import json, html, re
from datetime import datetime, timedelta, timezone
import cloudscraper
from bs4 import BeautifulSoup

gmt1 = timezone(timedelta(hours=1))
now_gmt1 = datetime.now(gmt1)
today_str = now_gmt1.strftime("%Y-%m-%d")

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

def map_code(t):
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

def get_sats(code, ch):
    sats = [f"🇸🇦 {ch} (Nilesat 7°W / Es'hailSat 26°E / IPTV)"] if ch else []
    m = {
        "alg": ["ENTV الأرضية / السادسة (Nilesat 7°W / IPTV)"],
        "eng": ["Sport 1 / Sport 2 (Amos 4°W / IPTV)", "Canal+ PL / Viaplay (Hotbird 13°E)", "DAZN 1 PT (Hispasat 30°W)", "Spiler TV (Thor 0.8°W)"],
        "esp": ["ONE Sport (Amos 4°W / IPTV)", "Eleven Sports 1 (Hotbird 13°E)", "Movistar / DAZN (Astra 19.2°E / Hispasat 30°W)", "Digi Sport (Thor 0.8°W)"],
        "ita": ["ONE 2 Sport (Amos 4°W / IPTV)", "Sky Calcio / Eleven (Hotbird 13°E)", "Sport TV (Hispasat 30°W)", "Arena Sport (Thor 0.8°W)"],
        "fra": ["5 Sport (Amos 4°W / IPTV)", "Eleven Sports PL (Hotbird 13°E)", "Canal+ / DAZN FR (Astra 19.2°E)"],
        "ger": ["Sport 1 / Sport 2 (Amos 4°W / IPTV)", "Sky Bundesliga (Astra 19.2°E / Thor 0.8°W)"],
        "ucl": ["5 Sport (Amos 4°W / IPTV)", "Canal+ / Polsat (Hotbird 13°E / Astra 19.2°E)", "Sport TV 1 (Hispasat 30°W / Thor 0.8°W)"],
        "ksa": ["SSC 1 HD (Badr 26°E عرب سات / IPTV)", "Sport 1 (Amos 4°W)"]
    }
    for x in m.get(code, ["قنوات IPTV الرياضية المتنوعة"]):
        sats.append(f"🛰️ {x}")
    return sats

def to_gmt1(txt):
    m = re.search(r'(\d{1,2}):(\d{2})\s*([مص]?)', txt)
    if not m: return txt
    h, mins, p = int(m.group(1)), int(m.group(2)), m.group(3)
    if p == "م" and h < 12: h += 12
    elif p == "ص" and h == 12: h = 0
    return f"{(h - 1) % 24:02d}:{mins:02d}"

matches = []
try:
    scraper = cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False})
    resp = scraper.get("https://www." + "btolat.com" + "/matches?date=" + today_str, timeout=15)
    if resp.status_code == 200:
        soup = BeautifulSoup(resp.text, "html.parser")
        for footer in soup.find_all("div", class_="match-footer"):
            box = footer.parent
            if not box: continue
            teams = box.find_all("a", class_="team")
            if len(teams) < 2: continue
            txt = box.get_text(" | ", strip=True)
            if "انتهت" in txt: continue
            h2 = box.find_previous("h2")
            league = h2.get_text(strip=True) if h2 else "بطولات"
            code = map_code(league)
            hn = (teams[0].find("span") or teams[0]).get_text(strip=True)
            an = (teams[1].find("span") or teams[1]).get_text(strip=True)
            hi = (teams[0].find("img").get("data-src") or teams[0].find("img").get("src") or "") if teams[0].find("img") else ""
            ai = (teams[1].find("img").get("data-src") or teams[1].find("img").get("src") or "") if teams[1].find("img") else ""
            if hi.startswith("/"): hi = "http://btolat.com" + hi
            if ai.startswith("/"): ai = "http://btolat.com" + ai
            is_live = ("مباشر" in txt or "'" in txt or "الشوط" in txt)
            if is_live:
                nums = re.findall(r'\b\d+\b', txt)
                clk = re.search(r"(\d+['\+]\d*)", txt)
                clock = clk.group(1) if clk else "مباشر"
                sc = f"{nums[-2]} - {nums[-1]}" if len(nums) >= 2 else "0 - 0"
            else:
                clock, sc = "", to_gmt1(txt)
            interps = [s.get_text(strip=True) for s in footer.find_all("span", class_="sc-interp") if s.get_text(strip=True)]
            ch = interps[0] if len(interps) >= 1 else ""
            comm = interps[1] if len(interps) >= 2 else "غير محدد بعد"
            matches.append({
                "code": code, "league": league, "state": "in" if is_live else "pre",
                "date": now_gmt1.strftime("%d/%m"), "score": sc, "clock": clock,
                "h_name": hn, "h_logo": hi.replace("https://", "http://"),
                "a_name": an, "a_logo": ai.replace("https://", "http://"),
                "channels": [f"🎙️ المعلق العربي: {comm}"] + get_sats(code, ch)
            })
except Exception as e:
    print("Btolat error:", e)

matches.sort(key=lambda x: 1 if x["state"] == "in" else 2)
avail = {m["code"] for m in matches}
first_tab = next((c for c, _ in MAIN_TABS if c in avail), "eng")

btns = '<button class="tab-btn live-tab" tabindex="0" onclick="filterLeague(\'live\', this)">● مباشر</button>\n'
for c, name in MAIN_TABS:
    cls = " active" if c == first_tab else ""
    btns += f'<button class="tab-btn{cls}" tabindex="0" onclick="filterLeague(\'{c}\', this)">{html.escape(name)}</button>\n'

SVG = "data:image/svg+xml;utf8,<svg xmlns='http://w3.org' viewBox='0 0 64 64'><circle cx='32' cy='32' r='30' fill='%231e293b' stroke='%2338bdf8' stroke-width='3'/><text x='32' y='40' font-size='26' text-anchor='middle' fill='%23fff'>⚽</text></svg>"
cards = ""
for ev in matches:
    st = f'<div class="live">● مباشر ({html.escape(ev["clock"])})</div>' if ev["state"] == "in" else '<div class="upcoming">قادمة</div>'
    disp = "flex" if ev["code"] == first_tab else "none"
    cards += f'''<div class="match-card" style="display:{disp};" data-league="{ev['code']}" data-state="{ev['state']}" data-title="{html.escape(ev['h_name'] + ' × ' + ev['a_name'])}" data-channels="{html.escape(json.dumps(ev['channels'], ensure_ascii=False))}" tabindex="0" onclick="openModal(this)"><div class="teams"><div class="team home"><span>{html.escape(ev['h_name'])}</span><img src="{html.escape(ev['h_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"></div><div class="center-col"><div class="league-top">{html.escape(ev['league'])}</div><div class="score-box"><div class="date-tag">{ev['date']}</div><div class="score">{html.escape(ev['score'])}</div>{st}</div></div><div class="team away"><img src="{html.escape(ev['a_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"><span>{html.escape(ev['a_name'])}</span></div></div></div>'''

if len(matches) > 0:
    with open("template.html", "r", encoding="utf-8") as f:
        tpl = f.read()
    out = tpl.replace("__TIME__", now_gmt1.strftime("%H:%M")).replace("__BUTTONS__", btns).replace("__CARDS__", cards)
    with open("matches.html", "w", encoding="utf-8") as f:
        f.write(out)
    print("Btolat updated:", len(matches))
