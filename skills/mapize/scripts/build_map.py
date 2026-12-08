#!/usr/bin/env python3
"""mapize: turn a tidy CSV (one row per fact) into one self-contained interactive world map.

Usage:
  python3 build_map.py data.csv --out map.html --title "Title" [--subtitle ".."]
         [--type choropleth|bubble|points] [--metric NAME] [--lang en|ar]
         [--rubric "text or path to .md/.txt"]

CSV columns (header names are case-insensitive; only `place` or `code` or `lat`+`lon`, and `value`, are essential):
  place, code, lat, lon, time, metric, value, unit, basis, confidence, source, note
  basis = reported | calculated | judged
Rules enforced here:
  * a missing/blank value stays "no data" (hatched on the map). It is never turned into 0.
  * rows whose place cannot be matched to a country and have no lat/lon are listed under "Not on the map".
Outputs: <out>.html (self-contained, works offline) and <out>.data.json (normalised rows).
Python 3.8+, standard library only.
"""
import argparse, csv, json, pathlib, sys, unicodedata

HERE = pathlib.Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
FIELDS = ["place", "code", "lat", "lon", "time", "metric", "value", "unit", "basis", "confidence", "source", "note"]
BASIS = {"reported", "calculated", "judged"}


def norm(s):
    s = unicodedata.normalize("NFKC", str(s or "")).strip().lower()
    for pre in ("the ",):
        if s.startswith(pre):
            s = s[len(pre):]
    return " ".join(s.split())


def num(s):
    if s is None:
        return None
    t = str(s).strip().replace("−", "-")
    if t == "" or t.lower() in {"na", "n/a", "nan", "null", "none", "-", "—"}:
        return None
    t2 = t.replace(",", "").replace("%", "").strip()
    try:
        return float(t2)
    except ValueError:
        return t  # categorical text value


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--out", default="map.html")
    ap.add_argument("--title", default="Map")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--type", default="choropleth", choices=["choropleth", "bubble", "points"])
    ap.add_argument("--metric", default=None)
    ap.add_argument("--lang", default="en", choices=["en", "ar"])
    ap.add_argument("--rubric", default="")
    a = ap.parse_args()

    codes = json.loads((ASSETS / "iso_codes.json").read_text(encoding="utf-8"))
    by_key = {norm(k): v for k, v in codes["by_key"].items()}
    atlas_names = codes["atlas_names"]
    for k, n in atlas_names.items():
        by_key.setdefault(norm(n), k)

    rubric = a.rubric
    if rubric and pathlib.Path(rubric).is_file():
        rubric = pathlib.Path(rubric).read_text(encoding="utf-8")

    rows, unmapped, warns = [], [], []
    with open(a.csv, newline="", encoding="utf-8-sig") as f:
        rd = csv.DictReader(f)
        rd.fieldnames = [(h or "").strip().lower() for h in (rd.fieldnames or [])]
        if "value" not in rd.fieldnames:
            sys.exit("error: CSV needs a 'value' column (blank = no data)")
        for i, raw in enumerate(rd, start=2):
            r = {k: (raw.get(k) or "").strip() for k in FIELDS}
            if not (r["place"] or r["code"] or (r["lat"] and r["lon"])):
                continue
            lat = lon = None
            if r["lat"] and r["lon"]:
                try:
                    lat, lon = float(r["lat"]), float(r["lon"])
                    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                        raise ValueError
                except ValueError:
                    warns.append(f"line {i}: bad lat/lon for '{r['place']}', ignored")
                    lat = lon = None
            key = None
            for cand in (r["code"], r["place"]):
                if cand and norm(cand) in by_key:
                    key = by_key[norm(cand)]
                    break
            basis = r["basis"].lower()
            if basis and basis not in BASIS:
                warns.append(f"line {i}: basis '{basis}' is not reported/calculated/judged")
            row = {"place": r["place"] or r["code"] or f"{lat},{lon}", "code": r["code"], "key": key, "lat": lat, "lon": lon,
                   "time": r["time"], "metric": r["metric"] or "value", "value": num(r["value"]), "unit": r["unit"],
                   "basis": basis if basis in BASIS else "", "confidence": r["confidence"], "source": r["source"], "note": r["note"]}
            if key is None and lat is None:
                unmapped.append({"place": row["place"], "reason": "name not recognised as a country and no lat/lon"})
                continue
            rows.append(row)

    if not rows:
        sys.exit("error: no mappable rows")
    metrics = list(dict.fromkeys(r["metric"] for r in rows))
    if a.metric and a.metric not in metrics:
        sys.exit(f"error: metric '{a.metric}' not found; available: {metrics}")
    # duplicate guard: same place+metric+time twice
    seen = {}
    for r in rows:
        k = (r["key"] or r["place"], r["metric"], r["time"], r["lat"], r["lon"])
        if k in seen:
            warns.append(f"duplicate row for {r['place']} / {r['metric']} / {r['time'] or 'no time'} (last one wins)")
        seen[k] = r
    nomap = [r["place"] for r in rows if r["key"] and r["key"] not in atlas_names and not str(r["key"]).startswith("n:")]
    for n in nomap:
        warns.append(f"'{n}' is a country without a shape on the map")

    html = (HERE / "template.html").read_text(encoding="utf-8")
    topo = (ASSETS / "countries-50m.json").read_text(encoding="utf-8")
    data = {"meta": {"title": a.title, "subtitle": a.subtitle, "type": a.type, "metric": a.metric, "lang": a.lang,
                     "rtl": a.lang == "ar", "rubric": rubric},
            "rows": rows, "unmapped": unmapped}
    esc = lambda s: s.replace("</", "<\\/")
    html = (html.replace("__TITLE__", a.title.replace("<", "&lt;"))
                .replace("__DATA_JSON__", esc(json.dumps(data, ensure_ascii=False)))
                .replace("__TOPO_JSON__", esc(topo)))
    out = pathlib.Path(a.out)
    out.write_text(html, encoding="utf-8")
    out.with_suffix(".data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    nvals = sum(1 for r in rows if r["value"] is not None)
    print(f"ok: {len(rows)} rows ({nvals} with values), {len(metrics)} metric(s): {', '.join(metrics)}")
    print(f"wrote {out} ({out.stat().st_size // 1024} KB) and {out.with_suffix('.data.json').name}")
    if unmapped:
        print(f"not on the map ({len(unmapped)}): " + "; ".join(u["place"] for u in unmapped))
    for w in warns:
        print("warning:", w)


if __name__ == "__main__":
    main()
