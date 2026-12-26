import urllib.request
import json
import html
from datetime import datetime, timedelta, timezone

HOST = "https://" + "site.api." + "espn.com"
PATH = "/apis/site/v2/sports/soccer/"

LEAGUES = [
    ("alg.1", "الرابطة الجزائرية", "ENTV"),
    ("eng.1", "الإنجليزي", "beIN Sports 1"),
    ("esp.1", "الإسباني", "beIN Sports 3"),
    ("ita.1", "الإيطالي", "AD Sports"),
    ("fra.1", "الفرنسي", "beIN Sports 4"),
    ("ger.1", "الألماني", "beIN Sports 5"),
    ("uefa.champions", "أبطال أوروبا", "beIN Sports 1"),
    ("caf.champions", "أبطال أفريقيا", "beIN Sports 6"),
    ("ksa.1", "السعودي", "SSC"),
    ("mar.1", "المغربي", "Arryadia"),
    ("egy.1", "المصري", "OnTime Sports")
]

gmt1 = timezone(timedelta(hours=1))
now_gmt1 = datetime.now(gmt1)
seen_ids = set()
matches = []
active_leagues = {}

for code, league_name, fallback_channel in LEAGUES:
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
                active_leagues[code] = league_name

                ev_dt = datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(gmt1)
                state = ev["status"]["type"]["state"]
                comp = ev["competitions"][0]
                c0, c1 = comp["competitors"][0], comp["competitors"][1]
                home = c0 if c0["homeAway"] == "home" else c1
                away = c0 if c0["homeAway"] == "away" else c1

                # استخراج القناة الناقلة الرسمية من بيانات المباراة إن وجدت
                official_channels = []
                for b in comp.get("broadcasts", []):
                    for name in b.get("names", []):
                        if name and name not in official_channels:
                            official_channels.append(name)
                
                if not official_channels:
                    for gb in comp.get("geoBroadcasts", []):
                        media_name = gb.get("media", {}).get("shortName", "")
                        if media_name and media_name not in official_channels:
                            official_channels.append(media_name)

                channel_display = " / ".join(official_channels[:2]) if official_channels else fallback_channel

                matches.append({
                    "ts": ev_dt.timestamp(),
                    "code": code,
                    "league": league_name,
                    "channel": channel_display,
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

# بناء أزرار الدوريات المتاحة ديناميكياً
league_buttons_html = '''
    <button class="tab-btn active" tabindex="0" onclick="filterLeague('all', this)">الكل</button>
    <button class="tab-btn live-tab" tabindex="0" onclick="filterLeague('live', this)">● مباشر</button>
'''
for code, name, _ in LEAGUES:
    if code in active_leagues:
        league_buttons_html += f'<button class="tab-btn" tabindex="0" onclick="filterLeague(\'{code}\', this)">{html.escape(name)}</button>\n'

cards_html = ""
if not matches:
    cards_html = '<p style="text-align:center; padding:40px; font-size:22px; color:#94a3b8;">لا توجد مباريات متاحة حالياً.</p>'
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

        safe_channel = html.escape(ev["channel"]).replace("'", "\\'")

        cards_html += f'''
        <div class="match-card" data-league="{ev['code']}" data-state="{ev['state']}" tabindex="0" onclick="searchInApp('{safe_channel}')">
            <div class="meta">
                <div class="league-badge">🏆 {html.escape(ev['league'])}</div>
                <div class="channel">📺 {html.escape(ev['channel'])}</div>
            </div>
            <div class="teams">
                <div class="team home">
                    <span>{html.escape(ev['home_name'])}</span>
                    <img src="{html.escape(ev['home_logo'])}" alt="">
                </div>
                <div class="score-box">
                    <div class="date-tag">{ev['date']}</div>
                    <div class="score">{score_text}</div>
                    {status_html}
                </div>
                <div class="team away">
                    <img src="{html.escape(ev['away_logo'])}" alt="">
                    <span>{html.escape(ev['away_name'])}</span>
                </div>
            </div>
            <button class="btn-watch" tabindex="-1">مشاهدة ▶</button>
        </div>'''

html_template = f'''<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="refresh" content="120">
    <title>جدول المباريات المباشرة (GMT+1)</title>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, sans-serif; }}
        body {{ background-color: #080b12; color: #ffffff; padding: 18px; }}
        
        .top-header {{
            display: flex; justify-content: space-between; align-items: center;
            margin-bottom: 14px; padding: 0 5px;
        }}
        .top-header h1 {{ font-size: 24px; color: #38bdf8; }}
        .update-time {{ font-size: 16px; color: #94a3b8; background: #151c2c; padding: 6px 14px; border-radius: 8px; }}

        /* شريط أزرار الدوريات الكبير */
        .leagues-bar {{
            display: flex; flex-wrap: wrap; gap: 10px;
            background: #111827; padding: 14px; border-radius: 14px;
            margin-bottom: 18px; border: 1px solid #1f2937;
        }}
        .tab-btn {{
            background: #1e293b; color: #e2e8f0; border: 3px solid transparent;
            padding: 10px 18px; border-radius: 10px; font-weight: bold;
            font-size: 17px; cursor: pointer; transition: 0.15s;
        }}
        .tab-btn.live-tab {{ color: #fca5a5; }}
        .tab-btn.active {{
            background: #e50914; color: #ffffff; border-color: #ff4d57;
        }}
        .tab-btn:focus, .tab-btn:hover {{
            border-color: #38bdf8; transform: scale(1.05); outline: none;
        }}

        /* بطاقة المباراة بحجم تلفزيوني واضح عن بعد */
        .match-card {{
            background: #131b2e; border: 3px solid #1e293b; border-radius: 14px;
            padding: 18px 22px; margin-bottom: 14px; display: flex;
            align-items: center; justify-content: space-between; cursor: pointer;
            transition: 0.15s;
        }}
        .match-card:focus, .match-card:hover {{
            border-color: #ff2e3b; background: #1b2640; outline: none; transform: scale(1.015);
        }}

        .meta {{ width: 24%; display: flex; flex-direction: column; gap: 8px; }}
        .league-badge {{ font-size: 16px; color: #cbd5e1; font-weight: bold; }}
        .channel {{
            display: inline-block; background: #090d16; color: #38bdf8;
            padding: 6px 12px; border-radius: 8px; font-weight: bold; font-size: 16px;
            border: 1px solid #1e293b; width: fit-content;
        }}

        .teams {{ width: 58%; display: flex; align-items: center; justify-content: center; gap: 18px; }}
        .team {{ width: 42%; display: flex; align-items: center; gap: 14px; font-weight: bold; font-size: 20px; }}
        .team.home {{ justify-content: flex-end; text-align: left; }}
        .team.away {{ justify-content: flex-start; text-align: right; }}
        .team img {{ width: 52px; height: 52px; object-fit: contain; }}

        .score-box {{
            background: #080b12; padding: 10px 18px; border-radius: 12px;
            text-align: center; min-width: 120px; border: 1px solid #1e293b;
        }}
        .date-tag {{ font-size: 13px; color: #94a3b8; margin-bottom: 4px; }}
        .score {{ font-size: 24px; font-weight: bold; color: #ffffff; letter-spacing: 1px; }}
        .live {{ color: #ff4757; font-size: 15px; font-weight: bold; margin-top: 4px; }}
        .upcoming {{ color: #2ed573; font-size: 15px; font-weight: bold; margin-top: 4px; }}
        .finished {{ color: #94a3b8; font-size: 15px; margin-top: 4px; }}

        .btn-watch {{
            background: #e50914; color: #ffffff; border: none; padding: 14px 20px;
            border-radius: 10px; font-weight: bold; font-size: 18px;
        }}
    </style>
</head>
<body>

<div class="top-header">
    <h1>⚽ جدول المباريات المباشرة والقادمة</h1>
    <div class="update-time">تحديث: {now_gmt1.strftime('%H:%M')} (GMT+1)</div>
</div>

<div class="leagues-bar" id="leagues-bar">
    {league_buttons_html}
</div>

<div id="matches-container">
    {cards_html}
</div>

<script>
function filterLeague(filterKey, btn) {{
    var btns = document.querySelectorAll('.tab-btn');
    for (var i = 0; i < btns.length; i++) btns[i].classList.remove('active');
    btn.classList.add('active');

    var cards = document.querySelectorAll('.match-card');
    for (var i = 0; i < cards.length; i++) {{
        var card = cards[i];
        var lg = card.getAttribute('data-league');
        var st = card.getAttribute('data-state');

        if (filterKey === 'all') {{
            card.style.display = 'flex';
        }} else if (filterKey === 'live') {{
            card.style.display = (st === 'in') ? 'flex' : 'none';
        }} else {{
            card.style.display = (lg === filterKey) ? 'flex' : 'none';
        }}
    }}
}}

function searchInApp(ch) {{
    // أخذ اسم القناة الأولى قبل علامة / وتنظيفه للبحث في التطبيق
    var firstChannel = ch.split('/')[0].trim();
    var q = firstChannel.split(' ')[0];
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
