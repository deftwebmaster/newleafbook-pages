#!/usr/bin/env python3
"""Render the publication catalogue into a static homepage."""

import argparse
import json
from html import escape
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
ORIGIN = "https://newleafbook.com/"
STATUSES = {"coming-soon": "Coming Soon", "available": "Available"}
FORMATS = {"ebook": ("ebook", "EBook"), "paperback": ("paperback", "Paperback")}


def local_asset(value):
    url = urlsplit(value)
    if url.netloc or url.scheme or not url.path or value.startswith("//") or "\\" in value:
        raise ValueError(f"Expected a local asset path, got {value!r}")
    file = (PUBLIC / unquote(url.path).lstrip("/")).resolve()
    if not file.is_relative_to(PUBLIC.resolve()) or not file.is_file():
        raise ValueError(f"Missing or invalid public asset: {value!r}")


LIBRARY = "Newleaf Library"


def is_https(value):
    url = urlsplit(value)
    if not url.scheme:
        return False
    if url.scheme != "https" or not url.hostname or url.username or url.password or "\\" in value:
        raise ValueError(f"Expected a valid HTTPS URL: {value!r}")
    return True


def check_image(value):
    if not is_https(value):
        local_asset(value)


def image_url(value):
    return value if urlsplit(value).scheme else ORIGIN + value.lstrip("/")


def page_url(book):
    value = book.get("pageUrl")
    if value is None:
        return None
    if book["status"] != "available" or not value or any(c.isspace() for c in value):
        raise ValueError(f"Supply a page URL only for an available book: {book['id']}")
    if is_https(value):
        return value
    url = urlsplit(value)
    if url.netloc or url.query or url.fragment or not url.path.endswith("/") or "\\" in value:
        raise ValueError(f"Expected an HTTPS URL or a local page path ending in '/', got {value!r}")
    local_asset(url.path + "index.html")
    return value


def render_note(book):
    note = book.get("note")
    if note is None:
        return ""
    url = urlsplit(note["href"])
    if url.scheme != "https" or not url.hostname or url.username or url.password:
        raise ValueError(f"Expected an HTTPS note link for {book['id']}: {note['href']!r}")
    return (
        f'<p class="book-note">{escape(note["text"])} '
        f'<a href="{escape(note["href"])}">{escape(note["linkText"])}</a>.</p>'
    )


def download_url(book):
    value = book.get("downloadUrl")
    if value is None and (book["status"] == "coming-soon" or page_url(book)):
        return None
    if book["status"] != "available" or not value or any(c.isspace() for c in value):
        raise ValueError(f"Supply a download URL or page URL for an available book, and neither for a coming-soon one: {book['id']}")
    url = urlsplit(value)
    if url.scheme:
        if url.scheme != "https" or not url.hostname or url.username or url.password or "\\" in value:
            raise ValueError(f"Expected a valid HTTPS download URL: {value!r}")
    else:
        local_asset(value)
    return value


def render_publication(book, heading="h3"):
    status = STATUSES[book["status"]]
    status_class = " tag-available" if book["status"] == "available" else ""
    format_label, _ = FORMATS[book["format"]]
    price = book["price"]
    if price < 0:
        raise ValueError(f"Negative price for {book['id']}")
    format_text = f"Free {format_label}" if price == 0 else format_label
    if price == 0:
        pricing = (
            "<strong>Free. Always.</strong>"
            "<p>No payment. No subscription. Just a resource for anyone ready to build something better.</p>"
        )
    else:
        pricing = f"<strong>{escape(book['currency'])} {price:,.2f}</strong>"
    cover = book["cover"]
    check_image(cover["src"])
    description = "".join(f"<p>{escape(paragraph)}</p>" for paragraph in book["description"])
    description += render_note(book)
    url = download_url(book)
    page = page_url(book)
    link = ""
    if page:
        label = f"Get the free {format_label}" if price == 0 else f"Get the {format_label}"
        link += f'\n            <a class="button download" href="{escape(page)}">{escape(label)}</a>'
    if url:
        download_attr = "" if urlsplit(url).netloc else " download"
        link += f'\n            <a class="button download" href="{escape(url)}"{download_attr}>Download {escape(format_label)}</a>'
    book_id = escape(book["id"])
    return f'''        <article class="publication" aria-labelledby="{book_id}-title">
          <figure class="cover-stage">
            <img src="{escape(cover["src"])}" width="{int(cover["width"])}" height="{int(cover["height"])}" alt="{escape(cover["alt"])}" decoding="async">
          </figure>
          <div class="publication-copy">
            <div class="publication-meta">
              <span class="tag tag-status{status_class}">{status}</span>
              <span class="tag tag-format">{escape(format_text)}</span>
            </div>
            <{heading} class="publication-title" id="{book_id}-title">{escape(book["title"])}</{heading}>
            <p class="subtitle">{escape(book["subtitle"])}</p>
            <p class="byline">By {escape(book["author"])}</p>
            <div class="book-description">{description}</div>
            <div class="price">{pricing}</div>{link}
          </div>
        </article>'''


