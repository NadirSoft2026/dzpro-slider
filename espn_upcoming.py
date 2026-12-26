import urllib.request, json, html
from datetime import datetime, timedelta, timezone

gmt1 = timezone(timedelta(hours=1))
now_gmt1 = datetime.now(gmt1)
tom_str = (now_gmt1 + timedelta(days=1)).strftime("%Y%m%d")
aft_str = (now_gmt1 + timedelta(days=2)).strftime("%Y%m%d")
dates_param = f"{tom_str}-{aft_str}"

LEAGUES = [
    ("alg.1", "alg", "الرابطة الجزائرية"), ("eng.1", "eng", "الدوري الإنجليزي"),
    ("esp.1", "esp", "الدوري الإسباني"), ("ita.1", "ita", "الدوري الإيطالي"),
    ("fra.1", "fra", "الدوري الفرنسي"), ("ger.1", "ger", "الدوري الألماني"),
    ("ned.1", "ned", "الدوري الهولندي"), ("uefa.champions", "ucl", "دوري أبطال أوروبا"),
    ("uefa.europa", "uel", "الدوري الأوروبي"), ("caf.champions", "caf", "دوري أبطال أفريقيا"),
    ("ksa.1", "ksa", "الدوري السعودي"), ("qat.1", "qat", "الدوري القطري"),
    ("mar.1", "mar", "الدوري المغربي"), ("egy.1", "egy", "الدوري المصري")
]

def get_sats(code):
    m = {
        "alg": ["ENTV الأرضية / السادسة (Nilesat 7°W / IPTV)"],
        "eng": ["beIN Sports HD 1 (Nilesat 7°W / Es'hailSat 26°E)", "Sport 1 / 2 (Amos 4°W)", "Canal+ PL (Hotbird 13°E)", "DAZN 1 PT (Hispasat 30°W)"],
        "esp": ["beIN Sports HD 3 (Nilesat 7°W / Es'hailSat 26°E)", "ONE Sport (Amos 4°W)", "Eleven Sports 1 (Hotbird 13°E)", "Movistar / DAZN (Astra 19.2°E)"],
        "ita": ["AD Sports Premium 1 (Nilesat 7°W)", "ONE 2 Sport (Amos 4°W)", "Sky Calcio (Hotbird 13°E)", "Sport TV (Hispasat 30°W)"],
        "fra": ["beIN Sports HD 4 (Nilesat 7°W / Es'hailSat 26°E)", "5 Sport (Amos 4°W)", "Canal+ / DAZN FR (Astra 19.2°E)"],
        "ger": ["beIN Sports HD 5 (Nilesat 7°W / Es'hailSat 26°E)", "Sport 1 / 2 (Amos 4°W)", "Sky Bundesliga (Astra 19.2°E)"],
        "ucl": ["beIN Sports HD 1 / 2 (Nilesat 7°W / Es'hailSat 26°E)", "5 Sport (Amos 4°W)", "Canal+ / Polsat (Hotbird 13°E / Astra 19.2°E)"],
        "ksa": ["SSC 1 HD (Badr 26°E عرب سات / IPTV)", "Sport 1 (Amos 4°W)"]
    }
    return ["🎙️ المعلق العربي: يُحدد يوم المباراة"] + [f"🛰️ {x}" for x in m.get(code, ["beIN Sports / قنوات IPTV الرياضية"])]

matches, seen = [], set()
HOST = "https://site.api." + "espn.com"

for e_code, t_code, title in LEAGUES:
    try:
        url = f"{HOST}/apis/site/v2/sports/soccer/{e_code}/scoreboard?dates={dates_param}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            for ev in data.get("events", []):
                if ev["id"] in seen: continue
                if ev["status"]["type"]["state"] == "post": continue
                seen.add(ev["id"])
                dt = datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(gmt1)
                comp = ev["competitions"][0]
                c0, c1 = comp["competitors"][0], comp["competitors"][1]
                home = c0 if c0["homeAway"] == "home" else c1
                away = c0 if c0["homeAway"] == "away" else c1
                matches.append({
                    "ts": dt.timestamp(), "code": t_code, "league": title,
                    "date": dt.strftime("%d/%m"), "time": dt.strftime("%H:%M"),
                    "h_name": home["team"]["shortDisplayName"],
                    "h_logo": home["team"].get("logo", "").replace("https://", "http://"),
                    "a_name": away["team"]["shortDisplayName"],
                    "a_logo": away["team"].get("logo", "").replace("https://", "http://"),
                    "channels": get_sats(t_code)
                })
    except Exception as e:
        print("ESPN error:", e)

matches.sort(key=lambda x: x["ts"])
avail = {m["code"] for m in matches}
first_tab = next((t for _, t, _ in LEAGUES if t in avail), "eng")

btns = '<a href="matches.html" class="tab-btn" style="background:#0284c7; color:#fff; text-decoration:none;">⬅ مباريات اليوم</a>\n'
for _, t_code, name in LEAGUES:
    cls = " active" if t_code == first_tab else ""
    btns += f'<button class="tab-btn{cls}" tabindex="0" onclick="filterLeague(\'{t_code}\', this)">{html.escape(name)}</button>\n'

SVG = "data:image/svg+xml;utf8,<svg xmlns='http://w3.org' viewBox='0 0 64 64'><circle cx='32' cy='32' r='30' fill='%231e293b' stroke='%2338bdf8' stroke-width='3'/><text x='32' y='40' font-size='26' text-anchor='middle' fill='%23fff'>⚽</text></svg>"
cards = ""
for ev in matches:
    disp = "flex" if ev["code"] == first_tab else "none"
    cards += f'''<div class="match-card" style="display:{disp};" data-league="{ev['code']}" data-state="pre" data-title="{html.escape(ev['h_name'] + ' × ' + ev['a_name'])}" data-channels="{html.escape(json.dumps(ev['channels'], ensure_ascii=False))}" tabindex="0" onclick="openModal(this)"><div class="teams"><div class="team home"><span>{html.escape(ev['h_name'])}</span><img src="{html.escape(ev['h_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"></div><div class="center-col"><div class="league-top">{html.escape(ev['league'])}</div><div class="score-box"><div class="date-tag">{ev['date']}</div><div class="score">{ev['time']}</div><div class="upcoming">قادمة</div></div></div><div class="team away"><img src="{html.escape(ev['a_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"><span>{html.escape(ev['a_name'])}</span></div></div></div>'''

if len(matches) > 0:
    with open("template.html", "r", encoding="utf-8") as f:
        tpl = f.read()
    out = tpl.replace("__TIME__", now_gmt1.strftime("%H:%M") + " (القادمة)").replace("__BUTTONS__", btns).replace("__CARDS__", cards)
    with open("upcoming.html", "w", encoding="utf-8") as f:
        f.write(out)
    print("ESPN upcoming updated:", len(matches))
