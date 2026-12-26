import json, html, re, time
from datetime import datetime, timedelta, timezone
import cloudscraper
from bs4 import BeautifulSoup

gmt1 = timezone(timedelta(hours=1))
now = datetime.now(gmt1)
tom = now + timedelta(days=1)

P_HTTP = "ht" + "tp://"
P_HTTPS = "ht" + "tps://"
DOMAIN = "www." + "btolat" + ".com"
BASE = P_HTTP + DOMAIN
SEC = P_HTTPS + DOMAIN
HEADERS = {"Accept-Language": "ar,en;q=0.9", "Referer": SEC + "/"}

def get_sats(lg, ch, comm):
    sats = []
    if ch:
        c_txt = f" - {comm}" if (comm and comm != "غير محدد") else ""
        sats.append(f"📺 {ch} (7°W / 26°E){c_txt}")
    elif comm and comm != "غير محدد":
        sats.append(f"🎙️ {comm}")

    if "الجزائر" in lg: sats += ["🛰️ ENTV / TV6 (7°W / IPTV)"]
    elif "الإنجليزي" in lg: sats += ["🛰️ Sport 1 / 2 (4°W)", "🛰️ Canal+ PL / Viaplay (13°E)", "🛰️ DAZN 1 PT (30°W)"]
    elif "الإسباني" in lg or "الاسباني" in lg: sats += ["🛰️ ONE Sport (4°W)", "🛰️ Eleven Sports 1 (13°E)", "🛰️ Movistar / DAZN (19.2°E)"]
    elif "الإيطالي" in lg or "الايطالي" in lg: sats += ["🛰️ ONE 2 Sport (4°W)", "🛰️ Sky Calcio (13°E)", "🛰️ Sport TV (30°W)"]
    elif "الفرنسي" in lg: sats += ["🛰️ 5 Sport (4°W)", "🛰️ Canal+ / DAZN FR (19.2°E)"]
    elif "الألماني" in lg or "الالماني" in lg: sats += ["🛰️ Sport 1 / 2 (4°W)", "🛰️ Sky Bundesliga (19.2°E)"]
    elif "أبطال" in lg or "ابطال" in lg: sats += ["🛰️ 5 Sport (4°W)", "🛰️ Canal+ / Polsat (13°E / 19.2°E)"]
    elif "السعودي" in lg: sats += ["🛰️ SSC 1 HD (26°E / IPTV)"]
    else: sats += ["🛰️ 7°W / 19.2°E / 13°E / IPTV"]
    return sats

def to_gmt1(t):
    m = re.search(r'(\d{1,2}):(\d{2})\s*([مص]?)', t)
    if not m: return t
    h, mn, p = int(m.group(1)), int(m.group(2)), m.group(3)
    if p == "م" and h < 12: h += 12
    elif p == "ص" and h == 12: h = 0
    return f"{(h - 1) % 24:02d}:{mn:02d}"

