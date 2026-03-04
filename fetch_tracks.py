"""
fetch_tracks.py
Fetches all GPS tracks from peakbagger.com ascents of Mount Olympus (pid=950)
and saves them as GPX files in ./gpx_tracks/.
"""

import os
import re
import time
import subprocess

BASE_URL = "https://www.peakbagger.com"
LIST_URL = f"{BASE_URL}/climber/PeakAscents.aspx?pid=950&sort=ascentdate&u=ft"

HEADERS = [
    "-H", "User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
           "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "-H", "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "-H", "Accept-Language: en-US,en;q=0.5",
    "--compressed",
]


def curl_get(url, retries=3, delay=2):
    for attempt in range(retries):
        try:
            result = subprocess.run(
                ["curl", "-s", "-L", "--max-time", "20"] + HEADERS + [url],
                capture_output=True, text=True, timeout=30
            )
            if result.returncode == 0 and result.stdout:
                return result.stdout
        except Exception as e:
            print(f"  curl error: {e}")
        if attempt < retries - 1:
            time.sleep(delay * (attempt + 1))
    return None


def curl_get_binary(url, retries=3, delay=2):
    for attempt in range(retries):
        try:
            result = subprocess.run(
                ["curl", "-s", "-L", "--max-time", "20"] + HEADERS + [url],
                capture_output=True, timeout=30
            )
            if result.returncode == 0 and result.stdout:
                return result.stdout
        except Exception as e:
            print(f"  curl error: {e}")
        if attempt < retries - 1:
            time.sleep(delay * (attempt + 1))
    return None


def get_ascent_ids():
    print("Fetching ascent list…")
    html = curl_get(LIST_URL)
    if not html:
        raise RuntimeError("Failed to fetch ascent list")
    aids = re.findall(r'ascent\.aspx\?aid=(\d+)', html)
    return sorted(set(aids))


def fetch_track(aid, outdir):
    """Returns (date_str, climber_str) if GPX was downloaded, else None."""
    url = f"{BASE_URL}/climber/ascent.aspx?aid={aid}"
    html = curl_get(url)
    if not html:
        return None

    # Check for GPS data
    if "GPS Data for Ascent" not in html and "GPXFile.aspx" not in html:
        return None

    # Extract date and climber for labeling
    date_m = re.search(r'<b>Date:</b>.*?(\d{4}-\d{2}-\d{2})', html, re.DOTALL)
    climber_m = re.search(r"<h2>Climber:.*?cid=\d+>([^<]+)</a>", html)
    date_str = date_m.group(1) if date_m else "unknown"
    climber_str = climber_m.group(1).strip() if climber_m else "unknown"

    # Download GPX
    gpx_url = f"{BASE_URL}/climber/GPXFile.aspx?aid={aid}&sep=1"
    gpx_data = curl_get_binary(gpx_url)
    if not gpx_data:
        return None

    # Validate it's actually GPX (XML)
    try:
        text = gpx_data.decode("utf-8", errors="replace")
    except Exception:
        return None
    if "<gpx" not in text.lower() and "<trk" not in text.lower():
        return None

    outpath = os.path.join(outdir, f"{date_str}_{aid}.gpx")
    with open(outpath, "wb") as f:
        f.write(gpx_data)

    print(f"  ✓ aid={aid}  {date_str}  {climber_str}")
    return (date_str, climber_str, outpath)


if __name__ == "__main__":
    os.makedirs("gpx_tracks", exist_ok=True)

    aids = get_ascent_ids()
    print(f"Found {len(aids)} ascents. Checking each for GPS tracks…\n")

    results = []
    for i, aid in enumerate(aids, 1):
        print(f"[{i}/{len(aids)}] aid={aid}", end=" ")
        info = fetch_track(aid, "gpx_tracks")
        if info is None:
            print("— no GPS track")
        results.append((aid, info))
        time.sleep(0.4)   # be polite

    tracks_found = [(aid, info) for aid, info in results if info]
    print(f"\nDone. {len(tracks_found)} GPX tracks saved to ./gpx_tracks/")
