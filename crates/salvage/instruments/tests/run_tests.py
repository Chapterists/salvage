#!/usr/bin/env python3
"""Build the Unreal Signposts Instruments package and check it on a recording.

Builds UnrealSignposts.instrpkg with instrumentbuilder, records
emit_signposts.c (which makes the same os_signpost calls Unreal does) with
xctrace and the package's two instruments, exports the tables and checks:

- every frame shows up in the game thread and render thread frame lanes, and
  look-alike names ("Frame Sync Time", FSceneRenderer_RenderShadowDepthMaps)
  don't;
- every named event shows up, on the thread that sent it;
- nesting is laid out per thread: a thread's outermost scope is on row 0 of
  its own lane, whatever the other threads are doing.

Needs macOS with Xcode. Usage: python3 crates/salvage/instruments/tests/run_tests.py [-v]
"""

import collections
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.join(HERE, "..", "UnrealSignposts.instrpkg")
EMITTER = os.path.join(HERE, "emit_signposts.c")
FRAMES = 60
EVENTS_PER_FRAME = 12

VERBOSE = "-v" in sys.argv[1:]


def run(cmd, echo=True, **kwargs):
    if VERBOSE:
        print("+", " ".join(cmd), flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True, **kwargs)
    if VERBOSE and echo and result.stdout.strip():
        print(result.stdout.strip())
    if result.returncode != 0:
        sys.stderr.write(result.stdout + result.stderr)
        raise SystemExit(f"command failed ({result.returncode}): {' '.join(cmd)}")
    return result


def export_rows(trace, schema):
    """Return the rows of one table as dicts of mnemonic -> display text."""
    xpath = f'/trace-toc/run[@number="1"]/data/table[@schema="{schema}"]'
    out = run(["xcrun", "xctrace", "export", "--input", trace, "--xpath", xpath], echo=False).stdout
    root = ET.fromstring(out)
    node = root.find("node")
    if node is None:
        raise SystemExit(f"table {schema} is missing from the trace")
    columns = [c.findtext("mnemonic") for c in node.find("schema").findall("col")]
    seen = {}
    rows = []
    for row in node.findall("row"):
        values = {}
        for mnemonic, cell in zip(columns, list(row)):
            if "ref" in cell.attrib:
                cell = seen[cell.attrib["ref"]]
            else:
                seen[cell.attrib["id"]] = cell
            values[mnemonic] = cell.attrib.get("fmt", cell.text)
        rows.append(values)
    return rows


def thread_name(fmt):
    # "RenderThread 0 (0x1a2b3c) (emit_signposts, pid: 123)" -> "RenderThread 0"
    return re.sub(r" \(0x[0-9a-f]+\).*$", "", fmt)


def main():
    if sys.platform != "darwin":
        raise SystemExit("needs macOS")
    failures = []

    def check(ok, message):
        if VERBOSE or not ok:
            print(("ok   " if ok else "FAIL ") + message)
        if not ok:
            failures.append(message)

    work = tempfile.mkdtemp(prefix="salvage-instruments-")
    try:
        package = os.path.join(work, "UnrealSignposts.instrdst")
        built = run(["xcrun", "instrumentbuilder", "-i", PACKAGE, "-o", package])
        check("warning:" not in built.stdout + built.stderr, "package builds without warnings")

        emitter = os.path.join(work, "emit_signposts")
        run(["xcrun", "clang", "-O1", "-o", emitter, EMITTER])

        trace = os.path.join(work, "emit.trace")
        run([
            "xcrun", "xctrace", "record",
            "--package", package,
            "--instrument", "Unreal Frames",
            "--instrument", "Unreal Named Events",
            "--time-limit", "60s", "--no-prompt",
            "--output", trace,
            "--launch", "--", emitter, str(FRAMES),
        ])

        game = export_rows(trace, "unreal-game-frame")
        render = export_rows(trace, "unreal-render-frame")
        events = export_rows(trace, "unreal-named-event")

        check(len(game) == FRAMES, f"game thread frames: {len(game)}, expected {FRAMES}")
        check(all(thread_name(r["thread"]) == "GameThread" for r in game), "game thread frames are on GameThread")
        check(len(render) == FRAMES, f"render thread frames: {len(render)}, expected {FRAMES}")
        check(
            all(r["event"] == "FDeferredShadingSceneRenderer_Render" for r in render),
            "render thread frames are FDeferredShadingSceneRenderer_Render only",
        )

        expected = FRAMES * EVENTS_PER_FRAME
        check(len(events) == expected, f"named events: {len(events)}, expected {expected}")

        by_thread = collections.defaultdict(collections.Counter)
        rows_by_name = collections.defaultdict(set)
        for r in events:
            t = thread_name(r["thread"])
            by_thread[t][r["event"]] += 1
            rows_by_name[(t, r["event"])].add(int(r["layout-qualifier"]))

        check(by_thread["GameThread"]["FEngineLoop::Tick"] == FRAMES, "FEngineLoop::Tick is on GameThread once a frame")
        check(by_thread["RenderThread 0"]["InitViews"] == FRAMES, "InitViews is on RenderThread 0 once a frame")
        check(by_thread["RHIThread"]["RHI_Translate"] == 2 * FRAMES, "RHI_Translate is on RHIThread twice a frame")

        # Per-thread layout: each thread's outermost scopes sit on row 0 and
        # their children one row down, regardless of the other threads.
        for key, row in [
            (("GameThread", "FEngineLoop::Tick"), 0),
            (("GameThread", "Tick_Engine"), 1),
            (("GameThread", "UWorld_Tick"), 2),
            (("RenderThread 0", "FDeferredShadingSceneRenderer_Render"), 0),
            (("RenderThread 0", "BasePass"), 1),
            (("RHIThread", "RHI_Translate"), 0),
        ]:
            check(rows_by_name[key] == {row}, f"{key[1]} on {key[0]} is on row {row} (got {sorted(rows_by_name[key])})")
    finally:
        shutil.rmtree(work, ignore_errors=True)

    if failures:
        raise SystemExit(f"{len(failures)} check(s) failed")
    print("all Instruments package checks passed")


if __name__ == "__main__":
    main()
