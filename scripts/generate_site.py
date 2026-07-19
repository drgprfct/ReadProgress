#!/usr/bin/env python3
"""Generate static localized ReadProgress product and policy pages."""

from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
DATA = ROOT / "site" / "locales.json"
BASE_URL = "https://drgprfct.github.io/ReadProgress"
PAGES = ("index", "privacy", "support", "terms")


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def href(locale_id: str, page: str) -> str:
    suffix = "" if page == "index" else f"{page}.html"
    if locale_id == "en-US":
        return f"{BASE_URL}/{suffix}"
    return f"{BASE_URL}/{locale_id}/{suffix}"


def relative_href(locale_id: str, page: str) -> str:
    suffix = "index.html" if page == "index" else f"{page}.html"
    if locale_id == "en-US":
        return suffix
    return suffix


def head(locale: dict, page: str, locales: list[dict]) -> str:
    title = locale["pages"][page]["title"]
    alternates = "\n".join(
        f'  <link rel="alternate" hreflang="{esc(item["id"])}" href="{esc(href(item["id"], page))}">'
        for item in locales
    )
    alternates += f'\n  <link rel="alternate" hreflang="x-default" href="{esc(href("en-US", page))}">'
    return f"""<!doctype html>
<html lang="{esc(locale['id'])}" dir="{esc(locale['direction'])}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <link rel="canonical" href="{esc(href(locale['id'], page))}">
{alternates}
  <link rel="stylesheet" href="{'styles.css' if locale['id'] == 'en-US' else '../styles.css'}">
</head>"""


def language_nav(locale: dict, page: str, locales: list[dict]) -> str:
    links = []
    for item in locales:
        links.append(f'<a lang="{esc(item["id"])}" href="{esc(href(item["id"], page))}">{esc(item["nativeName"])}</a>')
    return f'<nav class="languages" aria-label="{esc(locale["languageLabel"])}">' + "".join(links) + "</nav>"


def primary_nav(locale: dict) -> str:
    labels = locale["navigation"]
    return "<nav class=\"links\">" + "".join(
        f'<a href="{esc(relative_href(locale["id"], page))}">{esc(labels[page])}</a>'
        for page in PAGES
    ) + "</nav>"


def render(locale: dict, page: str, locales: list[dict]) -> str:
    content = locale["pages"][page]
    sections = []
    for section in content.get("sections", []):
        paragraphs = "".join(f"<p>{esc(value)}</p>" for value in section.get("paragraphs", []))
        items = ""
        if section.get("items"):
            items = "<ul>" + "".join(f"<li>{esc(value)}</li>" for value in section["items"]) + "</ul>"
        sections.append(f'<section><h2>{esc(section["heading"])}</h2>{paragraphs}{items}</section>')

    body_class = "page" if page == "index" else "page prose"
    updated = f'<p class="updated"><time datetime="{esc(locale["lastUpdated"])}">{esc(locale["lastUpdated"])}</time></p>' if page in {"privacy", "terms"} else ""
    support_link = '<p><a href="https://github.com/drgprfct/ReadProgress/issues">github.com/drgprfct/ReadProgress/issues</a></p>' if page == "support" else ""
    details = "\n    ".join(value for value in (updated, support_link, "".join(sections)) if value)
    if details:
        details += "\n    "
    return f"""{head(locale, page, locales)}
<body>
  <main class="{body_class}">
    <p class="eyebrow">ReadProgress</p>
    <h1>{esc(content['heading'])}</h1>
    <p class="lead">{esc(content['lead'])}</p>
    {details}{primary_nav(locale)}
    {language_nav(locale, page, locales)}
  </main>
</body>
</html>
"""


def main() -> None:
    payload = json.loads(DATA.read_text(encoding="utf-8"))
    locales = payload["locales"]
    if len(locales) != 23 or len({item["id"] for item in locales}) != 23:
        raise SystemExit("site locale data must contain 23 unique locales")

    for locale in locales:
        required = set(PAGES)
        if set(locale.get("pages", {})) != required:
            raise SystemExit(f"incomplete pages for {locale.get('id')}")
        output_dir = DOCS if locale["id"] == "en-US" else DOCS / locale["id"]
        output_dir.mkdir(parents=True, exist_ok=True)
        for page in PAGES:
            file_name = "index.html" if page == "index" else f"{page}.html"
            (output_dir / file_name).write_text(render(locale, page, locales), encoding="utf-8")

    print(f"generated {len(locales) * len(PAGES)} localized pages")


if __name__ == "__main__":
    main()
