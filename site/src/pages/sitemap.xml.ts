// sitemap.xml: every page on the site, from the files in src/pages. Uses the
// `site` URL in astro.config.mjs, so every entry is https://salvage.chapterists.com.
// Each <lastmod> is the date of the last commit that touched the page's file,
// never the build time.
import type { APIRoute } from "astro";
import { lastCommitDate } from "../lib/site";

const files = Object.keys(import.meta.glob("./**/*.astro"));

export const GET: APIRoute = ({ site }) => {
  const pages = files
    .map((file) => file.replace(/^\.\//, "").replace(/\.astro$/, ""))
    .filter((page) => page !== "404" && !page.includes("["))
    .map((page) => ({
      path: page === "index" ? "/" : `/${page.replace(/\/?index$/, "")}/`,
      lastmod: lastCommitDate(`site/src/pages/${page}.astro`),
    }))
    .sort((a, b) => a.path.localeCompare(b.path));
  const urls = pages
    .map(({ path, lastmod }) => `  <url><loc>${new URL(path, site)}</loc>${lastmod ? `<lastmod>${lastmod}</lastmod>` : ""}</url>`)
    .join("\n");
  const body = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>\n`;
  return new Response(body, { headers: { "Content-Type": "application/xml; charset=utf-8" } });
};
