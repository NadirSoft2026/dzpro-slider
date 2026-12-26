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
    ("ned.1", "الهولندي", "beIN Sports"),
    ("uefa.champions", "أبطال أوروبا", "beIN Sports 1"),
    ("uefa.europa", "الدوري الأوروبي", "beIN Sports 2"),
    ("caf.champions", "أبطال أفريقيا", "beIN Sports 6"),
    ("ksa.1", "السعودي", "SSC"),
    ("qat.1", "القطري", "Alkass"),
    ("mar.1", "المغربي", "Arryadia"),
    ("egy.1", "المصري", "OnTime Sports")
]

ARABIC_IPTV_KEYWORDS = ["bein", "ssc", "alkass", "kass", "ad sports", "abu dhabi", "entv", "arryadia", "ontime", "on time", "dubai", "sharjah"]

gmt1 = timezone(timedelta(hours=1))
now_gmt1 = datetime.now(gmt1)
seen_ids = set()
matches = []
active_leagues = {}

def sort_channels(official_list, fallback_channel):
    arabic_chs = []
    other_chs = []
    for ch in official_list:
        ch_clean = ch.strip()
        if not ch_clean:
            continue
        is_ar = any(kw in ch_clean.lower() for kw in ARABIC_IPTV_KEYWORDS)
        if is_ar and ch_clean not in arabic_chs:
            arabic_chs.append(ch_clean)
        elif not is_ar and ch_clean not in other_chs:
            other_chs.append(ch_clean)

    # دمج القنوات العربية أولاً ثم العالمية
    ordered = arabic_chs + other_chs
    if not ordered:
        ordered = [fallback_channel] if fallback_channel else ["قنوات IPTV"]
    elif fallback_channel and not arabic_chs:
        # إضافة القناة العربية الافتراضية في الأعلى بجانب القنوات العالمية
        ordered.insert(0, fallback_channel)
    return ordered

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

                official_channels = []
                for b in comp.get("broadcasts", []):
                    for name in b.get("names", []):
                        if name and name not in official_channels:
                            official_channels.append(name)
                for gb in comp.get("geoBroadcasts", []):
                    media_name = gb.get("media", {}).get("shortName", "")
                    if media_name and media_name not in official_channels:
                        official_channels.append(media_name)

                channels_list = sort_channels(official_channels, fallback_channel)

                matches.append({
                    "ts": ev_dt.timestamp(),
                    "code": code,
                    "league": league_name,
                    "channels": channels_list,
                    "main_channel": channels_list[0],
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

order = {"in": 1, "pre": 2, "post": 3}
matches.sort(key=lambda x: (order.get(x["state"], 4), x["ts"]))

first_active_code = ""
for code, name, _ in LEAGUES:
    if code in active_leagues:
        first_active_code = code
        break

league_buttons_html = '<button class="tab-btn live-tab" tabindex="0" onclick="filterLeague(\'live\', this)">● مباشر</button>\n'
for code, name, _ in LEAGUES:
    if code in active_leagues:
        active_cls = " active" if code == first_active_code else ""
        league_buttons_html += f'<button class="tab-btn{active_cls}" tabindex="0" onclick="filterLeague(\'{code}\', this)">{html.escape(name)}</button>\n'

FALLBACK_SVG = "data:image/svg+xml;utf8,<svg xmlns='http://w3.org' viewBox='0 0 64 64'><circle cx='32' cy='32' r='30' fill='%231e293b' stroke='%2338bdf8' stroke-width='3'/><text x='32' y='40' font-size='26' text-anchor='middle' fill='%23fff'>⚽</text></svg>"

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

        channels_json = html.escape(json.dumps(ev["channels"], ensure_ascii=False))
        match_title = html.escape(f"{ev['home_name']} × {ev['away_name']}")
        display_style = "flex" if ev["code"] == first_active_code else "none"
        h_logo = html.escape(ev["home_logo"]) if ev["home_logo"] else FALLBACK_SVG
        a_logo = html.escape(ev["away_logo"]) if ev["away_logo"] else FALLBACK_SVG
        extra_count = len(ev["channels"]) - 1
        ch_badge_text = ev["main_channel"] + (f" (+{extra_count})" if extra_count > 0 else "")

        cards_html += f'''
        <div class="match-card" style="display:{display_style};" data-league="{ev['code']}" data-state="{ev['state']}" data-title="{match_title}" data-channels="{channels_json}" tabindex="0" onclick="openChannelsModal(this)">
            <div class="meta">
                <div class="league-badge">🏆 {html.escape(ev['league'])}</div>
                <div class="channel">📺 {html.escape(ch_badge_text)}</div>
            </div>
            <div class="teams">
                <div class="team home">
                    <span>{html.escape(ev['home_name'])}</span>
                    <img src="{h_logo}" onerror="this.onerror=null;this.src='{FALLBACK_SVG}';" alt="">
                </div>
                <div class="score-box">
                    <div class="date-tag">{ev['date']}</div>
                    <div class="score">{score_text}</div>
                    {status_html}
                </div>
                <div class="team away">
                    <img src="{a_logo}" onerror="this.onerror=null;this.src='{FALLBACK_SVG}';" alt="">
                    <span>{html.escape(ev['away_name'])}</span>
                </div>
            </div>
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

        .leagues-bar {{
            display: flex; flex-wrap: wrap; gap: 10px;
            background: #111827; padding: 14px; border-radius: 14px;
            margin-bottom: 18px; border: 1px solid #1f2937;
        }}
        .tab-btn {{
            background: #1e293b; color: #e2e8f0; border: 3px solid transparent;
            padding: 10px 18px; border-radius: 10px; font-weight: bold;
            font-size: 18px; cursor: pointer; transition: 0.15s;
        }}
        .tab-btn.live-tab {{ color: #fca5a5; }}
        .tab-btn.active {{
            background: #e50914; color: #ffffff; border-color: #ff4d57;
        }}
        .tab-btn:focus, .tab-btn:hover {{
            border-color: #38bdf8; transform: scale(1.05); outline: none;
        }}

        /* بطاقة المباراة كاملة بدون زر جانبي لتعطي مساحة أكبر للأسماء والشعارات */
        .match-card {{
            background: #131b2e; border: 4px solid #1e293b; border-radius: 14px;
            padding: 20px 26px; margin-bottom: 14px;
            align-items: center; justify-content: space-between; cursor: pointer;
            transition: 0.15s;
        }}
        /* التظليل بالأحمر الواضح عند التنقل بالريموت */
        .match-card:focus, .match-card:hover {{
            border-color: #ff1e2d; background: #26121b; outline: none; transform: scale(1.015);
            box-shadow: 0 0 18px rgba(255, 30, 45, 0.45);
        }}

        .meta {{ width: 28%; display: flex; flex-direction: column; gap: 8px; }}
        .league-badge {{ font-size: 17px; color: #cbd5e1; font-weight: bold; }}
        .channel {{
            display: inline-block; background: #090d16; color: #38bdf8;
            padding: 6px 14px; border-radius: 8px; font-weight: bold; font-size: 17px;
            border: 1px solid #1e293b; width: fit-content;
        }}

        .teams {{ width: 72%; display: flex; align-items: center; justify-content: center; gap: 22px; }}
        .team {{ width: 42%; display: flex; align-items: center; gap: 16px; font-weight: bold; font-size: 23px; }}
        .team.home {{ justify-content: flex-end; text-align: left; }}
        .team.away {{ justify-content: flex-start; text-align: right; }}
        .team img {{ width: 60px; height: 60px; object-fit: contain; }}

        .score-box {{
            background: #080b12; padding: 12px 22px; border-radius: 12px;
            text-align: center; min-width: 135px; border: 2px solid #1e293b;
        }}
        .date-tag {{ font-size: 14px; color: #94a3b8; margin-bottom: 4px; }}
        .score {{ font-size: 26px; font-weight: bold; color: #ffffff; letter-spacing: 1px; }}
        .live {{ color: #ff4757; font-size: 16px; font-weight: bold; margin-top: 4px; }}
        .upcoming {{ color: #2ed573; font-size: 16px; font-weight: bold; margin-top: 4px; }}
        .finished {{ color: #94a3b8; font-size: 16px; margin-top: 4px; }}

        /* نافذة قائمة القنوات المنبثقة عند الضغط على OK */
        .modal-overlay {{
            display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%;
            background: rgba(0, 0, 0, 0.85); z-index: 999;
            align-items: center; justify-content: center; padding: 20px;
        }}
        .modal-box {{
            background: #131b2e; border: 3px solid #38bdf8; border-radius: 16px;
            width: 100%; max-width: 520px; padding: 24px; text-align: center;
        }}
        .modal-title {{ font-size: 22px; color: #ffffff; margin-bottom: 6px; font-weight: bold; }}
        .modal-sub {{ font-size: 16px; color: #94a3b8; margin-bottom: 18px; }}
        .channels-list {{ display: flex; flex-direction: column; gap: 12px; max-height: 55vh; overflow-y: auto; }}
        .ch-option {{
            background: #1e293b; color: #ffffff; border: 3px solid #334155;
            padding: 15px 20px; border-radius: 12px; font-size: 20px; font-weight: bold;
            cursor: pointer; text-align: center; transition: 0.15s;
        }}
        .ch-option:focus, .ch-option:hover {{
            background: #e50914; border-color: #ff4d57; outline: none; transform: scale(1.03);
        }}
        .close-btn {{
            margin-top: 18px; background: #0f172a; color: #cbd5e1; border: 2px solid #475569;
            padding: 12px 24px; border-radius: 10px; font-size: 18px; font-weight: bold; width: 100%; cursor: pointer;
        }}
        .close-btn:focus, .close-btn:hover {{
            border-color: #38bdf8; color: #ffffff; outline: none;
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
    <p id="empty-msg" style="display:none; text-align:center; padding:40px; font-size:20px; color:#94a3b8;">لا توجد مباريات في هذا القسم حالياً.</p>
    {cards_html}
</div>

<!-- نافذة اختيار القناة عند الضغط على OK -->
<div class="modal-overlay" id="channels-modal">
    <div class="modal-box">
        <div class="modal-title" id="modal-match-title"></div>
        <div class="modal-sub">اختر القناة الناقلة للمشاهدة:</div>
        <div class="channels-list" id="modal-channels-list"></div>
        <button class="close-btn" tabindex="0" onclick="closeChannelsModal()">إغلاق ✖</button>
    </div>
</div>

<script>
var lastFocusedCard = null;

function filterLeague(filterKey, btn) {{
    var btns = document.querySelectorAll('.tab-btn');
    for (var i = 0; i < btns.length; i++) btns[i].classList.remove('active');
    btn.classList.add('active');

    var cards = document.querySelectorAll('.match-card');
    var visibleCount = 0;
    for (var i = 0; i < cards.length; i++) {{
        var card = cards[i];
        var lg = card.getAttribute('data-league');
        var st = card.getAttribute('data-state');
        var show = (filterKey === 'live') ? (st === 'in') : (lg === filterKey);

        card.style.display = show ? 'flex' : 'none';
        if (show) visibleCount++;
    }}
    var emptyMsg = document.getElementById('empty-msg');
    if (emptyMsg) emptyMsg.style.display = (visibleCount === 0) ? 'block' : 'none';
}}

function openChannelsModal(cardEl) {{
    lastFocusedCard = cardEl;
    var title = cardEl.getAttribute('data-title');
    var channels = JSON.parse(cardEl.getAttribute('data-channels') || '[]');

    document.getElementById('modal-match-title').innerText = title;
    var listContainer = document.getElementById('modal-channels-list');
    listContainer.innerHTML = '';

    for (var i = 0; i < channels.length; i++) {{
        var chName = channels[i];
        var btn = document.createElement('button');
        btn.className = 'ch-option';
        btn.tabIndex = 0;
        btn.innerText = '📺 ' + chName;
        btn.setAttribute('data-ch', chName);
        btn.onclick = function() {{
            searchInApp(this.getAttribute('data-ch'));
        }};
        listContainer.appendChild(btn);
    }}

    var modal = document.getElementById('channels-modal');
    modal.style.display = 'flex';

    // وضع التركيز مباشرة على أول قناة لتسهيل الاختيار بالريموت
    var firstOption = listContainer.querySelector('.ch-option');
    if (firstOption) firstOption.focus();
}}

function closeChannelsModal() {{
    document.getElementById('channels-modal').style.display = 'none';
    if (lastFocusedCard) lastFocusedCard.focus();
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
