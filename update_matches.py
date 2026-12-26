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
after_str = (now_gmt1 + timedelta(days=2)).strftime("%Y-%m-%d")

MAIN_TABS = [
    ("alg", "الرابطة الجزائرية"), ("eng", "الدوري الإنجليزي"),
    ("esp", "الدوري الإسباني"), ("ita", "الدوري الإيطالي"),
    ("fra", "الدوري الفرنسي"), ("ger", "الدوري الألماني"),
    ("ned", "الدوري الهولندي"), ("ucl", "دوري أبطال أوروبا"),
    ("uel", "الدوري الأوروبي"), ("caf", "دوري أبطال أفريقيا"),
    ("afc", "دوري أبطال آسيا"), ("ksa", "الدوري السعودي"),
    ("qat", "الدوري القطري"), ("mar", "الدوري المغربي"),
    ("tun", "الدوري التونسي"), ("egy", "الدوري المصري"),
    ("irq", "الدوري العراقي"), ("jor", "الدوري الأردني")
]

def map_league_code(t):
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

def get_satellites(code, official_ch):
    sats = []
    if official_ch:
        sats.append(f"🇸🇦 {official_ch} (Nilesat 7°W / Es'hailSat 26°E / IPTV)")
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

def to_gmt1(txt):
    m = re.search(r'(\d{1,2}):(\d{2})\s*([مص]?)', txt)
    if not m: return txt
    h, mins, p = int(m.group(1)), int(m.group(2)), m.group(3)
    if p == "م" and h < 12: h += 12
    elif p == "ص" and h == 12: h = 0
    return f"{(h - 1) % 24:02d}:{mins:02d}"
def scrape_btolat_today():
    """جلب مباريات اليوم والمباشرة بالعربية مع المعلقين من بطولات"""
    results = []
    if not HAS_SCRAPER:
        return results
    try:
        scraper = cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False})
        url = "https://" + "btolat.com" + "/matches?date=" + today_str
        resp = scraper.get(url, timeout=15)
        if resp.status_code != 200:
            return results
        soup = BeautifulSoup(resp.text, "html.parser")
        for footer in soup.find_all("div", class_="match-footer"):
            box = footer.parent
            if not box: continue
            teams = box.find_all("a", class_="team")
            if len(teams) < 2: continue
            h2 = box.find_previous("h2")
            league = h2.get_text(strip=True) if h2 else "بطولات"
            code = map_league_code(league)
            txt = box.get_text(" | ", strip=True)
            if "انتهت" in txt: continue

            h_name = (teams[0].find("span") or teams[0]).get_text(strip=True)
            a_name = (teams[1].find("span") or teams[1]).get_text(strip=True)
            h_img = teams[0].find("img")
            a_img = teams[1].find("img")
            h_logo = (h_img.get("data-src") or h_img.get("src") or "") if h_img else ""
            a_logo = (a_img.get("data-src") or a_img.get("src") or "") if a_img else ""
            if h_logo.startswith("/"): h_logo = "http://btolat.com" + h_logo
            if a_logo.startswith("/"): a_logo = "http://btolat.com" + a_logo

            is_live = ("مباشر" in txt or "'" in txt or "الشوط" in txt)
            state = "in" if is_live else "pre"
            if is_live:
                nums = re.findall(r'\b\d+\b', txt)
                clk = re.search(r"(\d+['\+]\d*)", txt)
                clock = clk.group(1) if clk else "مباشر"
                score = f"{nums[-2]} - {nums[-1]}" if len(nums) >= 2 else "0 - 0"
            else:
                clock, score = "", to_gmt1(txt)

            interps = [s.get_text(strip=True) for s in footer.find_all("span", class_="sc-interp") if s.get_text(strip=True)]
            ch_ar = interps[0] if len(interps) >= 1 else ""
            comm_ar = interps[1] if len(interps) >= 2 else "غير محدد بعد"

            results.append({
                "code": code, "league": league, "state": state,
                "date": now_gmt1.strftime("%d/%m"), "score": score, "clock": clock,
                "h_name": h_name, "h_logo": h_logo.replace("https://", "http://"),
                "a_name": a_name, "a_logo": a_logo.replace("https://", "http://"),
                "channels": [f"🎙️ المعلق العربي: {comm_ar}"] + get_satellites(code, ch_ar)
            })
    except Exception as e:
        print("Btolat error:", e)
    return results

