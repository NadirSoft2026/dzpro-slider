import urllib.request
import json
import html
import re
from datetime import datetime, timedelta, timezone

try:
    import cloudscraper
    from bs4 import BeautifulSoup
    HAS_SCRAPER = True
except ImportError:
    HAS_SCRAPER = False

gmt1 = timezone(timedelta(hours=1))
now_gmt1 = datetime.now(gmt1)
today_str = now_gmt1.strftime("%Y-%m-%d")
tomorrow_str = (now_gmt1 + timedelta(days=1)).strftime("%Y-%m-%d")

MAIN_TABS = [
    ("alg", "الرابطة الجزائرية"),
    ("eng", "الدوري الإنجليزي"),
    ("esp", "الدوري الإسباني"),
    ("ita", "الدوري الإيطالي"),
    ("fra", "الدوري الفرنسي"),
    ("ger", "الدوري الألماني"),
    ("ned", "الدوري الهولندي"),
    ("ucl", "دوري أبطال أوروبا"),
    ("uel", "الدوري الأوروبي"),
    ("caf", "دوري أبطال أفريقيا"),
    ("afc", "دوري أبطال آسيا"),
    ("ksa", "الدوري السعودي"),
    ("qat", "الدوري القطري"),
    ("mar", "الدوري المغربي"),
    ("tun", "الدوري التونسي"),
    ("egy", "الدوري المصري"),
    ("irq", "الدوري العراقي"),
    ("jor", "الدوري الأردني")
]

def map_league_code(ar_league):
    t = ar_league.strip()
    if "الجزائر" in t: return "alg"
    if "الإنجليزي" in t and "الدرجة" not in t: return "eng"
    if "الإسباني" in t or "الاسباني" in t: return "esp"
    if "الإيطالي" in t or "الايطالي" in t: return "ita"
    if "الفرنسي" in t: return "fra"
    if "الألماني" in t or "الالماني" in t: return "ger"
    if "الهولندي" in t: return "ned"
    if "أبطال أوروبا" in t or "ابطال اوروبا" in t: return "ucl"
    if "الأوروبي" in t or "الاوروبي" in t: return "uel"
    if "أبطال أفريقيا" in t or "ابطال افريقيا" in t: return "caf"
    if "أبطال آسيا" in t or "ابطال اسيا" in t: return "afc"
    if "السعودي" in t: return "ksa"
    if "القطري" in t: return "qat"
    if "المغربي" in t: return "mar"
    if "التونسي" in t: return "tun"
    if "المصري" in t: return "egy"
    if "العراقي" in t: return "irq"
    if "الأردني" in t or "الاردني" in t: return "jor"
    return "other"

def get_satellites_for_league(code, official_channel):
    sats = []
    if official_channel:
        sats.append(f"🇸🇦 {official_channel} (Nilesat 7°W / Es'hailSat 26°E / IPTV)")
    
    sat_map = {
        "alg": ["ENTV الأرضية / السادسة (Nilesat 7°W / IPTV)"],
        "eng": ["Sport 1 / Sport 2 (Amos 4°W / IPTV)", "Canal+ Sport PL / Viaplay (Hotbird 13°E / IPTV)", "DAZN 1 Portugal (Hispasat 30°W / IPTV)", "Spiler TV / Match4 (Thor 0.8°W / IPTV)"],
        "esp": ["ONE Sport (Amos 4°W / IPTV)", "Eleven Sports 1 / Canal+ PL (Hotbird 13°E / IPTV)", "DAZN LaLiga / Movistar (Astra 19.2°E / Hispasat 30°W)", "Digi Sport 1 / Nova Sport (Thor 0.8°W / IPTV)"],
        "ita": ["ONE 2 Sport (Amos 4°W / IPTV)", "Eleven Sports 1 / Sky Calcio (Hotbird 13°E / IPTV)", "Sport TV (Hispasat 30°W / IPTV)", "Digi Sport / Arena Sport (Thor 0.8°W / IPTV)"],
        "fra": ["5 Sport / 5 Plus (Amos 4°W / IPTV)", "Eleven Sports PL (Hotbird 13°E / IPTV)", "Sport TV (Hispasat 30°W / IPTV)", "Canal+ / DAZN FR (Astra 19.2°E / IPTV)"],
        "ger": ["Sport 1 / Sport 2 (Amos 4°W / IPTV)", "Eleven Sports PL (Hotbird 13°E / IPTV)", "DAZN Portugal (Hispasat 30°W / IPTV)", "Sky Bundesliga (Astra 19.2°E / Thor 0.8°W)"],
        "ned": ["Sport 1 / Sport 4 (Amos 4°W / IPTV)", "Polsat Sport (Hotbird 13°E / IPTV)", "ESPN NL (Astra 23.5°E / IPTV)"],
        "ucl": ["5 Sport / 5 Stars (Amos 4°W / IPTV)", "Canal+ Extra / Polsat (Hotbird 13°E / IPTV)", "Sport TV 1 / DAZN PT (Hispasat 30°W / IPTV)", "Canal+ / DAZN / Movistar (Astra 19.2°E / Thor 0.8°W)"],
        "uel": ["Sport 1 / Sport 2 (Amos 4°W / IPTV)", "Polsat Sport Premium (Hotbird 13°E / IPTV)", "Sport TV / DAZN PT (Hispasat 30°W / IPTV)", "Canal+ / Sky Sport (Astra 19.2°E / Thor 0.8°W)"],
        "ksa": ["SSC 1 HD (Badr 26°E عرب سات / IPTV)", "Sport 1 / Sport 2 (Amos 4°W / IPTV)", "Polsat Sport (Hotbird 13°E / IPTV)"],
        "qat": ["الكأس Alkass One (Nilesat 7°W / Es'hailSat 26°E / IPTV)"],
        "mar": ["الرياضية Arryadia (Nilesat 7°W / Hotbird 13°E / IPTV)"],
        "tun": ["الوطنية 1 / 2 (Nilesat 7°W / Badr 26°E / IPTV)"],
        "egy": ["OnTime Sports 1 (Nilesat 7°W / IPTV)"],
        "irq": ["العراقية الرياضية (Nilesat 7°W / IPTV)"],
        "jor": ["الأردن الرياضية (Nilesat 7°W / IPTV)"]
    }
    for item in sat_map.get(code, ["قنوات IPTV الرياضية المتنوعة"]):
        sats.append(f"🛰️ {item}")
    return sats

