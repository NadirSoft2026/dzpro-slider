import json, html, re, time, os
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
BASE = P_HTTP + DOMAIN
SEC = P_HTTPS + DOMAIN
SVG_NS = P_HTTP + "".join(["www.", "w3", ".org", "/2000/svg"])
ESPN_ALL = P_HTTPS + "".join(["site.api.", "espn", ".com", "/apis/site/v2/sports/soccer/all/scoreboard?dates="])
S365_AR = P_HTTPS + "".join(["webws.", "365scores", ".com", "/web/games/allscores/?appTypeId=5&langId=27&timezoneName=Africa/Algiers&userCountryId=131&sports=1"])
S365_EN = P_HTTPS + "".join(["webws.", "365scores", ".com", "/web/games/allscores/?appTypeId=5&langId=1&timezoneName=Africa/Algiers&userCountryId=131&sports=1"])

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "ar,en;q=0.9",
    "Referer": SEC + "/"
}

def norm_ar(s):
    return s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه").replace("ى", "ي").replace("ال", "").strip()

def build_official_abbr_map(dt_obj):
    """جلب الرموز المختصرة الرسمية (abbreviation) للأندية من بطولاتها في 365Scores و ESPN"""
    abbr_map = {}
    d_365 = dt_obj.strftime("%d/%m/%Y")
    d_espn = dt_obj.strftime("%Y%m%d")

    # 1. ربط الاسم العربي بالرمز المختصر الرسمي من البطولات في 365Scores (عربي + إنجليزي)
    try:
        r_ar = requests.get(f"{S365_AR}&startDate={d_365}&endDate={d_365}", headers=HEADERS, timeout=12).json()
        r_en = requests.get(f"{S365_EN}&startDate={d_365}&endDate={d_365}", headers=HEADERS, timeout=12).json()

        en_abbr_by_id = {}
        for g in r_en.get("games", []):
            for side in ("homeCompetitor", "awayCompetitor"):
                c = g.get(side, {})
                cid = c.get("id")
                sym = c.get("symbolicName") or c.get("nameForURL", "")[:3].upper()
                if cid and sym:
                    en_abbr_by_id[cid] = sym.upper()

        for g in r_ar.get("games", []):
            for side in ("homeCompetitor", "awayCompetitor"):
                c = g.get(side, {})
                cid = c.get("id")
                ar_name = c.get("name", "")
                if cid in en_abbr_by_id and ar_name:
                    abbr_map[norm_ar(ar_name)] = en_abbr_by_id[cid]
    except Exception as e:
        print("365 abbr err:", e)

    # 2. جلب الرموز المختصرة الرسمية من ESPN
    try:
        r_es = requests.get(f"{ESPN_ALL}{d_espn}&limit=300", headers=HEADERS, timeout=12).json()
        for ev in r_es.get("events", []):
            comp = ev.get("competitions", [{}])[0]
            for c in comp.get("competitors", []):
                tm = c.get("team", {})
                ab = tm.get("abbreviation", "")
                nm = tm.get("name", "")
                if ab and nm:
                    abbr_map[nm.lower()] = ab.upper()
    except Exception:
        pass

    return abbr_map

def get_team_official_code(ar_name, team_url, abbr_map):
    # 1. البحث في خريطة الرموز الرسمية المجلوبة من البطولات
    c_ar = norm_ar(ar_name)
    if c_ar in abbr_map:
        return abbr_map[c_ar]
    for k, v in abbr_map.items():
        if len(k) >= 4 and (k in c_ar or c_ar in k):
            return v

    # 2. استخراج الرمز من رابط الفريق في بطولات (مثل /team/real-madrid-123 -> RMA)
    if team_url:
        slug = team_url.rstrip("/").split("/")[-1]
        words = [w for w in re.findall(r'[a-zA-Z]+', slug) if w.lower() not in {"fc", "sc", "al", "el", "club"}]
        if len(words) >= 2:
            return (words[0][0] + words[1][:2]).upper()
        elif words:
            return words[0][:3].upper()

    return ar_name

