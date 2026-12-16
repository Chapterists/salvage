<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brand/salvage-lockup-dark.svg">
  <img alt="Salvage" src="assets/brand/salvage-lockup-light.svg" width="440">
</picture>

**Website:** [salvage.chapterists.com](https://salvage.chapterists.com) · **Releases:** [github.com/Chapterists/salvage/releases](https://github.com/Chapterists/salvage/releases)

Salvage is a command-line tool for people who make games with Unreal Engine on a Mac.

It is free and open source, under the MIT license.

## Features

- Checks the machine and engine setup, including Xcode, the Metal Toolchain, disk space and memory, and prints a fix for each problem.
- Compares each installed Xcode with the engine's supported range and Epic's recommendations, and prints the `DEVELOPER_DIR` that pins one per build.
- Installs LLDB formatters that show `FString`, `TArray`, `TSharedPtr` and other Unreal types as values in Xcode and LLDB.
- Generates a compile database and clangd config for a C++ project, for VS Code, Neovim or any editor that supports clangd.
- Symbolicates Unreal crash folders and macOS crash reports offline, matching each binary by UUID, and groups repeat crashes by signature.
- Finds what keeps a Windows-only plugin from building on macOS, adds Mac to its platform lists, and rebuilds and verifies it.
- Reports where memory goes from a memreport or LLM CSV, compares two captures, and can fail a CI run that exceeds a target machine size.
- Writes memory settings for 8, 12 and 16 GB machines into a project's config, with the reason for each value, and removes them with `--undo`.
- Includes an [Instruments package](crates/salvage/instruments/README.md) that shows Unreal's signposts as game and render thread frames and per-thread lanes.
- Prints JSON from `doctor`, `xcode`, `crash`, `refit` and `soundings` for use in scripts.
- Ships as a single binary for macOS, Windows and Linux.

## Installation

### Prebuilt binaries

Archives for macOS (universal), Windows (x86_64) and Linux (x86_64) are on the [releases page](https://github.com/Chapterists/salvage/releases), with a `SHA256SUMS` file. The macOS binary is signed and notarized.

On macOS:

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

If `~/.local/bin` is not on your `PATH`, add `export PATH="$HOME/.local/bin:$PATH"` to `~/.zshrc`.

### Building from source

Building requires Git and a stable Rust toolchain ([rustup.rs](https://rustup.rs)).

```sh
git clone https://github.com/Chapterists/salvage.git
cd salvage
cargo install --locked --path crates/salvage
```

This installs `salvage` to `~/.cargo/bin`.

### Uninstall

If you installed the LLDB formatters, run `salvage lldb uninstall` first. Then delete the `salvage` binary, or run `cargo uninstall salvage` if you built it from source.

## Requirements

- macOS on Apple silicon or Intel.
- Unreal Engine 5 (UE5).
- Xcode, for `clangd`, `crash`, `lldb`, `refit build` and `xcode`.

`doctor` (6 of its 12 checks), `soundings`, `trim`, `clangd` and `refit scan`, `patch` and `check` also run on Windows and Linux.

## Usage

```
salvage <command> [options]
```

Run `salvage doctor` in a project folder to check the machine and engine for common problems:

```sh
salvage doctor
salvage doctor --project ~/Projects/MyGame
salvage doctor --json
```

Run `salvage <command> --help` for the options of each command.

## Commands

| Command | Description |
| --- | --- |
| `doctor` | Check the machine and engine setup for common problems |
| `xcode` | List installed Xcode versions, check each against the engine, and pin one per build |
| `lldb` | Install LLDB formatters for Unreal types |
| `clangd` | Generate `compile_commands.json` and a clangd config for a project |
| `crash` | Symbolicate Unreal crash reports and group them by signature |
| `refit` | Scan, patch and rebuild Windows-only plugins for macOS |
| `soundings` | Report memory use from a memreport or LLM CSV |
| `trim` | Add memory tiers for 8, 12 and 16 GB machines to a project's config |

`trim`, `clangd`, `refit patch` and `lldb install` back up any file they change. `trim --undo`, `refit patch --undo` and `lldb uninstall` restore the originals.

### Engine discovery

Commands that need an engine use the project's engine association, then the Epic Games Launcher's installs, then the default install folder. On Linux, only source builds registered in `~/.config/Epic/UnrealEngine/Install.ini` are found. To choose an engine, pass `--engine <path>` (the folder that contains `Engine/`) or set `SALVAGE_ENGINE`.

## Instruments package

[crates/salvage/instruments](crates/salvage/instruments/README.md) contains an Instruments package that shows Unreal's os_signpost named events as game and render thread frames and per-thread lanes. Build it with:

```sh
xcrun instrumentbuilder -i crates/salvage/instruments/UnrealSignposts.instrpkg -o UnrealSignposts.instrdst
```

See [Unreal's signposts in Instruments](docs/instruments-unreal-signposts.md) for which builds emit signposts, how to enable them and how to record with `xctrace`.

## Documentation

- Command reference: [salvage.chapterists.com](https://salvage.chapterists.com)
- [Capturing memory runs](docs/benchmark-recipe.md) for `soundings`
- [LLDB formatters](crates/salvage/lldb/README.md)
- Benchmarks: [`trim` on the Third Person template](docs/soundings/trim-third-person-m4-16gb.md), [`refit` on Unreal Engine 5.8 plugins](docs/soundings/refit-ue58-mac.md), [`crash` on real crash reports](docs/soundings/crash-symbolication-m4.md)

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). This repository is public, and its checks keep secrets, internal material and Unreal Engine source out of it.

## Security

See [SECURITY.md](SECURITY.md). Do not open a public issue for a security problem or a leaked secret.

## License

[MIT](LICENSE). Made by [Chapterists](https://chapterists.com).

This repository contains no Unreal Engine source code or Epic content. Unreal and Unreal Engine are trademarks or registered trademarks of Epic Games, Inc. in the United States and elsewhere. Salvage is not affiliated with or endorsed by Epic Games.
