"""
build_map.py
Reads all GPX files in ./gpx_tracks/ and renders an interactive Folium map
saved as olympus_tracks_map.html.

Tracks are colour-coded by year; each year gets its own toggleable layer group.
"""

import os, re, time, subprocess
import gpxpy
import folium

BASE_URL = "https://www.peakbagger.com"
HEADERS = [
    "-H", "User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
           "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "-H", "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "-H", "Accept-Language: en-US,en;q=0.5",
    "--compressed",
]

# One colour per year (up to 15 distinct years)
YEAR_COLORS = [
    "#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4",
    "#42d4f4", "#f032e6", "#bfef45", "#469990", "#9A6324",
    "#800000", "#aaffc3", "#808000", "#000075", "#a9a9a9",
]


def curl_get(url):
    result = subprocess.run(
        ["curl", "-s", "-L", "--max-time", "15"] + HEADERS + [url],
        capture_output=True, text=True, timeout=25
    )
    return result.stdout if result.returncode == 0 else ""


def get_ascent_meta(aid):
    html = curl_get(f"{BASE_URL}/climber/ascent.aspx?aid={aid}")
    date_m = re.search(r'Ascent of .+ on (\d{4}-\d{2}-\d{2})', html)
    climber_m = re.search(r'<h2>Climber:.*?cid=\d+>([^<]+)</a>', html)
    date_str = date_m.group(1) if date_m else "unknown"
    climber_str = climber_m.group(1).strip() if climber_m else "unknown"
    return date_str, climber_str


# ── load GPX files ─────────────────────────────────────────────────────────────
gpx_dir = "gpx_tracks"
gpx_files = sorted(f for f in os.listdir(gpx_dir) if f.endswith(".gpx"))
print(f"Loading {len(gpx_files)} GPX tracks…")

tracks = []
for fname in gpx_files:
    aid_m = re.search(r'_(\d+)\.gpx', fname)
    aid = aid_m.group(1) if aid_m else "?"
    path = os.path.join(gpx_dir, fname)

    with open(path, encoding="utf-8", errors="replace") as fh:
        gpx = gpxpy.parse(fh)

    points = []
    first_time = None
    for track in gpx.tracks:
        for seg in track.segments:
            for pt in seg.points:
                points.append((pt.latitude, pt.longitude))
                if first_time is None and pt.time:
                    first_time = pt.time

    if not points:
        print(f"  ⚠ {fname}: no track points, skipping")
        continue

    if first_time:
        date_label = first_time.strftime("%Y-%m-%d")
    else:
        m = re.match(r'(\d{4}-\d{2}-\d{2})', fname)
        date_label = m.group(1) if m else "unknown"

    tracks.append({
        "aid": aid,
        "fname": fname,
        "points": points,
        "date": date_label,
        "year": date_label[:4],
        "climber": None,
    })
    print(f"  ✓ {fname}: {len(points)} pts  date={date_label}")

# ── fetch climber names ────────────────────────────────────────────────────────
print("\nFetching climber names…")
for t in tracks:
    date_str, climber_str = get_ascent_meta(t["aid"])
    if t["date"] in ("unknown", "2005-01-15"):
        t["date"] = date_str
        t["year"] = date_str[:4]
    t["climber"] = climber_str
    print(f"  aid={t['aid']}  {t['date']}  {climber_str}")
    time.sleep(0.3)

# ── deduplicate identical tracks ──────────────────────────────────────────────
seen_fps = {}
deduped = []
for t in tracks:
    fp = (t["points"][0], t["points"][-1], len(t["points"]))
    if fp in seen_fps:
        deduped[seen_fps[fp]]["climber"] += f" & {t['climber']}"
    else:
        seen_fps[fp] = len(deduped)
        deduped.append(t)

tracks = deduped
print(f"\n{len(tracks)} unique tracks after deduplication")

# ── assign year colours ────────────────────────────────────────────────────────
years_sorted = sorted(set(t["year"] for t in tracks))
year_color = {yr: YEAR_COLORS[i % len(YEAR_COLORS)] for i, yr in enumerate(years_sorted)}
print("Year → colour:", year_color)

