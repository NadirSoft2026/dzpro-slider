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

def is_wanted_league(lg):
    if any(r in lg for r in REJECT_WORDS):
        return False
    return any(a in lg for a in ALLOWED_LEAGUES)

def ltr_line(txt):
    return f"\u202A{txt}\u202C"

def get_sats(lg, pairs):
    sats = []
    for ch, comm in pairs:
        if ch and ch != "غير محدد":
            if "ثمانية" in ch or "thmanyah" in ch.lower() or "ssc" in ch.lower():
                orb = "(26°E / IPTV)"
            elif "أون" in ch or "اون" in ch or "on sport" in ch.lower() or "الجزائرية" in ch or "المغربية" in ch or "الوطنية" in ch:
                orb = "(7°W)"
            else:
                orb = "(7°W / 26°E)"

            comm_part = f" | 🎙️ {comm}" if (comm and comm != "غير محدد") else ""
            sats.append(ltr_line(f"📺 {ch} {orb}{comm_part}"))
        elif comm and comm != "غير محدد":
            sats.append(ltr_line(f"🎙️ {comm}"))

    if "الإنجليزي" in lg or "الانجليزي" in lg or "تشامبيونشيب" in lg:
        sats += [ltr_line("🛰️ Canal+ Sport (13°E)"), ltr_line("🛰️ Sport 1 (4°W)"), ltr_line("🛰️ DAZN 1 PT (30°W)")]
    elif "الإسباني" in lg or "الاسباني" in lg:
        sats += [ltr_line("🛰️ Movistar LaLiga (19.2°E)"), ltr_line("🛰️ Eleven Sports 1 (13°E)"), ltr_line("🛰️ ONE Sport (4°W)")]
    elif "الإيطالي" in lg or "الايطالي" in lg:
        sats += [ltr_line("🛰️ Sky Sport Calcio (13°E)"), ltr_line("🛰️ Sport TV 2 (30°W)"), ltr_line("🛰️ ONE 2 Sport (4°W)")]
    elif "الفرنسي" in lg:
        sats += [ltr_line("🛰️ DAZN 1 FR (19.2°E)"), ltr_line("🛰️ 5 Sport (4°W)")]
    elif "الألماني" in lg or "الالماني" in lg:
        sats += [ltr_line("🛰️ Sky Sport Bundesliga (19.2°E)"), ltr_line("🛰️ Sport 2 (4°W)")]
    elif "الهولندي" in lg:
        sats += [ltr_line("🛰️ ESPN NL (19.2°E / 23.5°E)"), ltr_line("🛰️ Sport TV (30°W)")]
    elif "السعودي" in lg or "الملك" in lg:
        sats += [ltr_line("🛰️ SSC 1 HD (26°E)"), ltr_line("🛰️ Canal+ Sport (13°E)"), ltr_line("🛰️ Sport TV 1 (30°W)")]
    elif "الجزائري" in lg or "الجزائر" in lg:
        sats += [ltr_line("🛰️ ENTV Programme National (7°W / 22°W)")]
    elif "المصري" in lg or "مصر" in lg:
        sats += [ltr_line("🛰️ OnTime Sports 1 (7°W)")]
    elif "المغربي" in lg or "الاحترافية" in lg or "العرش" in lg:
        sats += [ltr_line("🛰️ Arryadia HD (7°W / 13°E / 26°E)")]
    elif "التونسي" in lg or "تونس" in lg:
        sats += [ltr_line("🛰️ Watania 1 / 2 (7°W / 26°E)")]
    elif "القطري" in lg or "نجوم" in lg or "الأمير" in lg:
        sats += [ltr_line("🛰️ Alkass One HD (7°W / 26°E)")]
    else:
        sats += [ltr_line("🛰️ beIN Sports HD (7°W / 26°E)"), ltr_line("🛰️ Canal+ Sport (13°E / 19.2°E)"), ltr_line("🛰️ Sport TV 1 (30°W)")]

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

        # fallback: إذا المباراة مباشرة لكن لا يوجد وقت بداية → احسبه من الدقيقة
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
    else:
        st = f'<div class="upcoming">لم تبدأ بعد ({html.escape(ev["clock"])})</div>'

    data_start = f' data-start="{ev.get("start_time","")}"' if ev["state"] == "in" and ev.get("start_time") else ''
    cards += f'''<div class="match-card" style="display:flex;" data-day="{ev['day']}" data-state="{ev['state']}"{data_start} data-title="{html.escape(ev['h_name']+' × '+ev['a_name'])}" data-channels="{html.escape(json.dumps(ev['channels'], ensure_ascii=False))}" tabindex="0" onclick="openModal(this)"><div class="teams"><div class="team home"><span>{html.escape(ev['h_name'])}</span><img src="{html.escape(ev['h_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"></div><div class="center-col"><div class="league-top">{html.escape(ev['league'])}</div><div class="score-box"><div class="date-tag">{ev['date']}</div><div class="score">{html.escape(ev['score'])}</div>{st}</div></div><div class="team away"><img src="{html.escape(ev['a_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"><span>{html.escape(ev['a_name'])}</span></div></div></div>'''

print("DZ Pro Player -> Live:", len(live_m), "Today:", len(today_m), "Tomorrow:", len(tom_m))
with open("template.html", "r", encoding="utf-8") as f:
    tpl = f.read()

tpl = tpl.replace('id="modal-channels-list"', 'id="modal-channels-list" dir="ltr" style="text-align:left;"')

out = (tpl.replace("__LIVE_COUNT__", str(len(live_m)))
          .replace("__TODAY_COUNT__", str(len(today_m)))
          .replace("__TOM_COUNT__", str(len(tom_m)))
          .replace("__CARDS__", cards if cards else '<div style="text-align:center;padding:30px;color:#94a3b8;">لا توجد مباريات حالياً.</div>'))

with open("matches.html", "w", encoding="utf-8") as f:
    f.write(out)
print("Successfully updated matches.html")   
