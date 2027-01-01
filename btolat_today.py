import json, html, re, time, subprocess, sys
from datetime import datetime, timedelta, timezone
import requests
from bs4 import BeautifulSoup

try:
    from curl_cffi import requests as c_requests
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "curl_cffi"])
    from curl_cffi import requests as c_requests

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
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "ar,en;q=0.9",
    "Referer": SEC_URL + "/"
}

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

REJECT_WORDS = [
    "الثانية", "الثالثة", "شباب", "ناشئين", "سيدات", "رديف", "ودية",
    "ليبيا", "العراق", "الأردن", "الاردن", "سوريا", "عمان", "اليمن",
    "لبنان", "البحرين", "الكويت", "الإمارات"
]

CHANNEL_NAMES_LTR = {
    "تطبيق ثمانية": "Thmanyah App",
    "ثمانية": "Thmanyah",
    "أون سبورت": "ON Time Sports",
    "اون سبورت": "ON Time Sports",
    "أون تايم": "ON Time",
    "اون تايم": "ON Time",
    "العراقية الرياضية": "Iraq Sports",
    "الجزائرية": "ENTV Algeria",
    "المغربية": "Arryadia Morocco",
    "الوطنية": "Watania Tunisia",
    "الرياضية": "Sports",
    "القطرية": "Alkass Qatar",
    "السعودية": "SSC Saudi",
    "المصرية": "ON Egypt",
    "التونسية": "Watania Tunisia",
}

def to_ltr_name(ch):
    for ar, en in CHANNEL_NAMES_LTR.items():
        if ar in ch:
            ch = ch.replace(ar, en)
    return ch

def is_wanted_league(lg):
    if any(r in lg for r in REJECT_WORDS):
        return False
    return any(a in lg for a in ALLOWED_LEAGUES)

def get_sats(lg, pairs):
    sats = []
    for ch, comm in pairs:
        if ch and ch != "غير محدد":
            ch = to_ltr_name(ch)
            if "Thmanyah" in ch or "thmanyah" in ch.lower() or "ssc" in ch.lower():
                orb = "26E"
            elif "ON" in ch or "Arryadia" in ch or "Watania" in ch or "ENTV" in ch:
                orb = "7W"
            elif "Sky" in ch or "DAZN" in ch:
                orb = "28.2E"
            elif "Alkass" in ch or "alkass" in ch.lower():
                orb = "7W"
            elif "beIN" in ch or "bein" in ch.lower():
                orb = "7W"
            else:
                orb = "7W"
            comm_part = f" | 🎙️ {comm}" if (comm and comm != "غير محدد") else ""
            sats.append(f"📺 {ch} ({orb}){comm_part}")
        elif comm and comm != "غير محدد":
            sats.append(f"🎙️ {comm}")
    return list(dict.fromkeys(sats))

def to_gmt1(t):
    m = re.search(r'(\d{1,2}):(\d{2})\s*([مص]?)', t)
    if not m: return t
    h, mn, p = int(m.group(1)), int(m.group(2)), m.group(3)
    if p == "م" and h < 12: h += 12
    elif p == "ص" and h == 12: h = 0
    return f"{(h - 1) % 24:02d}:{mn:02d}"

# ═══ Livescore.com API (لحظي) ═══
def fetch_livescore(date_str):
    """
    date_str: YYYYMMDD
    Returns list of matches with live data
    """
    url = f"https://prod-public-api.livescore.com/v1/api/react/date/soccer/{date_str}/1.00?MD=1"
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return {}

