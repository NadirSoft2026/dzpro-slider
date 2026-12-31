import json, html, re, time
from datetime import datetime, timedelta, timezone
import requests
import cloudscraper
from bs4 import BeautifulSoup

gmt1 = timezone(timedelta(hours=1))
now = datetime.now(gmt1)
tom = now + timedelta(days=1)

P_HTTP = "".join(["ht", "tp", "://"])
P_HTTPS = "".join(["ht", "tps", "://"])
ESPN_API = P_HTTPS + "".join(["site.api.", "espn", ".com", "/apis/site/v2/sports/soccer/"])
LSTV_URL = P_HTTPS + "".join(["www.", "livesoccertv", ".com", "/schedules/"])
BTOLAT_URL = P_HTTPS + "".join(["www.", "btolat", ".com", "/match-score?d="])
SVG_NS = P_HTTP + "".join(["www.", "w3", ".org", "/2000/svg"])

# قائمة شاملة لأهم البطولات العالمية والعربية
LEAGUES = [
    ("eng.1", "Premier League"),
    ("eng.2", "EFL Championship"),
    ("esp.1", "LaLiga"),
    ("ita.1", "Serie A"),
    ("ger.1", "Bundesliga"),
    ("fra.1", "Ligue 1"),
    ("uefa.champions", "UEFA Champions League"),
    ("uefa.europa", "UEFA Europa League"),
    ("uefa.europa.conf", "UEFA Conference League"),
    ("ksa.1", "Saudi Pro League"),
    ("egy.1", "Egyptian Premier League"),
    ("egy.cup", "Egypt Cup"),
    ("mar.1", "Botola Pro"),
    ("alg.1", "Ligue 1 Algeria"),
    ("uae.1", "UAE Pro League"),
    ("qat.1", "Qatar Stars League"),
    ("caf.champions", "CAF Champions League"),
    ("caf.confed", "CAF Confederation Cup"),
    ("caf.nations", "Africa Cup of Nations"),
    ("afc.champions", "AFC Champions League"),
]

# قاموس مرن يقبل أكثر من صيغة لاسم الفريق بالعربية
TEAM_AR_MAP = {
    "arsenal": ["ارسنال"],
    "liverpool": ["ليفربول"],
    "manchester city": ["مانشستر سيتي"],
    "man city": ["مانشستر سيتي"],
    "manchester united": ["مانشستر يونايتد"],
    "man united": ["مانشستر يونايتد"],
    "chelsea": ["تشيلسي"],
    "tottenham": ["توتنهام"],
    "aston villa": ["استون فيلا"],
    "newcastle": ["نيوكاسل"],
    "real madrid": ["ريال مدريد"],
    "barcelona": ["برشلونة", "برشلونه"],
    "atletico madrid": ["اتلتيكو مدريد"],
    "athletic club": ["اتلتيك بلباو"],
    "real sociedad": ["ريال سوسيداد"],
    "villarreal": ["فياريال"],
    "real betis": ["ريال بيتيس"],
    "sevilla": ["اشبيلية", "اشبيليه"],
    "inter": ["انتر"],
    "milan": ["ميلان"],
    "juventus": ["يوفنتوس"],
    "napoli": ["نابولي"],
    "roma": ["روما"],
    "lazio": ["لاتسيو"],
    "atalanta": ["اتالانتا"],
    "bayern": ["بايرن"],
    "dortmund": ["دورتموند"],
    "leverkusen": ["ليفركوزن"],
    "psg": ["باريس"],
    "paris": ["باريس"],
    "marseille": ["مارسيليا"],
    "lyon": ["ليون"],
    "monaco": ["موناكو"],
    "lille": ["ليل"],
    "al hilal": ["الهلال"],
    "al nassr": ["النصر"],
    "al ittihad": ["الاتحاد", "اتحاد جدة", "اتحاد جده"],
    "al ahli": ["الاهلي", "اهلي جدة", "اهلي جده"],
    "al shabab": ["الشباب"],
    "al ettifaq": ["الاتفاق"],
    "al fayha": ["الفيحاء"],
    "al taawoun": ["التعاون"],
    "al kholood": ["الخلود"],
    "al hazem": ["الحزم"],
    "al qadsiah": ["القادسية", "القادسيه"],
    "al fateh": ["الفتح"],
    "al raed": ["الرائد"],
    "damac": ["ضمك"],
    "al okhdood": ["الاخدود"],
    "al orubah": ["العروبة", "العروبه"],
    "al riyadh": ["الرياض"],
    "al wehda": ["الوحدة", "الوحده"],
    "al khaleej": ["الخليج"],
    "pyramids": ["بيراميدز"],
    "national bank": ["البنك الاهلي"],
    "zamalek": ["الزمالك"],
    "enppi": ["انبي", "الشرقية انبي"],
    "al ahly": ["الاهلي"],
    "al masry": ["المصري"],
    "ismaily": ["الاسماعيلي"],
    "ceramica": ["سيراميكا"],
    "algeria": ["الجزائر"],
    "egypt": ["مصر"],
    "morocco": ["المغرب"],
    "tunisia": ["تونس"],
}

