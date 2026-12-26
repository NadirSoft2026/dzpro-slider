import urllib.request, json, html, re, time
from datetime import datetime, timedelta, timezone
import cloudscraper
from bs4 import BeautifulSoup

gmt1 = timezone(timedelta(hours=1))
now = datetime.now(gmt1)
tom = now + timedelta(days=1)
BASE = "".join(["http://", "www.", "btolat", ".com"])
SEC = "".join(["https://", "www.", "btolat", ".com"])

def get_sats(lg, ch):
    sats = [f"🇸🇦 {ch} (Nilesat 7°W / Es'hailSat 26°E / IPTV)"] if ch else []
    if "الجزائر" in lg: sats += ["🛰️ ENTV الأرضية / السادسة (Nilesat 7°W / IPTV)"]
    elif "الإنجليزي" in lg: sats += ["🛰️ Sport 1 / 2 (Amos 4°W)", "🛰️ Canal+ PL / Viaplay (Hotbird 13°E)", "🛰️ DAZN 1 PT (Hispasat 30°W)"]
    elif "الإسباني" in lg or "الاسباني" in lg: sats += ["🛰️ ONE Sport (Amos 4°W)", "🛰️ Eleven Sports 1 (Hotbird 13°E)", "🛰️ Movistar / DAZN (Astra 19.2°E)"]
    elif "الإيطالي" in lg or "الايطالي" in lg: sats += ["🛰️ ONE 2 Sport (Amos 4°W)", "🛰️ Sky Calcio (Hotbird 13°E)", "🛰️ Sport TV (Hispasat 30°W)"]
    elif "الفرنسي" in lg: sats += ["🛰️ 5 Sport (Amos 4°W)", "🛰️ Canal+ / DAZN FR (Astra 19.2°E)"]
    elif "الألماني" in lg or "الالماني" in lg: sats += ["🛰️ Sport 1 / 2 (Amos 4°W)", "🛰️ Sky Bundesliga (Astra 19.2°E)"]
    elif "أبطال" in lg or "ابطال" in lg: sats += ["🛰️ 5 Sport (Amos 4°W)", "🛰️ Canal+ / Polsat (Hotbird 13°E / Astra 19.2°E)"]
    elif "السعودي" in lg: sats += ["🛰️ SSC 1 HD (Badr 26°E عرب سات / IPTV)"]
    else: sats += ["🛰️ Nilesat 7°W / Astra 19.2°E / Hotbird 13°E / IPTV"]
    return sats

def to_gmt1(t):
    m = re.search(r'(\d{1,2}):(\d{2})\s*([مص]?)', t)
    if not m: return t
    h, mn, p = int(m.group(1)), int(m.group(2)), m.group(3)
    if p == "م" and h < 12: h += 12
    elif p == "ص" and h == 12: h = 0
    return f"{(h - 1) % 24:02d}:{mn:02d}"
HEADERS = {"Accept-Language": "ar,en;q=0.9", "Referer": SEC + "/"}

def scrape_day(sc, d_param, day_key, lbl):
    items = []
    try:
        r = sc.get(f"{SEC}/match-score?d={d_param}", headers=HEADERS, timeout=15)
        if r.status_code != 200: return items
        soup = BeautifulSoup(r.text, "html.parser")
        
        # العودة لنفس طريقة البحث الناجحة (match-footer)
        for ft in soup.find_all("div", class_="match-footer"):
            box = ft.parent
            if not box: continue
            tms = box.find_all("a", class_="team")
            if len(tms) < 2: continue
            
            h2 = box.find_previous("h2")
            lg = h2.get_text(strip=True) if h2 else "مباراة"
            hn = (tms[0].find("span") or tms[0]).get_text(strip=True)
            an = (tms[1].find("span") or tms[1]).get_text(strip=True)
            hi = (tms[0].find("img").get("data-src") or tms[0].find("img").get("src") or "") if tms[0].find("img") else ""
            ai = (tms[1].find("img").get("data-src") or tms[1].find("img").get("src") or "") if tms[1].find("img") else ""
            if hi.startswith("/"): hi = BASE + hi
            if ai.startswith("/"): ai = BASE + ai

            txt = box.get_text(" ", strip=True)
            s1_el = box.find("div", class_="team1Score")
            s2_el = box.find("div", class_="team2Score")
            s1 = s1_el.get_text(strip=True) if s1_el else ""
            s2 = s2_el.get_text(strip=True) if s2_el else ""
            bdg_el = box.find("span", class_="status-badge")
            bdg = bdg_el.get_text(strip=True) if bdg_el else ""

            if "انتهت" in bdg or "انتهت" in txt:
                st, clk, score = "post", "انتهت", f"{s1} - {s2}" if (s1 != "" and s2 != "") else "انتهت"
            elif "مباشر" in bdg or "'" in bdg or "مباشر" in txt or "'" in txt:
                st, clk, score = "in", bdg or "مباشر", f"{s1} - {s2}" if (s1 != "" and s2 != "") else "0 - 0"
            else:
                st, clk, score = "pre", "", to_gmt1(txt)

            ch, comm = "", "غير محدد"
            interps = [s.get_text(strip=True) for s in ft.find_all("span", class_="sc-interp") if s.get_text(strip=True)]
            if len(interps) >= 1: ch = interps[0]
            if len(interps) >= 2: comm = interps[1]
            else:
                pts = [p.strip() for p in ft.get_text("|", strip=True).split("|") if p.strip()]
                if len(pts) >= 1: ch = pts[0]
                if len(pts) >= 2: comm = pts[1]

            chs = [f"🎙️ المعلق العربي: {comm}"] + get_sats(lg, ch)
            items.append({"day": day_key, "league": lg, "state": st, "date": lbl, "score": score, "clock": clk, "h_name": hn, "h_logo": hi.replace("https://", "http://"), "a_name": an, "a_logo": ai.replace("https://", "http://"), "channels": chs})
    except Exception as e:
        print("Btolat err:", e)
    return items

