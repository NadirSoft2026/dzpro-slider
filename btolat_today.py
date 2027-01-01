import json, html, re, time, subprocess, sys, difflib, os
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
CACHE_FILE = "los_cache_v2.json"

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
    "الدوري الفرنسي", "الدوري الهولندي", "الدوري البرتغالي",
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
    "تطبيق ثمانية": "Thmanyah App", "ثمانية": "Thmanyah",
    "أون سبورت": "ON Time Sports", "اون سبورت": "ON Time Sports",
    "أون تايم": "ON Time", "اون تايم": "ON Time",
    "العراقية الرياضية": "Iraq Sports", "الجزائرية": "ENTV Algeria",
    "المغربية": "Arryadia Morocco", "الوطنية": "Watania Tunisia",
    "الرياضية": "Sports", "القطرية": "Alkass Qatar",
    "السعودية": "SSC Saudi", "المصرية": "ON Egypt", "التونسية": "Watania Tunisia",
}

TEAM_AR_TO_EN = {
    "ريال مدريد": "real madrid", "برشلونة": "barcelona", "أتلتيكو مدريد": "atletico madrid",
    "إشبيلية": "sevilla", "فالنسيا": "valencia", "فياريال": "villarreal", "ريال بيتيس": "real betis",
    "ريال سوسيداد": "real sociedad", "أتلتيك بلباو": "athletic bilbao",
    "مانشستر سيتي": "manchester city", "مانشستر يونايتد": "manchester united",
    "ليفربول": "liverpool", "أرسنال": "arsenal", "ارسنال": "arsenal", "تشيلسي": "chelsea",
    "توتنهام": "tottenham", "نيوكاسل": "newcastle", "أستون فيلا": "aston villa",
    "وست هام": "west ham", "برايتون": "brighton", "فولهام": "fulham", "برينتفورد": "brentford",
    "كريستال بالاس": "crystal palace", "إيفرتون": "everton", "نوتينغهام": "nottingham",
    "ليدز": "leeds", "وولفرهامبتون": "wolves", "بورنموث": "bournemouth", "سندرلاند": "sunderland",
    "بايرن ميونخ": "bayern munich", "بوروسيا دورتموند": "borussia dortmund",
    "باير ليفركوزن": "bayer leverkusen", "لايبزيج": "rb leipzig", "آينتراخت فرانكفورت": "eintracht frankfurt",
    "باريس سان جيرمان": "paris saint-germain", "مارسيليا": "marseille", "موناكو": "monaco", "ليون": "lyon", "ليل": "lille",
    "يوفنتوس": "juventus", "إنتر ميلان": "inter", "انتر ميلان": "inter", "ميلان": "ac milan",
    "نابولي": "napoli", "روما": "roma", "لاتسيو": "lazio", "أتالانتا": "atalanta", "فيورنتينا": "fiorentina",
    "الهلال": "al hilal", "النصر": "al nassr", "الاتحاد": "al ittihad", "الأهلي": "al ahli", "الشباب": "al shabab",
    "الزمالك": "zamalek", "بيراميدز": "pyramids", "الوداد": "wydad", "الرجاء": "raja",
    "الترجي": "esperance", "النجم الساحلي": "etoile sahel", "مولودية الجزائر": "mc alger",
    "شباب بلوزداد": "cr belouizdad", "اتحاد العاصمة": "usm alger", "شبيبة القبائل": "js kabylie",
    "بنفيكا": "benfica", "بورتو": "porto", "سبورتينغ لشبونة": "sporting", "أياكس": "ajax", "آيندهوفن": "psv"
}

ALLOWED_ORBITS = {
    "30W", "7W", "0.8W", "1.9E", "9E", "13E", "16E", "19.2E", "23.5E", "26E", "28.2E"
}

