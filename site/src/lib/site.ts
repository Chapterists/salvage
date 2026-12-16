// Values shared by the page head, the JSON-LD and the sitemap.
import { readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { resolve } from "node:path";

export const SITE = "https://salvage.chapterists.com";
export const REPO = "https://github.com/Chapterists/salvage";
export const RELEASES = `${REPO}/releases`;
export const ORGANIZATION_ID = "https://chapterists.com/#organization";

// The home page's <title> and og:title.
export const HOME_TITLE = "Salvage – Command-line tools for Unreal Engine on Mac";

// The home page's meta description. The JSON-LD description reads this too.
export const DESCRIPTION =
  "Salvage is a free, open-source command-line tool for Unreal Engine on macOS that checks your setup, picks Xcode, symbolicates crashes and fixes plugins.";

// The share image for every page (public/images/og.png).
export const OG_IMAGE = { path: "/images/og.png", width: 1200, height: 630, alt: "Salvage, a Chapterists tool" };

// The command pages, in the order of the home page's Commands table.
export const COMMANDS = ["doctor", "xcode", "lldb", "clangd", "crash", "refit", "soundings", "trim"] as const;

// The build runs in site/, so the repository root is its parent.
const repoRoot = resolve(process.cwd(), "..") + "/";

// The CLI's version, from [workspace.package] in the root Cargo.toml.
function cargoVersion(): string {
  const toml = readFileSync(`${repoRoot}Cargo.toml`, "utf8");
  const section = toml.split(/^\[workspace\.package\]$/m)[1]?.split(/^\[/m)[0] ?? "";
  const version = section.match(/^version\s*=\s*"([^"]+)"/m)?.[1];
  if (!version) throw new Error("No version in [workspace.package] in Cargo.toml");
  return version;
}
export const VERSION = cargoVersion();

function git(args: string[]): string {
  return execFileSync("git", args, { cwd: repoRoot, encoding: "utf8" }).trim();
}

// A shallow clone (the default in GitHub Actions) has no history to date a
// file from: every file would get the newest commit's date.
let shallow: boolean | undefined;
function isShallow(): boolean {
  if (shallow === undefined) {
    try {
      shallow = git(["rev-parse", "--is-shallow-repository"]) !== "false";
    } catch {
      shallow = true;
    }
  }
  return shallow;
}

// The date of the last commit that touched a file, as YYYY-MM-DD. Returns
// nothing without git or full history, so the sitemap leaves lastmod out
// rather than guess.
export function lastCommitDate(path: string): string | undefined {
  if (isShallow()) return undefined;
  try {
    const date = git(["log", "-1", "--format=%cs", "--", path]);
    return date || undefined;
  } catch {
    return undefined;
  }
}
