import urllib.request, json, html
from datetime import datetime, timedelta, timezone

gmt1 = timezone(timedelta(hours=1))
now = datetime.now(gmt1)
tom = now + timedelta(days=1)

today_str = now.strftime("%Y%m%d")
tom_str = tom.strftime("%Y%m%d")

LEAGUES = [
    ("alg.1", "الرابطة الجزائرية"), ("eng.1", "الدوري الإنجليزي"),
    ("eng.2", "دوري الدرجة الأولى الإنجليزي"), ("esp.1", "الدوري الإسباني"),
    ("ita.1", "الدوري الإيطالي"), ("fra.1", "الدوري الفرنسي"),
    ("ger.1", "الدوري الألماني"), ("ned.1", "الدوري الهولندي"),
    ("por.1", "الدوري البرتغالي"), ("sco.1", "الدوري الأسكتلندي"),
    ("uefa.champions", "دوري أبطال أوروبا"), ("uefa.europa", "الدوري الأوروبي"),
    ("caf.champions", "دوري أبطال أفريقيا"), ("afc.champions", "دوري أبطال آسيا"),
    ("ksa.1", "الدوري السعودي"), ("qat.1", "الدوري القطري"),
    ("mar.1", "الدوري المغربي"), ("tun.1", "الدوري التونسي"),
    ("egy.1", "الدوري المصري"), ("fifa.friendly", "مباراة ودية دولية")
]

SATS = [
    "📡 beIN Sports / ENTV / SSC (Nilesat 7°W / Es'hailSat 26°E / Badr 26°E)",
    "🛰️ Canal+ / Sky / DAZN / Eleven (Astra 19.2°E / Hotbird 13°E / Hispasat 30°W)",
    "📺 Sport 1 / 5 Sport / Digi Sport (Amos 4°W / Thor 0.8°W / IPTV)"
]
all_m, seen = [], set()
HOST = "https://site.api." + "espn" + ".com"

for code, title in LEAGUES:
    for d_str, d_key, d_lbl in [(today_str, "today", now.strftime("%d/%m")), (tom_str, "tomorrow", tom.strftime("%d/%m"))]:
        try:
            url = f"{HOST}/apis/site/v2/sports/soccer/{code}/scoreboard?dates={d_str}"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as r:
                data = json.loads(r.read().decode("utf-8"))
                for ev in data.get("events", []):
                    uid = f"{ev['id']}_{d_key}"
                    if uid in seen: continue
                    seen.add(uid)
                    dt = datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(gmt1)
                    st = ev["status"]["type"]["state"]
                    comp = ev["competitions"][0]
                    c0, c1 = comp["competitors"][0], comp["competitors"][1]
                    home = c0 if c0["homeAway"] == "home" else c1
                    away = c0 if c0["homeAway"] == "away" else c1
                    sc = f"{home.get('score','0')} - {away.get('score','0')}" if st in ("in", "post") else dt.strftime("%H:%M")
                    clk = "انتهت" if st == "post" else ev["status"].get("displayClock", "")
                    all_m.append({
                        "day": d_key, "league": title, "state": st, "date": d_lbl,
                        "score": sc, "clock": clk, "ts": dt.timestamp(),
                        "h_name": home["team"]["shortDisplayName"],
                        "h_logo": home["team"].get("logo", "").replace("https://", "http://"),
                        "a_name": away["team"]["shortDisplayName"],
                        "a_logo": away["team"].get("logo", "").replace("https://", "http://"),
                        "channels": SATS
                    })
        except Exception:
            pass

all_m.sort(key=lambda x: (1 if x["state"] == "in" else (2 if x["state"] == "pre" else 3), x["ts"]))

SVG = "data:image/svg+xml;utf8,<svg xmlns='http://w3.org' viewBox='0 0 64 64'><circle cx='32' cy='32' r='30' fill='%231e293b' stroke='%2338bdf8' stroke-width='3'/><text x='32' y='40' font-size='26' text-anchor='middle' fill='%23fff'>⚽</text></svg>"
cards = ""
for ev in all_m:
    st_h = f'<div class="live">● مباشر ({html.escape(ev["clock"])})</div>' if ev["state"] == "in" else ('<div style="color:#94a3b8;font-size:16px;margin-top:4px;">انتهت</div>' if ev["state"] == "post" else '<div class="upcoming">قادمة</div>')
    cards += f'''<div class="match-card" style="display:flex;" data-day="{ev['day']}" data-state="{ev['state']}" data-title="{html.escape(ev['h_name']+' × '+ev['a_name'])}" data-channels="{html.escape(json.dumps(ev['channels'], ensure_ascii=False))}" tabindex="0" onclick="openModal(this)"><div class="teams"><div class="team home"><span>{html.escape(ev['h_name'])}</span><img src="{html.escape(ev['h_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"></div><div class="center-col"><div class="league-top">{html.escape(ev['league'])}</div><div class="score-box"><div class="date-tag">{ev['date']}</div><div class="score">{html.escape(ev['score'])}</div>{st_h}</div></div><div class="team away"><img src="{html.escape(ev['a_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"><span>{html.escape(ev['a_name'])}</span></div></div></div>'''

if len(all_m) > 0:
    with open("template.html", "r", encoding="utf-8") as f: tpl = f.read()
    out = tpl.replace("__TIME__", now.strftime("%H:%M")).replace("__LIVE_COUNT__", str(sum(1 for m in all_m if m["state"]=="in"))).replace("__TODAY_COUNT__", str(sum(1 for m in all_m if m["day"]=="today"))).replace("__TOM_COUNT__", str(sum(1 for m in all_m if m["day"]=="tomorrow"))).replace("__CARDS__", cards)
    with open("matches.html", "w", encoding="utf-8") as f: f.write(out)
    print("Saved:", len(all_m))