SAT_MAP = {
    "bein sports": "7°W / 26°E",
    "ssc": "26°E",
    "thmanyah": "26°E",
    "ثمانية": "26°E",
    "on sport": "7°W",
    "أون سبورت": "7°W",
    "اون سبورت": "7°W",
    "ad sports": "7°W / 26°E",
    "canal+ sport": "13°E / 19.2°E",
    "canal+": "19.2°E / 13°E",
    "movistar": "19.2°E",
    "dazn": "19.2°E / 30°W",
    "sky sport": "19.2°E / 13°E",
    "eleven sports": "13°E / 30°W",
    "polsat": "13°E",
    "sport tv": "30°W",
    "sport 1": "4°W / 19.2°E",
    "sport 2": "4°W",
    "5 sport": "4°W",
    "one": "4°W",
    "arena sport": "16°E",
    "sport klub": "16°E",
    "tnt sports": "28.2°E",
    "entv": "7°W / 22°W",
    "programme national": "7°W / 22°W"
}

LEAGUE_SATS = {
    "Premier League": [
        "🛰️ beIN Sports HD 1 (7°W / 26°E)",
        "🛰️ Canal+ Sport (13°E)",
        "🛰️ Sport 1 (4°W)",
        "🛰️ DAZN 1 PT (30°W)"
    ],
    "LaLiga": [
        "🛰️ beIN Sports HD 3 (7°W / 26°E)",
        "🛰️ Movistar LaLiga (19.2°E)",
        "🛰️ Eleven Sports 1 (13°E)",
        "🛰️ ONE Sport (4°W)"
    ],
    "Serie A": [
        "🛰️ AD Sports Premium 1 (7°W / IPTV)",
        "🛰️ Sky Sport Calcio (13°E)",
        "🛰️ Sport TV 2 (30°W)",
        "🛰️ ONE 2 Sport (4°W)"
    ],
    "Bundesliga": [
        "🛰️ beIN Sports HD 5 (7°W / 26°E)",
        "🛰️ Sky Sport Bundesliga (19.2°E)",
        "🛰️ Sport 2 (4°W)"
    ],
    "Ligue 1": [
        "🛰️ beIN Sports HD 4 (7°W / 26°E)",
        "🛰️ DAZN 1 FR (19.2°E)",
        "🛰️ 5 Sport (4°W)"
    ],
    "UEFA Champions League": [
        "🛰️ beIN Sports HD 1 (7°W / 26°E)",
        "🛰️ Canal+ Sport (13°E / 19.2°E)",
        "🛰️ Sport TV 1 (30°W)",
        "🛰️ 5 Sport (4°W)"
    ],
    "UEFA Europa League": [
        "🛰️ beIN Sports HD 2 (7°W / 26°E)",
        "🛰️ Canal+ Foot (19.2°E)",
        "🛰️ Sport TV 2 (30°W)",
        "🛰️ Sport 1 (4°W)"
    ],
    "Saudi Pro League": [
        "🛰️ SSC 1 HD (26°E)",
        "🛰️ Canal+ Sport (13°E)",
        "🛰️ Sport TV 1 (30°W)"
    ],
    "Egyptian Premier League": [
        "🛰️ OnTime Sports 1 (7°W)"
    ],
    "Egypt Cup": [
        "🛰️ OnTime Sports 1 (7°W)"
    ],
    "Africa Cup of Nations": [
        "🛰️ ENTV Programme National (7°W / 22°W)",
        "🛰️ beIN Sports MAX 1 (7°W / 26°E)",
        "🛰️ Sport 1 (4°W)"
    ]
}

sc = cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False})

def clean_ar(txt):
    return txt.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه").replace("ى", "ي").strip()