def fetch_espn_upcoming(include_today=False):
    """جلب المباريات القادمة (الغد وما بعده، أو اليوم إذا تعذر بطولات) من ESPN"""
    leagues = [
        ("alg.1", "alg", "الرابطة الجزائرية"), ("eng.1", "eng", "الدوري الإنجليزي"),
        ("esp.1", "esp", "الدوري الإسباني"), ("ita.1", "ita", "الدوري الإيطالي"),
        ("fra.1", "fra", "الدوري الفرنسي"), ("ger.1", "ger", "الدوري الألماني"),
        ("ned.1", "ned", "الدوري الهولندي"), ("uefa.champions", "ucl", "دوري أبطال أوروبا"),
        ("uefa.europa", "uel", "الدوري الأوروبي"), ("caf.champions", "caf", "دوري أبطال أفريقيا"),
        ("ksa.1", "ksa", "الدوري السعودي"), ("qat.1", "qat", "الدوري القطري"),
        ("mar.1", "mar", "الدوري المغربي"), ("egy.1", "egy", "الدوري المصري")
    ]
    results, seen = [], set()
    start_d = today_str if include_today else tomorrow_str
    dates = f"{start_d.replace('-', '')}-{after_str.replace('-', '')}"
    host = "https://site.api." + "espn.com"
    for e_code, t_code, title in leagues:
        try:
            url = f"{host}/apis/site/v2/sports/soccer/{e_code}/scoreboard?dates={dates}"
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
                    sc = f"{home.get('score','0')} - {away.get('score','0')}" if st == "in" else dt.strftime("%H:%M")
                    results.append({
                        "code": t_code, "league": title, "state": st,
                        "date": dt.strftime("%d/%m"), "score": sc,
                        "clock": ev["status"].get("displayClock", ""),
                        "h_name": home["team"]["shortDisplayName"],
                        "h_logo": home["team"].get("logo", "").replace("https://", "http://"),
                        "a_name": away["team"]["shortDisplayName"],
                        "a_logo": away["team"].get("logo", "").replace("https://", "http://"),
                        "channels": ["🎙️ المعلق العربي: يُحدد يوم المباراة"] + get_satellites(t_code, "")
                    })
        except Exception:
            pass
    return results

today_matches = scrape_btolat_today()
if len(today_matches) > 0:
    # اليوم والمباشر من بطولات + القادمة من ESPN
    upcoming_matches = fetch_espn_upcoming(include_today=False)
    all_matches = today_matches + upcoming_matches
else:
    # في حال حظر بطولات مؤقتاً، نجلب اليوم والغد معاً من ESPN
    all_matches = fetch_espn_upcoming(include_today=True)

all_matches.sort(key=lambda x: (1 if x["state"] == "in" else 2, x["date"], x["score"]))

avail = {m["code"] for m in all_matches}
first_tab = next((c for c, _ in MAIN_TABS if c in avail), MAIN_TABS[0][0])

btns_html = '<button class="tab-btn live-tab" tabindex="0" onclick="filterLeague(\'live\', this)">● مباشر</button>\n'
for c, name in MAIN_TABS:
    cls = " active" if c == first_tab else ""
    btns_html += f'<button class="tab-btn{cls}" tabindex="0" onclick="filterLeague(\'{c}\', this)">{html.escape(name)}</button>\n'
btns_html += '<button class="tab-btn" tabindex="0" onclick="filterLeague(\'other\', this)">بطولات أخرى</button>\n'

