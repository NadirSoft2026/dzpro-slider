import urllib.request
import json
import html
from datetime import datetime, timedelta, timezone

HOST = "https://site.api." + "espn" + ".com"
PATH = "/apis/site/v2/sports/soccer/"

LEAGUES = [
    ("alg.1", "الرابطة الجزائرية", ["ENTV الأرضية (Nilesat 7°W / IPTV)", "القناة الشبابية TV6 (Nilesat 7°W / IPTV)"]),
    ("eng.1", "الدوري الإنجليزي", ["beIN Sports HD 1 (Nilesat 7°W / Es'hailSat 26°E / IPTV)", "Sport 1 / Sport 2 (Amos 4°W / IPTV)", "Canal+ Sport PL (Hotbird 13°E / IPTV)", "DAZN 1 PT (Hispasat 30°W / IPTV)"]),
    ("esp.1", "الدوري الإسباني", ["beIN Sports HD 3 (Nilesat 7°W / Es'hailSat 26°E / IPTV)", "ONE Sport (Amos 4°W / IPTV)", "Eleven Sports 1 (Hotbird 13°E / IPTV)", "Movistar / DAZN (Astra 19.2°E / Hispasat 30°W)"]),
    ("ita.1", "الدوري الإيطالي", ["AD Sports Premium 1 (Nilesat 7°W / IPTV)", "ONE 2 Sport (Amos 4°W / IPTV)", "Sky Calcio / Eleven (Hotbird 13°E / IPTV)", "Sport TV (Hispasat 30°W / IPTV)"]),
    ("fra.1", "الدوري الفرنسي", ["beIN Sports HD 4 (Nilesat 7°W / Es'hailSat 26°E / IPTV)", "5 Sport (Amos 4°W / IPTV)", "Eleven Sports PL (Hotbird 13°E / IPTV)", "Canal+ / DAZN FR (Astra 19.2°E / IPTV)"]),
    ("ger.1", "الدوري الألماني", ["beIN Sports HD 5 (Nilesat 7°W / Es'hailSat 26°E / IPTV)", "Sport 1 / Sport 2 (Amos 4°W / IPTV)", "Sky Bundesliga (Astra 19.2°E / Thor 0.8°W)"]),
    ("ned.1", "الدوري الهولندي", ["beIN Sports (Nilesat 7°W / IPTV)", "ESPN NL (Astra 23.5°E / IPTV)"]),
    ("uefa.champions", "دوري أبطال أوروبا", ["beIN Sports HD 1 / 2 (Nilesat 7°W / Es'hailSat 26°E / IPTV)", "Canal+ / Polsat (Hotbird 13°E / Astra 19.2°E)", "Sport TV 1 (Hispasat 30°W / Amos 4°W)"]),
    ("uefa.europa", "الدوري الأوروبي", ["beIN Sports HD 1 / 2 (Nilesat 7°W / Es'hailSat 26°E / IPTV)", "Polsat Sport (Hotbird 13°E / Astra 19.2°E)"]),
    ("caf.champions", "دوري أبطال أفريقيا", ["beIN Sports HD 6 (Nilesat 7°W / Es'hailSat 26°E / IPTV)"]),
    ("ksa.1", "الدوري السعودي", ["SSC 1 HD (Badr 26°E عرب سات / IPTV)", "Sport 1 (Amos 4°W / IPTV)"]),
    ("qat.1", "الدوري القطري", ["الكأس Alkass One (Nilesat 7°W / Es'hailSat 26°E / IPTV)"]),
    ("mar.1", "الدوري المغربي", ["الرياضية Arryadia (Nilesat 7°W / Hotbird 13°E / IPTV)"]),
    ("egy.1", "الدوري المصري", ["OnTime Sports 1 (Nilesat 7°W / IPTV)"])
]

gmt1 = timezone(timedelta(hours=1))
now_gmt1 = datetime.now(gmt1)
today_fmt = now_gmt1.strftime("%Y%m%d")
tomorrow_fmt = (now_gmt1 + timedelta(days=1)).strftime("%Y%m%d")
dates_range = f"{today_fmt}-{tomorrow_fmt}"

seen_ids = set()
matches = []

for code, league_name, default_channels in LEAGUES:
    try:
        url = f"{HOST}{PATH}{code}/scoreboard?dates={dates_range}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            for ev in data.get("events", []):
                ev_id = ev.get("id")
                if ev_id in seen_ids:
                    continue
                state = ev["status"]["type"]["state"]
                if state == "post":
                    continue
                seen_ids.add(ev_id)

                ev_dt = datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(gmt1)
                comp = ev["competitions"][0]
                c0, c1 = comp["competitors"][0], comp["competitors"][1]
                home = c0 if c0["homeAway"] == "home" else c1
                away = c0 if c0["homeAway"] == "away" else c1

                channels_guide = [f"🛰️ {d}" for d in default_channels]
                for b in comp.get("broadcasts", []):
                    for name in b.get("names", []):
                        if name and len(channels_guide) < 7:
                            channels_guide.append(f"📺 {name} (بث عالمي / IPTV)")

                matches.append({
                    "ts": ev_dt.timestamp(),
                    "code": code,
                    "league": league_name,
                    "channels": channels_guide,
                    "date": ev_dt.strftime("%d/%m"),
                    "time": ev_dt.strftime("%H:%M"),
                    "state": state,
                    "clock": ev["status"].get("displayClock", ""),
                    "home_name": home["team"]["shortDisplayName"],
                    "home_logo": home["team"].get("logo", "").replace("https://", "http://"),
                    "home_score": home.get("score", "0"),
                    "away_name": away["team"]["shortDisplayName"],
                    "away_logo": away["team"].get("logo", "").replace("https://", "http://"),
                    "away_score": away.get("score", "0")
                })
    except Exception:
        pass
