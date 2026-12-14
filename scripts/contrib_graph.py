#!/usr/bin/env python3
"""Draws a crimson/black GitHub contribution grid with month + year labels."""
import json, os, random, sys, urllib.request
from datetime import date, timedelta

USER = os.environ.get("GH_USER", "Cyanide07x")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = sys.argv[1] if len(sys.argv) > 1 else "dist/contrib-graph.svg"

# empty -> most active (dark crimson to bright crimson)
COLORS = {"NONE": "#1a0508", "FIRST_QUARTILE": "#4a0a18", "SECOND_QUARTILE": "#8b0f2a",
          "THIRD_QUARTILE": "#c4123a", "FOURTH_QUARTILE": "#ff2d55"}
MONTHS = ["JAN","FEB","MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC"]

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{contributionCount contributionLevel date weekday}}}}}}"""

def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json",
                 "User-Agent": "contrib-graph"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return cal["totalContributions"], cal["weeks"]

def mock():
    random.seed(3)
    end = date.today(); start = end - timedelta(days=364)
    start -= timedelta(days=(start.weekday() + 1) % 7)  # back to Sunday
    weeks, d, total = [], start, 0
    lv = list(COLORS)
    while d <= end:
        days = []
        for i in range(7):
            if d <= end:
                n = random.choice([0,0,0,1,2,4,7]); total += n
                level = lv[0] if n == 0 else lv[min(4, 1 + n // 3)]
                days.append({"contributionCount": n, "contributionLevel": level,
                             "date": d.isoformat(), "weekday": i})
            d += timedelta(days=1)
        weeks.append({"contributionDays": days})
    return total, weeks

def render(total, weeks):
    CELL, GAP = 11, 3
    P = CELL + GAP
    LEFT, TOP = 46, 74
    W = LEFT + len(weeks) * P + 24
    H = TOP + 7 * P + 52
    first = weeks[0]["contributionDays"][0]["date"]
    last = weeks[-1]["contributionDays"][-1]["date"]
    f, l = date.fromisoformat(first), date.fromisoformat(last)
    rng = f"{MONTHS[f.month-1]} {f.year}  >>  {MONTHS[l.month-1]} {l.year}"

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="\'Courier New\',Courier,monospace">',
         f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="10" fill="#0a0a0a" stroke="#4a0a18" stroke-width="2"/>',
         f'<text x="20" y="28" font-size="14" font-weight="bold" fill="#ffffff">{total:,} CONTRIBUTIONS</text>',
         f'<text x="{W-20}" y="28" font-size="13" fill="#ffb7c5" text-anchor="end" letter-spacing="2">{rng}</text>']

    # month + year labels (year shown on the first label and on every January)
    labels, prev_m, events = [], None, 0
    for wi, wk in enumerate(weeks):
        d0 = date.fromisoformat(wk["contributionDays"][0]["date"])
        key = (d0.year, d0.month)
        if key != prev_m:
            show_year = prev_m is None or d0.month == 1
            text = MONTHS[d0.month-1]
            year = str(d0.year) if show_year else ""
            x = LEFT + wi * P
            width = max(len(text), len(year)) * 6.6 + 4
            collides = bool(labels) and x < labels[-1][0] + labels[-1][2]
            if collides and events == 1:     # first month is only a sliver: drop it
                labels.pop()
                collides = False
            if not collides:
                labels.append((x, text, width, year))
            events += 1
            prev_m = key
    for x, text, _, yr in labels:
        o.append(f'<text x="{x}" y="{TOP-10}" font-size="11" fill="#ffb7c5">{text}</text>')
        if yr:
            o.append(f'<text x="{x}" y="{TOP-23}" font-size="10" font-weight="bold" fill="#ff2d55">{yr}</text>')

    # weekday labels
    for r, name in ((1, "MON"), (3, "WED"), (5, "FRI")):
        o.append(f'<text x="{LEFT-8}" y="{TOP + r*P + CELL - 1}" font-size="10" fill="#8a6a70" text-anchor="end">{name}</text>')

    # cells
    for wi, wk in enumerate(weeks):
        for dd in wk["contributionDays"]:
            x, y = LEFT + wi * P, TOP + dd["weekday"] * P
            c = COLORS.get(dd["contributionLevel"], COLORS["NONE"])
            n = dd["contributionCount"]
            o.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{c}"><title>{dd["date"]}: {n} contribution{"s" if n != 1 else ""}</title></rect>')

    # legend
    ly = TOP + 7 * P + 24
    lx = W - 24 - 5 * P - 90
    o.append(f'<text x="{lx}" y="{ly+9}" font-size="10" fill="#8a6a70" text-anchor="end">LESS</text>')
    for i, c in enumerate(COLORS.values()):
        o.append(f'<rect x="{lx+8+i*P}" y="{ly}" width="{CELL}" height="{CELL}" rx="2" fill="{c}"/>')
    o.append(f'<text x="{lx+8+5*P+4}" y="{ly+9}" font-size="10" fill="#8a6a70">MORE</text>')
    o.append('</svg>')
    return "\n".join(o)

if __name__ == "__main__":
    total, weeks = mock() if os.environ.get("MOCK") else fetch()
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(render(total, weeks))
    print(f"wrote {OUT} ({total} contributions, {len(weeks)} weeks)")
