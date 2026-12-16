#!/usr/bin/env bash
# Signs and notarizes the macOS salvage command from a cli-v* release archive,
# then checks the result. Run it on a Mac with Xcode's command line tools.
#
#   scripts/release/mac-sign-notarize.sh <salvage-X.Y.Z-macos-universal.tar.gz> <out-dir>
#
# Environment (all required; the script never prints them):
#   SALVAGE_SIGN_IDENTITY   Developer ID Application identity (name or SHA-1)
#   SALVAGE_SIGN_KEYCHAIN   keychain that holds the identity's certificate and key
#   SALVAGE_NOTARY_KEY      path to the App Store Connect API key (.p8)
#   SALVAGE_NOTARY_KEY_ID   that key's ID
#   SALVAGE_NOTARY_ISSUER   that key's issuer ID
#
# Writes <out-dir>/<same archive name>, with the same layout as the release
# archive but a signed, notarized binary, and prints its sha256. A bare
# command-line binary can't be stapled, so Gatekeeper checks the notarization
# ticket online the first time the binary runs.
set -euo pipefail

usage="usage: $0 <salvage-X.Y.Z-macos-universal.tar.gz> <out-dir>"
archive="${1:?$usage}"
out_dir="${2:?$usage}"

missing=()
for var in SALVAGE_SIGN_IDENTITY SALVAGE_SIGN_KEYCHAIN SALVAGE_NOTARY_KEY SALVAGE_NOTARY_KEY_ID SALVAGE_NOTARY_ISSUER; do
  [ -n "${!var:-}" ] || missing+=("$var")
done
if [ "${#missing[@]}" -gt 0 ]; then
  echo "mac-sign-notarize: not set: ${missing[*]}" >&2
  exit 2
fi
[ -f "$archive" ] || { echo "mac-sign-notarize: no such archive: $archive" >&2; exit 2; }
[ -f "$SALVAGE_NOTARY_KEY" ] || { echo "mac-sign-notarize: SALVAGE_NOTARY_KEY is not a file" >&2; exit 2; }
[ -f "$SALVAGE_SIGN_KEYCHAIN" ] || { echo "mac-sign-notarize: SALVAGE_SIGN_KEYCHAIN is not a file" >&2; exit 2; }

name="$(basename "$archive")"
case "$name" in
  salvage-*-macos-*.tar.gz) base="${name%.tar.gz}" ;;
  *) echo "mac-sign-notarize: expected a salvage-<version>-macos-<arch>.tar.gz archive, got $name" >&2; exit 2 ;;
esac

mkdir -p "$out_dir"
out_dir="$(cd "$out_dir" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

tar -xzf "$archive" -C "$work"
bin="$work/$base/salvage"
[ -f "$bin" ] || { echo "mac-sign-notarize: $base/salvage not found in the archive" >&2; exit 1; }

echo "==> codesign"
codesign --force --options runtime --timestamp \
  --keychain "$SALVAGE_SIGN_KEYCHAIN" --sign "$SALVAGE_SIGN_IDENTITY" "$bin"

echo "==> notarytool submit"
zip="$work/$base-notarize.zip"
ditto -c -k --keepParent "$bin" "$zip"
result="$work/notary.plist"
xcrun notarytool submit "$zip" \
  --key "$SALVAGE_NOTARY_KEY" --key-id "$SALVAGE_NOTARY_KEY_ID" --issuer "$SALVAGE_NOTARY_ISSUER" \
  --wait --output-format plist > "$result" || true
id="$(plutil -extract id raw -o - "$result" 2>/dev/null || true)"
status="$(plutil -extract status raw -o - "$result" 2>/dev/null || true)"
echo "submission: ${id:-none}"
echo "status: ${status:-unknown}"
if [ "$status" != "Accepted" ]; then
  if [ -n "$id" ]; then
    echo "==> notarytool log"
    xcrun notarytool log "$id" \
      --key "$SALVAGE_NOTARY_KEY" --key-id "$SALVAGE_NOTARY_KEY_ID" --issuer "$SALVAGE_NOTARY_ISSUER" || true
  fi
  echo "mac-sign-notarize: notarization did not succeed" >&2
  exit 1
fi

echo "==> codesign --verify"
codesign --verify --strict --verbose=2 "$bin"

echo "==> codesign -dv"
details="$(codesign -dv --verbose=4 "$bin" 2>&1)"
grep -E '^(Identifier=|Format=|CodeDirectory |Authority=|Timestamp=|TeamIdentifier=|Runtime Version=)' <<<"$details" || true
grep -Eq 'flags=0x[0-9a-f]+\([^)]*runtime' <<<"$details" \
  || { echo "mac-sign-notarize: hardened runtime flag missing" >&2; exit 1; }
grep -q '^Timestamp=' <<<"$details" \
  || { echo "mac-sign-notarize: no secure timestamp" >&2; exit 1; }
grep -q '^Authority=Developer ID Application:' <<<"$details" \
  || { echo "mac-sign-notarize: not signed with a Developer ID Application identity" >&2; exit 1; }

echo "==> spctl"
# A bare binary isn't an app, so the execute check rejects it ("does not seem to
# be an app") even when it is notarized. The open check with the primary-signature
# context is the one that says "source=Notarized Developer ID".
spctl --assess --type execute -vv "$bin" 2>&1 || true
spctl --assess --type open --context context:primary-signature -vv "$bin" 2>&1 || true

rm -f "$zip" "$result"
(cd "$work" && COPYFILE_DISABLE=1 tar -czf "$out_dir/$name" "$base")
echo "==> signed archive"
(cd "$out_dir" && shasum -a 256 "$name")
echo "$out_dir/$name"
