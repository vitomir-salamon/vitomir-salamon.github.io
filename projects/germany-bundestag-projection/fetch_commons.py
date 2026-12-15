"""Download party logos + leader portraits from Wikimedia Commons into remotion/public/img.
Credit on video: "Photos: Wikimedia Commons". Run: py fetch_commons.py
"""
import os, sys, time, json, urllib.request, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "remotion", "public", "img")
os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "EUMD-dataviz/1.0 (https://www.instagram.com/eu_meets_data)"}

FILES = {
    # logos (rendered PNG by Commons)
    "logo_afd": "AfD_Logo_2021.svg",
    "logo_cdu": None,                     # searched below
    "logo_csu": "CSU Logo 2021.svg",
    "logo_spd": "SPD-Logo 2022 (rot).svg",
    "logo_gruene": "Bündnis_90_-_Die_Grünen_Logo_(transparent).svg",
    "logo_linke": "Logo_Die_Linke_(2023).svg",
    # portraits
    "face_afd": "2025-02-17_ARD-Wahlarena_zur_Bundestagswahl_2025_by_Sandro_Halank–051.jpg",
    "face_cdu": "Friedrich_Merz_in_2026.jpg",
    "face_csu": "2026-03-20_Besuch_von_Dr._Markus_Söder_vor_der_Oberbürgermeisterstichwahl_in_Hof_(Saale)_HOF9967_RAW-Export_(cropped).jpg",
    "face_spd": "2025-05-05_Unterzeichnung_des_Koalitionsvertrages_der_21._Wahlperiode_des_Bundestages_by_Sandro_Halank–049_(cropped).jpg",
    "face_gruene": "2025-01-27-Franziska_Brantner-Hart_aber_fair-1472.jpg",
    "face_linke": "2025-01-18_Außerordentlicher_Bundesparteitag_Die_Linke_2025_in_Berlin_by_Sandro_Halank–197.jpg",
}

def api(params):
    q = urllib.parse.urlencode({"format": "json", **params})
    req = urllib.request.Request("https://commons.wikimedia.org/w/api.php?" + q, headers=UA)
    return json.load(urllib.request.urlopen(req, timeout=30))

if FILES["logo_cdu"] is None:
    r = api({"action": "query", "list": "search", "srnamespace": 6, "srlimit": 15,
             "srsearch": "intitle:CDU intitle:logo filetype:drawing"})
    titles = [s["title"] for s in r["query"]["search"]]
    print("CDU candidates:", titles)
    pick = [t for t in titles if "CSU" not in t and "Fraktion" not in t and "Junge" not in t]
    FILES["logo_cdu"] = pick[0].replace("File:", "") if pick else sys.exit("no CDU logo found")
    time.sleep(1.5)

for key, fn in FILES.items():
    width = 600 if key.startswith("logo") else 900
    r = api({"action": "query", "prop": "imageinfo", "iiprop": "url|size", "iiurlwidth": width,
             "titles": "File:" + fn.replace("_", " ")})
    page = next(iter(r["query"]["pages"].values()))
    if "imageinfo" not in page:
        print("MISSING", key, fn); continue
    ii = page["imageinfo"][0]
    url = ii.get("thumburl") or ii["url"]
    ext = ".png" if fn.lower().endswith(".svg") else os.path.splitext(url)[1].lower()
    dst = os.path.join(OUT, key + ext)
    req = urllib.request.Request(url, headers=UA)
    open(dst, "wb").write(urllib.request.urlopen(req, timeout=60).read())
    print(key, fn, f"{ii['width']}x{ii['height']}", "->", os.path.basename(dst))
    time.sleep(1.5)