def get_btolat_commentators(dt_obj):
    """جلب القنوات والمعلقين من btolat.com بدقة"""
    ar_data = []
    d_param = dt_obj.strftime("%m.%d.%Y")
    try:
        r = sc.get(f"{BTOLAT_URL}{d_param}", timeout=20)
        if r.status_code != 200:
            print(f"Btolat status {r.status_code} for {d_param}")
            return ar_data
        soup = BeautifulSoup(r.text, "html.parser")
        for ft in soup.find_all("div", class_="match-footer"):
            box = ft.parent
            if not box:
                continue
            tms = box.find_all("a", class_="team")
            if len(tms) < 2:
                continue
            t1 = clean_ar((tms[0].find("span") or tms[0]).get_text(strip=True))
            t2 = clean_ar((tms[1].find("span") or tms[1]).get_text(strip=True))

            # استخراج أزواج (القناة + المعلق) من footer
            pairs = []
            interps = [s.get_text(strip=True) for s in ft.find_all("span", class_="sc-interp") if s.get_text(strip=True)]
            if interps:
                for i in range(0, len(interps), 2):
                    ch = interps[i]
                    cm = interps[i + 1] if (i + 1) < len(interps) else ""
                    if cm == "غير محدد":
                        cm = ""
                    pairs.append((ch, cm))
            else:
                pts = [p.strip() for p in ft.get_text("|", strip=True).split("|") if p.strip()]
                if pts:
                    ch = pts[0]
                    cm = pts[1] if len(pts) > 1 and pts[1] != "غير محدد" else ""
                    pairs.append((ch, cm))

            if pairs:
                ar_data.append({"t1": t1, "t2": t2, "pairs": pairs})
    except Exception as e:
        print("Btolat err:", e)
    print(f"Btolat fetched {len(ar_data)} matches with commentators for {d_param}")
    return ar_data

def find_arabic_info(h_en, a_en, ar_list):
    h_low, a_low = h_en.lower(), a_en.lower()
    h_variants = next((v for k, v in TEAM_AR_MAP.items() if k in h_low), [])
    a_variants = next((v for k, v in TEAM_AR_MAP.items() if k in a_low), [])
    if not h_variants and not a_variants:
        return None

    for item in ar_list:
        t_all = f"{item['t1']} {item['t2']}"
        h_match = any(v in t_all for v in h_variants)
        a_match = any(v in t_all for v in a_variants)
        if h_match and a_match:
            return item
    for item in ar_list:
        t_all = f"{item['t1']} {item['t2']}"
        if any(v in t_all for v in h_variants) or any(v in t_all for v in a_variants):
            return item
    return None

def format_channel_with_sat(ch_name):
    low = ch_name.lower()
    for key, sat in SAT_MAP.items():
        if key in low:
            return f"🛰️ {ch_name} ({sat})"
    return f"📺 {ch_name}"

def get_livesoccertv_channels(dt_obj):
    date_str = dt_obj.strftime("%Y-%m-%d")
    url = f"{LSTV_URL}{date_str}/"
    matches_channels = {}
    try:
        r = sc.get(url, timeout=20)
        if r.status_code != 200:
            return matches_channels
        soup = BeautifulSoup(r.text, "html.parser")
        for row in soup.select("tr.matchrow"):
            match_link = row.select_one("td.match a")
            chs_td = row.select_one("td.channels")
            if not match_link or not chs_td:
                continue
            title = match_link.get_text(" ", strip=True).lower()
            raw_chs = [a.get_text(strip=True) for a in chs_td.find_all("a") if a.get_text(strip=True)]
            formatted = []
            for c in raw_chs:
                if any(k in c.lower() for k in SAT_MAP.keys()):
                    formatted.append(format_channel_with_sat(c))
            if not formatted:
                formatted = [f"📺 {c}" for c in raw_chs[:6]]
            matches_channels[title] = list(dict.fromkeys(formatted))
    except Exception as e:
        print("LiveSoccerTV err:", e)
    return matches_channels

def normalize_words(name):
    ignore = {"fc", "cf", "sc", "afc", "ac", "as", "real", "club", "de", "united", "city"}
    words = [w for w in re.findall(r'[a-z]+', name.lower()) if len(w) > 2 and w not in ignore]
    return words or [name.lower().split()[0]]

def find_channels_for_match(h_name, a_name, lstv_map):
    h_words = normalize_words(h_name)
    a_words = normalize_words(a_name)
    for title, chs in lstv_map.items():
        if any(w in title for w in h_words) and any(w in title for w in a_words):
            return chs
    return []