def detect_orbit(ch_name):
    c = ch_name.lower()

    if any(k in c for k in [
        "usa", "fox deportes", "fox soccer", "univision", "tudn", "telemundo",
        "espn+", "paramount+", "peacock", "stan sport", "optus", "tsn",
        "sportsnet", "canada", "fubo", "trt spor", "trt 1", "s sport",
        "bein sports turkey", "tv 8", "tv8,5", "match tv", "setanta"
    ]):
        return None

    if any(k in c for k in ["sport tv", "benfica tv", "dazn 1 portugal", "dazn 2 portugal", "eleven sports pt", "rtp", "sic", "tvi"]):
        return "30W"

    if any(k in c for k in ["bein sports mena", "bein sports max", "alkass", "abu dhabi", "dubai", "on time", "entv", "arryadia", "watania", "sharjah", "kuwait"]):
        return "7W"

    if any(k in c for k in ["digi sport", "prima sport", "arena4", "match4", "spiler", "tv2 sport"]):
        return "0.8W"

    if any(k in c for k in ["diema sport", "max sport", "nova sport bg", "ring bg"]):
        return "1.9E"

    if any(k in c for k in ["sky sport italia", "sky sport calcio", "sky sport uno", "sky sport arena", "eleven sports", "polsat", "canal+ extra", "canal+ sport 1 pl", "canal+ sport 2 pl", "tvp sport", "nova sport", "cosmote", "rsi", "rts", "srf", "italia 1", "canale 5"]):
        return "13E"

    if any(k in c for k in ["arena sport", "arena premium", "sportklub", "sport klub", "supersport", "tringsport"]):
        return "16E"

    if any(k in c for k in ["sky sport de", "sky sport bundesliga", "sky sport premier league de", "sky sport top event", "dazn 1 de", "dazn 2 de", "movistar", "dazn laliga", "canal+ france", "canal+ foot", "canal+ sport", "canal+ live", "bein sports france", "sport1 de", "rtl", "sat.1", "zdf", "das erste"]):
        return "19.2E"

    if any(k in c for k in ["ziggo sport", "canal+ sport cz", "nova sport 3", "nova sport 4"]):
        return "23.5E"

    if any(k in c for k in ["ssc", "thmanyah"]):
        return "26E"

    if any(k in c for k in ["sky sports uk", "sky sports football", "sky sports main", "sky sports premier", "tnt sports", "bbc", "itv", "premier sports"]):
        return "28.2E"

    return None

