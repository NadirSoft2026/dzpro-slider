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
LOGO_CDN = P_HTTP + "".join(["imagecache.", "365scores", ".com"]) + "/image/upload/f_png,w_64,h_64,c_limit,q_auto:eco,dpr_2/v4/Competitors/"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ar,en;q=0.9",
    "Referer": SEC + "/"
}

# معرفات البطولات الرسمية في 365Scores (إنجلترا 1+2، إسبانيا 1، إيطاليا 1، ألمانيا 1، فرنسا 1، هولندا 1)
ALLOWED_COMP_IDS = {
    7,    # Premier League (England 1)
    8,    # Championship (England 2)
    11,   # LaLiga (Spain 1)
    17,   # Serie A (Italy 1)
    25,   # Bundesliga (Germany 1)
    35,   # Ligue 1 (France 1)
    57,   # Eredivisie (Netherlands 1)
}

# الكلمات المفتاحية للبطولات القارية والعالمية والأوروبية الخمس + هولندا
CONTINENTAL_KEYWORDS = [
    # أوروبا (UEFA)
    "أبطال أوروبا", "الدوري الأوروبي", "دوري المؤتمر", "أمم أوروبا", "دوري الأمم الأوروبية", "السوبر الأوروبي",
    "champions league", "europa league", "conference league", "uefa", "euro ", "nations league",
    # أفريقيا (CAF)
    "أبطال أفريقيا", "أبطال إفريقيا", "الكونفدرالية", "أمم أفريقيا", "أمم إفريقيا", "السوبر الأفريقي", "السوبر الإفريقي", "الشان",
    "caf ", "africa cup", "afcon", "confederation cup",
    # آسيا (AFC)
    "أبطال آسيا", "كأس آسيا", "كأس الاتحاد الآسيوي", "النخبة الآسيوية",
    "afc ", "asian cup",
    # العالم (FIFA)
    "كأس العالم", "مونديال", "إنتركونتيننتال", "القارات",
    "world cup", "club world cup", "intercontinental", "fifa"
]

# استبعاد أي بطولات شباب أو سيدات أو وديات
EXCLUDE_KEYWORDS = ["شباب", "ناشئين", "سيدات", "رديف", "ودية", "u17", "u19", "u20", "u21", "u23", "women", "youth", "friendly", "friendlies"]

def is_wanted_competition(comp_id=None, lg_ar="", lg_en=""):
    full_txt = f"{lg_ar} {lg_en}".lower()
    if any(ex in full_txt for ex in EXCLUDE_KEYWORDS):
        return False
    if comp_id in ALLOWED_COMP_IDS:
        return True
    # التحقق من الدوريات الستة بالاسم الدقيق (من btolat)
    ar_exact = [
        "الدوري الإنجليزي", "الدوري الانجليزي", "تشامبيونشيب", "دوري البطولة الإنجليزية",
        "الدوري الإسباني", "الدوري الاسباني",
        "الدوري الإيطالي", "الدوري الايطالي",
        "الدوري الألماني", "الدوري الالماني",
        "الدوري الفرنسي",
        "الدوري الهولندي"
    ]
    if any(k in lg_ar for k in ar_exact):
        return True
    # التحقق من جميع البطولات القارية والعالمية
    if any(k in full_txt for k in CONTINENTAL_KEYWORDS):
        return True
    return False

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

def get_sats(lg, pairs):
    sats = []
    for ch, comm in pairs:
        if ch:
            c_txt = f" 🎙️ {comm}" if (comm and comm != "غير محدد") else ""
            sats.append(f"📺 {ch} (7°W / 26°E){c_txt}")
        elif comm and comm != "غير محدد":
            sats.append(f"🎙️ {comm}")

    low = lg.lower()
    if "الإنجليزي" in lg or "الانجليزي" in lg or "تشامبيونشيب" in lg or "championship" in low or "premier" in low:
        sats += ["🛰️ beIN Sports HD 1/2 (7°W / 26°E)", "🛰️ Canal+ Sport (13°E)", "🛰️ Sport 1 (4°W)", "🛰️ DAZN 1 PT (30°W)"]
    elif "الإسباني" in lg or "الاسباني" in lg or "laliga" in low:
        sats += ["🛰️ beIN Sports HD 3 (7°W / 26°E)", "🛰️ Movistar LaLiga (19.2°E)", "🛰️ Eleven Sports 1 (13°E)", "🛰️ ONE Sport (4°W)"]
    elif "الإيطالي" in lg or "الايطالي" in lg or "serie a" in low:
        sats += ["🛰️ AD Sports Premium 1 (7°W / IPTV)", "🛰️ Sky Sport Calcio (13°E)", "🛰️ Sport TV 2 (30°W)", "🛰️ ONE 2 Sport (4°W)"]
    elif "الفرنسي" in lg or "ligue 1" in low:
        sats += ["🛰️ beIN Sports HD 4 (7°W / 26°E)", "🛰️ DAZN 1 FR (19.2°E)", "🛰️ 5 Sport (4°W)"]
    elif "الألماني" in lg or "الالماني" in lg or "bundesliga" in low:
        sats += ["🛰️ beIN Sports HD 5 (7°W / 26°E)", "🛰️ Sky Sport Bundesliga (19.2°E)", "🛰️ Sport 2 (4°W)"]
    elif "الهولندي" in lg or "eredivisie" in low:
        sats += ["🛰️ ESPN NL (19.2°E / 23.5°E)", "🛰️ Sport TV (30°W)"]
    elif "أفريقيا" in lg or "إفريقيا" in lg or "caf" in low or "afcon" in low:
        sats += ["🛰️ beIN Sports MAX (7°W / 26°E)", "🛰️ ENTV Programme National (7°W / 22°W)", "🛰️ Sport 1 (4°W)"]
    elif "آسيا" in lg or "الآسيوي" in lg or "afc" in low:
        sats += ["🛰️ beIN Sports AFC (7°W / 26°E)", "🛰️ SSC 1 HD (26°E)"]
    else:
        sats += ["🛰️ beIN Sports HD (7°W / 26°E)", "🛰️ Canal+ Sport (13°E / 19.2°E)", "🛰️ Sport TV 1 (30°W)", "🛰️ 5 Sport (4°W)"]

    return list(dict.fromkeys(sats))

