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
ESPN_ALL = P_HTTPS + "".join(["site.api.", "espn", ".com", "/apis/site/v2/sports/soccer/all/scoreboard?dates="])
LSTV_URL = P_HTTPS + "".join(["www.", "livesoccertv", ".com", "/schedules/"])
BTOLAT_BASE = P_HTTPS + "".join(["www.", "btolat", ".com"])
BTOLAT_URL = BTOLAT_BASE + "/match-score?d="
SVG_NS = P_HTTP + "".join(["www.", "w3", ".org", "/2000/svg"])

BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "ar,en-US;q=0.9,en;q=0.8",
    "Referer": BTOLAT_BASE + "/",
    "Cache-Control": "no-cache"
}

PRIORITY_LEAGUES = [
    "Premier League", "LaLiga", "Serie A", "Bundesliga", "Ligue 1",
    "UEFA Champions League", "UEFA Europa League", "Saudi Pro League",
    "Egyptian Premier League", "Egypt Cup", "Africa Cup of Nations",
    "Botola Pro", "Ligue 1 Algeria", "Iraqi Stars League", "Jordanian Pro League"
]

TEAM_AR_MAP = {
    "Arsenal": ["ارسنال"], "Liverpool": ["ليفربول"], "Man City": ["مانشستر سيتي"],
    "Man United": ["مانشستر يونايتد"], "Chelsea": ["تشيلسي"], "Tottenham": ["توتنهام"],
    "Aston Villa": ["استون فيلا"], "Newcastle": ["نيوكاسل"],
    "Real Madrid": ["ريال مدريد"], "Barcelona": ["برشلونة", "برشلونه"],
    "Atletico Madrid": ["اتلتيكو مدريد"], "Inter": ["انتر"], "AC Milan": ["ميلان"],
    "Juventus": ["يوفنتوس"], "Napoli": ["نابولي"], "Roma": ["روما"],
    "Bayern Munich": ["بايرن"], "Dortmund": ["دورتموند"], "PSG": ["باريس"],
    "Al Hilal": ["الهلال"], "Al Nassr": ["النصر"],
    "Al Ittihad": ["الاتحاد", "اتحاد جدة", "اتحاد جده"],
    "Al Ahli": ["الاهلي", "اهلي جدة"], "Al Shabab": ["الشباب"],
    "Al Ettifaq": ["الاتفاق"], "Al Fayha": ["الفيحاء"], "Al Taawoun": ["التعاون"],
    "Al Kholood": ["الخلود"], "Al Hazem": ["الحزم"], "Al Qadsiah": ["القادسية", "القادسيه"],
    "Pyramids FC": ["بيراميدز"], "National Bank": ["البنك الاهلي"],
    "Zamalek": ["الزمالك"], "ENPPI": ["انبي", "الشرقية انبي"],
    "Al Ahly": ["الاهلي"], "Al Masry": ["المصري"],
    "Al Karkh": ["الكرخ"], "Zakho": ["زاخو"], "Duhok": ["دهوك"],
    "Al Kahrabaa": ["الكهرباء"], "Al Gharraf": ["غراف", "الغراف"], "Al Karma": ["الكرمة", "الكرمه"],
    "Naft Maysan": ["نفط ميسان"], "Karbala": ["كربلاء"],
    "Doqarah": ["دوقرة", "دوقره"], "Al Ramtha": ["الرمثا"],
    "Algeria": ["الجزائر"], "Egypt": ["مصر"], "Morocco": ["المغرب"], "Tunisia": ["تونس"]
}