def get_sats(lg, pairs):
    sats = []
    for ch, comm in pairs:
        if ch:
            c_txt = f" 🎙️ {comm}" if (comm and comm != "غير محدد") else ""
            sats.append(f"📺 {ch} (7°W / 26°E){c_txt}")
        elif comm and comm != "غير محدد":
            sats.append(f"🎙️ {comm}")

    if "الجزائر" in lg:
        sats += ["🛰️ ENTV Programme National (7°W / 22°W)"]
    elif "الإنجليزي" in lg or "الانجليزي" in lg:
        sats += ["🛰️ Canal+ Sport (13°E)", "🛰️ Sport 1 (4°W)", "🛰️ DAZN 1 PT (30°W)"]
    elif "الإسباني" in lg or "الاسباني" in lg:
        sats += ["🛰️ Movistar LaLiga (19.2°E)", "🛰️ Eleven Sports 1 (13°E)", "🛰️ ONE Sport (4°W)"]
    elif "الإيطالي" in lg or "الايطالي" in lg:
        sats += ["🛰️ Sky Sport Calcio (13°E)", "🛰️ Sport TV 2 (30°W)", "🛰️ ONE 2 Sport (4°W)"]
    elif "الفرنسي" in lg:
        sats += ["🛰️ DAZN 1 FR (19.2°E)", "🛰️ 5 Sport (4°W)"]
    elif "الألماني" in lg or "الالماني" in lg:
        sats += ["🛰️ Sky Sport Bundesliga (19.2°E)", "🛰️ Sport 2 (4°W)"]
    elif "أبطال" in lg or "ابطال" in lg:
        sats += ["🛰️ Canal+ Sport (13°E / 19.2°E)", "🛰️ Sport TV 1 (30°W)", "🛰️ 5 Sport (4°W)"]
    elif "السعودي" in lg:
        sats += ["🛰️ SSC 1 HD (26°E)", "🛰️ Canal+ Sport (13°E)", "🛰️ Sport TV 1 (30°W)"]
    elif "مصر" in lg or "المصري" in lg:
        sats += ["🛰️ OnTime Sports 1 (7°W)"]
    elif "العراقي" in lg:
        sats += ["🛰️ Al Iraqiya Sports (7°W / 26°E)"]
    elif "الأردني" in lg or "الاردني" in lg:
        sats += ["🛰️ Jordan Sport HD (7°W / 26°E)"]

    if not sats:
        sats = ["🛰️ beIN Sports (7°W / 26°E)", "🛰️ Canal+ Sport (13°E)", "🛰️ Sport TV (30°W)"]
    return list(dict.fromkeys(sats))

def to_gmt1(t):
    m = re.search(r'(\d{1,2}):(\d{2})\s*([مص]?)', t)
    if not m:
        return t
    h, mn, p = int(m.group(1)), int(m.group(2)), m.group(3)
    if p == "م" and h < 12:
        h += 12
    elif p == "ص" and h == 12:
        h = 0
    return f"{(h - 1) % 24:02d}:{mn:02d}"