def get_365_data(dt_obj, day_key):
    d_fmt = dt_obj.strftime("%d/%m/%Y")
    lbl = dt_obj.strftime("%d/%m")
    abbr_map, en_by_id, en_comps, fallback_items = {}, {}, {}, []
    try:
        r_en = requests.get(f"{S365_EN}&startDate={d_fmt}&endDate={d_fmt}", headers=HEADERS, timeout=15).json()
        en_comps = {c["id"]: c["name"] for c in r_en.get("competitions", [])}
        for g in r_en.get("games", []):
            for side in ("homeCompetitor", "awayCompetitor"):
                c = g.get(side, {})
                if c.get("id"):
                    en_by_id[c["id"]] = get_official_abbr(c)

        r_ar = requests.get(f"{S365_AR}&startDate={d_fmt}&endDate={d_fmt}", headers=HEADERS, timeout=15).json()
        comps_ar = {c["id"]: c["name"] for c in r_ar.get("competitions", [])}
        tv_ar = {t["id"]: t["name"] for t in r_ar.get("tvNetworks", [])}

        for g in r_ar.get("games", []):
            cid_comp = g.get("competitionId")
            lg_ar = comps_ar.get(cid_comp, "مباراة")
            lg_en = en_comps.get(cid_comp, "")

            hc, ac = g.get("homeCompetitor", {}), g.get("awayCompetitor", {})
            hid, aid = hc.get("id"), ac.get("id")
            hn_ar, an_ar = hc.get("name", ""), ac.get("name", "")
            hn = en_by_id.get(hid) or get_official_abbr(hc)
            an = en_by_id.get(aid) or get_official_abbr(ac)
            if hn_ar: abbr_map[norm_ar(hn_ar)] = hn
            if an_ar: abbr_map[norm_ar(an_ar)] = an

            # تطبيق الفلتر الصارم للبطولات الـ 7 فقط
            if not is_wanted_competition(cid_comp, lg_ar, lg_en):
                continue

            sg = g.get("statusGroup", 2)
            s1, s2 = max(0, int(hc.get("score", 0))), max(0, int(ac.get("score", 0)))
            tm = datetime.fromisoformat(g["startTime"]).astimezone(gmt1).strftime("%H:%M") if g.get("startTime") else ""

            if sg == 4: st, clk, score = "post", "انتهت", f"{s1} - {s2}"
            elif sg == 3: st, clk, score = "in", g.get("shortStatusText") or "مباشر", f"{s1} - {s2}"
            else: st, clk, score = "pre", "", tm

            pairs = [(tv_ar[tid], "غير محدد") for tid in g.get("tvNetworks", []) if tid in tv_ar]
            fallback_items.append({
                "day": day_key, "league": lg_ar, "state": st, "date": lbl,
                "score": score, "clock": clk, "h_name": hn, "h_logo": f"{LOGO_CDN}{hid or 0}",
                "a_name": an, "a_logo": f"{LOGO_CDN}{aid or 0}", "channels": get_sats(lg_ar, pairs)
            })
    except Exception as e:
        print("365 err:", e)
    return abbr_map, fallback_items

def team_to_code(ar_name, href, abbr_map):
    c = norm_ar(ar_name)
    if c in abbr_map: return abbr_map[c]
    for k, v in abbr_map.items():
        if len(k) >= 4 and (k in c or c in k): return v
    if href:
        slug = href.rstrip("/").split("/")[-1]
        words = [w for w in re.findall(r'[a-zA-Z]+', slug) if w.lower() not in {"fc", "sc", "al", "el", "club"}]
        if len(words) >= 2: return (words[0][0] + words[1][:2]).upper()
        if words: return words[0][:3].upper()
    return ar_name