def scrape_url(sc, url, day_key, lbl):
    items = []
    try:
        r = sc.get(url, headers=HEADERS, timeout=15)
        print(day_key, "HTTP:", r.status_code)
        if r.status_code != 200: return items
        soup = BeautifulSoup(r.text, "html.parser")
        boxes = soup.find_all("li", class_="item")
        if not boxes:
            boxes = [ft.parent for ft in soup.find_all("div", class_="match-footer") if ft.parent]

        for box in boxes:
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
            hi = hi.replace(P_HTTPS, P_HTTP)
            ai = ai.replace(P_HTTPS, P_HTTP)

            cls = box.get("class", [])
            txt = box.get_text(" ", strip=True)
            s1_el = box.find("div", class_="team1Score")
            s2_el = box.find("div", class_="team2Score")
            s1 = s1_el.get_text(strip=True) if s1_el else ""
            s2 = s2_el.get_text(strip=True) if s2_el else ""
            bdg_el = box.find("span", class_="status-badge")
            bdg = bdg_el.get_text(strip=True) if bdg_el else ""

            if "Finished" in cls or "انتهت" in bdg or "انتهت" in txt:
                st, clk, score = "post", "انتهت", f"{s1} - {s2}" if (s1 != "" and s2 != "") else "انتهت"
            elif "Playing" in cls or "مباشر" in bdg or "'" in bdg or "مباشر" in txt or "'" in txt:
                st, clk, score = "in", bdg or "مباشر", f"{s1} - {s2}" if (s1 != "" and s2 != "") else "0 - 0"
            else:
                st, clk, score = "pre", "", to_gmt1(txt)

            ch, comm = "", "غير محدد"
            ft = box.find("div", class_="match-footer")
            if ft:
                interps = [s.get_text(strip=True) for s in ft.find_all("span", class_="sc-interp") if s.get_text(strip=True)]
                if len(interps) >= 1: ch = interps[0]
                if len(interps) >= 2: comm = interps[1]
                else:
                    pts = [p.strip() for p in ft.get_text("|", strip=True).split("|") if p.strip()]
                    if len(pts) >= 1: ch = pts[0]
                    if len(pts) >= 2: comm = pts[1]

            chs = get_sats(lg, ch, comm)
            items.append({"day": day_key, "league": lg, "state": st, "date": lbl, "score": score, "clock": clk, "h_name": hn, "h_logo": hi, "a_name": an, "a_logo": ai, "channels": chs})
    except Exception as e:
        print("Btolat err:", e)
    return items

sc = cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False})
today_m = scrape_url(sc, f"{SEC}/match-score", "today", now.strftime("%d/%m"))
time.sleep(2)
tom_m = scrape_url(sc, f"{SEC}/match-score?d={tom.strftime('%m.%d.%Y')}", "tomorrow", tom.strftime("%d/%m"))
all_m = today_m + tom_m

SVG_NS = P_HTTP + "www." + "w3." + "org/2000/svg"
SVG = f"data:image/svg+xml;utf8,<svg xmlns='{SVG_NS}' viewBox='0 0 64 64'><circle cx='32' cy='32' r='30' fill='%231e293b' stroke='%2338bdf8' stroke-width='3'/><text x='32' y='40' font-size='26' text-anchor='middle' fill='%23fff'>⚽</text></svg>"

cards = ""
for ev in all_m:
    st = f'<div class="live">● مباشر ({html.escape(ev["clock"])})</div>' if ev["state"] == "in" else ('<div style="color:#94a3b8;font-size:16px;margin-top:4px;">انتهت</div>' if ev["state"] == "post" else '<div class="upcoming">قادمة</div>')
    cards += f'''<div class="match-card" style="display:flex;" data-day="{ev['day']}" data-state="{ev['state']}" data-title="{html.escape(ev['h_name']+' × '+ev['a_name'])}" data-channels="{html.escape(json.dumps(ev['channels'], ensure_ascii=False))}" tabindex="0" onclick="openModal(this)"><div class="teams"><div class="team home"><span>{html.escape(ev['h_name'])}</span><img src="{html.escape(ev['h_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"></div><div class="center-col"><div class="league-top">{html.escape(ev['league'])}</div><div class="score-box"><div class="date-tag">{ev['date']}</div><div class="score">{html.escape(ev['score'])}</div>{st}</div></div><div class="team away"><img src="{html.escape(ev['a_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"><span>{html.escape(ev['a_name'])}</span></div></div></div>'''

print("Arabic Counts -> Today:", len(today_m), "Tomorrow:", len(tom_m))
if len(all_m) > 0:
    with open("template.html", "r", encoding="utf-8") as f:
        tpl = f.read()
    out = tpl.replace("__TIME__", now.strftime("%H:%M")).replace("__LIVE_COUNT__", str(sum(1 for m in all_m if m["state"]=="in"))).replace("__TODAY_COUNT__", str(len(today_m))).replace("__TOM_COUNT__", str(len(tom_m))).replace("__CARDS__", cards)
    with open("matches.html", "w", encoding="utf-8") as f:
        f.write(out)
