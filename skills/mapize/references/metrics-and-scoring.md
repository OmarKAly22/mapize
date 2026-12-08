# Metrics, scoring and normalizing

## Choosing the quantification

| If the information is... | Use | Map | Watch out for |
|---|---|---|---|
| a number a source states per place | measure | shaded (rate) or bubble (total) | units, year, definition differences between countries |
| events, treaties, incidents, visits | count | bubble | define what counts; count events, not articles |
| a qualitative relationship or condition | score 0-5 with rubric | shaded | subjectivity: show the rubric |
| a label (ally/rival, regime type) | category | shaded, max 3 colours + Other | too many categories |
| movement between places | count or measure per origin and per destination (v1 has no flow arrows) | two bubble metrics | direction is lost, say so |

## Rubric template for scores

Write this before scoring, show it to the user, pass it with `--rubric`:

```
Metric: <name>, scale 0-5, <time or period>
0 = <no relationship / none observed>
1 = <minimal: ...>
2 = <limited: ...>
3 = <moderate: ...>
4 = <strong: ...>
5 = <maximal: ...>
Evidence rule: each score cites at least one source in `source` and a few words in `note`.
Policy: <how historical/disputed entities are treated>
Judged by: <who/what> on <date>. This is an ordering, not a measurement.
```

## Normalizing

- Per capita / per km² / share of total / % change vs a base year. Put the formula and the denominator source in `note` and set `basis=calculated`.
- Check the denominator year matches the numerator year.
- Indexed values (base year = 100) are fine for time series; say the base year in the subtitle.

## Time

- One row per place, metric and time. `time` can be a year, a decade label or any sortable text ("1950", "1960s", "2024-Q3"). It sorts as text, so use zero-padded or same-length labels.
- The colour scale is fixed across all times of a metric, so frames are comparable.
- Rows without a `time` appear in every frame.

## Places the map cannot draw

Very small states and territories may have no shape (the script lists them). Options: give lat/lon so they appear as a point, or leave them in the table and say so. Historical states (Ottoman Empire, Soviet Union): map their successors with a note, or use points; never draw old borders silently.

## Colour rules (already built in)

Sequential single-hue ramp for magnitude; blue-red diverging with a grey midpoint when values cross zero; at most three category colours (more fold into "Other"); no-data is hatched, never a colour from the scale; dark mode and a table view are included.
