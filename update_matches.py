import urllib.request
import http.cookiejar
import json
import html
import re
from datetime import datetime, timedelta, timezone

HOST = "https://" + "site.api." + "espn.com"
PATH = "/apis/site/v2/sports/soccer/"

LEAGUES = [
    ("alg.1", "الرابطة الجزائرية", [
        "ENTV الأرضية (Nilesat 7°W / IPTV)",
        "القناة الشبابية TV6 (Nilesat 7°W / IPTV)"
    ]),
    ("eng.1", "الإنجليزي", [
        "beIN Sports HD 1 (Nilesat 7°W / Es'hailSat 26°E / IPTV)",
        "Sport 1 / Sport 2 (Amos 4°W / IPTV)",
        "Canal+ Sport PL / Viaplay (Hotbird 13°E / IPTV)",
        "DAZN 1 Portugal (Hispasat 30°W / IPTV)",
        "Spiler TV / Match4 (Thor 0.8°W / IPTV)"
    ]),
    ("esp.1", "الإسباني", [
        "beIN Sports HD 3 (Nilesat 7°W / Es'hailSat 26°E / IPTV)",
        "ONE Sport (Amos 4°W / IPTV)",
        "Eleven Sports 1 / Canal+ PL (Hotbird 13°E / IPTV)",
        "DAZN LaLiga / Movistar (Astra 19.2°E / Hispasat 30°W)",
        "Digi Sport 1 / Nova Sport (Thor 0.8°W / IPTV)"
    ]),
    ("ita.1", "الإيطالي", [
        "AD Sports Premium 1 (Nilesat 7°W / IPTV)",
        "ONE 2 Sport (Amos 4°W / IPTV)",
        "Eleven Sports 1 / Sky Calcio (Hotbird 13°E / IPTV)",
        "Sport TV (Hispasat 30°W / IPTV)",
        "Digi Sport / Arena Sport (Thor 0.8°W / IPTV)"
    ]),
    ("fra.1", "الفرنسي", [
        "beIN Sports HD 4 (Nilesat 7°W / Es'hailSat 26°E / IPTV)",
        "5 Sport / 5 Plus (Amos 4°W / IPTV)",
        "Eleven Sports PL (Hotbird 13°E / IPTV)",
        "Sport TV (Hispasat 30°W / IPTV)",
        "Canal+ / DAZN FR (Astra 19.2°E / IPTV)"
    ]),
    ("ger.1", "الألماني", [
        "beIN Sports HD 5 (Nilesat 7°W / Es'hailSat 26°E / IPTV)",
        "Sport 1 / Sport 2 (Amos 4°W / IPTV)",
        "Eleven Sports PL (Hotbird 13°E / IPTV)",
        "DAZN Portugal (Hispasat 30°W / IPTV)",
        "Sky Bundesliga (Astra 19.2°E / Thor 0.8°W)"
    ]),
    ("ned.1", "الهولندي", [
        "beIN Sports (Nilesat 7°W / Es'hailSat 26°E / IPTV)",
        "Sport 1 / Sport 4 (Amos 4°W / IPTV)",
        "Polsat Sport (Hotbird 13°E / IPTV)",
        "ESPN NL (Astra 23.5°E / IPTV)"
    ]),
    ("uefa.champions", "أبطال أوروبا", [
        "beIN Sports HD 1 / 2 (Nilesat 7°W / Es'hailSat 26°E / IPTV)",
        "5 Sport / 5 Stars (Amos 4°W / IPTV)",
        "Canal+ Extra / Polsat (Hotbird 13°E / IPTV)",
        "Sport TV 1 / DAZN PT (Hispasat 30°W / IPTV)",
        "Canal+ / DAZN / Movistar (Astra 19.2°E / Thor 0.8°W)"
    ]),
    ("uefa.europa", "الدوري الأوروبي", [
        "beIN Sports HD 1 / 2 (Nilesat 7°W / Es'hailSat 26°E / IPTV)",
        "Sport 1 / Sport 2 (Amos 4°W / IPTV)",
        "Polsat Sport Premium (Hotbird 13°E / IPTV)",
        "Sport TV / DAZN PT (Hispasat 30°W / IPTV)",
        "Canal+ / Sky Sport (Astra 19.2°E / Thor 0.8°W)"
    ]),
    ("caf.champions", "أبطال أفريقيا", [
        "beIN Sports HD 6 (Nilesat 7°W / Es'hailSat 26°E / IPTV)",
        "قنوات IPTV الرياضية"
    ]),
    ("ksa.1", "السعودي", [
        "SSC 1 HD (Badr 26°E عرب سات / IPTV)",
        "Sport 1 / Sport 2 (Amos 4°W / IPTV)",
        "Polsat Sport (Hotbird 13°E / IPTV)",
        "Sport TV (Hispasat 30°W / IPTV)"
    ]),
    ("qat.1", "القطري", [
        "الكأس Alkass One (Nilesat 7°W / Es'hailSat 26°E / IPTV)",
        "beIN Sports (Nilesat 7°W / Es'hailSat 26°E)"
    ]),
    ("mar.1", "المغربي", [
        "الرياضية Arryadia (Nilesat 7°W / Hotbird 13°E / IPTV)"
    ]),
    ("egy.1", "المصري", [
        "OnTime Sports 1 (Nilesat 7°W / IPTV)"
    ])
]