def convert_gmt2_to_gmt1(time_text):
    m = re.search(r'(\d{1,2}):(\d{2})\s*([مص]?)', time_text)
    if not m:
        return time_text
    h = int(m.group(1))
    mins = int(m.group(2))
    period = m.group(3)
    if period == "م" and h < 12:
        h += 12
    elif period == "ص" and h == 12:
        h = 0
    h = (h - 1) % 24
    return f"{h:02d}:{mins:02d}"

def scrape_btolat(date_str, date_label):
    results = []
    if not HAS_SCRAPER:
        return results
    try:
        scraper = cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False})
        # الرابط الصحيح لصفحة جدول المباريات في بطولات
        url = "https://" + "btolat.com" + "/matches?date=" + date_str
        resp = scraper.get(url, timeout=15)
        if resp.status_code != 200:
            return results
        soup = BeautifulSoup(resp.text, "html.parser")
        
        for footer in soup.find_all("div", class_="match-footer"):
            card_box = footer.parent
            if not card_box:
                continue
            teams = card_box.find_all("a", class_="team")
            if len(teams) < 2:
                continue

            # البحث عن عنوان الدوري السابق لهذه البطاقة
            prev_h2 = card_box.find_previous("h2")
            league_title = prev_h2.get_text(strip=True) if prev_h2 else "بطولات"
            code = map_league_code(league_title)

            home_span = teams[0].find("span")
            away_span = teams[1].find("span")
            home_name = home_span.get_text(strip=True) if home_span else teams[0].get_text(strip=True)
            away_name = away_span.get_text(strip=True) if away_span else teams[1].get_text(strip=True)

            home_img = teams[0].find("img")
            away_img = teams[1].find("img")
            home_logo = (home_img.get("data-src") or home_img.get("src") or "") if home_img else ""
            away_logo = (away_img.get("data-src") or away_img.get("src") or "") if away_img else ""
            if home_logo.startswith("/"): home_logo = "http://btolat.com" + home_logo
            if away_logo.startswith("/"): away_logo = "http://btolat.com" + away_logo
            home_logo = home_logo.replace("https://", "http://")
            away_logo = away_logo.replace("https://", "http://")

            full_text = card_box.get_text(" | ", strip=True)
            if "انتهت" in full_text:
                continue

            is_live = ("مباشر" in full_text or "'" in full_text or "الشوط" in full_text)
            state = "in" if is_live else "pre"

            if is_live:
                nums = re.findall(r'\b\d+\b', full_text)
                min_match = re.search(r"(\d+['\+]\d*)", full_text)
                clock_text = min_match.group(1) if min_match else "مباشر"
                score_text = f"{nums[-2]} - {nums[-1]}" if len(nums) >= 2 else "0 - 0"
            else:
                clock_text = ""
                score_text = convert_gmt2_to_gmt1(full_text)

            channel_ar = ""
            commentator_ar = "غير محدد بعد"
            interps = [s.get_text(strip=True) for s in footer.find_all("span", class_="sc-interp") if s.get_text(strip=True)]
            if len(interps) >= 1:
                channel_ar = interps[0]
            if len(interps) >= 2:
                commentator_ar = interps[1]

            guide_list = [f"🎙️ المعلق العربي: {commentator_ar}"] + get_satellites_for_league(code, channel_ar)

            results.append({
                "code": code,
                "league": league_title,
                "state": state,
                "date": date_label,
                "score_or_time": score_text,
                "clock": clock_text,
                "home_name": home_name,
                "home_logo": home_logo,
                "away_name": away_name,
                "away_logo": away_logo,
                "channels": guide_list
            })
    except Exception as e:
        print("Btolat error:", e)
    return results

