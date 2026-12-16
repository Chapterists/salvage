# Instruments package for Unreal's signposts

`UnrealSignposts.instrpkg` is an Instruments package that shows the os_signpost intervals Unreal Engine emits on a Mac. It adds two instruments:

- **Unreal Frames**: a Game Thread lane (one `FEngineLoop::Tick` per frame) and a Render Thread lane (one `FDeferredShadingSceneRenderer_Render` or `FMobileSceneRenderer_Render` per frame), each labelled with how long it took, plus a frame list and a summary.
- **Unreal Named Events**: every named event, one lane per thread (GameThread, RenderThread, RHIThread and the task workers), nested as the scopes were, plus a summary by thread and event and a full list.

Build it with Xcode's `instrumentbuilder`, which needs no GUI:

```sh
xcrun instrumentbuilder -i crates/salvage/instruments/UnrealSignposts.instrpkg -o UnrealSignposts.instrdst
```

Then record with `xctrace record --package UnrealSignposts.instrdst --instrument "Unreal Frames" --instrument "Unreal Named Events" ...`. To use it in the Instruments app, open `UnrealSignposts.instrdst` and Instruments offers to install it; uninstall it again from Instruments' Settings, under Packages.

[docs/instruments-unreal-signposts.md](../../../docs/instruments-unreal-signposts.md) is the guide: what Unreal emits and in which builds, how to turn it on, verified commands for recording a game, and the limits found on the way.

## Why a package and not a .tracetemplate

A `.tracetemplate` is a binary archive that only the Instruments app writes (File > Save As Template). Instruments packages are XML, build from the command line and give full control of the lanes. If you'd like a template, open a recording made with the package and save it as one.

## How it was written

From Instruments' package schema (`instrument_package.xsd` in Xcode) and the signpost calls in the engine's `ApplePlatformDebugEvents.cpp`, read on UE 5.9. It contains no engine code.

## Tests

`tests/emit_signposts.c` makes the same os_signpost calls Unreal does, on threads named like Unreal's. `tests/run_tests.py` builds the package, records the emitter with xctrace and checks the frame lanes, that every event lands on the thread that sent it, and that nesting is laid out per thread. CI runs it on macOS:

```sh
python3 crates/salvage/instruments/tests/run_tests.py -v
```