# ── build Folium map ──────────────────────────────────────────────────────────
MAP_CENTER = [47.8013, -123.7111]
m = folium.Map(location=MAP_CENTER, zoom_start=12, tiles="OpenStreetMap")

folium.TileLayer(
    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attr="Esri World Imagery",
    name="Satellite",
    overlay=False,
).add_to(m)

folium.TileLayer(
    tiles="https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png",
    attr='Map data: &copy; <a href="https://opentopomap.org">OpenTopoMap</a>',
    name="Topo",
    overlay=False,
).add_to(m)

# One FeatureGroup per year so they can be toggled in the layer control
year_groups = {}
for yr in years_sorted:
    fg = folium.FeatureGroup(name=f"{yr} ({sum(1 for t in tracks if t['year']==yr)} tracks)", show=True)
    fg.add_to(m)
    year_groups[yr] = fg

# ── plot each track into its year group ───────────────────────────────────────
for t in sorted(tracks, key=lambda x: x["date"]):
    color = year_color[t["year"]]
    label = f"{t['date']} — {t['climber']}"
    group = year_groups[t["year"]]

    folium.PolyLine(
        locations=t["points"],
        color=color,
        weight=2.5,
        opacity=0.8,
        tooltip=label,
        popup=folium.Popup(
            f"<b>{t['date']}</b><br>"
            f"{t['climber']}<br>"
            f"{len(t['points'])} track points<br>"
            f"<a href='{BASE_URL}/climber/ascent.aspx?aid={t['aid']}' target='_blank'>"
            f"View on Peakbagger ↗</a>",
            max_width=260,
        ),
    ).add_to(group)

# ── summit marker ─────────────────────────────────────────────────────────────
folium.Marker(
    location=[47.8013, -123.7111],
    tooltip="Mount Olympus  7,973 ft",
    popup="<b>Mount Olympus</b><br>7,973 ft / 2,430 m<br>Washington, USA",
    icon=folium.Icon(color="red", icon="star", prefix="fa"),
).add_to(m)

# ── HTML legend (grouped by year) ─────────────────────────────────────────────
legend_sections = ""
for yr in years_sorted:
    yr_tracks = sorted([t for t in tracks if t["year"] == yr], key=lambda x: x["date"])
    color = year_color[yr]
    rows = "".join(
        f'<tr>'
        f'<td style="padding:1px 6px;font-size:11px">'
        f'<a href="{BASE_URL}/climber/ascent.aspx?aid={t["aid"]}" target="_blank">'
        f'{t["date"]}</a>&nbsp;{t["climber"]}</td>'
        f'</tr>'
        for t in yr_tracks
    )
    legend_sections += (
        f'<tr><td colspan=2 style="padding-top:6px">'
        f'<span style="background:{color};display:inline-block;'
        f'width:22px;height:4px;vertical-align:middle;border-radius:2px;"></span>'
        f'&nbsp;<b style="font-size:12px">{yr}</b>'
        f'&nbsp;<span style="font-size:10px;color:#666">({len(yr_tracks)})</span>'
        f'</td></tr>'
        f'{rows}'
    )

legend_html = f"""
<div id="map-legend" style="
    position:fixed;bottom:30px;left:30px;z-index:1000;
    background:rgba(255,255,255,0.93);padding:10px 14px;
    border-radius:8px;border:1px solid #ccc;
    box-shadow:2px 2px 6px rgba(0,0,0,.3);
    max-height:65vh;overflow-y:auto;font-family:Arial,sans-serif;
    min-width:220px;">
  <b style="font-size:13px">Mount Olympus GPS Tracks</b>
  <br><small style="color:#555">{len(tracks)} routes &mdash; {len(years_sorted)} years &mdash; peakbagger.com</small>
  <table style="border-collapse:collapse;margin-top:4px">
    {legend_sections}
  </table>
</div>
"""
m.get_root().html.add_child(folium.Element(legend_html))

# ── layer control & save ──────────────────────────────────────────────────────
folium.LayerControl(position="topright", collapsed=False).add_to(m)

outfile = "olympus_tracks_map.html"
m.save(outfile)
print(f"\nMap saved → {outfile}")