def publisher(book):
    name = book.get("publisher", LIBRARY)
    if name == LIBRARY:
        return {"@type": "Organization", "name": LIBRARY, "url": ORIGIN}
    return {"@type": "Person", "name": name}


def is_library(book):
    return book.get("publisher", LIBRARY) == LIBRARY


def render_shelf(shelf_id, title, intro, books):
    if not books:
        return ""
    intro_markup = f'\n          <p class="shelf-intro">{escape(intro)}</p>' if intro else ""
    markup = "\n".join(render_publication(book, heading="h4") for book in books)
    return f'''
        <section class="catalogue" aria-labelledby="{shelf_id}">
          <h3 class="section-title" id="{shelf_id}">{escape(title)}</h3>{intro_markup}
{markup}
        </section>'''


def structured_book(book):
    _, schema_format = FORMATS[book["format"]]
    data = {
        "@type": "Book",
        "name": book["title"],
        "alternateName": book["subtitle"],
        "author": {"@type": "Person", "name": book["author"]},
        "publisher": publisher(book),
        "description": " ".join(book["description"]),
        "image": image_url(book["cover"]["src"]),
        "inLanguage": "en",
        "bookFormat": "https://schema.org/" + schema_format,
        "isAccessibleForFree": book["price"] == 0,
    }
    page = page_url(book)
    if page:
        data["url"] = page if urlsplit(page).scheme else ORIGIN + page.lstrip("/")
    if book["status"] == "available":
        data["offers"] = {
            "@type": "Offer",
            "price": book["price"],
            "priceCurrency": book["currency"],
            "availability": "https://schema.org/InStock",
            "url": data.get("url", ORIGIN + "#" + book["id"] + "-title"),
        }
    return data


def render():
    catalogue = json.loads((ROOT / "content/publications.json").read_text(encoding="utf-8"))
    books = catalogue["publications"]
    by_id = {book["id"]: book for book in books}
    if len(by_id) != len(books):
        raise ValueError("Publication IDs must be unique")
    featured = by_id[catalogue["featured"]]
    if not is_library(featured):
        raise ValueError("The featured book must be a Newleaf Library title")
    others = [book for book in books if book is not featured]
    library = [book for book in others if is_library(book)]
    elsewhere = [book for book in others if not is_library(book)]
    featured_markup = render_publication(featured)
    featured_markup += render_shelf("catalogue-title", "More from the library", None, library)
    if elsewhere:
        shelf = catalogue["elsewhere"]
        featured_markup += render_shelf("elsewhere-title", shelf["title"], shelf.get("intro"), elsewhere)
    cover = featured["cover"]
    schema = json.dumps(
        {"@context": "https://schema.org", "@graph": [structured_book(book) for book in books]},
        ensure_ascii=False, indent=2,
    ).replace("<", "\\u003c")
    replacements = {
        "@@FEATURED@@": featured_markup,
        "@@BOOK_DATA@@": schema,
        "@@OG_IMAGE@@": escape(image_url(cover["src"])),
        "@@OG_WIDTH@@": str(int(cover["width"])),
        "@@OG_HEIGHT@@": str(int(cover["height"])),
        "@@OG_ALT@@": escape(cover["alt"]),
    }
    html = (ROOT / "content/index.template.html").read_text(encoding="utf-8")
    for marker, value in replacements.items():
        html = html.replace(marker, value)
    return html


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check that public/index.html is current")
    args = parser.parse_args()
    output = PUBLIC / "index.html"
    html = render()
    if args.check:
        if not output.is_file() or output.read_text(encoding="utf-8") != html:
            parser.exit(1, "public/index.html is out of date. Run python3 scripts/render.py.\n")
        return
    output.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    main()
