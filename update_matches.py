import urllib.request
import json
import html
from datetime import datetime, timedelta, timezone

HOST = "https://" + "site.api." + "espn.com"
PATH = "/apis/site/v2/sports/soccer/"

LEAGUES = [
    ("alg.1", "الرابطة الجزائرية", "ENTV"),
    ("eng.1", "الدوري الإنجليزي", "beIN Sports 1"),
    ("esp.1", "الدوري الإسباني", "beIN Sports 3"),
    ("ita.1", "الدوري الإيطالي", "AD Sports"),
    ("fra.1", "الدوري الفرنسي", "beIN Sports 4"),
    ("ger.1", "الدوري الألماني", "beIN Sports 5"),
    ("uefa.champions", "أبطال أوروبا", "beIN Sports 1"),
    ("caf.champions", "أبطال أفريقيا", "beIN Sports 6"),
    ("ksa.1", "الدوري السعودي", "SSC"),
    ("mar.1", "الدوري المغربي", "Arryadia"),
    ("egy.1", "الدوري المصري", "OnTime Sports")
]

gmt1 = timezone(timedelta(hours=1))
now_gmt1 = datetime.now(gmt1)
seen_ids = set()
matches = []

for code, league_name, channel in LEAGUES:
    try:
        url = f"{HOST}{PATH}{code}/scoreboard"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            for ev in data.get("events", []):
                ev_id = ev.get("id")
                if ev_id in seen_ids:
                    continue
                seen_ids.add(ev_id)
                ev_dt = datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(gmt1)
                state = ev["status"]["type"]["state"]
                comp = ev["competitions"][0]
                c0, c1 = comp["competitors"][0], comp["competitors"][1]
                home = c0 if c0["homeAway"] == "home" else c1
                away = c0 if c0["homeAway"] == "away" else c1

                matches.append({
                    "ts": ev_dt.timestamp(),
                    "league": league_name,
                    "channel": channel,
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

# ترتيب: المباشر أولاً ثم القادمة ثم المنتهية
order = {"in": 1, "pre": 2, "post": 3}
matches.sort(key=lambda x: (order.get(x["state"], 4), x["ts"]))

cards_html = ""
if not matches:
    cards_html = '<p style="text-align:center; padding:30px; color:#94a3b8;">لا توجد مباريات متاحة حالياً.</p>'
else:
    for ev in matches:
        is_live = (ev["state"] == "in")
        is_post = (ev["state"] == "post")
        score_text = f'{ev["home_score"]} - {ev["away_score"]}' if (is_live or is_post) else ev["time"]
        
        if is_live:
            status_html = f'<div class="live">● مباشر ({html.escape(ev["clock"])})</div>'
        elif is_post:
            status_html = '<div class="finished">انتهت</div>'
        else:
            status_html = '<div class="upcoming">قادمة</div>'

        cards_html += f'''
        <div class="match-card" data-state="{ev['state']}" tabindex="0" onclick="searchInApp('{ev['channel']}')">
            <div class="meta">
                <div>🏆 {html.escape(ev['league'])}</div>
                <div class="channel">📺 {html.escape(ev['channel'])}</div>
            </div>
            <div class="teams">
                <div class="team home"><span>{html.escape(ev['home_name'])}</span><img src="{html.escape(ev['home_logo'])}"></div>
                <div class="score-box"><div class="date-tag">{ev['date']}</div><div class="score">{score_text}</div>{status_html}</div>
                <div class="team away"><img src="{html.escape(ev['away_logo'])}"><span>{html.escape(ev['away_name'])}</span></div>
            </div>
            <button class="btn-watch">مشاهدة ▶</button>
        </div>'''

html_template = f'''<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="refresh" content="120">
    <title>جدول المباريات (GMT+1)</title>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: sans-serif; }}
        body {{ background-color: #0b0f19; color: #ffffff; padding: 12px; }}
        .header {{
            display: flex; justify-content: space-between; align-items: center;
            background: #151c2c; padding: 12px 16px; border-radius: 10px;
            margin-bottom: 12px; border: 1px solid #232d42;
        }}
        .header h2 {{ font-size: 18px; color: #38bdf8; }}
        .tabs {{ display: flex; gap: 6px; }}
        .tab-btn {{
            background: #0f172a; color: #94a3b8; border: 2px solid #232d42;
            padding: 6px 14px; border-radius: 8px; font-weight: bold; font-size: 13px; cursor: pointer;
        }}
        .tab-btn.active, .tab-btn:focus {{
            background: #e50914; color: #ffffff; border-color: #e50914; outline: none;
        }}
        .match-card {{
            background: #151c2c; border: 2px solid #232d42; border-radius: 10px;
            padding: 12px 14px; margin-bottom: 8px; display: flex;
            align-items: center; justify-content: space-between; cursor: pointer;
        }}
        .match-card:focus, .match-card:hover {{ border-color: #e50914; background: #1e293b; outline: none; }}
        .meta {{ width: 26%; font-size: 12px; color: #94a3b8; }}
        .channel {{ display: inline-block; background: #0f172a; color: #38bdf8; padding: 3px 8px; border-radius: 5px; margin-top: 5px; font-weight: bold; }}
        .teams {{ width: 54%; display: flex; align-items: center; justify-content: center; gap: 10px; }}
        .team {{ width: 42%; display: flex; align-items: center; gap: 8px; font-weight: bold; font-size: 14px; }}
        .team.home {{ justify-content: flex-end; text-align: left; }}
        .team.away {{ justify-content: flex-start; text-align: right; }}
        .team img {{ width: 28px; height: 28px; object-fit: contain; }}
        .score-box {{ background: #0b0f19; padding: 6px 10px; border-radius: 6px; text-align: center; min-width: 80px; }}
        .score {{ font-size: 15px; font-weight: bold; }}
        .date-tag {{ font-size: 10px; color: #94a3b8; margin-bottom: 2px; }}
        .live {{ color: #ef4444; font-size: 11px; font-weight: bold; }}
        .upcoming {{ color: #22c55e; font-size: 11px; }}
        .finished {{ color: #64748b; font-size: 11px; }}
        .btn-watch {{ background: #e50914; color: #fff; border: none; padding: 8px 12px; border-radius: 6px; font-weight: bold; font-size: 13px; }}
    </style>
</head>
<body>

<div class="header">
    <h2>⚽ جدول المباريات (تحديث {now_gmt1.strftime('%H:%M')})</h2>
    <div class="tabs">
        <button class="tab-btn active" onclick="filterCards('all', this)">الكل</button>
        <button class="tab-btn" onclick="filterCards('in', this)">مباشر</button>
        <button class="tab-btn" onclick="filterCards('pre', this)">القادمة</button>
    </div>
</div>

<div id="matches-container">
    {cards_html}
</div>

<script>
function filterCards(state, btn) {{
    var btns = document.querySelectorAll('.tab-btn');
    for (var i = 0; i < btns.length; i++) btns[i].classList.remove('active');
    btn.classList.add('active');
    var cards = document.querySelectorAll('.match-card');
    for (var i = 0; i < cards.length; i++) {{
        cards[i].style.display = (state === 'all' || cards[i].getAttribute('data-state') === state) ? 'flex' : 'none';
    }}
}}
function searchInApp(ch) {{
    var q = ch.split(' ')[0];
    for (var k in window) {{
        try {{
            if (window[k] && typeof window[k].showToast === 'function') {{
                window[k].showToast(q);
                return;
            }}
        }} catch (e) {{}}
    }}
}}
</script>
</body>
</html>'''

with open("matches.html", "w", encoding="utf-8") as f:
    f.write(html_template)
