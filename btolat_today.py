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
BASE = P_HTTP + DOMAIN
SEC = P_HTTPS + DOMAIN
SVG_NS = P_HTTP + "".join(["www.", "w3", ".org", "/2000/svg"])

S365_HOST = "".join(["webws.", "365scores", ".com"])
S365_PATH = "/web/games/allscores/?appTypeId=5&timezoneName=Africa/Algiers&userCountryId=131&sports=1"
S365_EN = P_HTTPS + S365_HOST + S365_PATH + "&langId=1"
S365_AR = P_HTTPS + S365_HOST + S365_PATH + "&langId=27"
PROXY_URL = P_HTTPS + "".join(["api.allorigins", ".win/raw?url="])

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "ar,en;q=0.9",
    "Referer": SEC + "/"
}

def norm_ar(s):
    s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه").replace("ى", "ي")
    return re.sub(r'\bال', '', s).strip()

def get_official_abbr(comp):
    sym = comp.get("symbolicName", "").strip()
    if sym and len(sym) <= 4:
        return sym.upper()
    url_slug = comp.get("nameForURL", "")
    if url_slug:
        parts = [p for p in url_slug.split("-") if p.lower() not in {"fc", "sc", "al", "el", "club"}]
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][:2]).upper()
        if parts:
            return parts[0][:3].upper()
    return comp.get("name", "TBD")[:3].upper()

def build_abbr_map(dt_obj):
    abbr_map = {}
    d_fmt = dt_obj.strftime("%d/%m/%Y")
    try:
        r_en = requests.get(f"{S365_EN}&startDate={d_fmt}&endDate={d_fmt}", headers=HEADERS, timeout=12).json()
        r_ar = requests.get(f"{S365_AR}&startDate={d_fmt}&endDate={d_fmt}", headers=HEADERS, timeout=12).json()
        en_by_id = {}
        for g in r_en.get("games", []):
            for side in ("homeCompetitor", "awayCompetitor"):
                c = g.get(side, {})
                if c.get("id"):
                    en_by_id[c["id"]] = get_official_abbr(c)
        for g in r_ar.get("games", []):
            for side in ("homeCompetitor", "awayCompetitor"):
                c = g.get(side, {})
                cid, ar_n = c.get("id"), c.get("name", "")
                if cid in en_by_id and ar_n:
                    abbr_map[norm_ar(ar_n)] = en_by_id[cid]
    except Exception:
        pass
    return abbr_map

def team_to_code(ar_name, href, abbr_map):
    c = norm_ar(ar_name)
    if c in abbr_map:
        return abbr_map[c]
    for k, v in abbr_map.items():
        if len(k) >= 4 and (k in c or c in k):
            return v
    if href:
        slug = href.rstrip("/").split("/")[-1]
        words = [w for w in re.findall(r'[a-zA-Z]+', slug) if w.lower() not in {"fc", "sc", "al", "el", "club"}]
        if len(words) >= 2:
            return (words[0][0] + words[1][:2]).upper()
        if words:
            return words[0][:3].upper()
    return ar_name

def fetch_btolat_html(sc, target_url):
    # 1. محاولة cloudscraper
    try:
        r = sc.get(target_url, headers=HEADERS, timeout=15)
        if r.status_code == 200 and "match-footer" in r.text:
            return r.text
    except Exception:
        pass
    # 2. محاولة requests المباشر
    try:
        r = requests.get(target_url, headers=HEADERS, timeout=15)
        if r.status_code == 200 and "match-footer" in r.text:
            return r.text
    except Exception:
        pass
    # 3. محاولة عبر بروكسي مجاني لتجاوز حظر IP خوادم GitHub
    try:
        r = requests.get(PROXY_URL + requests.utils.quote(target_url), timeout=20)
        if r.status_code == 200 and "match-footer" in r.text:
            return r.text
    except Exception as e:
        print("Proxy fetch err:", e)
    return ""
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

def scrape_day(sc, dt_obj, day_key):
    d_param = dt_obj.strftime("%m.%d.%Y")
    lbl = dt_obj.strftime("%d/%m")
    abbr_map = build_abbr_map(dt_obj)
    html_text = fetch_btolat_html(sc, f"{SEC}/match-score?d={d_param}")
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

        hn_ar = (tms[0].find("span") or tms[0]).get_text(strip=True)
        an_ar = (tms[1].find("span") or tms[1]).get_text(strip=True)
        hn = team_to_code(hn_ar, tms[0].get("href", ""), abbr_map)
        an = team_to_code(an_ar, tms[1].get("href", ""), abbr_map)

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
