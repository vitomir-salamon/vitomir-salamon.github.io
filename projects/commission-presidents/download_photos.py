"""
Downloads the Commission presidents' photos from Wikimedia Commons into photos next to this script,
named the way commission_album.py expects (photos/delors.jpg ...), and writes photos/credits.csv
(author + licence of every photo, for the "Photos:" credit line).

    py download_photos.py
"""
import os, json, csv, time, urllib.request, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "photos")
os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "EUMeetsData/1.0 (data graphics; contact via @eu_meets_data)"}

FILES = {   # slug in commission_presidents.csv -> file on Wikimedia Commons (from the Wikidata query)
    "hallstein":   "Bundesarchiv B 145 Bild-F004665-0003, Walter Hallstein.jpg",
    "rey":         "Jean Rey 1966 (cropped).jpg",
    "malfatti":    "Franco Maria Malfatti.jpg",
    "mansholt":    "Beel I - Sicco Mansholt.jpg",
    "ortoli":      "FGO Portrait 1973.jpg",
    "jenkins":     "Roy Jenkins 1977 (cropped).jpg",
    "thorn":       "Gaston Thorn 1990 (cropped).jpg",
    "delors":      "Jacques Delors (1993) (cropped).jpg",
    "santer":      "Jacques Santer 2025 (cropped).jpg",
    "marin":       "Manuel Marín EC 1995 (cropped).jpg",
    "prodi":       "Romano Prodi - Giornata Autonomia 2014.JPG",
    "barroso":     "José Manuel Barroso (cropped).jpg",
    "juncker":     "Jean-Claude Juncker April 2019.jpg",
    "vonderleyen": "Ursula von der Leyen 2024.jpg",
}

def get(url, tries=6):
    """Download with patience: on 429 (too many requests) wait and try again, longer each time."""
    import urllib.error
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or k == tries - 1:
                raise
            wait = int(e.headers.get("Retry-After") or 0) or 10 * (k + 1)
            print(f"     busy, waiting {wait} s ...", flush=True)
            time.sleep(wait)

def clean(html):
    import re
    return re.sub(r"<[^>]+>", "", html or "").strip()

rows = []
for slug, name in FILES.items():
    url = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(name) + "?width=800"
    ext = os.path.splitext(name)[1].lower().replace(".jpeg", ".jpg")
    path = os.path.join(OUT, slug + ext)
    try:
        if not os.path.isfile(path) or os.path.getsize(path) < 5000:
            data = get(url)
            open(path, "wb").write(data)
            time.sleep(2)
        api = ("https://commons.wikimedia.org/w/api.php?action=query&format=json&prop=imageinfo&iiprop=extmetadata&titles="
               + urllib.parse.quote("File:" + name))
        pages = json.loads(get(api))["query"]["pages"]
        meta = next(iter(pages.values()))["imageinfo"][0]["extmetadata"]
        artist = clean(meta.get("Artist", {}).get("value"))
        lic = clean(meta.get("LicenseShortName", {}).get("value"))
        rows.append([slug, name, artist, lic])
        print(f"ok   {slug:12s} {lic:15s} {artist[:50]}")
    except Exception as e:
        print(f"FAIL {slug:12s} {e}")
    time.sleep(3)

with open(os.path.join(OUT, "credits.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["slug", "file", "author", "licence"]); w.writerows(rows)
print("\nsaved to", OUT)
