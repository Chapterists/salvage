---
title: salvage crash
date: 2026-11-06
---

When Unreal crashes on a Mac, its own report marks the wrong thread as the one that crashed, and its symbolized call stack drops the frames it couldn't name, which are often the game's. `salvage crash` reads the crash on your own machine, finds the symbols of the exact build that crashed by UUID, and gets function, file and line back from `atos`: on a test project, the null dereference came out at the right line of the right file. When the symbols are from a different build, it says so instead of printing wrong lines. `salvage crash list` groups a project's crashes by their top frames in your own code. Nothing is uploaded.
