# Unreal's signposts in Instruments

Unreal Engine can send every named event (the scopes Unreal Insights shows) to Apple's unified logging as os_signpost intervals. Instruments can show them next to Time Profiler, Metal and the rest. Out of the box Instruments has no idea what they mean, so you get a flat list under os_signpost. Salvage's Instruments package lays them out properly:

![Unreal's named events in Instruments with Salvage's package: game and render thread frames at the top, then one lane per thread with nested scopes](images/instruments-unreal-signposts.png)

*A blank Blueprint project from UE 5.9 (`-game`, Development editor binary, capped at 30 fps) on an M4 MacBook Pro with 16 GB, Xcode 27.3. The top lanes are frames: game thread frames of about 33 ms and render thread frames of about 3 ms. Under them is each thread's named events, nested.*

The package is in [crates/salvage/instruments](../crates/salvage/instruments/README.md). It has two instruments:

| Instrument | Lanes | Detail views |
| --- | --- | --- |
| Unreal Frames | Game Thread: one `FEngineLoop::Tick` per frame. Render Thread: one `FDeferredShadingSceneRenderer_Render` (or `FMobileSceneRenderer_Render`) per frame. Each is labelled with its duration. | Game and render thread frame lists, and a summary (count, average, min, max) |
| Unreal Named Events | One lane per thread (GameThread, RenderThread, RHIThread, RHISubmissionThread, the task workers and so on), with nested scopes stacked within the thread's own lane | Summary by thread then event (count, total, average, max), and every event |

## What Unreal sends, and when

Read from the UE 5.9 source (`Engine/Source/Runtime/Core/Private/Apple/ApplePlatformDebugEvents.cpp` and its headers):

- **The signposts.** Each named event is an os_signpost interval on subsystem `com.epicgames.namedevents`, category `PointsOfInterest`, signpost name `NamedEvent`. The message is just the event's name. Every `SCOPED_NAMED_EVENT` sends one, and so does every cycle stat when `stats.NamedEvents` is on.
- **Which builds.** Debug and Development only. The code is behind `APPLE_PROFILING_ENABLED`, which defaults to `UE_BUILD_DEBUG | UE_BUILD_DEVELOPMENT`. Test and Shipping builds send nothing. A build with FramePro enabled doesn't send them either. The Development editor binary that comes with the launcher (`UnrealEditor -game`) qualifies.
- **The switch.** The console variable `Apple.InstrumentsEvents` turns them on. It's 0 by default, and Epic's own help text warns that it has "a noticeable performance impact". Set it on the command line (`-dpcvars=Apple.InstrumentsEvents=1`), in the console, or at a given frame with `-csvExecCmds` (below).
- **Frames.** Unreal also emits a `Frame N` named event, but only while Unreal Insights' CPU channel is off, and that channel is on by default. While it's on, the frame event is named just ` N`. So the package doesn't use it: it takes `FEngineLoop::Tick` for the game thread and the scene renderer's `Render` for the render thread. Both come once per frame.
- **The RHI thread** has no per-frame scope of its own. Its work shows as many `RHI_Translate`, `RHI_SubmitToGPU` and `RHI_CloseChain` events per frame, in its lane under Unreal Named Events.
- **Not covered:** the `-Instruments` command-line profiler. Its frame marker uses the older kdebug signposts, not os_signpost, and it tries to start `/usr/bin/instruments`, which no longer ships with Xcode.

## Before you start

Unreal's editor binary checks for the Metal compiler as it starts and quits if it can't run it. Since Xcode 26 the Metal Toolchain is a separate download. `salvage doctor` checks for it, and `salvage xcode` checks every Xcode you have and shows which one builds use:

```sh
salvage doctor
xcodebuild -downloadComponent MetalToolchain   # if it says the Metal Toolchain is missing
```

Then build the package once:

```sh
xcrun instrumentbuilder -i crates/salvage/instruments/UnrealSignposts.instrpkg -o UnrealSignposts.instrdst
```

## Record a game

