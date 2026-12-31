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

def extract_pairs(ft):
    """استخراج أزواج (قناة، معلق) من match-footer بطريقة مرنة"""
    pairs = []

    # محاولة 1: sc-interp
    interps = [s.get_text(strip=True) for s in ft.find_all("span", class_="sc-interp") if s.get_text(strip=True)]
    if len(interps) >= 2:
        for i in range(0, len(interps), 2):
            pairs.append((interps[i], interps[i+1] if i+1 < len(interps) else "غير محدد"))
        return pairs

    # محاولة 2: أي span يحتوي على كلمات قناة معروفة
    channel_keywords = ["beIN", "bein", "Bein", "SSC", "ssc", "ON Time", "OnTime",
                        "Alkass", "alkass", "Arryadia", "On Sport", "Canal+",
                        "beIN SPORTS", "SSC 1", "SSC 2", "SSC 3", "Alkass",
                        "الثمانية", "ثمانية", "قناة", "SPORTS", "Sports", "sport"]
    all_spans = [s for s in ft.find_all("span") if s.get_text(strip=True)]
    for idx, s in enumerate(all_spans):
        txt = s.get_text(strip=True)
        if any(kw in txt for kw in channel_keywords) and len(txt) < 60:
            next_span = all_spans[idx+1] if idx+1 < len(all_spans) else None
            comm = next_span.get_text(strip=True) if next_span else "غير محدد"
            pairs.append((txt, comm))
    if pairs:
        return pairs

    # محاولة 3: تقسيم النص الكامل بـ | أو - أو ;
    raw = ft.get_text(" ", strip=True)
    raw = re.sub(r'(مباشر|انتهت|تأجلت|بين الشوطين|\d+\+?\s*\'|\d{1,2}:\d{2}\s*[مص])', ' ', raw)
    raw = re.sub(r'\s+', ' ', raw).strip()
    parts = re.split(r'[|\-;]', raw)
    parts = [p.strip() for p in parts if p.strip() and len(p.strip()) > 2]
    if len(parts) >= 2:
        for i in range(0, len(parts), 2):
            pairs.append((parts[i], parts[i+1] if i+1 < len(parts) else "غير محدد"))

    return pairs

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
            print(f"DEBUG fetch: {r.status_code} | len={len(r.text)} | has_match_footer={'match-footer' in r.text} | url={target_url}")
            if r.status_code == 200 and "match-footer" in r.text:
                return r.text
            elif r.status_code == 200:
                with open(f"debug_page_{int(time.time())}.html", "w", encoding="utf-8") as f:
                    f.write(r.text)
                print(f"DEBUG: صفحة محفوظة للمعاينة (لا يوجد match-footer)")
        except Exception as e:
            print(f"DEBUG fetch error: {e}")
    return ""

def scrape_day(sc, dt_obj, day_key):
    lbl = dt_obj.strftime("%d/%m")
    items = []

    d_formats = [f"{dt_obj.month}.{dt_obj.day}.{dt_obj.year}", dt_obj.strftime("%m.%d.%Y")]
    html_text = ""
    for d_param in dict.fromkeys(d_formats):
        html_text = fetch_btolat_page(sc, f"{SEC_URL}/match-score?d={d_param}")
        if html_text:
            break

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

        # استخراج اسم البطولة بشكل مرن
        lg = ""
        parent = box.parent
        if parent:
            for tag in parent.find_all(["h2", "h3", "h4"]):
                txt = tag.get_text(strip=True)
                if txt and len(txt) > 3:
                    lg = txt
                    break
            if not lg:
                for div in parent.find_all("div", class_=re.compile(r"league|comp|title|header", re.I)):
                    lg = div.get_text(strip=True)
                    if lg:
                        break
        if not lg:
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

        if "تأجلت" in head_txt:
            st, clk, score = "pre", "", "تأجلت"
        elif "انتهت" in head_txt:
            st, clk, score = "post", "انتهت", f"{s1} - {s2}" if (s1 != "" and s2 != "") else "انتهت"
        elif "مباشر" in head_txt or min_m or "بين الشوطين" in head_txt:
            clk_val = min_m.group(1).strip() if min_m else (bdg or "مباشر")
            st, clk, score = "in", clk_val, f"{s1} - {s2}" if (s1 != "" and s2 != "") else "0 - 0"
        else:
            st, clk, score = "pre", "", to_gmt1(time_m.group(1)) if time_m else ""

        pairs = extract_pairs(ft)

        items.append({
            "day": day_key, "league": lg, "state": st, "date": lbl,
            "score": score, "clock": clk, "h_name": hn, "h_logo": hi,
            "a_name": an, "a_logo": ai, "channels": get_sats(lg, pairs)
        })

    items.sort(key=lambda x: 0 if x["state"] == "in" else 1)
    return items


sc = cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False})
today_m = scrape_day(sc, now, "today")
time.sleep(1)
tom_m = scrape_day(sc, tom, "tomorrow")
all_m = today_m + tom_m

SVG = f"data:image/svg+xml;utf8,<svg xmlns='{SVG_NS}' viewBox='0 0 64 64'><circle cx='32' cy='32' r='30' fill='%231e293b' stroke='%2338bdf8' stroke-width='3'/><text x='32' y='40' font-size='26' text-anchor='middle' fill='%23fff'>⚽</text></svg>"

cards = ""
for ev in all_m:
    st = f'<div class="live">● مباشر ({html.escape(ev["clock"])})</div>' if ev["state"] == "in" else ('<div style="color:#94a3b8;font-size:16px;margin-top:4px;">انتهت</div>' if ev["state"] == "post" else '<div class="upcoming">قادمة</div>')
    cards += f'''<div class="match-card" style="display:flex;" data-day="{ev['day']}" data-state="{ev['state']}" data-title="{html.escape(ev['h_name']+' × '+ev['a_name'])}" data-channels="{html.escape(json.dumps(ev['channels'], ensure_ascii=False))}" tabindex="0" onclick="openModal(this)"><div class="teams"><div class="team home"><span>{html.escape(ev['h_name'])}</span><img src="{html.escape(ev['h_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"></div><div class="center-col"><div class="league-top">{html.escape(ev['league'])}</div><div class="score-box"><div class="date-tag">{ev['date']}</div><div class="score">{html.escape(ev['score'])}</div>{st}</div></div><div class="team away"><img src="{html.escape(ev['a_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"><span>{html.escape(ev['a_name'])}</span></div></div></div>'''

print("Btolat Counts -> Live:", sum(1 for m in all_m if m["state"] == "in"), "Today:", len(today_m), "Tomorrow:", len(tom_m))
with open("template.html", "r", encoding="utf-8") as f:
    tpl = f.read()

out = (tpl.replace("__TIME__", now.strftime("%H:%M"))
          .replace("__LIVE_COUNT__", str(sum(1 for m in all_m if m["state"] == "in")))
          .replace("__TODAY_COUNT__", str(len(today_m)))
          .replace("__TOM_COUNT__", str(len(tom_m)))
          .replace("__CARDS__", cards if cards else '<div style="text-align:center;padding:30px;color:#94a3b8;">لا توجد مباريات حالياً.</div>'))

with open("matches.html", "w", encoding="utf-8") as f:
    f.write(out)
print("Successfully updated matches.html")   
