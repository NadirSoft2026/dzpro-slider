import json, html, re, time
from datetime import datetime, timedelta, timezone
import requests
import cloudscraper
from bs4 import BeautifulSoup

gmt1 = timezone(timedelta(hours=1))
now = datetime.now(gmt1)
tom = now + timedelta(days=1)

P_HTTP = "".join(["ht", "tp", "://"])
P_HTTPS = "".join(["ht", "tps", "://"])
DOMAIN = "".join(["www.", "btolat", ".com"])
BASE_URL = P_HTTP + DOMAIN
SEC_URL = P_HTTPS + DOMAIN
SVG_NS = P_HTTP + "".join(["www.", "w3", ".org", "/2000/svg"])

PROXY_1 = P_HTTPS + "".join(["api.codetabs", ".com/v1/proxy?quest="])
PROXY_2 = P_HTTPS + "".join(["api.allorigins", ".win/raw?url="])

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "ar,en;q=0.9",
    "Referer": SEC_URL + "/"
}

# البطولات المطلوبة حصراً: الأوروبية الـ 6 + العربية الـ 6 وكؤوسها + القارية والعالمية
ALLOWED_LEAGUES = [
    "الدوري الإنجليزي", "الدوري الانجليزي", "دوري الدرجة الأولى الإنجليزي", "تشامبيونشيب",
    "الدوري الإسباني", "الدوري الاسباني",
    "الدوري الإيطالي", "الدوري الايطالي",
    "الدوري الألماني", "الدوري الالماني",
    "الدوري الفرنسي",
    "الدوري الهولندي",
    "الدوري السعودي", "دوري روشن", "كأس الملك", "كأس خادم الحرمين", "السوبر السعودي",
    "الدوري الجزائري", "الرابطة المحترفة الجزائرية", "كأس الجزائر",
    "الدوري القطري", "دوري نجوم قطر", "كأس أمير قطر", "كأس قطر",
    "الدوري التونسي", "الرابطة التونسية", "كأس تونس",
    "الدوري المصري", "كأس مصر", "السوبر المصري",
    "الدوري المغربي", "البطولة الاحترافية", "كأس العرش",
    "أبطال أوروبا", "الدوري الأوروبي", "دوري المؤتمر", "أمم أوروبا", "دوري الأمم الأوروبية",
    "أبطال أفريقيا", "أبطال إفريقيا", "الكونفدرالية", "أمم أفريقيا", "أمم إفريقيا", "السوبر الأفريقي",
    "أبطال آسيا", "كأس آسيا", "النخبة الآسيوية",
    "كأس العالم", "مونديال", "إنتركونتيننتال"
]

REJECT_WORDS = ["الثانية", "الثالثة", "شباب", "ناشئين", "سيدات", "رديف", "ودية", "ليبيا", "العراق", "الأردن", "الاردن", "سوريا", "عمان", "اليمن", "لبنان", "البحرين", "الكويت", "الإمارات"]

def is_wanted_league(lg):
    if any(r in lg for r in REJECT_WORDS):
        return False
    return any(a in lg for a in ALLOWED_LEAGUES)

def get_sats(lg, pairs):
    sats = []
    for ch, comm in pairs:
        if comm and comm != "غير محدد":
            sats.append(f"🎙️ المعلق: {comm}")
        if ch and ch != "غير محدد":
            if "ثمانية" in ch or "thmanyah" in ch.lower() or "ssc" in ch.lower():
                orb = "(26°E / IPTV)"
            elif "أون" in ch or "اون" in ch or "on sport" in ch.lower() or "الجزائرية" in ch or "المغربية" in ch or "الوطنية" in ch:
                orb = "(7°W)"
            else:
                orb = "(7°W / 26°E)"
            sats.append(f"📺 {ch} {orb}")

    if "الإنجليزي" in lg or "الانجليزي" in lg or "تشامبيونشيب" in lg:
        sats += ["🛰️ Canal+ Sport (13°E)", "🛰️ Sport 1 (4°W)", "🛰️ DAZN 1 PT (30°W)"]
    elif "الإسباني" in lg or "الاسباني" in lg:
        sats += ["🛰️ Movistar LaLiga (19.2°E)", "🛰️ Eleven Sports 1 (13°E)", "🛰️ ONE Sport (4°W)"]
    elif "الإيطالي" in lg or "الايطالي" in lg:
        sats += ["🛰️ Sky Sport Calcio (13°E)", "🛰️ Sport TV 2 (30°W)", "🛰️ ONE 2 Sport (4°W)"]
    elif "الفرنسي" in lg:
        sats += ["🛰️ DAZN 1 FR (19.2°E)", "🛰️ 5 Sport (4°W)"]
    elif "الألماني" in lg or "الالماني" in lg:
        sats += ["🛰️ Sky Sport Bundesliga (19.2°E)", "🛰️ Sport 2 (4°W)"]
    elif "الهولندي" in lg:
        sats += ["🛰️ ESPN NL (19.2°E / 23.5°E)", "🛰️ Sport TV (30°W)"]
    elif "السعودي" in lg or "الملك" in lg:
        sats += ["🛰️ SSC 1 HD (26°E)", "🛰️ Canal+ Sport (13°E)", "🛰️ Sport TV 1 (30°W)"]
    elif "الجزائري" in lg or "الجزائر" in lg:
        sats += ["🛰️ ENTV Programme National (7°W / 22°W)"]
    elif "المصري" in lg or "مصر" in lg:
        sats += ["🛰️ OnTime Sports 1 (7°W)"]
    elif "المغربي" in lg or "الاحترافية" in lg or "العرش" in lg:
        sats += ["🛰️ Arryadia HD (7°W / 13°E / 26°E)"]
    elif "التونسي" in lg or "تونس" in lg:
        sats += ["🛰️ Watania 1 / 2 (7°W / 26°E)"]
    elif "القطري" in lg or "نجوم" in lg or "الأمير" in lg:
        sats += ["🛰️ Alkass One HD (7°W / 26°E)"]
    else:
        sats += ["🛰️ beIN Sports HD (7°W / 26°E)", "🛰️ Canal+ Sport (13°E / 19.2°E)", "🛰️ Sport TV 1 (30°W)"]

    return list(dict.fromkeys(sats))

def to_gmt1(t):
    m = re.search(r'(\d{1,2}):(\d{2})\s*([مص]?)', t)
    if not m: return t
    h, mn, p = int(m.group(1)), int(m.group(2)), m.group(3)
    if p == "م" and h < 12: h += 12
    elif p == "ص" and h == 12: h = 0
    return f"{(h - 1) % 24:02d}:{mn:02d}"

def fetch_btolat_page(sc, target_url):
    attempts = [
        lambda: sc.get(target_url, headers=HEADERS, timeout=15),
        lambda: requests.get(target_url, headers=HEADERS, timeout=15),
        lambda: requests.get(PROXY_1 + requests.utils.quote(target_url), timeout=20),
        lambda: requests.get(PROXY_2 + requests.utils.quote(target_url), timeout=20),
    ]
    for fn in attempts:
        try:
            r = fn()
            if r.status_code == 200 and "match-footer" in r.text:
                return r.text
        except Exception:
            pass
    return ""
