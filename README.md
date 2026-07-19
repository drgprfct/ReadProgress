# ReadProgress

ReadProgress is a local-first document read-aloud app for iPhone, iPad, and Mac.

Public App Store support documents:

- [Privacy Policy](https://drgprfct.github.io/ReadProgress/privacy.html)
- [Support](https://drgprfct.github.io/ReadProgress/support.html)
- [Terms of Use](https://drgprfct.github.io/ReadProgress/terms.html)

This repository hosts the public support pages used for App Store review.

## Localized site generation

The checked-in pages are static so privacy and support information remains readable without JavaScript. `site/locales.json` is the versioned 23-locale copy corpus. Regenerate and validate it with:

```sh
python3 scripts/generate_locale_data.py
python3 scripts/generate_site.py
python3 scripts/validate_site.py
```

English is authoritative. The 22 translated locale sets are machine-assisted and automatically validated; native-language review is not claimed.