def parse_livescore(data, day_key):
    """Parse livescore JSON into our format"""
    items = []
    stages = data.get("Stages", [])
    for stage in stages:
        league_name = stage.get("Tournament", {}).get("Nm", "")
        # Filter by allowed leagues (match English names)
        if not is_wanted_league(league_name):
            # Try matching English league names
            en_leagues = [
                "Premier League", "Championship", "La Liga", "Serie A",
                "Bundesliga", "Ligue 1", "Eredivisie", "Roshn", "Saudi",
                "Algerian", "Qatari", "Tunisian", "Egyptian", "Moroccan",
                "Champions League", "Europa League", "Conference League",
                "Africa Cup", "Champions League Africa", "AFC",
                "World Cup", "Intercontinental"
            ]
            if not any(el in league_name for el in en_leagues):
                continue

        events = stage.get("Events", [])
        for ev in events:
            t1 = ev.get("T1", [{}])[0]
            t2 = ev.get("T2", [{}])[0]
            home_name = t1.get("Nm", "")
            away_name = t2.get("Nm", "")
            home_score = t1.get("S", 0)
            away_score = t2.get("S", 0)

            status_code = ev.get("StatusCode", "")
            minute = ev.get("Min", "")

            # Determine state
            if status_code in ("1H", "2H", "ET", "P", "INT"):
                st = "in"
                clk = f"{minute}'" if minute else "الجارية الآن"
                score = f"{home_score} - {away_score}"
            elif status_code in ("FT", "AET", "PEN"):
                st = "post"
                clk = "انتهت"
                score = f"{home_score} - {away_score}"
            else:
                st = "pre"
                clk = ""
                score = "0 - 0"

            # Get start time
            esd = ev.get("Esd", "")
            start_time = ""
            if esd:
                try:
                    dt = datetime.strptime(str(esd), "%Y%m%d%H%M%S")
                    start_time = dt.strftime("%H:%M")
                except:
                    pass

            # Get logos
            home_logo = t1.get("Logo", "")
            away_logo = t2.get("Logo", "")
            if home_logo and home_logo.startswith("/"):
                home_logo = "https://www.livescore.com" + home_logo
            if away_logo and away_logo.startswith("/"):
                away_logo = "https://www.livescore.com" + away_logo

            items.append({
                "day": day_key,
                "league": league_name,
                "state": st,
                "date": day_key,
                "score": score,
                "clock": clk,
                "h_name": home_name,
                "h_logo": home_logo,
                "a_name": away_name,
                "a_logo": away_logo,
                "channels": [],  # Will be filled from btolat
                "start_time": start_time
            })

    items.sort(key=lambda x: 0 if x["state"] == "in" else 1)
    return items

# ═══ Btolat (للقنوات والمعلقين فقط) ═══
def fetch_btolat_page(target_url):
    base_target = target_url.split("#")[0]
    attempts = [
        lambda: c_requests.get(base_target, impersonate="chrome124", headers=HEADERS, timeout=15),
        lambda: c_requests.get(base_target, impersonate="safari15_5", headers=HEADERS, timeout=15),
        lambda: requests.get(PROXY_1 + requests.utils.quote(base_target), timeout=20),
        lambda: requests.get(PROXY_2 + requests.utils.quote(base_target), timeout=20),
    ]
    for fn in attempts:
        try:
            r = fn()
            if r.status_code == 200 and "match-footer" in r.text:
                return r.text
        except Exception:
            pass
    return ""

def scrape_btolat_channels(dt_obj):
    """Extract only channels+commentators from btolat, match by team names"""
    d_param = dt_obj.strftime("%m.%d.%Y")
    urls = [f"{SEC_URL}/match-score", f"{SEC_URL}/match-score?d={d_param}"]
    html_text = ""
    for u in urls:
        html_text = fetch_btolat_page(u)
        if html_text:
            break
    if not html_text:
        return {}

    soup = BeautifulSoup(html_text, "html.parser")
    channels_map = {}
    for ft in soup.find_all("div", class_="match-footer"):
        box = ft.parent
        if not box:
            continue
        tms = box.find_all("a", class_="team")
        if len(tms) < 2:
            continue
        hn = (tms[0].find("span") or tms[0]).get_text(strip=True)
        an = (tms[1].find("span") or tms[1]).get_text(strip=True)
        key = f"{hn}|{an}"

        h2 = box.find_previous("h2")
        lg = h2.get_text(strip=True) if h2 else ""

        interps = [s.get_text(strip=True) for s in ft.find_all("span", class_="sc-interp") if s.get_text(strip=True)]
        pairs = [(interps[i], interps[i+1] if i+1 < len(interps) else "غير محدد") for i in range(0, len(interps), 2)]
        if not pairs:
            pts = [p.strip() for p in ft.get_text("|", strip=True).split("|") if p.strip()]
            for i in range(0, len(pts), 2):
                pairs.append((pts[i], pts[i+1] if i+1 < len(pts) else "غير محدد"))

        channels_map[key] = get_sats(lg, pairs)

    return channels_map

