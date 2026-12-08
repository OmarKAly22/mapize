# mapize

**Mapize anything.** Give Claude an article, a piece of history, a PDF, notes or a dataset, and get back sourced numbers per place and an interactive world map.

Free and open source (MIT). It runs on your own Claude plan: no API key, no server, no account.

## What it does

1. Extracts places, dates and claims from your input.
2. Checks that the information can honestly be mapped.
3. Proposes 2-3 metrics (measure, count, score, category) and lets you choose.
4. Builds a tidy table: `place, code, lat, lon, time, metric, value, unit, basis, confidence, source, note`.
5. Renders one self-contained HTML map: shaded countries, bubbles or points, a time slider, a metric selector, tooltips with source and basis, a table view, CSV download, dark mode, English or Arabic (RTL).

Rules it follows: never invents a number; blank means "no data" (hatched, never zero); every value is labelled reported / calculated / judged; scores come with a visible rubric.

## Install

In Claude Code:

```
/plugin marketplace add OmarKAly22/mapize
/plugin install mapize@mapize
```

Or download the zip from the latest GitHub Release and add it as a plugin in Claude.

## Use

```
/mapize <paste text, a file path, or a topic>
```

Or just say "mapize this" with your input attached.

## Use the script directly

```bash
python3 skills/mapize/scripts/build_map.py skills/mapize/examples/demo.csv --out demo.html --title "Demo"
```

Python 3.8+, standard library only. The world shapes (Natural Earth, via the `world-atlas` package, ISC/public domain) are bundled, so the output works offline.

## Limits (v1)

- Country level plus lat/lon points. No sub-national regions, no flow arrows yet.
- Modern borders only; historical and disputed entities need an explicit policy (see `skills/mapize/references/metrics-and-scoring.md`).
- Some very small territories have no shape; the script lists them.

## License

MIT. Map data: Natural Earth (public domain) through `world-atlas` (ISC).
