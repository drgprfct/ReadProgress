#!/usr/bin/env python3
"""Deterministically validate localized static public pages."""

from __future__ import annotations

import json
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
DATA = ROOT / "site" / "locales.json"
BASE = "https://drgprfct.github.io/ReadProgress"
PAGES = ("index", "privacy", "support", "terms")


def url(locale: str, page: str) -> str:
    name = "" if page == "index" else f"{page}.html"
    prefix = "" if locale == "en-US" else f"{locale}/"
    return f"{BASE}/{prefix}{name}"


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.html_attrs: dict[str, str] = {}
        self.canonical: list[str] = []
        self.alternates: dict[str, str] = {}
        self.language_links: dict[str, str] = {}
        self.has_h1 = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key: value or "" for key, value in attrs}
        if tag == "html":
            self.html_attrs = values
        if tag == "h1":
            self.has_h1 = True
        if tag == "link" and values.get("rel") == "canonical":
            self.canonical.append(values.get("href", ""))
        if tag == "link" and values.get("rel") == "alternate":
            self.alternates[values.get("hreflang", "")] = values.get("href", "")
        if tag == "a" and values.get("lang"):
            self.language_links[values["lang"]] = values.get("href", "")


def main() -> int:
    payload = json.loads(DATA.read_text(encoding="utf-8"))
    locales = payload.get("locales", [])
    ids = [item.get("id") for item in locales]
    errors: list[str] = []
    if len(ids) != 23 or len(set(ids)) != 23:
        errors.append("site corpus must have exactly 23 unique locales")
    if payload.get("sourceLocale") != "en-US" or not ids or ids[0] != "en-US":
        errors.append("English (en-US) must be the source and first locale")
    expected_ids = set(ids) | {"x-default"}
    expected_paths: set[Path] = set()
    english_pages = locales[0].get("pages", {}) if locales else {}

    for item in locales:
        locale = item["id"]
        expected_direction = "rtl" if locale in {"ar-SA", "he-IL"} else "ltr"
        if item.get("direction") != expected_direction:
            errors.append(f"wrong direction in corpus: {locale}")
        assertions = item.get("privacyAssertions", {})
        if set(assertions) != {"localDocumentOCRProgressStorage", "iosShareHandoff", "userSelectedURLFetch", "appleSystemSpeechVariesByDevice", "localDeletion", "noDeveloperCollection"} or not all(assertions.values()):
            errors.append(f"privacy assertion contract incomplete: {locale}")
        if locale != "en-US" and item.get("translationMethod") != "machine-assisted-automated-qa":
            errors.append(f"translation method not disclosed: {locale}")
        pages = item.get("pages", {})
        if set(pages) != set(PAGES):
            errors.append(f"page corpus incomplete: {locale}")
        for page in PAGES:
            content = pages.get(page, {})
            if not all(isinstance(content.get(field), str) and content[field].strip() for field in ("title", "heading", "lead")):
                errors.append(f"empty page copy {page}: {locale}")
            if locale != "en-US" and content.get("lead") == english_pages.get(page, {}).get("lead"):
                errors.append(f"untranslated English lead {page}: {locale}")
        privacy_lead = pages.get("privacy", {}).get("lead", "")
        for token in ("ReadProgress", "OCR", "Apple", "iOS", "iPadOS"):
            if token not in privacy_lead:
                errors.append(f"privacy copy missing {token}: {locale}")
        if "github.com/drgprfct/ReadProgress/issues" not in pages.get("support", {}).get("lead", ""):
            errors.append(f"support issue path missing: {locale}")

        for page in PAGES:
            file_name = "index.html" if page == "index" else f"{page}.html"
            path = DOCS / file_name if locale == "en-US" else DOCS / locale / file_name
            expected_paths.add(path)
            if not path.is_file():
                errors.append(f"missing page: {path.relative_to(ROOT)}")
                continue
            parser = PageParser()
            source = path.read_text(encoding="utf-8")
            parser.feed(source)
            if "<script" in source.lower():
                errors.append(f"JavaScript found in static page: {path.relative_to(ROOT)}")
            if parser.html_attrs.get("lang") != locale:
                errors.append(f"wrong lang: {path.relative_to(ROOT)}")
            if parser.html_attrs.get("dir") != expected_direction:
                errors.append(f"wrong dir: {path.relative_to(ROOT)}")
            expected_canonical = url(locale, page)
            if parser.canonical != [expected_canonical]:
                errors.append(f"wrong canonical: {path.relative_to(ROOT)}")
            if set(parser.alternates) != expected_ids:
                errors.append(f"incomplete hreflang set: {path.relative_to(ROOT)}")
            for alternate in ids:
                if parser.alternates.get(alternate) != url(alternate, page):
                    errors.append(f"wrong hreflang {alternate}: {path.relative_to(ROOT)}")
            if parser.alternates.get("x-default") != url("en-US", page):
                errors.append(f"wrong x-default: {path.relative_to(ROOT)}")
            if set(parser.language_links) != set(ids):
                errors.append(f"incomplete language selector: {path.relative_to(ROOT)}")
            for language_id in ids:
                if parser.language_links.get(language_id) != url(language_id, page):
                    errors.append(f"wrong language selector link {language_id}: {path.relative_to(ROOT)}")
            if not parser.has_h1:
                errors.append(f"missing h1: {path.relative_to(ROOT)}")

    generated = {
        path for path in DOCS.rglob("*.html")
        if path.parent == DOCS or path.parent.name in set(ids) - {"en-US"}
    }
    if generated != expected_paths:
        errors.append(f"page set mismatch: expected {len(expected_paths)}, found {len(generated)}")

    print(json.dumps({"localeCount": len(ids), "pageCount": len(generated), "expectedPageCount": 92, "errors": errors}, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
