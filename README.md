# Lifeline

Lifeline is an emergency guide for New York City that works without an internet
connection. It is one HTML file. Save it before you need it, and it opens from
your phone or computer with nothing else to download.

The guide is in English and Spanish and has:

- emergency numbers: 911, 988, Poison Help and 311
- first aid until help arrives, based on FEMA's *You Are the Help Until Help
  Arrives*
- the city's 60 hurricane evacuation centers, by borough

**[Download the latest version](https://github.com/gfonseca-labs/lifeline/releases/latest)**

## Before you rely on it

- No clinician has reviewed the first aid text. It is not medical advice and
  does not replace training or a call to 911.
- The Spanish text is not a professional translation. A fluent speaker reviewed
  it against the English.
- Evacuation centers open only when the City orders an evacuation. Check nyc.gov
  or call 311 before you go.
- A saved copy cannot update itself. After 1 June 2027 the page warns that it is
  out of date, as long as the device's clock is right.
- The automated tests use desktop versions of Chromium, Firefox and WebKit.
  Phone browsers and file viewers may behave differently, so open your saved
  copy in airplane mode once to be sure.

## Check a download

Run this and compare the result with `SHA256SUMS` on the release page:

```bash
shasum -a 256 lifeline-nyc-0.1.0.html
```

## How it works

A small Python program reads the guide's text, sources and dates from TOML files
and writes the HTML file. It has no dependencies outside the standard library.

- Styles and script are inside the file. A Content Security Policy blocks
  anything else from loading.
- All the guidance is plain HTML and can be read with JavaScript off. The script
  only switches language and shows the out-of-date warning.
- The build stops if an item has no source or review date, or if a translation
  is missing an entry or a first aid step.
- The same content always gives the same file, byte for byte.

## Build it yourself

You need Python 3.11 or later.

```bash
python -m pip install -e '.[test]'
lifeline check content/nyc
lifeline build content/nyc --out out/lifeline-nyc-0.1.0.html
```

`build` prints the file's SHA-256. It should match `content/nyc/expected.sha256`.

To make a guide for another place, start from `examples/synthetic`. Everything in
that example is invented. A guide needs:

- `guide.toml`: sources, phone numbers, first aid topics and review dates
- one file per language, such as `en.toml`, with all the text
- `shelters.toml`, if you want the evacuation centers in their own file

## Test

```bash
python -m pytest -m "not browser"
```

The browser tests check that the page makes no network requests, reads without
JavaScript, fits a 320 px screen and passes axe-core's WCAG 2.2 A and AA rules in
both languages. Passing them does not prove the page is fully accessible.

```bash
python -m pip install -e '.[test,browser]'
python -m playwright install chromium firefox webkit
python -m pytest -m browser
```

## Sources

- First aid: FEMA, *You Are the Help Until Help Arrives*, web tutorial version
  1.0, checked against the IFRC first aid guidelines of 2025. Each topic lists
  the pages used. There are no CPR instructions; the page says to call 911, where
  the operator can give them.
- Phone and text numbers: nyc.gov, 988lifeline.org, poisonhelp.hrsa.gov and
  NYC311, checked on 2 December 2026.
- Evacuation centers: NYC Emergency Management, from NYC Open Data
  (`p5md-weyf`), downloaded on 2 December 2026. The original data is in
  `data/nycem`.

[NOTICE](NOTICE) has the full attributions. This project is not affiliated with
any of these organizations, or with the 988 Suicide & Crisis Lifeline.

## License

The code is under the [MIT License](LICENSE). Source material keeps its own terms.