order = {"in": 1, "pre": 2}
matches.sort(key=lambda x: (order.get(x["state"], 3), x["ts"]))

avail_codes = {m["code"] for m in matches}
first_tab = next((c for c, _, _ in LEAGUES if c in avail_codes), LEAGUES[0][0])

btns_html = '<button class="tab-btn live-tab" tabindex="0" onclick="filterLeague(\'live\', this)">● مباشر</button>\n'
for code, name, _ in LEAGUES:
    cls = " active" if code == first_tab else ""
    btns_html += f'<button class="tab-btn{cls}" tabindex="0" onclick="filterLeague(\'{code}\', this)">{html.escape(name)}</button>\n'

SVG = "data:image/svg+xml;utf8,<svg xmlns='http://w3.org' viewBox='0 0 64 64'><circle cx='32' cy='32' r='30' fill='%231e293b' stroke='%2338bdf8' stroke-width='3'/><text x='32' y='40' font-size='26' text-anchor='middle' fill='%23fff'>⚽</text></svg>"

cards_html = ""
for ev in matches:
    is_live = (ev["state"] == "in")
    score_txt = f'{ev["home_score"]} - {ev["away_score"]}' if is_live else ev["time"]
    st_html = f'<div class="live">● مباشر ({html.escape(ev["clock"])})</div>' if is_live else '<div class="upcoming">قادمة</div>'
    ch_json = html.escape(json.dumps(ev["channels"], ensure_ascii=False))
    title = html.escape(f"{ev['home_name']} × {ev['away_name']}")
    disp = "flex" if ev["code"] == first_tab else "none"
    hl = html.escape(ev["home_logo"]) if ev["home_logo"] else SVG
    al = html.escape(ev["away_logo"]) if ev["away_logo"] else SVG

    cards_html += f'''
    <div class="match-card" style="display:{disp};" data-league="{ev['code']}" data-state="{ev['state']}" data-title="{title}" data-channels="{ch_json}" tabindex="0" onclick="openChannelsModal(this)">
        <div class="teams">
            <div class="team home"><span>{html.escape(ev['home_name'])}</span><img src="{hl}" onerror="this.onerror=null;this.src='{SVG}';"></div>
            <div class="center-col">
                <div class="league-top">{html.escape(ev['league'])}</div>
                <div class="score-box"><div class="date-tag">{ev['date']}</div><div class="score">{score_txt}</div>{st_html}</div>
            </div>
            <div class="team away"><img src="{al}" onerror="this.onerror=null;this.src='{SVG}';"><span>{html.escape(ev['away_name'])}</span></div>
        </div>
    </div>'''