LEAGUE_AR_TO_EN = {
    "الدوري السعودي": "Saudi Pro League",
    "كأس مصر": "Egypt Cup",
    "الدوري المصري": "Egyptian Premier League",
    "الدوري العراقي": "Iraqi Stars League",
    "الدوري الأردني": "Jordanian Pro League",
    "الدوري الإنجليزي": "Premier League",
    "الدوري الإسباني": "LaLiga",
    "الدوري الإيطالي": "Serie A",
    "الدوري الألماني": "Bundesliga",
    "الدوري الفرنسي": "Ligue 1",
    "دوري أبطال أوروبا": "UEFA Champions League",
    "كأس الأمم الأفريقية": "Africa Cup of Nations"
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
    "Premier League": ["🛰️ beIN Sports HD 1 (7°W / 26°E)", "🛰️ Canal+ Sport (13°E)", "🛰️ Sport 1 (4°W)", "🛰️ DAZN 1 PT (30°W)"],
    "LaLiga": ["🛰️ beIN Sports HD 3 (7°W / 26°E)", "🛰️ Movistar LaLiga (19.2°E)", "🛰️ Eleven Sports 1 (13°E)", "🛰️ ONE Sport (4°W)"],
    "Serie A": ["🛰️ AD Sports Premium 1 (7°W / IPTV)", "🛰️ Sky Sport Calcio (13°E)", "🛰️ Sport TV 2 (30°W)", "🛰️ ONE 2 Sport (4°W)"],
    "Bundesliga": ["🛰️ beIN Sports HD 5 (7°W / 26°E)", "🛰️ Sky Sport Bundesliga (19.2°E)", "🛰️ Sport 2 (4°W)"],
    "Ligue 1": ["🛰️ beIN Sports HD 4 (7°W / 26°E)", "🛰️ DAZN 1 FR (19.2°E)", "🛰️ 5 Sport (4°W)"],
    "UEFA Champions League": ["🛰️ beIN Sports HD 1 (7°W / 26°E)", "🛰️ Canal+ Sport (13°E / 19.2°E)", "🛰️ Sport TV 1 (30°W)", "🛰️ 5 Sport (4°W)"],
    "Saudi Pro League": ["🛰️ SSC 1 HD (26°E)", "🛰️ Canal+ Sport (13°E)", "🛰️ Sport TV 1 (30°W)"],
    "Egypt Cup": ["🛰️ OnTime Sports 1 (7°W)"],
    "Egyptian Premier League": ["🛰️ OnTime Sports 1 (7°W)"],
    "Iraqi Stars League": ["🛰️ Al Iraqiya Sports (7°W / 26°E)"],
    "Jordanian Pro League": ["🛰️ Jordan Sport HD (7°W / 26°E)"]
}

sc = cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False})

def clean_ar(txt):
    return txt.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه").replace("ى", "ي").strip()

def ar_to_en_team(ar_name):
    c = clean_ar(ar_name)
    for en, variants in TEAM_AR_MAP.items():
        if any(v in c for v in variants):
            return en
    return ar_name

def to_gmt1_from_ar(t):
    m = re.search(r'(\d{1,2}):(\d{2})\s*([مص]?)', t)
    if not m:
        return t
    h, mn, p = int(m.group(1)), int(m.group(2)), m.group(3)
    if p == "م" and h < 12:
        h += 12
    elif p == "ص" and h == 12:
        h = 0
    return f"{(h - 1) % 24:02d}:{mn:02d}"

def fetch_html_safe(url):
    # محاولة أولى عبر requests المباشر (يعمل غالباً مع btolat أسرع من cloudscraper)
    try:
        r = requests.get(url, headers=BROWSER_HEADERS, timeout=15)
        if r.status_code == 200 and "match-footer" in r.text:
            return r.text
    except Exception:
        pass
    # محاولة ثانية عبر cloudscraper
    try:
        r = sc.get(url, headers=BROWSER_HEADERS, timeout=20)
        if r.status_code == 200:
            return r.text
        print(f"Fetch status {r.status_code} for {url}")
    except Exception as e:
        print(f"Fetch err for {url}:", e)
    return ""

