# Newleaf Library

Newleaf Library is an independent recovery publishing initiative created by [Matt Livingston](https://mattlivingston.com/). This repo contains the static homepage for [newleafbook.com](https://newleafbook.com/).

## Local development

From the repo root, serve the checked-in site with Python 3.9 or later.

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory public
```

Open [localhost:8000](http://127.0.0.1:8000/). The page runs entirely as HTML and CSS with local images and fonts. There are no package installs or browser scripts.

- `content/index.template.html` holds the page structure and editorial copy.
- `content/publications.json` holds publication copy, metadata, cover dimensions and release details.
- `scripts/render.py` turns the template and publication data into `public/index.html`.
- `public/assets/` holds the CSS, WebP cover, illustrations, favicon and licensed fonts. The Fraunces and Inter SIL Open Font Licenses ship with their font files.

After editing the template or catalogue, regenerate and check the deployable HTML.

```sh
python3 scripts/render.py
python3 scripts/render.py --check
```

Include the updated `public/index.html` with the source changes.

## Cloudflare Pages

Deploy the contents of `public/`. Serve this directory directly so `index.html` sits at the site root and authoring files stay outside the deploy.

- **Git integration.** In Workers & Pages, continue to Pages and import the repository. Choose the production branch, use no framework preset, enter `exit 0` as the build command, and set the build output directory to `public`. Deploy the branch. [Cloudflare static HTML deployment](https://developers.cloudflare.com/pages/framework-guides/deploy-anything/)
- **Direct Upload.** For a Pages project created for Direct Upload, run `npx wrangler pages deploy public --project-name <project-name> --branch main` from the repo root after signing in to Wrangler. Use your configured production branch if it differs. Wrangler also deploys the redirect middleware from `functions/`. [Cloudflare Direct Upload](https://developers.cloudflare.com/pages/get-started/direct-upload/)
- **Custom domain.** Attach `newleafbook.com` and `www.newleafbook.com` in the Pages project's **Custom domains** tab. Point both hostnames at `newleafbook-pages.pages.dev` with proxied CNAME records. The apex domain must be a Cloudflare zone in the same account as the Pages project and use Cloudflare nameservers. After Cloudflare reports both domains active, verify HTTPS on the apex and check that HTTP and www redirect to the HTTPS apex with their path and query preserved. The Pages middleware in `functions/_middleware.js` handles those redirects. [Cloudflare Pages custom domains](https://developers.cloudflare.com/pages/configuration/custom-domains/)

## Add a publication

1. Place its cover in `public/assets/images/`. Export a WebP at the artwork's native aspect ratio.
2. Add an entry to the `publications` array in `content/publications.json`. Copy the first entry as a guide and give the new record a unique, URL-friendly `id`. Set its title, subtitle, author, description paragraphs, cover filename, pixel dimensions, alt text, status, format, price and ISO currency code. Supported formats are `ebook` and `paperback`.
   To list a free book that isn't a Newleaf Library title, set its `publisher` (for example `"Matt Livingston"`). It appears in a separate section titled by the top-level `elsewhere` field, and its `pageUrl` and cover `src` may be HTTPS URLs on another site. An optional `note` (`text`, `linkText`, `href`) adds one linked line after a book's description.
3. The top-level `featured` field selects the lead book. Additional entries appear beneath it in catalogue order. When changing the featured selection, review the homepage's first-release copy and the workbook section for relevance.
4. Regenerate the HTML, preview the layout, and deploy.

## Launch the featured ebook

1. Put the release file in `public/downloads/`, or use a public, direct HTTPS file URL.
2. In the featured publication record, change `status` from `coming-soon` to `available` and set `downloadUrl` to the actual file path relative to `public/` or to the HTTPS URL. Keep `price` at `0` for the inaugural ebook. If the book has its own landing page under `public/` (for example `public/sober-now-what/index.html`), set `pageUrl` to that folder path with a trailing slash, such as `sober-now-what/`, instead of or as well as `downloadUrl`. The homepage then links to the page and uses its URL in the Book metadata.
3. Run `python3 scripts/render.py`. The generated site switches the status to **Available**, adds the download link and includes the available offer in the Book metadata. Local paths use the browser's download behavior. For an external file, configure its host to send `Content-Disposition: attachment` if a direct download is desired.
4. Test the link in the preview and again after deployment.