def to_gmt1(t):
    m = re.search(r'(\d{1,2}):(\d{2})\s*([مص]?)', t)
    if not m: return t
    h, mn, p = int(m.group(1)), int(m.group(2)), m.group(3)
    if p == "م" and h < 12: h += 12
    elif p == "ص" and h == 12: h = 0
    return f"{(h - 1) % 24:02d}:{mn:02d}"

def scrape_day(sc, dt_obj, day_key):
    d_param = dt_obj.strftime("%m.%d.%Y")
    lbl = dt_obj.strftime("%d/%m")
    abbr_map, fallback_items = get_365_data(dt_obj, day_key)
    items = []

    for getter in (lambda u: sc.get(u, headers=HEADERS, timeout=15), lambda u: requests.get(u, headers=HEADERS, timeout=15)):
        try:
            r = getter(f"{SEC}/match-score?d={d_param}")
            if r.status_code == 200 and "match-footer" in r.text:
                soup = BeautifulSoup(r.text, "html.parser")
                for ft in soup.find_all("div", class_="match-footer"):
                    box = ft.parent
                    if not box: continue
                    tms = box.find_all("a", class_="team")
                    if len(tms) < 2: continue
                    h2 = box.find_previous("h2")
                    lg = h2.get_text(strip=True) if h2 else "مباراة"

                    # تطبيق نفس الفلتر على بطولات btolat
                    if not is_wanted_competition(None, lg, ""):
                        continue

                    hn = team_to_code((tms[0].find("span") or tms[0]).get_text(strip=True), tms[0].get("href", ""), abbr_map)
                    an = team_to_code((tms[1].find("span") or tms[1]).get_text(strip=True), tms[1].get("href", ""), abbr_map)
                    img1, img2 = tms[0].find("img"), tms[1].find("img")
                    hi = ((img1.get("data-src") or img1.get("src") or "") if img1 else "").replace(P_HTTPS, P_HTTP)
                    ai = ((img2.get("data-src") or img2.get("src") or "") if img2 else "").replace(P_HTTPS, P_HTTP)
                    if hi.startswith("/"): hi = BASE + hi
                    if ai.startswith("/"): ai = BASE + ai

                    txt = box.get_text(" ", strip=True)
                    s1 = (box.find("div", class_="team1Score") or BeautifulSoup("", "html.parser")).get_text(strip=True)
                    s2 = (box.find("div", class_="team2Score") or BeautifulSoup("", "html.parser")).get_text(strip=True)
                    bdg = (box.find("span", class_="status-badge") or BeautifulSoup("", "html.parser")).get_text(strip=True)
                    is_live = bool(re.search(r"مباشر|\d+\s*'", bdg)) or ("مباشر" in txt) or bool(re.search(r"\d+\s*'", txt))

                    if "انتهت" in bdg or "انتهت" in txt: st, clk, score = "post", "انتهت", f"{s1} - {s2}" if (s1 and s2) else "انتهت"
                    elif is_live: st, clk, score = "in", bdg or "مباشر", f"{s1} - {s2}" if (s1 and s2) else "0 - 0"
                    else: st, clk, score = "pre", "", to_gmt1(txt)

                    interps = [s.get_text(strip=True) for s in ft.find_all("span", class_="sc-interp") if s.get_text(strip=True)]
                    pairs = [(interps[i], interps[i+1] if i+1 < len(interps) else "غير محدد") for i in range(0, len(interps), 2)]
                    if not pairs:
                        pts = [p.strip() for p in ft.get_text("|", strip=True).split("|") if p.strip()]
                        if pts: pairs = [(pts[0], pts[1] if len(pts) > 1 else "غير محدد")]

                    items.append({"day": day_key, "league": lg, "state": st, "date": lbl, "score": score, "clock": clk, "h_name": hn, "h_logo": hi, "a_name": an, "a_logo": ai, "channels": get_sats(lg, pairs)})
                break
        except Exception:
            pass

    if not items:
        items = fallback_items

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

print("Filtered Counts -> Live:", sum(1 for m in all_m if m["state"] == "in"), "Today:", len(today_m), "Tomorrow:", len(tom_m))
with open("template.html", "r", encoding="utf-8") as f:
    tpl = f.read()

out = (tpl.replace("__TIME__", now.strftime("%H:%M"))
          .replace("__LIVE_COUNT__", str(sum(1 for m in all_m if m["state"] == "in")))
          .replace("__TODAY_COUNT__", str(len(today_m)))
          .replace("__TOM_COUNT__", str(len(tom_m)))
          .replace("__CARDS__", cards if cards else '<div style="text-align:center;padding:30px;color:#94a3b8;">لا توجد مباريات في البطولات المحددة حالياً.</div>'))

with open("matches.html", "w", encoding="utf-8") as f:
    f.write(out)
print("Successfully updated matches.html")