TEAM_AR_KEYWORDS = {
    "liverpool": "ليفربول", "arsenal": "أرسنال", "man city": "مانشستر سيتي",
    "man united": "مانشستر يونايتد", "chelsea": "تشيلسي", "tottenham": "توتنهام",
    "newcastle": "نيوكاسل", "aston villa": "أستون فيلا", "west ham": "وست هام",
    "brighton": "برايتون", "everton": "إيفرتون", "fulham": "فولهام",
    "leeds": "ليدز", "sunderland": "سندرلاند", "bournemouth": "بورنموث",
    "brentford": "برينتفورد", "ipswich": "إبسويتش", "hull": "هال سيتي",
    "wolves": "ولفرهامبتون", "wolverhampton": "ولفرهامبتون", "southampton": "ساوثهامبتون",
    "burnley": "بيرنلي", "sheffield": "شيفيلد", "norwich": "نورويتش",
    "nottingham": "نوتنجهام", "crystal palace": "كريستال بالاس", "leicester": "ليستر",
    "real madrid": "ريال مدريد", "barcelona": "برشلونة", "atletico": "أتلتيكو مدريد",
    "sevilla": "إشبيلية", "valencia": "فالنسيا", "villarreal": "فياريال",
    "real sociedad": "ريال سوسيداد", "athletic club": "أتلتيك بلباو", "betis": "ريال بيتيس",
    "getafe": "خيتافي", "osasuna": "أوساسونا", "celta": "سيلتا فيغو", "girona": "جيرونا",
    "inter": "إنتر", "milan": "ميلان", "juventus": "يوفنتوس", "napoli": "نابولي",
    "roma": "روما", "lazio": "لاتسيو", "atalanta": "أتالانتا", "fiorentina": "فيورنتينا",
    "bologna": "بولونيا", "torino": "تورينو", "udinese": "أودينيزي",
    "psg": "باريس", "paris": "باريس", "marseille": "مارسيليا", "lyon": "ليون",
    "monaco": "موناكو", "lille": "ليل", "nice": "نيس", "rennes": "رين", "lens": "لانس",
    "bayern": "بايرن", "dortmund": "دورتموند", "leverkusen": "ليفركوزن",
    "leipzig": "لايبزيج", "stuttgart": "شتوتغارت", "frankfurt": "فرانكفورت",
    "al hilal": "الهلال", "al nassr": "النصر", "al ittihad": "الاتحاد", "al ahli": "الأهلي",
    "al shabab": "الشباب", "al ettifaq": "الاتفاق", "al taawoun": "التعاون",
    "ajax": "أياكس", "psv": "آيندهوفن", "feyenoord": "فينورد",
    "usm alger": "اتحاد العاصمة", "mc alger": "مولودية الجزائر", "cr belouizdad": "شباب بلوزداد",
    "js kabylie": "شبيبة القبائل", "es setif": "وفاق سطيف", "cs constantine": "شباب قسنطينة",
    "al ahly": "الأهلي", "zamalek": "الزمالك", "pyramids": "بيراميدز",
    "wydad": "الوداد", "raja": "الرجاء", "far rabat": "الجيش الملكي",
    "al sadd": "السد", "al duhail": "الدحيل", "al rayyan": "الريان", "al gharafa": "الغرافة"
}

