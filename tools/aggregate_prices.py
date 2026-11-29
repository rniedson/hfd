#!/usr/bin/env python3
"""Keeps the weekly price record (price-history/YYYY-MM-DD.json), its page (price-history/README.md) and the page's
chart of the last week (price-history/chart.svg).

Usage: python3 tools/aggregate_prices.py --add <prices.json>   # adds that day's table and updates the page
       python3 tools/aggregate_prices.py --write               # updates price-history/README.md between the markers
       python3 tools/aggregate_prices.py --check               # exits with 1 if a record is invalid or the page is stale
       python3 tools/aggregate_prices.py                       # prints the page's generated part

A record is the day's price table that `connector.py prices` writes in a project (`.higgsfield-director/prices.json`),
added here once a week. It records what the connector quoted that day; it is never today's price, and the skill does
not read this folder. Standard library only: it reads and writes files of the repository and never touches the network.
"""
import datetime as _dt
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDER = "price-history"
START, END = "<!-- prices:start -->", "<!-- prices:end -->"
CHART = "chart.svg"
NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})\.json$")
KEY = ("type", "model", "tier_parameter", "tier", "duration", "audio")
WEEKS_SHOWN = 8
SOUND = {True: "on", "on": "on", False: "off", "off": "off"}


def _number(v):
    return type(v) in (int, float) and math.isfinite(v)


def _date(text):
    try:
        return _dt.date.fromisoformat(text) if isinstance(text, str) and len(text) == 10 else None
    except ValueError:
        return None


def validate(table, where):
    """The problems of one table, each naming where it is; [] when it can be recorded."""
    if not isinstance(table, dict) or table.get("format") != 1:
        return [f"{where}: not a price table (format 1, as connector.py prices writes it)"]
    problems = []
    if _date(table.get("date")) is None:
        problems.append(f"{where}: 'date' must be YYYY-MM-DD")
    rows = table.get("rows")
    if not isinstance(rows, list) or not rows:
        return problems + [f"{where}: 'rows' must be a list with at least one row"]
    seen = set()
    for i, r in enumerate(rows, 1):
        at = f"{where}: row {i}"
        if not isinstance(r, dict):
            problems.append(f"{at}: not an object")
            continue
        if not isinstance(r.get("model"), str) or not r["model"]:
            problems.append(f"{at}: 'model' must be a name")
        if r.get("type") not in ("video", "image"):
            problems.append(f"{at}: 'type' must be video or image")
        if not _number(r.get("credits")) or r["credits"] < 0:
            problems.append(f"{at}: 'credits' must be a number of 0 or more")
        if r.get("credits_per_second") is not None and not _number(r["credits_per_second"]):
            problems.append(f"{at}: 'credits_per_second' must be a number or null")
        if r.get("duration") is not None and (not _number(r["duration"]) or r["duration"] <= 0):
            problems.append(f"{at}: 'duration' must be a positive number or null")
        key = tuple(json.dumps(r.get(k), sort_keys=True) for k in KEY)
        if key in seen:
            problems.append(f"{at}: the same model, tier, duration and sound appear twice")
        seen.add(key)
    return problems


def _key(row):
    return tuple(json.dumps(row.get(k), sort_keys=True) for k in KEY)


def _normal(table):
    rows = [{k: r.get(k) for k in KEY + ("credits", "credits_per_second")} for r in table["rows"]]
    rows.sort(key=lambda r: (r["type"], r["model"], str(r["tier"]), str(r["duration"]), str(r["audio"])))
    return {"format": 1, "date": table["date"], "rows": rows}