def fetch_page(sc, url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code == 200 and "match-footer" in r.text:
            return r.text
    except Exception:
        pass
    try:
        r = sc.get(url, headers=HEADERS, timeout=20)
        if r.status_code == 200:
            return r.text
    except Exception as e:
        print("Btolat fetch err:", e)
    return ""

def scrape_day(sc, dt_obj, day_key, lbl):
    items = []
    d_param = dt_obj.strftime("%m.%d.%Y")
    abbr_map = build_official_abbr_map(dt_obj)
    html_text = fetch_page(sc, f"{SEC}/match-score?d={d_param}")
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

        hn_ar = (tms[0].find("span") or tms[0]).get_text(strip=True)
        an_ar = (tms[1].find("span") or tms[1]).get_text(strip=True)
        hn = get_team_official_code(hn_ar, tms[0].get("href", ""), abbr_map)
        an = get_team_official_code(an_ar, tms[1].get("href", ""), abbr_map)

        img1, img2 = tms[0].find("img"), tms[1].find("img")
        hi = (img1.get("data-src") or img1.get("src") or "") if img1 else ""
        ai = (img2.get("data-src") or img2.get("src") or "") if img2 else ""
        if hi.startswith("/"): hi = BASE + hi
        if ai.startswith("/"): ai = BASE + ai
        hi = hi.replace(P_HTTPS, P_HTTP)
        ai = ai.replace(P_HTTPS, P_HTTP)

        txt = box.get_text(" ", strip=True)
        s1_el = box.find("div", class_="team1Score")
        s2_el = box.find("div", class_="team2Score")
        s1 = s1_el.get_text(strip=True) if s1_el else ""
        s2 = s2_el.get_text(strip=True) if s2_el else ""
        bdg_el = box.find("span", class_="status-badge")
        bdg = bdg_el.get_text(strip=True) if bdg_el else ""

        is_live = bool(re.search(r"مباشر|\d+\s*'", bdg)) or ("مباشر" in txt) or bool(re.search(r"\d+\s*'", txt))

        if "انتهت" in bdg or "انتهت" in txt:
            st, clk, score = "post", "انتهت", f"{s1} - {s2}" if (s1 != "" and s2 != "") else "انتهت"
        elif is_live:
            st, clk, score = "in", bdg or "مباشر", f"{s1} - {s2}" if (s1 != "" and s2 != "") else "0 - 0"
        else:
            st, clk, score = "pre", "", to_gmt1(txt)

        pairs = []
        interps = [s.get_text(strip=True) for s in ft.find_all("span", class_="sc-interp") if s.get_text(strip=True)]
        if interps:
            for i in range(0, len(interps), 2):
                ch = interps[i]
                cm = interps[i + 1] if (i + 1) < len(interps) else "غير محدد"
                pairs.append((ch, cm))
        else:
            pts = [p.strip() for p in ft.get_text("|", strip=True).split("|") if p.strip()]
            if pts:
                ch = pts[0]
                cm = pts[1] if len(pts) > 1 else "غير محدد"
                pairs.append((ch, cm))

        chs = get_sats(lg, pairs)
        items.append({
            "day": day_key, "league": lg, "state": st, "date": lbl,
            "score": score, "clock": clk, "h_name": hn, "h_logo": hi,
            "a_name": an, "a_logo": ai, "channels": chs
        })

    items.sort(key=lambda x: 0 if x["state"] == "in" else 1)
    return items

sc = cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False})
today_m = scrape_day(sc, now, "today", now.strftime("%d/%m"))
time.sleep(2)
tom_m = scrape_day(sc, tom, "tomorrow", tom.strftime("%d/%m"))
all_m = today_m + tom_m

SVG = f"data:image/svg+xml;utf8,<svg xmlns='{SVG_NS}' viewBox='0 0 64 64'><circle cx='32' cy='32' r='30' fill='%231e293b' stroke='%2338bdf8' stroke-width='3'/><text x='32' y='40' font-size='26' text-anchor='middle' fill='%23fff'>⚽</text></svg>"

cards = ""
for ev in all_m:
    st = f'<div class="live">● مباشر ({html.escape(ev["clock"])})</div>' if ev["state"] == "in" else ('<div style="color:#94a3b8;font-size:16px;margin-top:4px;">انتهت</div>' if ev["state"] == "post" else '<div class="upcoming">قادمة</div>')
    cards += f'''<div class="match-card" style="display:flex;" data-day="{ev['day']}" data-state="{ev['state']}" data-title="{html.escape(ev['h_name']+' vs '+ev['a_name'])}" data-channels="{html.escape(json.dumps(ev['channels'], ensure_ascii=False))}" tabindex="0" onclick="openModal(this)"><div class="teams"><div class="team home"><span>{html.escape(ev['h_name'])}</span><img src="{html.escape(ev['h_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"></div><div class="center-col"><div class="league-top">{html.escape(ev['league'])}</div><div class="score-box"><div class="date-tag">{ev['date']}</div><div class="score">{html.escape(ev['score'])}</div>{st}</div></div><div class="team away"><img src="{html.escape(ev['a_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"><span>{html.escape(ev['a_name'])}</span></div></div></div>'''

print("Btolat Counts -> Live:", sum(1 for m in all_m if m["state"] == "in"), "Today:", len(today_m), "Tomorrow:", len(tom_m))
if len(all_m) > 0:
    with open("template.html", "r", encoding="utf-8") as f:
        tpl = f.read()
    out = (tpl.replace("__TIME__", now.strftime("%H:%M"))
              .replace("__LIVE_COUNT__", str(sum(1 for m in all_m if m["state"] == "in")))
              .replace("__TODAY_COUNT__", str(len(today_m)))
              .replace("__TOM_COUNT__", str(len(tom_m)))
              .replace("__CARDS__", cards))
    with open("matches.html", "w", encoding="utf-8") as f:
        f.write(out)
    print("Successfully updated matches.html")