def fetch_espn_fallback():
    """مصدر احتياطي سريع إذا حظر موقع بطولات خادم GitHub"""
    espn_leagues = [
        ("alg.1", "alg", "الرابطة الجزائرية"),
        ("eng.1", "eng", "الدوري الإنجليزي"),
        ("esp.1", "esp", "الدوري الإسباني"),
        ("ita.1", "ita", "الدوري الإيطالي"),
        ("fra.1", "fra", "الدوري الفرنسي"),
        ("ger.1", "ger", "الدوري الألماني"),
        ("ned.1", "ned", "الدوري الهولندي"),
        ("uefa.champions", "ucl", "دوري أبطال أوروبا"),
        ("uefa.europa", "uel", "الدوري الأوروبي"),
        ("caf.champions", "caf", "دوري أبطال أفريقيا"),
        ("ksa.1", "ksa", "الدوري السعودي"),
        ("qat.1", "qat", "الدوري القطري"),
        ("mar.1", "mar", "الدوري المغربي"),
        ("egy.1", "egy", "الدوري المصري")
    ]
    results = []
    seen = set()
    dates_param = f"{today_str.replace('-', '')}-{tomorrow_str.replace('-', '')}"
    host = "https://" + "site.api." + "espn.com"
    for espn_code, tab_code, title in espn_leagues:
        try:
            url = f"{host}/apis/site/v2/sports/soccer/{espn_code}/scoreboard?dates={dates_param}"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                for ev in data.get("events", []):
                    if ev["id"] in seen: continue
                    st = ev["status"]["type"]["state"]
                    if st == "post": continue
                    seen.add(ev["id"])
                    dt = datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(gmt1)
                    comp = ev["competitions"][0]
                    c0, c1 = comp["competitors"][0], comp["competitors"][1]
                    home = c0 if c0["homeAway"] == "home" else c1
                    away = c0 if c0["homeAway"] == "away" else c1
                    score_txt = f"{home.get('score','0')} - {away.get('score','0')}" if st == "in" else dt.strftime("%H:%M")
                    guide = ["🎙️ المعلق العربي: يُحدد قبل المباراة"] + get_satellites_for_league(tab_code, "")
                    results.append({
                        "code": tab_code,
                        "league": title,
                        "state": st,
                        "date": dt.strftime("%d/%m"),
                        "score_or_time": score_txt,
                        "clock": ev["status"].get("displayClock", ""),
                        "home_name": home["team"]["shortDisplayName"],
                        "home_logo": home["team"].get("logo", "").replace("https://", "http://"),
                        "away_name": away["team"]["shortDisplayName"],
                        "away_logo": away["team"].get("logo", "").replace("https://", "http://"),
                        "channels": guide
                    })
        except Exception:
            pass
    return results

all_matches = []
all_matches.extend(scrape_btolat(today_str, now_gmt1.strftime("%d/%m")))
all_matches.extend(scrape_btolat(tomorrow_str, (now_gmt1 + timedelta(days=1)).strftime("%d/%m")))

# إذا حظر موقع بطولات السيرفر السحابي، نفعّل المصدر الاحتياطي تلقائياً
if len(all_matches) == 0:
    print("Switching to ESPN fallback...")
    all_matches = fetch_espn_fallback()

all_matches.sort(key=lambda x: 1 if x["state"] == "in" else 2)

# اختيار أول تبويب يحتوي على مباريات ليُفتح تلقائياً، مع إبقاء جميع الأزرار ظاهرة
available_codes = {m["code"] for m in all_matches}
first_tab = MAIN_TABS[0][0]
for code, _ in MAIN_TABS:
    if code in available_codes:
        first_tab = code
        break

