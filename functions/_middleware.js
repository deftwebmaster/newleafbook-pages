const canonicalHost = "newleafbook.com";

// Pages that used to live on this site and now live elsewhere.
const movedPrefixes = [
  ["/sober-by-design", "https://mattlivingston.com/books/sober-by-design/"],
];

export function onRequest({ request, next }) {
  const url = new URL(request.url);

  for (const [prefix, destination] of movedPrefixes) {
    if (url.pathname === prefix || url.pathname.startsWith(`${prefix}/`)) {
      return Response.redirect(destination, 301);
    }
  }

  const isWww = url.hostname === `www.${canonicalHost}`;
  const isHttpApex = url.hostname === canonicalHost && url.protocol === "http:";

  if (!isWww && !isHttpApex) {
    return next();
  }

  url.protocol = "https:";
  url.hostname = canonicalHost;
  url.port = "";
  return Response.redirect(url, 301);
}