def get_btolat_full(dt_obj, day_key, lbl):
    ar_matches = []
    d_param = dt_obj.strftime("%m.%d.%Y")
    html_txt = fetch_html_safe(f"{BTOLAT_URL}{d_param}")
    if not html_txt:
        print(f"Btolat empty response for {d_param}")
        return ar_matches

    soup = BeautifulSoup(html_txt, "html.parser")
    for ft in soup.find_all("div", class_="match-footer"):
        box = ft.parent
        if not box:
            continue
        tms = box.find_all("a", class_="team")
        if len(tms) < 2:
            continue

        h2 = box.find_previous("h2")
        lg_ar = h2.get_text(strip=True) if h2 else "Football"
        lg_en = next((v for k, v in LEAGUE_AR_TO_EN.items() if k in lg_ar), lg_ar)

        t1_raw = (tms[0].find("span") or tms[0]).get_text(strip=True)
        t2_raw = (tms[1].find("span") or tms[1]).get_text(strip=True)
        t1_clean, t2_clean = clean_ar(t1_raw), clean_ar(t2_raw)

        img1, img2 = tms[0].find("img"), tms[1].find("img")
        hi = (img1.get("data-src") or img1.get("src") or "") if img1 else ""
        ai = (img2.get("data-src") or img2.get("src") or "") if img2 else ""
        if hi.startswith("/"): hi = P_HTTP + "btolat.com" + hi
        if ai.startswith("/"): ai = P_HTTP + "btolat.com" + ai
        hi = hi.replace(P_HTTPS, P_HTTP)
        ai = ai.replace(P_HTTPS, P_HTTP)

        txt = box.get_text(" ", strip=True)
        s1_el = box.find("div", class_="team1Score")
        s2_el = box.find("div", class_="team2Score")
        s1 = s1_el.get_text(strip=True) if s1_el else ""
        s2 = s2_el.get_text(strip=True) if s2_el else ""
        bdg_el = box.find("span", class_="status-badge")
        bdg = bdg_el.get_text(strip=True) if bdg_el else ""

        is_live = bool(re.search(r"مباشر|\d+\s*'", bdg)) or ("مباشر" in txt) or bool(re.search(r"\d+\s*'", txt))
        if "انتهت" in bdg or "انتهت" in txt:
            st, clk, score = "post", "FT", f"{s1} - {s2}" if (s1 != "" and s2 != "") else "FT"
        elif is_live:
            st, clk, score = "in", bdg or "LIVE", f"{s1} - {s2}" if (s1 != "" and s2 != "") else "0 - 0"
        else:
            st, clk, score = "pre", "", to_gmt1_from_ar(txt)

        pairs = []
        interps = [s.get_text(strip=True) for s in ft.find_all("span", class_="sc-interp") if s.get_text(strip=True)]
        if interps:
            for i in range(0, len(interps), 2):
                ch = interps[i]
                cm = interps[i + 1] if (i + 1) < len(interps) else ""
                if cm == "غير محدد": cm = ""
                pairs.append((ch, cm))
        else:
            pts = [p.strip() for p in ft.get_text("|", strip=True).split("|") if p.strip()]
            if pts:
                ch = pts[0]
                cm = pts[1] if len(pts) > 1 and pts[1] != "غير محدد" else ""
                pairs.append((ch, cm))

        ar_matches.append({
            "matched": False,
            "t1_clean": t1_clean,
            "t2_clean": t2_clean,
            "h_en": ar_to_en_team(t1_raw),
            "a_en": ar_to_en_team(t2_raw),
            "h_logo": hi,
            "a_logo": ai,
            "league": lg_en,
            "state": st,
            "clock": clk,
            "score": score,
            "date": lbl,
            "day": day_key,
            "pairs": pairs
        })

    print(f"Btolat fetched {len(ar_matches)} matches for {d_param}")
    return ar_matches

