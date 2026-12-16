<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/salvage-lockup-dark.svg">
  <img alt="Salvage" src="assets/brand/salvage-lockup-light.svg" width="440">
</picture>

### The tools we use to make our stories.

Salvage is Chapterists' open-source toolbox. Chapterists is a story company, and making stories takes a lot of tools. When one we've built is worth keeping, we haul it up, clean it off and share it here, under the MIT license.

It starts with Unreal Engine: lighter on low-RAM machines, better on a Mac.

## Why a toolbox

Every project leaves good tools behind: a script that fixed a build, a check that caught a problem before it cost a day, a setting that made a slow machine usable. Most of them stay buried in the project that needed them. Salvage is where we bring them up. A tool comes aboard when it's useful beyond the job it was made for.

Tools can be any shape: a command-line program, a Mac app, an Unreal plugin, an editor add-on. Each one is released on its own. More will join as the work on our stories needs them.

## First in the hold: Unreal Engine

Your machine has more in it than you think. RAM is expensive right now, and high-end games keep asking for more of it. A machine gets written off when a game or an editor wants more memory than it has, and upgrading is the usual answer. We would rather find out how much of that memory the work really needs, and cut what it doesn't. We don't sell you a new ship. We get yours sailing.

**Lighter Unreal.** Make Unreal Engine games and the editor run on lower-powered machines, memory first. A lighter is a barge that takes cargo off a ship so it can float into shallow water. That's the job: lighten the load so big games fit small machines.

**Unreal on Mac.** Make developing with Unreal Engine on macOS fast and pleasant.

Fixes that belong inside the engine go upstream to Epic Games as pull requests, so they reach everyone who uses Unreal, not only people who find this project. This repository never contains Unreal Engine source code or Epic content; that stays under Epic's license.

## What's in the box

### `salvage`, a command-line tool

One program with a subcommand for each job. It runs on macOS, Windows and Linux.

**`salvage doctor`** runs 12 checks on a Mac for the things that make Unreal Engine slow or broken: Xcode against the engine's supported range and Epic's documented versions, the Metal Toolchain, Rosetta, Mac shader formats, free space, caches, RAM, swap and the debugger's formatters. Each problem comes with a fix. On Windows and Linux it runs the 6 checks that aren't Mac-specific. It changes nothing; it reads your setup and prints fixes for you to run.

```sh
salvage doctor                      # finds your engine on its own
salvage doctor --project ~/Projects/MyGame
salvage doctor --json
```

Every command that needs an engine finds it on its own on macOS and Windows: the project's engine association, then the Epic Games Launcher's installs, then the default install folder. Linux has no Launcher, so there Salvage only finds a source build that the project's `EngineAssociation` names in `~/.config/Epic/UnrealEngine/Install.ini`. Otherwise, pass `--engine <path>` (the folder containing `Engine/`) or set it once with `export SALVAGE_ENGINE=/path/to/UE_5.8`. `salvage refit build` runs on macOS only, because BuildPlugin builds for the machine it runs on.

