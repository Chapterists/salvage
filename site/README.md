# Salvage site

The source for the Salvage website: a static site built with [Astro](https://astro.build), served by a Cloudflare Worker at salvage.chapterists.com. [docs/deploying-the-site.md](../docs/deploying-the-site.md) covers how.

## Run it

You need Node.js 22.23.4 or newer.

```sh
cd site
npm ci
npm run dev       # http://localhost:4321, reloads as you edit
npm run build     # writes the static site to site/dist/
```

CI builds the site on every pull request that touches it (`.github/workflows/site.yml`). Pushes to `main` that touch it run `.github/workflows/deploy-site.yml`, which deploys only once the Cloudflare secrets exist; until then it does nothing.

## Where things are

| Path | What it is |
| --- | --- |
| `src/pages/index.astro` | The home page: what Salvage is, how to install it, the commands and links to the docs. |
| `src/pages/docs/` | One page per `salvage` subcommand. |
| `src/examples/` | Real terminal output shown on the pages, captured with `--color never` and `COLUMNS=80`. Doctor's comes from one Mac; soundings' comes from the sample captures in `crates/salvage/tests/fixtures/`. Regenerate them when the output changes. |
| `src/lib/` | Numbers copied from the write-ups in `docs/soundings/`. If one changes there, change it here. |
| `src/components/Install.astro` | The one place the site says how to install `salvage`. Change it (and the README's "Get it" section) when there's a release. |
| `src/components/Terminal.astro` | Shows real command output, with the CLI's marks set in weight rather than color. |
| `src/layouts/` | `Base.astro` (header, footer) and `Page.astro` (every page but the home page). |
| `src/styles/global.css` | Colors, type and the shared styles. |
| `public/fonts/` | Self-hosted fonts, each with its license. |
| `public/images/mark-ink.svg`, `public/images/signoff-ink.svg` | The Chapterists lighthouse (header) and the "From the desk of Chapterists" sign-off lockup (footer), from chapterists.com. Used as CSS masks in the page's ink. Never retype, rearrange or crop them. |
| `public/_headers` | Security headers and caching, read by Cloudflare when the site is served. |
| `public/_redirects` | Old addresses from the earlier site, sent to where their content lives now. |
| `public/robots.txt`, `src/pages/sitemap.xml.ts` | For search engines. The sitemap lists every page except the 404. |
| `wrangler.jsonc` | The Cloudflare Worker that serves `dist/` at salvage.chapterists.com. |
| `public/` (icons) | `favicon.svg`, `favicon.ico`, `favicon-32.png`, `apple-touch-icon.png`, `icon-192.png`, `icon-512.png` and `site.webmanifest`. |

## Design notes

- **Few pages.** The home page and one page per command. Longer write-ups stay in `docs/` on GitHub and the site links to them.
- **Colors:** dark only, as on chapterists.com: paper ink (`#F1ECE0`) on `#000B09`, at 100% for text, 86% for labels, 72% for secondary text, 50% for faint text and 15% for rules. Links are ink with a 1 px underline at 55% that goes full on hover. There is no accent color.
- **Type:** Quarto for headings, loaded from chapterists.com under Chapterists' license (never commit Quarto files; Georgia shows until it loads). Lora (SIL Open Font License) for reading, 19 px on desktop and 18 px on phones, and IBM Plex Mono (SIL Open Font License) for commands and output. No text under 13 px.
- **No decoration.** No illustrations or icons. The only marks are the lighthouse in the header and the sign-off at the foot of every page.
- **Content-Security-Policy:** every page carries one in a `<meta>` tag, with hashes Astro works out at build time (`security.csp` in `astro.config.mjs`), and `public/_headers` adds `frame-ancestors`. Scripts, styles and images have to come from the site itself; fonts may also come from chapterists.com, for Quarto.
- **Copy:** plain and specific, one idea per sentence, sentence case, American spelling, no em dashes. Never describe something as available before it ships.