Instruments only keeps so many signposts in one recording (see the limits below), and a blank level already sends 20,000 to 26,000 named events a second. So record a few seconds of the part you care about, not the whole session. These two ways were tried on the machine above.

**Launch it, and switch the events on for a window of frames.** xctrace launches the game, so event names come through in full (see why below). `-csvExecCmds` turns the events on at frame 300, and the game quits by itself at frame 390, which ends the recording:

```sh
UE="/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
xcrun xctrace record --package UnrealSignposts.instrdst \
  --instrument "Unreal Frames" --instrument "Unreal Named Events" \
  --time-limit 2m --output unreal.trace \
  --launch -- "$UE" "$PWD/MyGame.uproject" -game -windowed -resx=1280 -resy=720 \
     -ExecCmds="t.MaxFPS 30" \
     -csvCaptureFrames=390 -ExitAfterCsvProfiling \
     -csvExecCmds="300:Apple.InstrumentsEvents 1"
```

That recorded 90 frames and 79,465 named events over 3 seconds: game thread frames at a median 33.3 ms (the 30 fps cap) and render thread frames at a median 3.4 ms. Pick the frames to suit your game. Don't switch the events off again before the recording ends: scopes that are open at that moment never get their end, and Instruments draws them running on to the end of the recording.

**Or start the game yourself and attach for a few seconds.** Start it with `OS_ACTIVITY_DT_MODE=YES` so names aren't redacted, and with the events on:

```sh
OS_ACTIVITY_DT_MODE=YES "$UE" "$PWD/MyGame.uproject" -game -windowed -dpcvars=Apple.InstrumentsEvents=1 &
# ...once it's running the part you want:
xcrun xctrace record --package UnrealSignposts.instrdst \
  --instrument "Unreal Frames" --instrument "Unreal Named Events" \
  --time-limit 3s --output unreal.trace --attach "$(pgrep -x UnrealEditor)"
```

That recorded 74 frames and 58,973 named events in 3 seconds. It's the recording in the screenshot.

Open the result with `open unreal.trace`. Selecting a row in a frame list scrolls the timeline to that frame. The package's instruments are also in the Instruments app's library once it's installed, so you can add them to any template, such as Time Profiler. That combination wasn't tried here.

## Limits found on the way

- **Names are redacted when you attach.** Unreal sends the name through `%s`, and the unified log treats that as private. A process xctrace launches has private data shown. One you attach to has it hidden, and every event arrives with the same placeholder name, unless the process was started with `OS_ACTIVITY_DT_MODE=YES`.
- **Recordings stop taking signposts after a while.** With Xcode 27.3, xctrace stopped recording signposts after about 222,000 intervals from the test emitter, whether they came at 8,000 or 25,000 a second, and after about 100,000 to 126,000 from Unreal, whose names are longer. Nothing reports it: the recording runs to its time limit and the lanes just end. The game kept running and emitting. Base templates (Blank or Logging) made no difference, and windowed recording (`--window`) recorded nothing for these instruments. Keep recordings short or switch the events on late, as above.
- **`stats.NamedEvents 1` multiplies the volume.** Every cycle stat becomes a signpost too. In one launch it filled the limit within about five seconds of gameplay. Use it with very short windows.
- **The overhead is real.** Each event costs an Objective-C string and a block on top of the signpost. With the events on, most frames held the 30 fps cap, but in one of the two launch recordings two stretches of about half a second ran at around 100 ms a frame. Use these recordings to see what runs when and in what order, and take absolute timings from Unreal Insights or Time Profiler.

## How it was checked

`crates/salvage/instruments/tests/run_tests.py` builds the package, records a small C program that makes the same signpost calls as Unreal on threads named like Unreal's, and checks the lanes, the per-thread nesting, and that look-alike names such as `Frame Sync Time` and `FSceneRenderer_RenderShadowDepthMaps` aren't taken for frames. CI runs it on macOS. The recordings above were made with UE 5.9 on an M4 MacBook Pro with 16 GB, macOS 27.2.1 and Xcode 27.3, in December 2026.