SVG = "data:image/svg+xml;utf8,<svg xmlns='http://w3.org' viewBox='0 0 64 64'><circle cx='32' cy='32' r='30' fill='%231e293b' stroke='%2338bdf8' stroke-width='3'/><text x='32' y='40' font-size='26' text-anchor='middle' fill='%23fff'>⚽</text></svg>"

cards_html = ""
for ev in all_matches:
    st_html = f'<div class="live">● مباشر ({html.escape(ev["clock"])})</div>' if ev["state"] == "in" else '<div class="upcoming">قادمة</div>'
    ch_json = html.escape(json.dumps(ev["channels"], ensure_ascii=False))
    title = html.escape(f"{ev['h_name']} × {ev['away_name']}")
    disp = "flex" if ev["code"] == first_tab else "none"
    hl = html.escape(ev["h_logo"]) if ev["h_logo"] else SVG
    al = html.escape(ev["a_logo"]) if ev["a_logo"] else SVG

    cards_html += f'''
    <div class="match-card" style="display:{disp};" data-league="{ev['code']}" data-state="{ev['state']}" data-title="{title}" data-channels="{ch_json}" tabindex="0" onclick="openModal(this)">
        <div class="teams">
            <div class="team home"><span>{html.escape(ev['h_name'])}</span><img src="{hl}" onerror="this.onerror=null;this.src='{SVG}';"></div>
            <div class="center-col">
                <div class="league-top">{html.escape(ev['league'])}</div>
                <div class="score-box"><div class="date-tag">{ev['date']}</div><div class="score">{html.escape(ev['score'])}</div>{st_html}</div>
            </div>
            <div class="team away"><img src="{al}" onerror="this.onerror=null;this.src='{SVG}';"><span>{html.escape(ev['away_name'])}</span></div>
        </div>
    </div>'''

html_out = f'''<!DOCTYPE html>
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
        .ch-item.comm-item {{ background: #271a38; border-color: #fbbf24; color: #fde68a; }}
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
    <p id="empty-msg" style="display:none; text-align:center; padding:40px; font-size:20px; color:#94a3b8;">لا توجد مباريات مجدولة في هذا القسم حالياً.</p>
    {cards_html}
</div>
<div class="modal-overlay" id="channels-modal" onclick="closeModal()">
    <div class="modal-box" onclick="event.stopPropagation()">
        <div class="modal-title" id="modal-match-title"></div>
        <div class="modal-sub">📡 المعلق العربي والقنوات والأقمار الصناعية:</div>
        <div class="channels-list" id="modal-channels-list"></div>
        <button class="close-btn" id="modal-close-btn" tabindex="0" onclick="closeModal()">إغلاق والعودة للمباريات ✖</button>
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
function openModal(el) {{
    lastCard = el;
    document.getElementById('modal-match-title').innerText = el.getAttribute('data-title');
    var list = JSON.parse(el.getAttribute('data-channels') || '[]'), box = document.getElementById('modal-channels-list');
    box.innerHTML = '';
    for (var i = 0; i < list.length; i++) {{
        var d = document.createElement('div');
        d.className = (i === 0) ? 'ch-item comm-item' : 'ch-item';
        d.innerText = list[i];
        box.appendChild(d);
    }}
    document.getElementById('channels-modal').style.display = 'flex';
    document.getElementById('modal-close-btn').focus();
}}
function closeModal() {{
    document.getElementById('channels-modal').style.display = 'none';
    if (lastCard) lastCard.focus();
}}
window.onload = function() {{ var b = document.querySelector('.tab-btn.active'); if (b) b.click(); }};
</script>
</body>
</html>'''

print("Today btolat:", len(today_matches), "| Total:", len(all_matches))
if len(all_matches) > 0:
    with open("matches.html", "w", encoding="utf-8") as f:
        f.write(html_out)