league_buttons_html = '<button class="tab-btn live-tab" tabindex="0" onclick="filterLeague(\'live\', this)">● مباشر</button>\n'
for code, name in MAIN_TABS:
    active_cls = " active" if code == first_tab else ""
    league_buttons_html += f'<button class="tab-btn{active_cls}" tabindex="0" onclick="filterLeague(\'{code}\', this)">{html.escape(name)}</button>\n'
league_buttons_html += '<button class="tab-btn" tabindex="0" onclick="filterLeague(\'other\', this)">بطولات أخرى</button>\n'

FALLBACK_SVG = "data:image/svg+xml;utf8,<svg xmlns='http://w3.org' viewBox='0 0 64 64'><circle cx='32' cy='32' r='30' fill='%231e293b' stroke='%2338bdf8' stroke-width='3'/><text x='32' y='40' font-size='26' text-anchor='middle' fill='%23fff'>⚽</text></svg>"

cards_html = ""
for ev in all_matches:
    is_live = (ev["state"] == "in")
    status_html = f'<div class="live">● مباشر ({html.escape(ev["clock"])})</div>' if is_live else '<div class="upcoming">قادمة</div>'
    channels_json = html.escape(json.dumps(ev["channels"], ensure_ascii=False))
    match_title = html.escape(f"{ev['home_name']} × {ev['away_name']}")
    display_style = "flex" if ev["code"] == first_tab else "none"
    h_logo = html.escape(ev["home_logo"]) if ev["home_logo"] else FALLBACK_SVG
    a_logo = html.escape(ev["away_logo"]) if ev["away_logo"] else FALLBACK_SVG

    cards_html += f'''
    <div class="match-card" style="display:{display_style};" data-league="{ev['code']}" data-state="{ev['state']}" data-title="{match_title}" data-channels="{channels_json}" tabindex="0" onclick="openChannelsModal(this)">
        <div class="teams">
            <div class="team home">
                <span>{html.escape(ev['home_name'])}</span>
                <img src="{h_logo}" onerror="this.onerror=null;this.src='{FALLBACK_SVG}';" alt="">
            </div>
            <div class="center-col">
                <div class="league-top">{html.escape(ev['league'])}</div>
                <div class="score-box">
                    <div class="date-tag">{ev['date']}</div>
                    <div class="score">{html.escape(ev['score_or_time'])}</div>
                    {status_html}
                </div>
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
    <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">
    <meta http-equiv="refresh" content="90">
    <title>جدول المباريات المباشرة (GMT+1)</title>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, sans-serif; }}
        body {{ background-color: #080b12; color: #ffffff; padding: 18px; }}
        
        .top-header {{
            display: flex; justify-content: center; align-items: center; gap: 15px;
            margin-bottom: 14px; text-align: center;
        }}
        .top-header h1 {{ font-size: 24px; color: #38bdf8; }}
        .update-time {{ font-size: 16px; color: #94a3b8; background: #151c2c; padding: 6px 14px; border-radius: 8px; }}

        .leagues-bar {{
            display: flex; flex-wrap: wrap; justify-content: center; gap: 10px;
            background: #111827; padding: 14px; border-radius: 14px;
            margin-bottom: 18px; border: 1px solid #1f2937;
        }}
        .tab-btn {{
            background: #1e293b; color: #e2e8f0; border: 3px solid transparent;
            padding: 10px 16px; border-radius: 10px; font-weight: bold;
            font-size: 17px; cursor: pointer; transition: 0.15s;
        }}
        .tab-btn.live-tab {{ color: #fca5a5; }}
        .tab-btn.active {{
            background: #e50914; color: #ffffff; border-color: #ff4d57;
        }}
        .tab-btn:focus, .tab-btn:hover {{
            border-color: #38bdf8; transform: scale(1.05); outline: none;
        }}

        .match-card {{
            background: #131b2e; border: 4px solid #1e293b; border-radius: 16px;
            padding: 18px 24px; margin: 0 auto 14px auto; max-width: 980px;
            align-items: center; justify-content: center; cursor: pointer;
            transition: 0.15s;
        }}
        .match-card:focus, .match-card:hover {{
            border-color: #ff1e2d; background: #26121b; outline: none; transform: scale(1.015);
            box-shadow: 0 0 18px rgba(255, 30, 45, 0.45);
        }}

        .teams {{ width: 100%; display: flex; align-items: center; justify-content: center; gap: 22px; }}
        .team {{ width: 38%; display: flex; align-items: center; gap: 16px; font-weight: bold; font-size: 23px; }}
        .team.home {{ justify-content: flex-end; text-align: left; }}
        .team.away {{ justify-content: flex-start; text-align: right; }}
        .team img {{ width: 62px; height: 62px; object-fit: contain; }}

        .center-col {{
            display: flex; flex-direction: column; align-items: center; justify-content: center;
            min-width: 185px; gap: 6px;
        }}
        .league-top {{
            font-size: 14px; font-weight: bold; color: #38bdf8;
            background: #0f172a; padding: 4px 14px; border-radius: 20px;
            border: 1px solid #1e293b; text-align: center;
        }}

        .score-box {{
            background: #080b12; padding: 10px 22px; border-radius: 12px;
            text-align: center; width: 100%; border: 2px solid #1e293b;
        }}
        .date-tag {{ font-size: 13px; color: #94a3b8; margin-bottom: 3px; }}
        .score {{ font-size: 26px; font-weight: bold; color: #ffffff; letter-spacing: 1px; }}
        .live {{ color: #ff4757; font-size: 16px; font-weight: bold; margin-top: 4px; }}
        .upcoming {{ color: #2ed573; font-size: 16px; font-weight: bold; margin-top: 4px; }}

        .modal-overlay {{
            display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%;
            background: rgba(0, 0, 0, 0.88); z-index: 999;
            align-items: center; justify-content: center; padding: 20px;
        }}
        .modal-box {{
            background: #131b2e; border: 3px solid #38bdf8; border-radius: 16px;
            width: 100%; max-width: 680px; padding: 24px; text-align: center;
        }}
        .modal-title {{ font-size: 24px; color: #ffffff; margin-bottom: 6px; font-weight: bold; }}
        .modal-sub {{ font-size: 17px; color: #38bdf8; margin-bottom: 18px; font-weight: bold; }}
        .channels-list {{ display: flex; flex-direction: column; gap: 10px; max-height: 58vh; overflow-y: auto; }}
        .ch-item {{
            background: #1e293b; color: #ffffff; border: 2px solid #334155;
            padding: 13px 18px; border-radius: 12px; font-size: 18px; font-weight: bold;
            text-align: right;
        }}
        .ch-item.comm-item {{
            background: #271a38; border-color: #fbbf24; color: #fde68a;
        }}
        .close-btn {{
            margin-top: 18px; background: #e50914; color: #ffffff; border: 3px solid #ff4d57;
            padding: 12px 24px; border-radius: 10px; font-size: 19px; font-weight: bold; width: 100%; cursor: pointer;
        }}
        .close-btn:focus, .close-btn:hover {{
            background: #ff1e2d; outline: none; transform: scale(1.02);
        }}
    </style>
</head>
<body>

<div class="top-header">
    <h1>⚽ دليل المباريات المباشرة والقادمة</h1>
    <div class="update-time">تحديث: {now_gmt1.strftime('%H:%M')} (GMT+1)</div>
</div>

<div class="leagues-bar" id="leagues-bar">
    {league_buttons_html}
</div>

<div id="matches-container">
    <p id="empty-msg" style="display:none; text-align:center; padding:40px; font-size:20px; color:#94a3b8;">لا توجد مباريات مجدولة في هذا القسم اليوم أو غداً.</p>
    {cards_html}
</div>

<div class="modal-overlay" id="channels-modal" onclick="closeChannelsModal()">
    <div class="modal-box" onclick="event.stopPropagation()">
        <div class="modal-title" id="modal-match-title"></div>
        <div class="modal-sub">📡 المعلق العربي والقنوات والأقمار الصناعية:</div>
        <div class="channels-list" id="modal-channels-list"></div>
        <button class="close-btn" id="modal-close-btn" tabindex="0" onclick="closeChannelsModal()">إغلاق والعودة للمباريات ✖</button>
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
        var div = document.createElement('div');
        div.className = (i === 0) ? 'ch-item comm-item' : 'ch-item';
        div.innerText = channels[i];
        listContainer.appendChild(div);
    }}

    document.getElementById('channels-modal').style.display = 'flex';
    document.getElementById('modal-close-btn').focus();
}}

function closeChannelsModal() {{
    document.getElementById('channels-modal').style.display = 'none';
    if (lastFocusedCard) lastFocusedCard.focus();
}}

window.onload = function() {{
    var activeBtn = document.querySelector('.tab-btn.active');
    if (activeBtn) activeBtn.click();
}};
</script>
</body>
</html>'''

with open("matches.html", "w", encoding="utf-8") as f:
    f.write(html_template)