def load(root=ROOT):
    """Returns (records sorted by date, problems). One record per week (ISO weeks, Monday to Sunday)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from public_boundary import published_files
    records, problems, weeks = [], [], {}
    for p in sorted(x for x in published_files(root) if x.startswith(FOLDER + "/")):
        name = p[len(FOLDER) + 1:]
        if name in ("README.md", CHART):
            continue
        m = NAME.match(name)
        if not m or "/" in name:
            problems.append(f"{p}: a record is {FOLDER}/YYYY-MM-DD.json, directly in the folder")
            continue
        try:
            table = json.loads((Path(root) / p).read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError) as e:
            problems.append(f"{p}: invalid JSON: {e}")
            continue
        errors = validate(table, p)
        if not errors and table["date"] != m.group(1):
            errors = [f"{p}: the date in the name must be the table's date"]
        problems += errors
        if errors:
            continue
        week = _dt.date.fromisoformat(table["date"]).isocalendar()[:2]
        if week in weeks:
            problems.append(f"{p}: week {week[0]}-W{week[1]:02d} already has {weeks[week]}: one record per week")
            continue
        weeks[week] = p
        records.append(table)
    return records, problems


def _fmt(v):
    return "—" if v is None else f"{v:g}"


def _index(records):
    """Per record: the mean of (credits / credits in the first record) x 100 over the rows priced in both."""
    first = {_key(r): r["credits"] for r in records[0]["rows"] if r["credits"]}
    out = []
    for rec in records:
        ratios = [r["credits"] / first[_key(r)] for r in rec["rows"] if _key(r) in first]
        out.append(round(100 * sum(ratios) / len(ratios), 1) if ratios else None)
    return out


CHART_SECONDS = 5
# Resolutions in order, and their colours: one blue, darker as the resolution grows, so the order reads without the
# legend and does not depend on telling hues apart. A tier that is not a resolution (std, pro, basic) is left out.
RESOLUTIONS = (("360p", "#c6dbef"), ("480p", "#9ecae1"), ("720p", "#6baed6"), ("1080p", "#3182bd"),
               ("4k", "#08519c"))


def _esc(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _ladders(last):
    """{model: {resolution: credits}} for the last record's 5 s videos, the cheapest row of each pair."""
    order = [name for name, _ in RESOLUTIONS]
    out = {}
    for r in last["rows"]:
        tier = str(r["tier"]).lower()
        if r["type"] == "video" and r["duration"] == CHART_SECONDS and tier in order:
            cell = out.setdefault(r["model"], {})
            if tier not in cell or r["credits"] < cell[tier]:
                cell[tier] = r["credits"]
    return out


def _nice(top):
    """A round axis end at or above top, and its step: 140 -> (150, 25)."""
    for step in (1, 2, 2.5, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 2500, 5000):
        if top / step <= 8:
            return math.ceil(round(top / step, 6)) * step, step
    step = 10 ** math.ceil(math.log10(top / 8))
    return math.ceil(round(top / step, 6)) * step, step


def chart(last):
    """The SVG of the last record: per model, one bar per resolution from zero, the value at its end; None when
    fewer than two models have a resolution to compare."""
    ladders = _ladders(last)
    if len(ladders) < 2:
        return None
    colours = dict(RESOLUTIONS)
    used = [name for name, _ in RESOLUTIONS if any(name in tiers for tiers in ladders.values())]
    models = sorted(ladders, key=lambda m: (ladders[m].get("1080p", math.inf), min(ladders[m].values()), m))
    top, step = _nice(max(v for tiers in ladders.values() for v in tiers.values()) or 1)
    width, left, right, bar, gap, group_gap = 860, 240, 70, 13, 3, 16
    plot = width - left - right
    head = 92
    rows = sum(len(ladders[m]) for m in models)
    height = head + rows * (bar + gap) + len(models) * group_gap + 44
    x = lambda v: left + plot * v / top  # noqa: E731
    title = f"Credits for a {CHART_SECONDS} s video, by model and resolution"
    desc = "; ".join(f"{m}: " + ", ".join(f"{t} {_fmt(ladders[m][t])}" for t in used if t in ladders[m])
                     for m in models)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="t d">',
           f'<title id="t">{_esc(title)}, quoted on {last["date"]}</title>',
           f'<desc id="d">{_esc(desc)}.</desc>',
           '<style>text{font-family:-apple-system,"Segoe UI",Helvetica,Arial,sans-serif;fill:#24292f}'
           '.m{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12px}'
           '.v{font-size:11px}.s{font-size:12px;fill:#57606a}.a{font-size:11px;fill:#57606a}</style>',
           f'<rect width="{width}" height="{height}" rx="8" fill="#ffffff" stroke="#d0d7de"/>',
           f'<text x="20" y="30" font-size="16" font-weight="600">{_esc(title)}</text>',
           f'<text class="s" x="20" y="50">Quoted by the Higgsfield connector on {last["date"]}, in credits. '
           f'Cheapest at 1080p first.</text>']
    lx = 20
    for name in used:
        out.append(f'<rect x="{lx}" y="62" width="12" height="12" rx="2" fill="{colours[name]}"/>'
                   f'<text class="s" x="{lx + 17}" y="72">{name}</text>')
        lx += 72
    y0, y1 = head - 6, height - 34
    tick = 0
    while tick <= top + 1e-9:
        tx = x(tick)
        out.append(f'<line x1="{tx:.1f}" y1="{y0}" x2="{tx:.1f}" y2="{y1}" stroke="#eaeef2"/>'
                   f'<text class="a" x="{tx:.1f}" y="{y1 + 16}" text-anchor="middle">{_fmt(tick)}</text>')
        tick = round(tick + step, 6)
    y = head
    for m in models:
        tiers = [t for t in used if t in ladders[m]]
        size = len(tiers) * (bar + gap) - gap
        out.append(f'<text class="m" x="{left - 12}" y="{y + size / 2 + 4:.1f}" text-anchor="end">{_esc(m)}</text>')
        for t in tiers:
            v = ladders[m][t]
            w = max(x(v) - left, 1)
            out.append(f'<rect x="{left}" y="{y}" width="{w:.1f}" height="{bar}" rx="2" fill="{colours[t]}">'
                       f'<title>{_esc(m)} {t}: {_fmt(v)} credits</title></rect>'
                       f'<text class="v" x="{left + w + 5:.1f}" y="{y + bar - 2}">{_fmt(v)}</text>')
            y += bar + gap
        y += group_gap
    out.append("</svg>")
    return "\n".join(out) + "\n"