def fetch_btolat_commentators():
    """جلب أسماء المعلقين من بطولات وكووورة"""
    comm_map = {}
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    opener.addheaders = [
        ("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"),
        ("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"),
        ("Accept-Language", "ar,en-US;q=0.9,en;q=0.8")
    ]

    urls = [
        "https://" + "btolat.com" + "/match-score",
        "https://" + "btolat.com" + "/matches",
        "https://" + "kooora.com" + "/?region=-1&area=0"
    ]

    for url in urls:
        try:
            with opener.open(url, timeout=12) as resp:
                raw_bytes = resp.read()
                try:
                    page = raw_bytes.decode("utf-8")
                except UnicodeDecodeError:
                    page = raw_bytes.decode("windows-1256", errors="ignore")

                clean_text = re.sub(r'<[^>]+>', ' | ', page)
                clean_text = re.sub(r'(\s*\|\s*)+', ' | ', clean_text)

                for eng_key, ar_name in TEAM_AR_KEYWORDS.items():
                    if ar_name in clean_text and eng_key not in comm_map:
                        idx = clean_text.find(ar_name)
                        after_team = clean_text[idx:min(len(clean_text), idx + 220)]
                        parts = [p.strip() for p in after_team.split('|') if p.strip()]

                        for i, part in enumerate(parts):
                            if any(ch_kw in part.upper() for ch_kw in ["BEIN", "SSC", "ALKASS", "الرياضية", "الوطنية", "العراقية", "الشارقة"]):
                                if i + 1 < len(parts):
                                    cand = parts[i + 1]
                                    if re.match(r'^[\u0600-\u06FF\s]{4,30}$', cand) and not any(bad in cand for bad in ["لم تبدأ", "انتهت", "مباشر", "أخبار", "فيديو"]):
                                        comm_map[eng_key] = cand
                                        break
                            if "تعليق" in part:
                                m = re.search(r'تعليق\s*[:\-]*\s*([\u0600-\u06FF\s]{4,30})', part)
                                if m:
                                    comm_map[eng_key] = m.group(1).strip()
                                    break
                                elif i + 1 < len(parts) and re.match(r'^[\u0600-\u06FF\s]{4,30}$', parts[i + 1]):
                                    comm_map[eng_key] = parts[i + 1]
                                    break
        except Exception as e:
            print("Source error:", url, e)

    print("Commentators found:", len(comm_map), comm_map)
    return comm_map

gmt1 = timezone(timedelta(hours=1))
now_gmt1 = datetime.now(gmt1)
seen_ids = set()
matches = []
active_leagues = {}

commentators_dict = fetch_btolat_commentators()

def find_commentator(home_name, away_name):
    h_low = home_name.lower()
    a_low = away_name.lower()
    for eng_key, comm in commentators_dict.items():
        if eng_key in h_low or eng_key in a_low:
            return comm
    return "غير محدد بعد"

def build_channels_guide(official_list, default_list, commentator):
    final_list = []
    final_list.append(f"🎙️ المعلق العربي: {commentator}")

    for d in default_list:
        final_list.append(f"🛰️ {d}")

    for ch in official_list:
        ch_clean = ch.strip()
        if not ch_clean:
            continue
        if any(ch_clean.lower() in item.lower() for item in final_list):
            continue
        if len(final_list) < 8:
            final_list.append(f"📺 {ch_clean} (بث رسمي / IPTV)")

    return final_list