def fetch_liveonsat_matches():
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                cache_data = json.load(f)
            if time.time() - cache_data.get("timestamp", 0) < 7200 and cache_data.get("matches"):
                print(f"LiveOnSat Cache Hit: {len(cache_data['matches'])} matches.")
                return cache_data["matches"]
        except Exception:
            pass

    los_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9"
    }

    u_mobile = P_HTTPS + "".join(["m.liveonsat", ".com/2day"])
    u_desk = P_HTTPS + "".join(["liveonsat", ".com/2day.php"])

    attempts = [
        lambda: c_requests.get(u_mobile, impersonate="chrome124", headers=los_headers, timeout=15),
        lambda: c_requests.get(u_desk, impersonate="chrome124", headers=los_headers, timeout=15),
        lambda: requests.get(PROXY_1 + requests.utils.quote(u_mobile), timeout=20),
        lambda: requests.get(PROXY_2 + requests.utils.quote(u_mobile), timeout=20),
        lambda: requests.get(PROXY_1 + requests.utils.quote(u_desk), timeout=20),
    ]

    html_text = ""
    for fn in attempts:
        try:
            r = fn()
            if r.status_code == 200 and (" v " in r.text or "ST:" in r.text):
                html_text = r.text
                break
        except Exception:
            pass

    matches_db = []
    if not html_text:
        print("Warning: Could not fetch LiveOnSat, checking old cache...")
        if os.path.exists(CACHE_FILE):
            try:
                with open(CACHE_FILE, "r", encoding="utf-8") as f:
                    return json.load(f).get("matches", [])
            except Exception:
                pass
        return matches_db

    soup = BeautifulSoup(html_text, "html.parser")
    lines = [line.strip() for line in soup.get_text("\n").split("\n") if line.strip()]
    
    current_match = None
    ignore_keywords = ["ST:", "Week", "Website Last", "HOME", "MEMBERS", "Don't ask", "QUICK INDEX", "Please Note", "GMT", "Daily TV"]
    
    for line in lines:
        if " v " in line and len(line) < 85 and not any(k in line for k in ["http", "www", "LiveOnSat"]):
            if current_match and current_match["channels"]:
                matches_db.append(current_match)
            parts = line.split(" v ", 1)
            current_match = {
                "home": re.sub(r'\(.*?\)', '', parts[0]).strip().lower(),
                "away": re.sub(r'\(.*?\)', '', parts[1]).strip().lower(),
                "channels": []
            }
        elif current_match:
            if any(day in line for day in ["Monday,", "Tuesday,", "Wednesday,", "Thursday,", "Friday,", "Saturday,", "Sunday,"]):
                if current_match["channels"]:
                    matches_db.append(current_match)
                current_match = None
                continue
            
            if any(ig in line for ig in ignore_keywords) or len(line) < 3 or len(line) > 55:
                continue
            if "[online]" in line.lower() or "($/geo/r)" in line.lower() or "[$]" in line.lower() or "[app]" in line.lower():
                continue
            
            clean_ch = line.replace("📺", "").strip()
            if clean_ch and not clean_ch.startswith("-"):
                orb = detect_orbit(clean_ch)
                if orb in ALLOWED_ORBITS:
                    current_match["channels"].append(f"📺 {clean_ch} ({orb})")

    if current_match and current_match["channels"]:
        matches_db.append(current_match)

    if matches_db:
        try:
            with open(CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump({"timestamp": time.time(), "matches": matches_db}, f, ensure_ascii=False)
        except Exception:
            pass

    print(f"LiveOnSat Loaded Fresh: {len(matches_db)} matches.")
    return matches_db

def normalize_team(name):
    clean = name.strip()
    for ar, en in TEAM_AR_TO_EN.items():
        if ar in clean:
            return en
    return clean.lower()

def get_liveonsat_channels(h_ar, a_ar, los_db):
    if not los_db:
        return []
    h_en = normalize_team(h_ar)
    a_en = normalize_team(a_ar)
    
    for m in los_db:
        sim_h = difflib.SequenceMatcher(None, h_en, m["home"]).ratio()
        sim_a = difflib.SequenceMatcher(None, a_en, m["away"]).ratio()
        cond_h = (sim_h >= 0.72) or (len(h_en) > 4 and h_en in m["home"])
        cond_a = (sim_a >= 0.72) or (len(a_en) > 4 and a_en in m["away"])
        if cond_h and cond_a:
            return m["channels"][:15]
    return []

def to_ltr_name(ch):
    for ar, en in CHANNEL_NAMES_LTR.items():
        if ar in ch:
            ch = ch.replace(ar, en)
    return ch

def is_wanted_league(lg):
    if any(r in lg for r in REJECT_WORDS):
        return False
    return any(a in lg for a in ALLOWED_LEAGUES)

def get_sats(lg, pairs, h_ar="", a_ar="", los_db=None):
    sats = []
    for ch, comm in pairs:
        if ch and ch != "غير محدد":
            ch = to_ltr_name(ch)
            if "Thmanyah" in ch or "thmanyah" in ch.lower() or "ssc" in ch.lower():
                orb = "26E"
            elif "Sky" in ch or "DAZN" in ch:
                orb = "19.2E"
            else:
                orb = "7W"
            comm_part = f" | 🎙️ {comm}" if (comm and comm != "غير محدد") else ""
            sats.append(f"📺 {ch} ({orb}){comm_part}")
        elif comm and comm != "غير محدد":
            sats.append(f"🎙️ {comm}")

    if los_db:
        extra_channels = get_liveonsat_channels(h_ar, a_ar, los_db)
        for ech in extra_channels:
            base_name = ech.split("(")[0].replace("📺", "").strip().lower()
            if not any(base_name in existing.lower() for existing in sats):
                sats.append(ech)

    return list(dict.fromkeys(sats))

def to_gmt1(t):
    m = re.search(r'(\d{1,2}):(\d{2})\s*([مص]?)', t)
    if not m: return t
    h, mn, p = int(m.group(1)), int(m.group(2)), m.group(3)
    if p == "م" and h < 12: h += 12
    elif p == "ص" and h == 12: h = 0
    return f"{(h - 1) % 24:02d}:{mn:02d}"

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

def scrape_day(dt_obj, day_key, is_today=False, los_db=None):
    d_param = dt_obj.strftime("%m.%d.%Y")
    lbl = dt_obj.strftime("%d/%m")
    urls = [f"{SEC_URL}/match-score", f"{SEC_URL}/match-score?d={d_param}"] if is_today else [f"{SEC_URL}/match-score?d={d_param}"]
    html_text = ""
    for u in urls:
        html_text = fetch_btolat_page(u)
        if html_text:
            break

    items = []
    if not html_text:
        return items

    soup = BeautifulSoup(html_text, "html.parser")
    for ft in soup.find_all("div", class_="match-footer"):
        box = ft.parent
        if not box:
            continue
        tms = box.find_all("a", class_="team")
        if len(tms) < 2:
            continue

        h2 = box.find_previous("h2")
        lg = h2.get_text(strip=True) if h2 else "مباراة"
        if not is_wanted_league(lg):
            continue

        hn = (tms[0].find("span") or tms[0]).get_text(strip=True)
        an = (tms[1].find("span") or tms[1]).get_text(strip=True)

        img1, img2 = tms[0].find("img"), tms[1].find("img")
        hi = ((img1.get("data-src") or img1.get("src") or "") if img1 else "").replace(P_HTTPS, P_HTTP)
        ai = ((img2.get("data-src") or img2.get("src") or "") if img2 else "").replace(P_HTTPS, P_HTTP)
        if hi.startswith("/"): hi = BASE_URL + hi
        if ai.startswith("/"): ai = BASE_URL + ai

        s1_el = box.find("div", class_="team1Score")
        s2_el = box.find("div", class_="team2Score")
        s1 = s1_el.get_text(strip=True) if s1_el else ""
        s2 = s2_el.get_text(strip=True) if s2_el else ""

        ft_txt = ft.get_text(" ", strip=True)
        head_txt = box.get_text(" ", strip=True).replace(ft_txt, "").strip()
        bdg_el = box.find("span", class_="status-badge")
        bdg = bdg_el.get_text(strip=True) if bdg_el else ""

        min_m = re.search(r"(\d+\+?\s*')", head_txt)
        time_m = re.search(r'(\d{1,2}:\d{2}\s*[مص])', head_txt)

        start_time = to_gmt1(time_m.group(1)) if time_m else ""

        if "تأجلت" in head_txt:
            st, clk, score = "pre", "", "تأجلت"
        elif "انتهت" in head_txt:
            st, clk, score = "post", "انتهت", f"{s1} - {s2}" if (s1 != "" and s2 != "") else "انتهت"
        elif "لم تبدأ" in head_txt:
            st, clk, score = "pre", "", to_gmt1(time_m.group(1)) if time_m else ""
        else:
            clk_val = min_m.group(1).strip() if min_m else (bdg or "الجارية الآن")
            st, clk, score = "in", clk_val, f"{s1} - {s2}" if (s1 != "" and s2 != "") else "0 - 0"

        if st == "in" and not start_time and min_m:
            try:
                cur_min = int(re.search(r'(\d+)', min_m.group(1)).group(1))
                now_gmt1 = datetime.now(timezone(timedelta(hours=1)))
                start_h = now_gmt1.hour - (cur_min // 60)
                start_m = now_gmt1.minute - (cur_min % 60)
                if start_m < 0:
                    start_m += 60
                    start_h -= 1
                start_time = f"{start_h:02d}:{start_m:02d}"
            except:
                pass

        interps = [s.get_text(strip=True) for s in ft.find_all("span", class_="sc-interp") if s.get_text(strip=True)]
        pairs = [(interps[i], interps[i+1] if i+1 < len(interps) else "غير محدد") for i in range(0, len(interps), 2)]
        if not pairs:
            pts = [p.strip() for p in ft.get_text("|", strip=True).split("|") if p.strip()]
            for i in range(0, len(pts), 2):
                pairs.append((pts[i], pts[i+1] if i+1 < len(pts) else "غير محدد"))

        items.append({
            "day": day_key, "league": lg, "state": st, "date": lbl,
            "score": score, "clock": clk, "h_name": hn, "h_logo": hi,
            "a_name": an, "a_logo": ai, "channels": get_sats(lg, pairs, hn, an, los_db),
            "start_time": start_time
        })

    items.sort(key=lambda x: 0 if x["state"] == "in" else 1)
    return items

los_matches = fetch_liveonsat_matches()
today_m = scrape_day(now, "today", is_today=True, los_db=los_matches)
time.sleep(2)
tom_m = scrape_day(tom, "tomorrow", is_today=False, los_db=los_matches)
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