def page(records):
    """The generated part of price-history/README.md."""
    if not records:
        return "No records yet."
    shown = records[-WEEKS_SHOWN:]
    first, last = records[0], records[-1]
    index = _index(records)
    points = [(r["date"], v) for r, v in zip(records, index) if v is not None]
    low = math.floor(min(v for _, v in points) - 5)
    high = math.ceil(max(v for _, v in points) + 5)
    # One point draws no line: GitHub showed an empty chart for the first record, so the chart waits for the second.
    lines = [
        "```mermaid",
        "xychart-beta",
        f'    title "Price index, 100 = {first["date"]}"',
        "    x-axis [" + ", ".join(f'"{d}"' for d, _ in points) + "]",
        f'    y-axis "index" {low} --> {high}',
        "    line [" + ", ".join(f"{v:g}" for _, v in points) + "]",
        "```",
    ] if len(points) > 1 else [f"The chart starts with the second weekly record: one week ({first['date']}) has "
                               "no line yet."]
    lines += [
        "",
        f"The index is the mean, over the rows quoted in both, of each row's credits against its credits on "
        f"{first['date']}: 100 means no change, 110 means 10% more on average.",
        "",
    ]
    if chart(last):
        lines += [f"![Credits for a {CHART_SECONDS} s video on {last['date']}, by model and resolution]({CHART})", "",
                  f"The last record side by side: for each model, one bar per resolution, each from zero. A tier that "
                  f"is not a resolution (std, pro, basic) or a clip of another length is in the table only.", ""]
    if len(records) > 1:
        prev = {_key(r): r["credits"] for r in records[-2]["rows"]}
        changed = sum(1 for r in last["rows"] if _key(r) in prev and prev[_key(r)] != r["credits"])
        new = sum(1 for r in last["rows"] if _key(r) not in prev)
        lines += [f"Since {records[-2]['date']}: {changed} of {len(last['rows'])} rows changed price"
                  + (f", {new} new" if new else "") + ".", ""]
    head = "| Model | Tier | Duration | Sound | " + " | ".join(r["date"] for r in shown) + f" | Since {first['date']} |"
    lines += [head, "|---|---|---|---|" + "---:|" * len(shown) + "---:|"]
    base = {_key(r): r["credits"] for r in first["rows"]}
    rows = {}
    for rec in shown:
        for r in rec["rows"]:
            rows.setdefault(_key(r), r)
    latest = {}
    for rec in shown:
        latest.update({_key(r): r["credits"] for r in rec["rows"]})
    for k in sorted(rows, key=lambda k: (rows[k]["type"], rows[k]["model"], latest[k], str(rows[k]["tier"]))):
        r = rows[k]
        cells = []
        for rec in shown:
            match = [x["credits"] for x in rec["rows"] if _key(x) == k]
            cells.append(_fmt(match[0]) if match else "—")
        now = [x["credits"] for x in last["rows"] if _key(x) == k]
        if k not in base or not now:
            change = "new" if now else "gone"
        elif not base[k]:
            change = "="
        else:
            pct = 100 * (now[0] - base[k]) / base[k]
            change = "=" if abs(pct) < 0.05 else f"{pct:+.1f}%"
        sound = "—" if r["audio"] is None else SOUND.get(r["audio"], str(r["audio"]))
        duration = "—" if r["duration"] is None else f"{r['duration']:g} s"
        lines.append(f"| `{r['model']}` | {r['tier'] or '—'} | {duration} | {sound} | " + " | ".join(cells)
                     + f" | {change} |")
    lines += ["", "Credits per generation, each model from its cheapest tier. Sound: the setting the quote sent; — means "
                  "the model takes no sound setting in the catalog, not that it has no sound.", "",
              f"Generated by `tools/aggregate_prices.py` from {len(records)} record(s) in `{FOLDER}/`, the last "
              f"{len(shown)} shown."]
    return "\n".join(lines)


