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

    extra = []
    if "الإنجليزي" in lg or "الانجليزي" in lg or "تشامبيونشيب" in lg:
        extra = [
            ("7W", "beIN Sports 1 HD"),
            ("7W", "beIN Sports 2 HD"),
            ("26E", "beIN Sports 1 HD"),
            ("13E", "Canal+ Sport"),
            ("30W", "DAZN 1 PT"),
            ("19.2E", "DAZN 1"),
            ("28.2E", "Sky Sports Football"),
            ("16E", "Arena Sport 1 HD"),
            ("16E", "Arena Sport 2 HD"),
            ("16E", "Premier League TV HD"),
            ("16E", "Nova Sport 1"),
            ("16E", "Eurosport 1"),
            ("4W", "Sport 1"),
        ]
    elif "الإسباني" in lg or "الاسباني" in lg:
        extra = [
            ("19.2E", "Movistar LaLiga"),
            ("13E", "Eleven Sports 1"),
            ("4W", "ONE Sport"),
            ("16E", "Arena Sport 1 HD"),
            ("16E", "Arena Sport 2 HD"),
            ("16E", "Eurosport 2"),
            ("30W", "Sport TV 1"),
        ]
    elif "الإيطالي" in lg or "الايطالي" in lg:
        extra = [
            ("13E", "Sky Sport Calcio"),
            ("13E", "Mediaset Premium"),
            ("30W", "Sport TV 2"),
            ("4W", "ONE 2 Sport"),
            ("16E", "Arena Sport 3 HD"),
            ("16E", "Tring Sport 1 HD"),
            ("16E", "Tring Sport 2 HD"),
            ("16E", "Eurosport 1"),
        ]
    elif "الفرنسي" in lg or "الفرنسية" in lg:
        extra = [
            ("19.2E", "DAZN 1 FR"),
            ("4W", "5 Sport"),
            ("16E", "beIN Sports FR"),
            ("13E", "Canal+ Sport"),
            ("16E", "Arena Sport 6 HD"),
            ("16E", "Eurosport 1"),
            ("30W", "Sport TV 3"),
        ]
    elif "الألماني" in lg or "الالماني" in lg:
        extra = [
            ("19.2E", "Sky Sport Bundesliga"),
            ("4W", "Sport 2"),
            ("16E", "Arena Sport 4 HD"),
            ("16E", "Tring Sport 3 HD"),
            ("16E", "Eurosport 2"),
            ("30W", "Sport TV 4"),
        ]
    elif "الهولندي" in lg:
        extra = [
            ("23.5E", "ESPN NL"),
            ("16E", "Arena Sport 5 HD"),
            ("16E", "Eurosport 1"),
            ("30W", "Sport TV"),
        ]
    elif "السعودي" in lg or "الملك" in lg:
        extra = [
            ("26E", "SSC 1 HD"),
            ("26E", "SSC 2 HD"),
            ("26E", "SSC 3 HD"),
            ("26E", "Thmanyah 1"),
            ("26E", "Thmanyah 2"),
            ("26E", "Thmanyah 3"),
            ("13E", "Canal+ Sport"),
            ("7W", "beIN Sports 1 HD"),
            ("30W", "Sport TV 1"),
        ]
    elif "الجزائري" in lg or "الجزائر" in lg:
        extra = [
            ("7W", "ENTV Programme National"),
            ("22W", "ENTV"),
            ("13E", "Canal+ Sport"),
            ("7W", "beIN Sports 1 HD"),
            ("16E", "Arena Sport 1 HD"),
            ("16E", "Eurosport 1"),
            ("30W", "Sport TV 1"),
        ]
    elif "المصري" in lg or "مصر" in lg:
        extra = [
            ("7W", "ON Time Sports 1"),
            ("7W", "ON Time Sports 2"),
            ("7W", "beIN Sports 1 HD"),
            ("13E", "Canal+ Sport"),
            ("30W", "Sport TV 1"),
        ]
    elif "المغربي" in lg or "الاحترافية" in lg or "العرش" in lg:
        extra = [
            ("7W", "Arryadia HD"),
            ("13E", "Arryadia HD"),
            ("26E", "Arryadia HD"),
            ("13E", "Canal+ Sport"),
            ("7W", "beIN Sports 1 HD"),
            ("30W", "Sport TV 1"),
        ]
    elif "التونسي" in lg or "تونس" in lg:
        extra = [
            ("7W", "Watania 1"),
            ("7W", "Watania 2"),
            ("26E", "Watania 1"),
            ("13E", "Canal+ Sport"),
            ("7W", "beIN Sports 1 HD"),
            ("30W", "Sport TV 1"),
        ]
    elif "القطري" in lg or "نجوم" in lg or "الأمير" in lg:
        extra = [
            ("7W", "Alkass 1 HD"),
            ("7W", "Alkass 2 HD"),
            ("26E", "Alkass 1 HD"),
            ("7W", "beIN Sports 1 HD"),
            ("13E", "Canal+ Sport"),
            ("30W", "Sport TV 1"),
        ]
    elif "أبطال أوروبا" in lg or "الدوري الأوروبي" in lg or "دوري المؤتمر" in lg:
        extra = [
            ("7W", "beIN Sports 1 HD"),
            ("7W", "beIN Sports 2 HD"),
            ("26E", "beIN Sports 1 HD"),
            ("13E", "Canal+ Sport"),
            ("19.2E", "Canal+ Sport"),
            ("16E", "Tring Sport 1 HD"),
            ("16E", "Tring Sport 2 HD"),
            ("16E", "Tring Sport 3 HD"),
            ("16E", "Arena Sport 1 HD"),
            ("16E", "Arena Sport 7 HD"),
            ("16E", "Arena Sport 8 HD"),
            ("16E", "Arena Sport 9 HD"),
            ("16E", "Arena Sport 10 HD"),
            ("16E", "Eurosport 1"),
            ("28.2E", "Sky Sports"),
            ("30W", "Sport TV 1"),
        ]
    else:
        extra = [
            ("7W", "beIN Sports 1 HD"),
            ("7W", "beIN Sports 2 HD"),
            ("26E", "beIN Sports 1 HD"),
            ("13E", "Canal+ Sport"),
            ("19.2E", "Canal+ Sport"),
            ("30W", "Sport TV 1"),
            ("16E", "Eurosport 1"),
            ("16E", "Arena Sport 1 HD"),
            ("28.2E", "Sky Sports"),
        ]

    grouped = {}
    order = []
    for sat, name in extra:
        if sat not in grouped:
            grouped[sat] = []
            order.append(sat)
        if name not in grouped[sat]:
            grouped[sat].append(name)

    result = []
    for item in sats:
        result.append(item)
    for sat in order:
        result.append(f"🛰️ {' / '.join(grouped[sat])} ({sat})")

    return list(dict.fromkeys(result))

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

def scrape_day(dt_obj, day_key, is_today=False):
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
        pairs = [(interps[i], interps[i + 1] if i + 1 < len(interps) else "غير محدد") for i in range(0, len(interps), 2)]
        if not pairs:
            pts = [p.strip() for p in ft.get_text("|", strip=True).split("|") if p.strip()]
            for i in range(0, len(pts), 2):
                pairs.append((pts[i], pts[i + 1] if i + 1 < len(pts) else "غير محدد"))

        items.append({
            "day": day_key, "league": lg, "state": st, "date": lbl,
            "score": score, "clock": clk, "h_name": hn, "h_logo": hi,
            "a_name": an, "a_logo": ai, "channels": get_sats(lg, pairs),
            "start_time": start_time
        })

    items.sort(key=lambda x: 0 if x["state"] == "in" else 1)
    return items

today_m = scrape_day(now, "today", is_today=True)
time.sleep(3)
tom_m = scrape_day(tom, "tomorrow", is_today=False)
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