def espn_backup(d_ymd, day_key, lbl):
    items = []
    lgs = [("alg.1", "الرابطة الجزائرية"), ("eng.1", "الدوري الإنجليزي"), ("esp.1", "الدوري الإسباني"), ("ita.1", "الدوري الإيطالي"), ("fra.1", "الدوري الفرنسي"), ("ger.1", "الدوري الألماني"), ("uefa.champions", "دوري أبطال أوروبا"), ("ksa.1", "الدوري السعودي"), ("mar.1", "الدوري المغربي"), ("egy.1", "الدوري المصري")]
    host = "".join(["https://", "site.api.", "espn", ".com"])
    for c, title in lgs:
        try:
            req = urllib.request.Request(f"{host}/apis/site/v2/sports/soccer/{c}/scoreboard?dates={d_ymd}", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as r:
                for ev in json.loads(r.read().decode("utf-8")).get("events", []):
                    st = ev["status"]["type"]["state"]
                    dt = datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(gmt1)
                    comp = ev["competitions"][0]
                    c0, c1 = comp["competitors"][0], comp["competitors"][1]
                    h = c0 if c0["homeAway"] == "home" else c1
                    a = c0 if c0["homeAway"] == "away" else c1
                    sc_txt = f"{h.get('score','0')} - {a.get('score','0')}" if st in ("in", "post") else dt.strftime("%H:%M")
                    clk = "انتهت" if st == "post" else ev["status"].get("displayClock", "")
                    items.append({"day": day_key, "league": title, "state": st, "date": lbl, "score": sc_txt, "clock": clk, "h_name": h["team"]["shortDisplayName"], "h_logo": h["team"].get("logo", "").replace("https://", "http://"), "a_name": a["team"]["shortDisplayName"], "a_logo": a["team"].get("logo", "").replace("https://", "http://"), "channels": ["🎙️ المعلق: يُحدد قبل المباراة"] + get_sats(title, "")})
        except Exception:
            pass
    return items

sc = cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False})
today_m = scrape_day(sc, now.strftime("%m.%d.%Y"), "today", now.strftime("%d/%m"))
if not today_m: today_m = espn_backup(now.strftime("%Y%m%d"), "today", now.strftime("%d/%m"))

time.sleep(2)
tom_m = scrape_day(sc, tom.strftime("%m.%d.%Y"), "tomorrow", tom.strftime("%d/%m"))
if not tom_m: tom_m = espn_backup(tom.strftime("%Y%m%d"), "tomorrow", tom.strftime("%d/%m"))

all_m = today_m + tom_m
SVG = "data:image/svg+xml;utf8,<svg xmlns='http://w3.org' viewBox='0 0 64 64'><circle cx='32' cy='32' r='30' fill='%231e293b' stroke='%2338bdf8' stroke-width='3'/><text x='32' y='40' font-size='26' text-anchor='middle' fill='%23fff'>⚽</text></svg>"
cards = ""
for ev in all_m:
    st = f'<div class="live">● مباشر ({html.escape(ev["clock"])})</div>' if ev["state"] == "in" else ('<div style="color:#94a3b8;font-size:16px;margin-top:4px;">انتهت</div>' if ev["state"] == "post" else '<div class="upcoming">قادمة</div>')
    cards += f'''<div class="match-card" style="display:flex;" data-day="{ev['day']}" data-state="{ev['state']}" data-title="{html.escape(ev['h_name']+' × '+ev['a_name'])}" data-channels="{html.escape(json.dumps(ev['channels'], ensure_ascii=False))}" tabindex="0" onclick="openModal(this)"><div class="teams"><div class="team home"><span>{html.escape(ev['h_name'])}</span><img src="{html.escape(ev['h_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"></div><div class="center-col"><div class="league-top">{html.escape(ev['league'])}</div><div class="score-box"><div class="date-tag">{ev['date']}</div><div class="score">{html.escape(ev['score'])}</div>{st}</div></div><div class="team away"><img src="{html.escape(ev['a_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"><span>{html.escape(ev['a_name'])}</span></div></div></div>'''

print("Counts -> Today:", len(today_m), "Tomorrow:", len(tom_m))
if len(all_m) > 0:
    with open("template.html", "r", encoding="utf-8") as f: tpl = f.read()
    out = tpl.replace("__TIME__", now.strftime("%H:%M")).replace("__LIVE_COUNT__", str(sum(1 for m in all_m if m["state"]=="in"))).replace("__TODAY_COUNT__", str(len(today_m))).replace("__TOM_COUNT__", str(len(tom_m))).replace("__CARDS__", cards)
    with open("matches.html", "w", encoding="utf-8") as f: f.write(out)