def find_arabic_info(h_en, a_en, ar_list):
    h_low, a_low = h_en.lower(), a_en.lower()
    h_variants = next((v for k, v in TEAM_AR_MAP.items() if k.lower() in h_low), [])
    a_variants = next((v for k, v in TEAM_AR_MAP.items() if k.lower() in a_low), [])
    if not h_variants and not a_variants:
        return None
    for item in ar_list:
        t_all = f"{item['t1_clean']} {item['t2_clean']}"
        if any(v in t_all for v in h_variants) and any(v in t_all for v in a_variants):
            item["matched"] = True
            return item
    for item in ar_list:
        t_all = f"{item['t1_clean']} {item['t2_clean']}"
        if any(v in t_all for v in h_variants) or any(v in t_all for v in a_variants):
            item["matched"] = True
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
        r = sc.get(url, headers=BROWSER_HEADERS, timeout=20)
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
            formatted = [format_channel_with_sat(c) for c in raw_chs if any(k in c.lower() for k in SAT_MAP.keys())]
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

def build_channels_list(ar_info, hn, an, lg_name, lstv_map):
    chs = []
    if ar_info:
        for ch_ar, cm_ar in ar_info["pairs"]:
            sat_tag = "(7°W)" if ("أون" in ch_ar or "اون" in ch_ar or "on" in ch_ar.lower() or "العراقية" in ch_ar or "الأردن" in ch_ar) else "(26°E / 7°W)"
            cm_txt = f" 🎙️ {cm_ar}" if cm_ar else ""
            chs.append(f"📺 {ch_ar} {sat_tag}{cm_txt}")

    lstv_chs = find_channels_for_match(hn, an, lstv_map)
    if lstv_chs:
        chs.extend(lstv_chs)
    else:
        for k_lg, v_sats in LEAGUE_SATS.items():
            if k_lg.lower() in lg_name.lower():
                chs.extend(v_sats)
                break

    if not chs:
        chs = [
            "🛰️ beIN Sports (7°W / 26°E)",
            "🛰️ Canal+ Sport (13°E)",
            "🛰️ Sport TV (30°W)"
        ]
    return list(dict.fromkeys(chs))

def scrape_all(dt_obj, day_key):
    items = []
    date_str = dt_obj.strftime("%Y%m%d")
    lbl = dt_obj.strftime("%d/%m")
    lstv_map = get_livesoccertv_channels(dt_obj)
    ar_list = get_btolat_full(dt_obj, day_key, lbl)

    url = f"{ESPN_ALL}{date_str}&limit=300"
    try:
        r = requests.get(url, headers=BROWSER_HEADERS, timeout=20)
        if r.status_code == 200:
            data = r.json()
            for ev in data.get("events", []):
                comp = ev.get("competitions", [{}])[0]
                competitors = comp.get("competitors", [])
                if len(competitors) < 2:
                    continue

                lg_obj = ev.get("league") or comp.get("league") or {}
                lg_name = lg_obj.get("name") or lg_obj.get("shortName") or "Football"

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

                ar_info = find_arabic_info(hn, an, ar_list)
                chs = build_channels_list(ar_info, hn, an, lg_name, lstv_map)

                prio = 0 if any(p.lower() in lg_name.lower() for p in PRIORITY_LEAGUES) else 1
                items.append({
                    "prio": prio, "day": day_key, "league": lg_name, "state": st,
                    "date": lbl, "score": score, "clock": clock_txt,
                    "h_name": hn, "h_logo": hi, "a_name": an, "a_logo": ai,
                    "channels": chs
                })
    except Exception as e:
        print("ESPN ALL err:", e)

    for ar_m in ar_list:
        if not ar_m["matched"]:
            chs = build_channels_list(ar_m, ar_m["h_en"], ar_m["a_en"], ar_m["league"], lstv_map)
            items.append({
                "prio": 0,
                "day": ar_m["day"],
                "league": ar_m["league"],
                "state": ar_m["state"],
                "date": ar_m["date"],
                "score": ar_m["score"],
                "clock": ar_m["clock"],
                "h_name": ar_m["h_en"],
                "h_logo": ar_m["h_logo"],
                "a_name": ar_m["a_en"],
                "a_logo": ar_m["a_logo"],
                "channels": chs
            })

    items.sort(key=lambda x: (0 if x["state"] == "in" else 1, x["prio"]))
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

print("Counts -> Live:", sum(1 for m in all_m if m["state"] == "in"), "Today:", len(today_m), "Tomorrow:", len(tom_m))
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