def scrape_all(dt_obj, day_key):
    items = []
    date_str = dt_obj.strftime("%Y%m%d")
    lbl = dt_obj.strftime("%d/%m")
    lstv_map = get_livesoccertv_channels(dt_obj)
    ar_list = get_btolat_commentators(dt_obj)

    for slug, lg_name in LEAGUES:
        url = f"{ESPN_API}{slug}/scoreboard?dates={date_str}"
        try:
            r = requests.get(url, timeout=15)
            if r.status_code != 200:
                continue
            data = r.json()

            for ev in data.get("events", []):
                comp = ev.get("competitions", [{}])[0]
                competitors = comp.get("competitors", [])
                if len(competitors) < 2:
                    continue

                home = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0])
                away = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1])

                hn = home.get("team", {}).get("shortDisplayName") or home.get("team", {}).get("name", "Home")
                an = away.get("team", {}).get("shortDisplayName") or away.get("team", {}).get("name", "Away")

                hi = home.get("team", {}).get("logo", "").replace(P_HTTPS, P_HTTP)
                ai = away.get("team", {}).get("logo", "").replace(P_HTTPS, P_HTTP)

                s1 = home.get("score", "0")
                s2 = away.get("score", "0")

                status_obj = ev.get("status", {})
                st_type = status_obj.get("type", {}).get("state", "pre")
                clk = status_obj.get("displayClock", "")

                raw_date = ev.get("date", "")
                match_time = ""
                if raw_date:
                    dt_utc = datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
                    match_time = dt_utc.astimezone(gmt1).strftime("%H:%M")

                if st_type == "post":
                    st, clock_txt, score = "post", "FT", f"{s1} - {s2}"
                elif st_type == "in":
                    st, clock_txt, score = "in", clk or "LIVE", f"{s1} - {s2}"
                else:
                    st, clock_txt, score = "pre", "", match_time

                chs = []
                # 1. إضافة كل قناة عربية ومعلقها من btolat في سطر مستقل
                ar_info = find_arabic_info(hn, an, ar_list)
                if ar_info:
                    for ch_ar, cm_ar in ar_info["pairs"]:
                        sat_tag = "(7°W)" if ("أون" in ch_ar or "اون" in ch_ar or "on" in ch_ar.lower()) else "(26°E / 7°W)"
                        cm_txt = f" 🎙️ {cm_ar}" if cm_ar else ""
                        chs.append(f"📺 {ch_ar} {sat_tag}{cm_txt}")

                # 2. إضافة القنوات الأجنبية (كل قناة وحدها بدون تردد)
                lstv_chs = find_channels_for_match(hn, an, lstv_map)
                if lstv_chs:
                    chs.extend(lstv_chs)
                else:
                    chs.extend(LEAGUE_SATS.get(lg_name, []))

                if not chs:
                    chs = [
                        "🛰️ beIN Sports (7°W / 26°E)",
                        "🛰️ Canal+ Sport (13°E)",
                        "🛰️ Sport TV (30°W)"
                    ]

                items.append({
                    "day": day_key,
                    "league": lg_name,
                    "state": st,
                    "date": lbl,
                    "score": score,
                    "clock": clock_txt,
                    "h_name": hn,
                    "h_logo": hi,
                    "a_name": an,
                    "a_logo": ai,
                    "channels": list(dict.fromkeys(chs))
                })
        except Exception as e:
            print(f"ESPN err ({slug}):", e)
        time.sleep(0.2)

    return items

today_m = scrape_all(now, "today")
tom_m = scrape_all(tom, "tomorrow")
all_m = today_m + tom_m

SVG = f"data:image/svg+xml;utf8,<svg xmlns='{SVG_NS}' viewBox='0 0 64 64'><circle cx='32' cy='32' r='30' fill='%231e293b' stroke='%2338bdf8' stroke-width='3'/><text x='32' y='40' font-size='26' text-anchor='middle' fill='%23fff'>⚽</text></svg>"

cards = ""
for ev in all_m:
    if ev["state"] == "in":
        st = f'<div class="live">● LIVE ({html.escape(ev["clock"])})</div>'
    elif ev["state"] == "post":
        st = '<div style="color:#94a3b8;font-size:16px;margin-top:4px;">FT</div>'
    else:
        st = '<div class="upcoming">Upcoming</div>'

    cards += f'''<div class="match-card" style="display:flex;" data-day="{ev['day']}" data-state="{ev['state']}" data-title="{html.escape(ev['h_name']+' vs '+ev['a_name'])}" data-channels="{html.escape(json.dumps(ev['channels'], ensure_ascii=False))}" tabindex="0" onclick="openModal(this)"><div class="teams"><div class="team home"><span>{html.escape(ev['h_name'])}</span><img src="{html.escape(ev['h_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"></div><div class="center-col"><div class="league-top">{html.escape(ev['league'])}</div><div class="score-box"><div class="date-tag">{ev['date']}</div><div class="score">{html.escape(ev['score'])}</div>{st}</div></div><div class="team away"><img src="{html.escape(ev['a_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"><span>{html.escape(ev['a_name'])}</span></div></div></div>'''

print("Counts -> Today:", len(today_m), "Tomorrow:", len(tom_m))
with open("template.html", "r", encoding="utf-8") as f:
    tpl = f.read()

out = (tpl.replace("__TIME__", now.strftime("%H:%M"))
          .replace("__LIVE_COUNT__", str(sum(1 for m in all_m if m["state"] == "in")))
          .replace("__TODAY_COUNT__", str(len(today_m)))
          .replace("__TOM_COUNT__", str(len(tom_m)))
          .replace("__CARDS__", cards if cards else '<div style="text-align:center;padding:30px;color:#94a3b8;">No matches found for today or tomorrow.</div>'))

with open("matches.html", "w", encoding="utf-8") as f:
    f.write(out)
print("Successfully updated matches.html")
