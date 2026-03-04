"""
build_map.py
Reads all GPX files in ./gpx_tracks/ and renders an interactive Folium map
saved as olympus_tracks_map.html.
"""

import os, re, time, subprocess
import gpxpy
import folium
from folium.plugins import PolyLineTextPath
from datetime import datetime, timezone

# ── colour palette (one per track) ────────────────────────────────────────────
PALETTE = [
    "#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4",
    "#42d4f4", "#f032e6", "#bfef45", "#fabed4", "#469990",
    "#dcbeff", "#9A6324", "#fffac8", "#800000", "#aaffc3",
    "#808000", "#ffd8b1", "#000075", "#a9a9a9",
]

BASE_URL = "https://www.peakbagger.com"
HEADERS = [
    "-H", "User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
           "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "-H", "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "-H", "Accept-Language: en-US,en;q=0.5",
    "--compressed",
]


def curl_get(url):
    result = subprocess.run(
        ["curl", "-s", "-L", "--max-time", "15"] + HEADERS + [url],
        capture_output=True, text=True, timeout=25
    )
    return result.stdout if result.returncode == 0 else ""


def get_ascent_meta(aid):
    """Return (date_str, climber_str) for an ascent id."""
    html = curl_get(f"{BASE_URL}/climber/ascent.aspx?aid={aid}")
    # Date from <h1>Ascent of … on YYYY-MM-DD</h1>
    date_m = re.search(r'Ascent of .+ on (\d{4}-\d{2}-\d{2})', html)
    climber_m = re.search(r'<h2>Climber:.*?cid=\d+>([^<]+)</a>', html)
    date_str = date_m.group(1) if date_m else "unknown"
    climber_str = climber_m.group(1).strip() if climber_m else "unknown"
    return date_str, climber_str


# ── load GPX files ─────────────────────────────────────────────────────────────
gpx_dir = "gpx_tracks"
gpx_files = sorted(f for f in os.listdir(gpx_dir) if f.endswith(".gpx"))

print(f"Loading {len(gpx_files)} GPX tracks…")

tracks = []   # list of dicts

for fname in gpx_files:
    aid = re.search(r'_(\d+)\.gpx', fname)
    aid = aid.group(1) if aid else "?"
    path = os.path.join(gpx_dir, fname)

    with open(path, encoding="utf-8", errors="replace") as fh:
        gpx = gpxpy.parse(fh)

    # Collect all (lat, lon, ele) points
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

    # Derive date label from GPX time or filename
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
        "climber": None,   # fetched below
    })
    print(f"  ✓ {fname}: {len(points)} pts  date={date_label}")

# ── fetch climber names (one request per track) ───────────────────────────────
print("\nFetching climber names…")
for t in tracks:
    date_str, climber_str = get_ascent_meta(t["aid"])
    # Prefer GPX-derived date, fall back to page date
    if t["date"] == "unknown":
        t["date"] = date_str
    t["climber"] = climber_str
    print(f"  aid={t['aid']}  {t['date']}  {climber_str}")
    time.sleep(0.3)

# ── deduplicate: identical track sets (same points) ──────────────────────────
# Some ascents share a track — keep the earliest aid but note both climbers
seen_fingerprints = {}
deduped = []
for t in tracks:
    # fingerprint: first + last point tuple
    fp = (t["points"][0], t["points"][-1], len(t["points"]))
    if fp in seen_fingerprints:
        # merge climber names
        idx = seen_fingerprints[fp]
        deduped[idx]["climber"] += f" & {t['climber']}"
    else:
        seen_fingerprints[fp] = len(deduped)
        deduped.append(t)

tracks = deduped
print(f"\n{len(tracks)} unique tracks after deduplication")

# ── build Folium map ──────────────────────────────────────────────────────────
# Centre on Mount Olympus summit
MAP_CENTER = [47.8013, -123.7111]

m = folium.Map(
    location=MAP_CENTER,
    zoom_start=12,
    tiles="OpenStreetMap",
)

# Add satellite layer
folium.TileLayer(
    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attr="Esri World Imagery",
    name="Satellite",
    overlay=False,
).add_to(m)

# Add topo layer
folium.TileLayer(
    tiles="https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png",
    attr='Map data: &copy; <a href="https://opentopomap.org">OpenTopoMap</a>',
    name="Topo",
    overlay=False,
).add_to(m)

# ── plot each track ────────────────────────────────────────────────────────────
for i, t in enumerate(tracks):
    color = PALETTE[i % len(PALETTE)]
    label = f"{t['date']} — {t['climber']}"

    # Main polyline
    folium.PolyLine(
        locations=t["points"],
        color=color,
        weight=3,
        opacity=0.85,
        tooltip=label,
        popup=folium.Popup(
            f"<b>{label}</b><br>"
            f"Points: {len(t['points'])}<br>"
            f"<a href='{BASE_URL}/climber/ascent.aspx?aid={t['aid']}' target='_blank'>"
            f"View on Peakbagger</a>",
            max_width=280,
        ),
    ).add_to(m)

    # Start marker
    folium.CircleMarker(
        location=t["points"][0],
        radius=5,
        color=color,
        fill=True,
        fill_opacity=0.9,
        tooltip=f"Start: {label}",
    ).add_to(m)

    # End marker
    folium.CircleMarker(
        location=t["points"][-1],
        radius=5,
        color=color,
        fill=True,
        fill_color="white",
        fill_opacity=0.9,
        tooltip=f"End: {label}",
    ).add_to(m)

# ── summit marker ─────────────────────────────────────────────────────────────
folium.Marker(
    location=[47.8013, -123.7111],
    tooltip="Mount Olympus  7,973 ft",
    popup="<b>Mount Olympus</b><br>7,973 ft / 2,430 m<br>Washington, USA",
    icon=folium.Icon(color="red", icon="star", prefix="fa"),
).add_to(m)

# ── HTML legend ───────────────────────────────────────────────────────────────
legend_rows = "".join(
    f'<tr>'
    f'<td><span style="background:{PALETTE[i%len(PALETTE)]};display:inline-block;'
    f'width:18px;height:4px;vertical-align:middle;border-radius:2px;"></span></td>'
    f'<td style="padding:1px 4px;font-size:12px">'
    f'<a href="{BASE_URL}/climber/ascent.aspx?aid={t["aid"]}" target="_blank">'
    f'{t["date"]}</a> — {t["climber"]}</td>'
    f'</tr>'
    for i, t in enumerate(tracks)
)

legend_html = f"""
<div id="map-legend" style="
    position:fixed;bottom:30px;left:30px;z-index:1000;
    background:rgba(255,255,255,0.92);padding:10px 14px;
    border-radius:8px;border:1px solid #ccc;
    box-shadow:2px 2px 6px rgba(0,0,0,.3);
    max-height:60vh;overflow-y:auto;font-family:Arial,sans-serif;">
  <b style="font-size:13px">Mount Olympus GPS Tracks</b>
  <br><small>{len(tracks)} tracks from peakbagger.com</small>
  <table style="border-collapse:collapse;margin-top:6px">
    {legend_rows}
  </table>
</div>
"""
m.get_root().html.add_child(folium.Element(legend_html))

# ── layer control & save ──────────────────────────────────────────────────────
folium.LayerControl(position="topright").add_to(m)

outfile = "olympus_tracks_map.html"
m.save(outfile)
print(f"\nMap saved → {outfile}")
print(f"Open with: python3 -m http.server  # then visit http://localhost:8000/{outfile}")