for code, league_name, default_channels in LEAGUES:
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

                home_short = home["team"]["shortDisplayName"]
                away_short = away["team"]["shortDisplayName"]
                commentator = find_commentator(home_short, away_short)

                official_channels = []
                for b in comp.get("broadcasts", []):
                    for name in b.get("names", []):
                        if name and name not in official_channels:
                            official_channels.append(name)
                for gb in comp.get("geoBroadcasts", []):
                    media_name = gb.get("media", {}).get("shortName", "")
                    if media_name and media_name not in official_channels:
                        official_channels.append(media_name)

                channels_guide = build_channels_guide(official_channels, default_channels, commentator)
                short_badge = default_channels[0].split("(")[0].strip()

                matches.append({
                    "ts": ev_dt.timestamp(),
                    "code": code,
                    "league": league_name,
                    "short_badge": short_badge,
                    "commentator": commentator,
                    "channels": channels_guide,
                    "date": ev_dt.strftime("%d/%m"),
                    "time": ev_dt.strftime("%H:%M"),
                    "state": state,
                    "clock": ev["status"].get("displayClock", ""),
                    "home_name": home_short,
                    "home_logo": home["team"].get("logo", "").replace("https://", "http://"),
                    "home_score": home.get("score", "0"),
                    "away_name": away_short,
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
        extra_count = len(ev["channels"]) - 2
        ch_badge_text = ev["short_badge"] + (f" (+{extra_count})" if extra_count > 0 else "")
        comm_badge_html = f'<div class="comm-badge">🎙️ {html.escape(ev["commentator"])}</div>' if ev["commentator"] != "غير محدد بعد" else ""

        cards_html += f'''
        <div class="match-card" style="display:{display_style};" data-league="{ev['code']}" data-state="{ev['state']}" data-title="{match_title}" data-channels="{channels_json}" tabindex="0" onclick="openChannelsModal(this)">
            <div class="meta">
                <div class="league-badge">🏆 {html.escape(ev['league'])}</div>
                <div class="channel">📺 {html.escape(ch_badge_text)}</div>
                {comm_badge_html}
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

        .match-card {{
            background: #131b2e; border: 4px solid #1e293b; border-radius: 14px;
            padding: 20px 26px; margin-bottom: 14px;
            align-items: center; justify-content: space-between; cursor: pointer;
            transition: 0.15s;
        }}
        .match-card:focus, .match-card:hover {{
            border-color: #ff1e2d; background: #26121b; outline: none; transform: scale(1.015);
            box-shadow: 0 0 18px rgba(255, 30, 45, 0.45);
        }}

        .meta {{ width: 30%; display: flex; flex-direction: column; gap: 7px; }}
        .league-badge {{ font-size: 17px; color: #cbd5e1; font-weight: bold; }}
        .channel {{
            display: inline-block; background: #090d16; color: #38bdf8;
            padding: 5px 12px; border-radius: 8px; font-weight: bold; font-size: 16px;
            border: 1px solid #1e293b; width: fit-content;
        }}
        .comm-badge {{
            display: inline-block; background: #1e1b2e; color: #fbbf24;
            padding: 5px 12px; border-radius: 8px; font-weight: bold; font-size: 15px;
            border: 1px solid #4c1d95; width: fit-content;
        }}

        .teams {{ width: 70%; display: flex; align-items: center; justify-content: center; gap: 22px; }}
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
    <h1>⚽ دليل المباريات والمعلقين والأقمار</h1>
    <div class="update-time">تحديث: {now_gmt1.strftime('%H:%M')} (GMT+1)</div>
</div>

<div class="leagues-bar" id="leagues-bar">
    {league_buttons_html}
</div>

<div id="matches-container">
    <p id="empty-msg" style="display:none; text-align:center; padding:40px; font-size:20px; color:#94a3b8;">لا توجد مباريات في هذا القسم حالياً.</p>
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
</script>
</body>
</html>'''

with open("matches.html", "w", encoding="utf-8") as f:
    f.write(html_template)