def updated_readme(records, root=ROOT):
    f = Path(root) / FOLDER / "README.md"
    text = f.read_text(encoding="utf-8") if f.exists() else ""
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
        return None, text
    before, rest = text.split(START)
    _, after = rest.split(END)
    return before + START + "\n" + page(records) + "\n" + END + after, text


def check(problems, root=ROOT):
    """Also used by tools/check_repo.py."""
    records, errors = load(root)
    problems += errors
    new, current = updated_readme(records, root)
    if new is None:
        problems.append(f"{FOLDER}/README.md: the markers {START} and {END} are missing, in this order")
    elif new != current:
        problems.append(f"{FOLDER}/README.md: the price page is out of date; run tools/aggregate_prices.py --write")
    want = chart(records[-1]) if records else None
    f = Path(root) / FOLDER / CHART
    have = f.read_text(encoding="utf-8") if f.exists() else None
    if want != have:
        problems.append(f"{FOLDER}/{CHART}: the chart is out of date; run tools/aggregate_prices.py --write")
    return records


def write(root=ROOT):
    records, problems = load(root)
    if problems:
        raise ValueError("\n".join(problems))
    new, current = updated_readme(records, root)
    if new is None:
        raise ValueError(f"{FOLDER}/README.md: the markers {START} and {END} are missing")
    if new != current:
        (Path(root) / FOLDER / "README.md").write_text(new, encoding="utf-8")
    svg, f = (chart(records[-1]) if records else None), Path(root) / FOLDER / CHART
    if svg is None:
        f.unlink(missing_ok=True)
    elif not f.exists() or f.read_text(encoding="utf-8") != svg:
        f.write_text(svg, encoding="utf-8")
    return records


def add(source, root=ROOT):
    """Copies a day's table into the folder, refusing a second record in the same week, and updates the page."""
    try:
        table = json.loads(Path(source).read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError) as e:
        raise ValueError(f"{source}: cannot read it as JSON: {e}")
    problems = validate(table, str(source))
    if problems:
        raise ValueError("\n".join(problems))
    records, problems = load(root)
    if problems:
        raise ValueError("\n".join(problems))
    week = _dt.date.fromisoformat(table["date"]).isocalendar()[:2]
    for rec in records:
        if _dt.date.fromisoformat(rec["date"]).isocalendar()[:2] == week:
            raise ValueError(f"week {week[0]}-W{week[1]:02d} already has the record of {rec['date']}: one per week")
    target = Path(root) / FOLDER / f"{table['date']}.json"
    target.write_text(json.dumps(_normal(table), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    records = write(root)
    prev = records[-2] if len(records) > 1 and records[-1]["date"] == table["date"] else None
    out = {"file": f"{FOLDER}/{target.name}", "rows": len(table["rows"]), "records": len(records)}
    if prev:
        before = {_key(r): r["credits"] for r in prev["rows"]}
        out["changed_since"] = prev["date"]
        out["changes"] = [f"{r['model']} {r['tier'] or ''} {_fmt(r['duration'])} s: {_fmt(before[_key(r)])} -> "
                          f"{_fmt(r['credits'])}".replace("  ", " ")
                          for r in table["rows"] if _key(r) in before and before[_key(r)] != r["credits"]]
    return out


def main(argv):
    try:
        if "--add" in argv:
            i = argv.index("--add")
            if i + 1 >= len(argv):
                raise ValueError("--add needs the path of a day's table")
            print(json.dumps(add(argv[i + 1]), ensure_ascii=False, indent=2))
            return 0
        if "--check" in argv:
            problems = []
            check(problems)
            for p in problems:
                print(p)
            print(f"{len(problems)} problem(s)" if problems else "ok: price records and page")
            return 1 if problems else 0
        if "--write" in argv:
            write()
            return 0
        records, problems = load()
        if problems:
            raise ValueError("\n".join(problems))
        print(page(records))
        return 0
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