**`salvage crash`** symbolicates Unreal crashes on a Mac, offline. Give it an Unreal crash folder (`Saved/Crashes/<id>`), a macOS `.ips` report from `~/Library/Logs/DiagnosticReports`, a `.crash` file, or a project (its newest crash). It matches every image in the report to a dSYM or binary by UUID (Spotlight's dSYM index, the paths in the report, the engine and the project), runs `atos` for function, file and line, and says plainly which images have no symbols and why: a binary from a different build, or nothing on this machine. It also works around two gaps in what Unreal writes on a Mac: its crash report marks Unreal's own crash-handling thread as the one that crashed, and its symbolized call stack drops the frames it couldn't name, which are often your game's own. `--all-threads` shows every thread. Each crash gets a signature from its top frames in your own modules, skipping the engine's assert and crash plumbing, and `salvage crash list` groups a project's crashes by it, with counts and dates. **Nothing is uploaded**: it only reads files on this machine.

```sh
salvage crash                                   # the newest crash of the project in this folder
salvage crash ~/Library/Logs/DiagnosticReports/MyGame-2026-01-01-120000.ips
salvage crash "Saved/Crashes/CrashReport-UE-MyGame-pid-123-…" --all-threads
salvage crash list                              # this project's crashes, grouped by signature
```

What it isn't: Unreal's CrashReportClient collects the crash folder and sends it to a crash-reporting server (Epic's, or one you set up), and hosted services such as [Sentry](https://sentry.io) and [BugSplat](https://www.bugsplat.com) receive those reports and symbolicate them for a team. `salvage crash` is for one machine and no server. The engine's UnrealAtoS looks up one address at a time from Unreal's `.udebugsymbols` files, which Unreal makes for iOS and tvOS builds; `salvage crash` calls it when a binary has one next to it, and uses `atos` with dSYMs otherwise. [docs/soundings/crash-symbolication-m4.md](docs/soundings/crash-symbolication-m4.md) shows it on real crashes.

**`salvage xcode`** finds every installed Xcode (Spotlight, `/Applications`, `~/Applications`, and xcodes' list if you use it) and judges each against the engine you build with, using two sources: the Xcode range the engine's own `Apple_SDK.json` accepts, read from your install, and Epic's macOS requirements page, which is narrower and names versions that don't work (for UE 5.8: minimum 26.0, recommended 26.1.1, and "Xcode 26.4 is not compatible", although the engine's config accepts 15.2 to 27.9). Salvage keeps that page as a small table with the source and the date it was checked, and warns, rather than fails, about a version the config accepts but Epic warns against. It also checks that each Xcode has the Metal Toolchain and the Metal tools the engine's shader compiler runs, and shows what xcode-select and `DEVELOPER_DIR` point at. Then it prints the `DEVELOPER_DIR=...` to pin the right Xcode for that engine, per build, or writes a small wrapper script with `--wrapper`. It never runs sudo or changes xcode-select. Installing and switching Xcode is [xcodes](https://github.com/XcodesOrg/xcodes)' job: when no installed Xcode is right, Salvage prints the `xcodes install <version>` command to run. `salvage doctor` checks the active Xcode the same way and points here.

```sh
salvage xcode                       # every installed Xcode, judged for this project's engine
salvage xcode --wrapper ./ue-xcode  # also write a script: ./ue-xcode .../RunUAT.sh BuildCookRun ...
salvage xcode --json
```

**`salvage soundings`** reads a memreport or LLM CSV from an Unreal Engine game, shows where the memory goes, and measures the run against 8, 12 and 16 GB machines. Give it two captures and it shows what changed. It only reads capture files, and it measures memory; it doesn't save any by itself. [docs/benchmark-recipe.md](docs/benchmark-recipe.md) covers how to take captures worth comparing.

```sh
salvage soundings run.memreport                     # where the memory goes
salvage soundings before.memreport after.memreport  # what changed
salvage soundings run.memreport --require 8         # exit 1 unless it fits 8 GB (for CI)
```

**`salvage trim`** writes memory tiers for 8, 12 and 16 GB machines into a project's config: a smaller Nanite streaming pool on all three, a smaller Lumen surface cache and earlier garbage collection on 12 and 8 GB, and fewer virtual shadow map pages and a smaller texture pool on 8 GB. The tiers use Unreal's own device profiles and memory buckets, so each machine size gets its own settings and machines with more than 16 GB keep stock ones, apart from a smaller audio stream cache, which is set per platform. No tier pins a value above what a quality preset would use. Every value has its reason written next to it, with a link to Epic's page for the setting where there is one. `--editor` adds a low-RAM preset for the editor (fewer shader compile workers with a memory limit, static Content Browser thumbnails). It backs up each file before changing it, and `--undo` takes everything out again. On Epic's Third Person template on a 16 GB M4 Mac, the 8 GB tier took the game from 7,687 MB to 6,583 MB with no change in frame rate; [docs/soundings/trim-third-person-m4-16gb.md](docs/soundings/trim-third-person-m4-16gb.md) has the method, what didn't help, and what the numbers don't show yet.

```sh
salvage trim --dry-run   # which files would change, and what would be written; run in the project folder
salvage trim             # write the tiers
salvage trim --editor    # also the low-RAM editor preset
salvage trim --undo      # take everything out again
```

**`salvage refit`** gets Windows-only Unreal plugins running on a Mac, where the source allows it. Windows plugin binaries can't load in the Mac editor, so the way through is rebuilding from source. `scan` says, per plugin, whether it works on Mac and what's in the way: no Mac binaries, allow lists that leave Mac out, prebuilt Windows-only libraries, Windows API calls in the source, or no source at all, with files and lines. `patch` adds Mac to the allow lists on a copy inside your project (never in the engine install), backing up the `.uplugin`, and `--undo` puts it back. `build` runs BuildPlugin for Mac and then checks that every module really came out as a Mac binary, because a plugin that leaves Mac out "builds" on a Mac without compiling anything. [docs/soundings/refit-ue58-mac.md](docs/soundings/refit-ue58-mac.md) shows it on Epic's PSDImporter and across every plugin in UE 5.8.

```sh
salvage refit scan                          # the project's Plugins folder; run in the project folder
salvage refit scan --engine-plugins         # every plugin in the engine, including Fab ones installed there
salvage refit scan Plugins/SomePlugin       # one plugin, with everything in its way
salvage refit patch "/path/to/SomePlugin"   # copy into this project and let Mac through its allow lists
salvage refit build Plugins/SomePlugin --install   # build for Mac, check the binaries, put them in place
salvage refit patch Plugins/SomePlugin --undo      # put the .uplugin back
```

**`salvage lldb`** makes Xcode and LLDB show Unreal types as values instead of raw memory. This one does change your machine: `install` writes the formatter script to Salvage's data folder and adds one marked line to `~/.lldbinit` (and to `~/.lldbinit-Xcode`, if you have one), after backing each file up. `uninstall` takes both out again.

```sh
salvage lldb install     # adds one marked line to ~/.lldbinit, after backing it up
salvage lldb uninstall   # takes it out again
```

It covers `FString`, `FUtf8String`, `FName`, `FText`, `TStringView`, `TArray`, `TArrayView`, `TSparseArray`, `TSet`, `TMap`, `TMultiMap`, `TSharedPtr`, `TSharedRef`, `TWeakPtr`, `TUniquePtr`, `TObjectPtr`, `FSoftObjectPath`, `TSoftObjectPtr`, `TSoftClassPtr`, `TOptional`, `TVariant`, `FGuid`, `FGameplayTag`, and the math types `FVector`, `FVector2D`, `FVector4`, `FRotator`, `FQuat`, `FTransform`, `FIntPoint`, `FIntVector`, `FColor` and `FLinearColor`. The formatters were written from scratch; [crates/salvage/lldb/README.md](crates/salvage/lldb/README.md) has the details.

**`salvage clangd`** sets up clangd for a project's C++, so VS Code or Neovim can complete, navigate and check Unreal code without Xcode's indexer. It runs UnrealBuildTool to write `compile_commands.json` into the project and adds a `.clangd` tuned for Unreal. With `--vscode` or `--neovim` it also writes that editor's settings, backing up anything it replaces. `--refresh` only reruns UnrealBuildTool when build rules or the set of source files changed. Everything it writes is inside the project; delete the files (or restore the backups) to undo it. It's been tried on macOS with Epic's C++ templates. Windows and Linux are covered by unit tests only, and it hasn't been tried on a large project yet.

```sh
salvage clangd --vscode            # or --neovim; run in the project folder
salvage clangd --vscode --refresh  # after adding source files or changing Build.cs
```

#### Get it

Download salvage 0.1.0 from the [cli-v0.1.0 release](https://github.com/Chapterists/salvage/releases/tag/cli-v0.1.0). On a Mac, this downloads the universal binary, checks it against `SHA256SUMS` and puts it in `~/.local/bin`:

```sh
base=https://github.com/Chapterists/salvage/releases/download/cli-v0.1.0
curl -LO $base/salvage-0.1.0-macos-universal.tar.gz
curl -LO $base/SHA256SUMS
shasum -a 256 -c SHA256SUMS --ignore-missing
tar xzf salvage-0.1.0-macos-universal.tar.gz
mkdir -p ~/.local/bin
mv salvage-0.1.0-macos-universal/salvage ~/.local/bin/
salvage --version
```

If your shell can't find `salvage`, add `export PATH="$HOME/.local/bin:$PATH"` to `~/.zshrc` and open a new terminal.

The macOS binary isn't signed or notarized yet. Downloads made with `curl` run as they are. If you downloaded it in a browser, run `xattr -d com.apple.quarantine ~/.local/bin/salvage` once.

The [release page](https://github.com/Chapterists/salvage/releases/tag/cli-v0.1.0) also has archives for Windows x86_64 and Linux x86_64. Check them against the same `SHA256SUMS`.

##### Build from source

You need Git and a stable Rust toolchain ([rustup.rs](https://rustup.rs)).

```sh
git clone https://github.com/Chapterists/salvage.git
cd salvage
cargo install --locked --path crates/salvage   # puts salvage in ~/.cargo/bin
```

Or run it from the repository without installing: `cargo run -p salvage -- doctor`.

##### Remove it

First run `salvage lldb uninstall` if you installed the formatters. Then delete the binary, or run `cargo uninstall salvage` if you built it from source.

## Status

Early. One tool is in the box, and its first release is [cli-v0.1.0](https://github.com/Chapterists/salvage/releases/tag/cli-v0.1.0). `doctor` and `soundings` are how we find what to fix and check the fixes; neither cuts memory use by itself. `trim` is the first tool that does, and its measurements so far are in [docs/soundings](docs/soundings/).

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) first. This repository is public, and a few checks keep secrets, internal material and engine source out of it.

To report a security problem or a leaked secret, see [SECURITY.md](SECURITY.md). Please don't open a public issue for those.

## License

[MIT](LICENSE). Salvage is made by [Chapterists](https://chapterists.com).

Unreal and Unreal Engine are trademarks or registered trademarks of Epic Games, Inc. in the United States and elsewhere. Salvage is not affiliated with or endorsed by Epic Games.
