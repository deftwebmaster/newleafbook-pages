const canonicalHost = "newleafbook.com";

export function onRequest({ request, next }) {
  const url = new URL(request.url);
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
