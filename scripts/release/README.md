# Releasing a tool

Salvage is a toolbox, and each tool releases on its own: its own tag, its own GitHub Release, and notes that only list changes to its own files. A tool can be part of the `salvage` command, or a separate thing with its own folder and build, such as a Mac app, an Unreal plugin or an editor add-on.

| Tool | Tag | Release title | Workflow |
| --- | --- | --- | --- |
| The `salvage` command | `cli-v<version>` | salvage command `<version>` | `.github/workflows/release-cli.yml` |

## How a release runs

1. A tool's own workflow, `release-<tool>.yml`, checks that the tag matches the version, builds the tool, and uploads the files to publish as artifacts named `<tool>-<anything>`.
2. It then calls the shared workflow, `release-publish.yml`. That workflow writes `SHA256SUMS`, writes the notes (an intro, then the commits since the tool's previous tag that touch the tool's paths), and publishes the GitHub Release.

Publishing only happens for a pushed tag with the tool's prefix. A manual run, or one from a pull request that changes the release tooling, is a dry run: everything is built and uploaded as workflow artifacts, and the notes appear in the run summary.

## Adding a tool

Say the tool is a Mac app in `apps/example/`, released from `example-v<version>` tags.

1. **Intro:** write `scripts/release/intros/example.md`. It's the top of every release's notes (what the tool is, how to install it, caveats such as signing). `{{version}}` is replaced with the version.
2. **Workflow:** add `.github/workflows/release-example.yml`:
   - Trigger on `push: tags: ['example-v*']` and `workflow_dispatch`.
   - Run a job that works out the version (however the tool stores it) and checks it with `scripts/release/check-tag.sh example-v <version>`.
   - Run a build job on whatever runner the tool needs. It should produce its archives or installers and upload them with `actions/upload-artifact`, named `example-<platform>`.
   - Run a `release` job with `permissions: contents: write` that calls the shared workflow:

     ```yaml
     uses: ./.github/workflows/release-publish.yml
     with:
       tool: example
       tag-prefix: example-v
       title: Salvage Example
       version: ${{ needs.version.outputs.version }}
       notes-intro: scripts/release/intros/example.md
       notes-paths: apps/example scripts/release/intros/example.md .github/workflows/release-example.yml
     ```

3. **Table:** add a row to the table above.

Nothing in `release-publish.yml` or the shared scripts needs to change. Pin every action by commit SHA, like the existing workflows.

## Signing and notarizing the macOS command

The release workflow publishes the macOS archive unsigned. After a `cli-v*` release, a maintainer with the Developer ID can sign and notarize it on a Mac with `scripts/release/mac-sign-notarize.sh`. It needs Xcode's command line tools and five environment variables, which it never prints:

| Variable | What it is |
| --- | --- |
| `SALVAGE_SIGN_IDENTITY` | The Developer ID Application identity, by name or SHA-1 |
| `SALVAGE_SIGN_KEYCHAIN` | The keychain that holds that identity's certificate and private key |
| `SALVAGE_NOTARY_KEY` | Path to the App Store Connect API key (`.p8`) used for notarization |
| `SALVAGE_NOTARY_KEY_ID` | That key's ID |
| `SALVAGE_NOTARY_ISSUER` | That key's issuer ID |

Download the archive, check it, and run the script on it:

```sh
gh release download cli-v0.1.0 -R Chapterists/salvage -p 'salvage-*-macos-*.tar.gz' -p SHA256SUMS -D /tmp/salvage-release
(cd /tmp/salvage-release && shasum -a 256 -c SHA256SUMS --ignore-missing)
scripts/release/mac-sign-notarize.sh /tmp/salvage-release/salvage-0.1.0-macos-universal.tar.gz ~/salvage-signed/cli-v0.1.0
```

The script signs `salvage` with the hardened runtime and a secure timestamp, zips it with `ditto`, submits it with `xcrun notarytool submit --wait` (and prints `notarytool log` if Apple rejects it), then checks the result with `codesign --verify --strict`, `codesign -dv` and `spctl`. It writes an archive with the same name and layout as the release's into the output folder and prints its sha256.

A few things to know:

- Keep the signing certificate out of your login keychain if you can: import the `.p12` into a temporary keychain made with `security create-keychain`, run `security set-key-partition-list -S apple-tool:,apple:,codesign:` on it so `codesign` can use the key without a prompt, add it to the search list for the run, and delete it afterwards.
- A bare command-line binary can't be stapled, so Gatekeeper looks up the notarization ticket online the first time a downloaded copy runs. `spctl --assess --type execute` rejects a bare binary as "not an app" even when it is notarized; the script's second check, `spctl --assess --type open --context context:primary-signature`, is the one that should say `source=Notarized Developer ID`.
- The script doesn't upload anything. Replacing the release's macOS archive also means updating `SHA256SUMS` and the "not signed yet" part of `scripts/release/intros/cli.md`.
