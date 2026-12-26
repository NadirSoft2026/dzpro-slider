import urllib.request, json, html, re
from datetime import datetime, timedelta, timezone
import cloudscraper
from bs4 import BeautifulSoup

gmt1 = timezone(timedelta(hours=1))
now_gmt1 = datetime.now(gmt1)
today_str = now_gmt1.strftime("%Y-%m-%d")
today_label = now_gmt1.strftime("%d/%m")
tom_dt = now_gmt1 + timedelta(days=1)
tom_str = tom_dt.strftime("%Y%m%d")
tom_label = tom_dt.strftime("%d/%m")

def map_code(t):
    if "الجزائر" in t: return "alg"
    if "الإنجليزي" in t and "الدرجة" not in t: return "eng"
    if "الإسباني" in t or "الاسباني" in t: return "esp"
    if "الإيطالي" in t or "الايطالي" in t: return "ita"
    if "الفرنسي" in t: return "fra"
    if "الألماني" in t or "الالماني" in t: return "ger"
    if "أبطال أوروبا" in t or "ابطال اوروبا" in t: return "ucl"
    if "السعودي" in t: return "ksa"
    return "other"

def get_sats(code, ch):
    sats = [f"🇸🇦 {ch} (Nilesat 7°W / Es'hailSat 26°E / IPTV)"] if ch else []
    m = {
        "alg": ["ENTV الأرضية / السادسة (Nilesat 7°W / IPTV)"],
        "eng": ["Sport 1 / Sport 2 (Amos 4°W / IPTV)", "Canal+ PL / Viaplay (Hotbird 13°E)", "DAZN 1 PT (Hispasat 30°W)", "Spiler TV (Thor 0.8°W)"],
        "esp": ["ONE Sport (Amos 4°W / IPTV)", "Eleven Sports 1 (Hotbird 13°E)", "Movistar / DAZN (Astra 19.2°E / Hispasat 30°W)"],
        "ita": ["ONE 2 Sport (Amos 4°W / IPTV)", "Sky Calcio / Eleven (Hotbird 13°E)", "Sport TV (Hispasat 30°W)"],
        "fra": ["5 Sport (Amos 4°W / IPTV)", "Canal+ / DAZN FR (Astra 19.2°E)"],
        "ger": ["Sport 1 / Sport 2 (Amos 4°W / IPTV)", "Sky Bundesliga (Astra 19.2°E / Thor 0.8°W)"],
        "ucl": ["5 Sport (Amos 4°W / IPTV)", "Canal+ / Polsat (Hotbird 13°E / Astra 19.2°E)", "Sport TV 1 (Hispasat 30°W)"],
        "ksa": ["SSC 1 HD (Badr 26°E عرب سات / IPTV)", "Sport 1 (Amos 4°W)"]
    }
    for x in m.get(code, ["قنوات IPTV الرياضية المتنوعة"]):
        sats.append(f"🛰️ {x}")
    return sats

def to_gmt1(txt):
    m = re.search(r'(\d{1,2}):(\d{2})\s*([مص]?)', txt)
    if not m: return txt
    h, mins, p = int(m.group(1)), int(m.group(2)), m.group(3)
    if p == "م" and h < 12: h += 12
    elif p == "ص" and h == 12: h = 0
    return f"{(h - 1) % 24:02d}:{mins:02d}"
