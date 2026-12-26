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
def scrape_btolat():
    results = []
    if not HAS_SCRAPER: return results
    try:
        scraper = cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False})
        url = "https://www." + "btolat" + ".com/match-score"
        resp = scraper.get(url, timeout=15)
        if resp.status_code != 200: return results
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

def fetch_espn():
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
    dates = f"{today_str.replace('-', '')}-{tomorrow_str.replace('-', '')}"
    host = "https://site.api." + "espn" + ".com"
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
                        "channels": ["🎙️ المعلق العربي: يُحدد قبل المباراة"] + get_satellites(t_code, "")
                    })
        except Exception:
            pass
    return results

all_matches = scrape_btolat()
if len(all_matches) == 0:
    print("Using ESPN backup...")
    all_matches = fetch_espn()

all_matches.sort(key=lambda x: 1 if x["state"] == "in" else 2)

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
    title = html.escape(f"{ev['h_name']} × {ev['a_name']}")
    disp = "flex" if ev["code"] == first_tab else "none"
    hl = html.escape(ev["h_logo"]) if ev["h_logo"] else SVG
    al = html.escape(ev["a_logo"]) if ev["a_logo"] else SVG

    cards_html += f'''
    <div class="match-card" style="display:{disp};" data-league="{ev['code']}" data-state="{ev['state']}" data-title="{title}" data-channels="{ch_json}" tabindex="0" onclick="openChannelsModal(this)">
        <div class="teams">
            <div class="team home"><span>{html.escape(ev['h_name'])}</span><img src="{hl}" onerror="this.onerror=null;this.src='{SVG}';"></div>
            <div class="center-col">
                <div class="league-top">{html.escape(ev['league'])}</div>
                <div class="score-box"><div class="date-tag">{ev['date']}</div><div class="score">{html.escape(ev['score'])}</div>{st_html}</div>
            </div>
            <div class="team away"><img src="{al}" onerror="this.onerror=null;this.src='{SVG}';"><span>{html.escape(ev['a_name'])}</span></div>
        </div>
    </div>'''

if len(all_matches) > 0:
    with open("template.html", "r", encoding="utf-8") as f:
        tpl = f.read()
    final_html = tpl.replace("__TIME__", now_gmt1.strftime("%H:%M")).replace("__BUTTONS__", btns_html).replace("__CARDS__", cards_html)
    with open("matches.html", "w", encoding="utf-8") as f:
        f.write(final_html)
    print(f"Updated {len(all_matches)} matches successfully.")
else:
    print("No matches fetched, keeping previous file.")