html_template = f'''<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">
    <meta http-equiv="refresh" content="90">
    <title>جدول المباريات (GMT+1)</title>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: sans-serif; }}
        body {{ background: #080b12; color: #fff; padding: 18px; }}
        .top-header {{ display: flex; justify-content: center; align-items: center; gap: 15px; margin-bottom: 14px; }}
        .top-header h1 {{ font-size: 24px; color: #38bdf8; }}
        .update-time {{ font-size: 16px; color: #94a3b8; background: #151c2c; padding: 6px 14px; border-radius: 8px; }}
        .leagues-bar {{ display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; background: #111827; padding: 14px; border-radius: 14px; margin-bottom: 18px; }}
        .tab-btn {{ background: #1e293b; color: #e2e8f0; border: 3px solid transparent; padding: 10px 16px; border-radius: 10px; font-weight: bold; font-size: 17px; cursor: pointer; }}
        .tab-btn.live-tab {{ color: #fca5a5; }}
        .tab-btn.active {{ background: #e50914; color: #fff; border-color: #ff4d57; }}
        .tab-btn:focus, .tab-btn:hover {{ border-color: #38bdf8; outline: none; }}
        .match-card {{ background: #131b2e; border: 4px solid #1e293b; border-radius: 16px; padding: 18px 24px; margin: 0 auto 14px auto; max-width: 980px; align-items: center; justify-content: center; cursor: pointer; }}
        .match-card:focus, .match-card:hover {{ border-color: #ff1e2d; background: #26121b; outline: none; }}
        .teams {{ width: 100%; display: flex; align-items: center; justify-content: center; gap: 22px; }}
        .team {{ width: 38%; display: flex; align-items: center; gap: 16px; font-weight: bold; font-size: 23px; }}
        .team.home {{ justify-content: flex-end; text-align: left; }}
        .team.away {{ justify-content: flex-start; text-align: right; }}
        .team img {{ width: 62px; height: 62px; object-fit: contain; }}
        .center-col {{ display: flex; flex-direction: column; align-items: center; min-width: 185px; gap: 6px; }}
        .league-top {{ font-size: 14px; font-weight: bold; color: #38bdf8; background: #0f172a; padding: 4px 14px; border-radius: 20px; }}
        .score-box {{ background: #080b12; padding: 10px 22px; border-radius: 12px; text-align: center; width: 100%; border: 2px solid #1e293b; }}
        .date-tag {{ font-size: 13px; color: #94a3b8; }}
        .score {{ font-size: 26px; font-weight: bold; }}
        .live {{ color: #ff4757; font-size: 16px; font-weight: bold; margin-top: 4px; }}
        .upcoming {{ color: #2ed573; font-size: 16px; font-weight: bold; margin-top: 4px; }}
        .modal-overlay {{ display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.88); z-index: 999; align-items: center; justify-content: center; padding: 20px; }}
        .modal-box {{ background: #131b2e; border: 3px solid #38bdf8; border-radius: 16px; width: 100%; max-width: 680px; padding: 24px; text-align: center; }}
        .modal-title {{ font-size: 24px; margin-bottom: 6px; font-weight: bold; }}
        .modal-sub {{ font-size: 17px; color: #38bdf8; margin-bottom: 18px; font-weight: bold; }}
        .channels-list {{ display: flex; flex-direction: column; gap: 10px; max-height: 58vh; overflow-y: auto; }}
        .ch-item {{ background: #1e293b; border: 2px solid #334155; padding: 13px 18px; border-radius: 12px; font-size: 18px; font-weight: bold; text-align: right; }}
        .close-btn {{ margin-top: 18px; background: #e50914; color: #fff; border: 3px solid #ff4d57; padding: 12px 24px; border-radius: 10px; font-size: 19px; font-weight: bold; width: 100%; cursor: pointer; }}
        .close-btn:focus {{ outline: none; background: #ff1e2d; }}
    </style>
</head>
<body>
<div class="top-header">
    <h1>⚽ دليل المباريات المباشرة والقادمة</h1>
    <div class="update-time">تحديث: {now_gmt1.strftime('%H:%M')} (GMT+1)</div>
</div>
<div class="leagues-bar">{btns_html}</div>
<div id="matches-container">
    <p id="empty-msg" style="display:none; text-align:center; padding:40px; font-size:20px; color:#94a3b8;">لا توجد مباريات مجدولة في هذا القسم اليوم أو غداً.</p>
    {cards_html}
</div>
<div class="modal-overlay" id="channels-modal" onclick="closeChannelsModal()">
    <div class="modal-box" onclick="event.stopPropagation()">
        <div class="modal-title" id="modal-match-title"></div>
        <div class="modal-sub">📡 القنوات الناقلة والأقمار الصناعية / IPTV:</div>
        <div class="channels-list" id="modal-channels-list"></div>
        <button class="close-btn" id="modal-close-btn" tabindex="0" onclick="closeChannelsModal()">إغلاق والعودة للمباريات ✖</button>
    </div>
</div>
<script>
var lastCard = null;
function filterLeague(key, btn) {{
    var btns = document.querySelectorAll('.tab-btn');
    for (var i = 0; i < btns.length; i++) btns[i].classList.remove('active');
    btn.classList.add('active');
    var cards = document.querySelectorAll('.match-card'), count = 0;
    for (var i = 0; i < cards.length; i++) {{
        var show = (key === 'live') ? (cards[i].getAttribute('data-state') === 'in') : (cards[i].getAttribute('data-league') === key);
        cards[i].style.display = show ? 'flex' : 'none';
        if (show) count++;
    }}
    document.getElementById('empty-msg').style.display = (count === 0) ? 'block' : 'none';
}}
function openChannelsModal(el) {{
    lastCard = el;
    document.getElementById('modal-match-title').innerText = el.getAttribute('data-title');
    var list = JSON.parse(el.getAttribute('data-channels') || '[]'), box = document.getElementById('modal-channels-list');
    box.innerHTML = '';
    for (var i = 0; i < list.length; i++) {{
        var d = document.createElement('div');
        d.className = 'ch-item';
        d.innerText = list[i];
        box.appendChild(d);
    }}
    document.getElementById('channels-modal').style.display = 'flex';
    document.getElementById('modal-close-btn').focus();
}}
function closeChannelsModal() {{
    document.getElementById('channels-modal').style.display = 'none';
    if (lastCard) lastCard.focus();
}}
window.onload = function() {{ var b = document.querySelector('.tab-btn.active'); if (b) b.click(); }};
</script>
</body>
</html>'''

if len(matches) > 0:
    with open("matches.html", "w", encoding="utf-8") as f:
        f.write(html_template)
    print(f"Saved {len(matches)} matches successfully.")
else:
    print("No matches fetched, keeping previous file.")