# ═══ Merge: livescore data + btolat channels ═══
def merge_matches(live_items, channels_map):
    """Match btolat channels to livescore matches by team names"""
    for item in live_items:
        # Try exact match
        key = f"{item['h_name']}|{item['a_name']}"
        if key in channels_map:
            item["channels"] = channels_map[key]
            continue
        # Try partial match (name might differ slightly)
        for bk, bv in channels_map.items():
            b_home, b_away = bk.split("|")
            if (b_home in item["h_name"] or item["h_name"] in b_home) and \
               (b_away in item["a_name"] or item["a_name"] in b_away):
                item["channels"] = bv
                break
        # If no match found, leave channels empty
    return live_items

# ═══ Main ═══
today_date = now.strftime("%Y%m%d")
tom_date = (now + timedelta(days=1)).strftime("%Y%m%d")

# Fetch from livescore
ls_today_data = fetch_livescore(today_date)
time.sleep(1)
ls_tom_data = fetch_livescore(tom_date)

# Parse livescore
today_m = parse_livescore(ls_today_data, "today")
tom_m = parse_livescore(ls_tom_data, "tomorrow")

# Fetch channels from btolat
btolat_channels = scrape_btolat_channels(now)

# Merge
today_m = merge_matches(today_m, btolat_channels)
tom_m = merge_matches(tom_m, btolat_channels)

live_m = [m for m in today_m if m["state"] == "in"]
all_m = today_m + tom_m

SVG = f"data:image/svg+xml;utf8,<svg xmlns='{SVG_NS}' viewBox='0 0 64 64'><circle cx='32' cy='32' r='30' fill='%231e293b' stroke='%2338bdf8' stroke-width='3'/><text x='32' y='40' font-size='26' text-anchor='middle' fill='%23fff'>⚽</text></svg>"

cards = ""
for ev in all_m:
    if ev["state"] == "in":
        st = f'<div class="live">● الجارية الآن ({html.escape(ev["clock"])})</div>'
    elif ev["state"] == "post":
        st = '<div class="upcoming" style="color:#94a3b8;">انتهت</div>'
    elif ev["day"] == "tomorrow":
        st = f'<div class="upcoming">قادمة ({html.escape(ev["clock"])})</div>' if ev["clock"] else '<div class="upcoming">قادمة</div>'
    else:
        st = f'<div class="upcoming">لم تبدأ ({html.escape(ev["clock"])})</div>' if ev["clock"] else '<div class="upcoming">لم تبدأ</div>'

    data_start = f' data-start="{ev.get("start_time","")}"' if ev["state"] == "in" and ev.get("start_time") else ''
    cards += f'''<div class="match-card" style="display:flex;" data-day="{ev['day']}" data-state="{ev['state']}"{data_start} data-title="{html.escape(ev['h_name']+' × '+ev['a_name'])}" data-channels="{html.escape(json.dumps(ev['channels'], ensure_ascii=False))}" tabindex="0" onclick="openModal(this)"><div class="teams"><div class="team home"><span>{html.escape(ev['h_name'])}</span><img src="{html.escape(ev['h_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"></div><div class="center-col"><div class="league-top">{html.escape(ev['league'])}</div><div class="score-box"><div class="date-tag">{ev['date']}</div><div class="score">{html.escape(ev['score'])}</div>{st}</div></div><div class="team away"><img src="{html.escape(ev['a_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"><span>{html.escape(ev['a_name'])}</span></div></div></div>'''

print("DZ Pro Player -> Live:", len(live_m), "Today:", len(today_m), "Tomorrow:", len(tom_m))
with open("template.html", "r", encoding="utf-8") as f:
    tpl = f.read()

out = (tpl.replace("__LIVE_COUNT__", str(len(live_m)))
          .replace("__TODAY_COUNT__", str(len(today_m)))
          .replace("__TOM_COUNT__", str(len(tom_m)))
          .replace("__CARDS__", cards if cards else '<div style="text-align:center;padding:30px;color:#94a3b8;">لا توجد مباريات حالياً.</div>'))

with open("matches.html", "w", encoding="utf-8") as f:
    f.write(out)
print("Successfully updated matches.html")   
