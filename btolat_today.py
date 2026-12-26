import urllib.request, json, html, re
from datetime import datetime, timedelta, timezone
import cloudscraper
from bs4 import BeautifulSoup

gmt1 = timezone(timedelta(hours=1))
now_gmt1 = datetime.now(gmt1)
today_str = now_gmt1.strftime("%Y-%m-%d")
today_label = now_gmt1.strftime("%d/%m")
tom_dt = now_gmt1 + timedelta(days=1)
tom_str = tom_dt.strftime("%Y%m%d")
tom_label = tom_dt.strftime("%d/%m")

def map_code(t):
    if "الجزائر" in t: return "alg"
    if "الإنجليزي" in t and "الدرجة" not in t: return "eng"
    if "الإسباني" in t or "الاسباني" in t: return "esp"
    if "الإيطالي" in t or "الايطالي" in t: return "ita"
    if "الفرنسي" in t: return "fra"
    if "الألماني" in t or "الالماني" in t: return "ger"
    if "أبطال أوروبا" in t or "ابطال اوروبا" in t: return "ucl"
    if "السعودي" in t: return "ksa"
    return "other"

def get_sats(code, ch):
    sats = [f"🇸🇦 {ch} (Nilesat 7°W / Es'hailSat 26°E / IPTV)"] if ch else []
    m = {
        "alg": ["ENTV الأرضية / السادسة (Nilesat 7°W / IPTV)"],
        "eng": ["Sport 1 / Sport 2 (Amos 4°W / IPTV)", "Canal+ PL / Viaplay (Hotbird 13°E)", "DAZN 1 PT (Hispasat 30°W)", "Spiler TV (Thor 0.8°W)"],
        "esp": ["ONE Sport (Amos 4°W / IPTV)", "Eleven Sports 1 (Hotbird 13°E)", "Movistar / DAZN (Astra 19.2°E / Hispasat 30°W)"],
        "ita": ["ONE 2 Sport (Amos 4°W / IPTV)", "Sky Calcio / Eleven (Hotbird 13°E)", "Sport TV (Hispasat 30°W)"],
        "fra": ["5 Sport (Amos 4°W / IPTV)", "Canal+ / DAZN FR (Astra 19.2°E)"],
        "ger": ["Sport 1 / Sport 2 (Amos 4°W / IPTV)", "Sky Bundesliga (Astra 19.2°E / Thor 0.8°W)"],
        "ucl": ["5 Sport (Amos 4°W / IPTV)", "Canal+ / Polsat (Hotbird 13°E / Astra 19.2°E)", "Sport TV 1 (Hispasat 30°W)"],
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
all_matches = []

try:
    scraper = cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False})
    url_btolat = "https://www." + "btolat" + ".com/matches?date=" + today_str
    resp = scraper.get(url_btolat, timeout=15)
    if resp.status_code == 200:
        soup = BeautifulSoup(resp.text, "html.parser")
        for footer in soup.find_all("div", class_="match-footer"):
            box = footer.parent
            if not box: continue
            teams = box.find_all("a", class_="team")
            if len(teams) < 2: continue
            txt = box.get_text(" | ", strip=True)
            h2 = box.find_previous("h2")
            league = h2.get_text(strip=True) if h2 else "مباراة"
            code = map_code(league)
            hn = (teams[0].find("span") or teams[0]).get_text(strip=True)
            an = (teams[1].find("span") or teams[1]).get_text(strip=True)
            hi = (teams[0].find("img").get("data-src") or teams[0].find("img").get("src") or "") if teams[0].find("img") else ""
            ai = (teams[1].find("img").get("data-src") or teams[1].find("img").get("src") or "") if teams[1].find("img") else ""
            if hi.startswith("/"): hi = "http://btolat.com" + hi
            if ai.startswith("/"): ai = "http://btolat.com" + ai

            is_finished = ("انتهت" in txt)
            is_live = (not is_finished) and ("مباشر" in txt or "'" in txt or "الشوط" in txt)
            if is_finished:
                state = "post"
                nums = re.findall(r'\b\d+\b', txt)
                clock, sc = "انتهت", f"{nums[-2]} - {nums[-1]}" if len(nums) >= 2 else "انتهت"
            elif is_live:
                state = "in"
                nums = re.findall(r'\b\d+\b', txt)
                clk = re.search(r"(\d+['\+]\d*)", txt)
                clock = clk.group(1) if clk else "مباشر"
                sc = f"{nums[-2]} - {nums[-1]}" if len(nums) >= 2 else "0 - 0"
            else:
                state = "pre"
                clock, sc = "", to_gmt1(txt)

            interps = [s.get_text(strip=True) for s in footer.find_all("span", class_="sc-interp") if s.get_text(strip=True)]
            ch = interps[0] if len(interps) >= 1 else ""
            comm = interps[1] if len(interps) >= 2 else "غير محدد بعد"
            all_matches.append({
                "day": "today", "league": league, "state": state,
                "date": today_label, "score": sc, "clock": clock,
                "h_name": hn, "h_logo": hi.replace("https://", "http://"),
                "a_name": an, "a_logo": ai.replace("https://", "http://"),
                "channels": [f"🎙️ المعلق العربي: {comm}"] + get_sats(code, ch)
            })
except Exception as e:
    print("Btolat error:", e)

espn_list = [
    ("alg.1", "alg", "الرابطة الجزائرية"), ("eng.1", "eng", "الدوري الإنجليزي"),
    ("eng.2", "eng", "دوري الدرجة الأولى الإنجليزي"), ("esp.1", "esp", "الدوري الإسباني"),
    ("ita.1", "ita", "الدوري الإيطالي"), ("fra.1", "fra", "الدوري الفرنسي"),
    ("ger.1", "ger", "الدوري الألماني"), ("ned.1", "ned", "الدوري الهولندي"),
    ("por.1", "por", "الدوري البرتغالي"), ("sco.1", "sco", "الدوري الأسكتلندي"),
    ("uefa.champions", "ucl", "دوري أبطال أوروبا"), ("uefa.europa", "uel", "الدوري الأوروبي"),
    ("caf.champions", "caf", "دوري أبطال أفريقيا"), ("ksa.1", "ksa", "الدوري السعودي"),
    ("qat.1", "qat", "الدوري القطري"), ("mar.1", "mar", "الدوري المغربي"),
    ("tun.1", "tun", "الدوري التونسي"), ("egy.1", "egy", "الدوري المصري")
]
HOST = "https://site.api." + "espn" + ".com"

if sum(1 for m in all_matches if m["day"] == "today") == 0:
    today_espn = now_gmt1.strftime("%Y%m%d")
    for e_code, t_code, title in espn_list:
        try:
            u = f"{HOST}/apis/site/v2/sports/soccer/{e_code}/scoreboard?dates={today_espn}"
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as r:
                d = json.loads(r.read().decode("utf-8"))
                for ev in d.get("events", []):
                    st_e = ev["status"]["type"]["state"]
                    dt = datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(gmt1)
                    comp = ev["competitions"][0]
                    c0, c1 = comp["competitors"][0], comp["competitors"][1]
                    home = c0 if c0["homeAway"] == "home" else c1
                    away = c0 if c0["homeAway"] == "away" else c1
                    sc_e = f"{home.get('score','0')} - {away.get('score','0')}" if st_e in ("in", "post") else dt.strftime("%H:%M")
                    all_matches.append({
                        "day": "today", "league": title, "state": st_e,
                        "date": today_label, "score": sc_e,
                        "clock": "انتهت" if st_e == "post" else ev["status"].get("displayClock", ""),
                        "h_name": home["team"]["shortDisplayName"],
                        "h_logo": home["team"].get("logo", "").replace("https://", "http://"),
                        "a_name": away["team"]["shortDisplayName"],
                        "a_logo": away["team"].get("logo", "").replace("https://", "http://"),
                        "channels": ["🎙️ المعلق العربي: يُحدد قبل المباراة"] + get_sats(t_code, "")
                    })
        except Exception:
            pass

seen = set()
for e_code, t_code, title in espn_list:
    try:
        url = f"{HOST}/apis/site/v2/sports/soccer/{e_code}/scoreboard?dates={tom_str}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            for ev in data.get("events", []):
                if ev["id"] in seen: continue
                seen.add(ev["id"])
                dt = datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(gmt1)
                comp = ev["competitions"][0]
                c0, c1 = comp["competitors"][0], comp["competitors"][1]
                home = c0 if c0["homeAway"] == "home" else c1
                away = c0 if c0["homeAway"] == "away" else c1
                all_matches.append({
                    "day": "tomorrow", "league": title, "state": "pre",
                    "date": tom_label, "score": dt.strftime("%H:%M"), "clock": "",
                    "h_name": home["team"]["shortDisplayName"],
                    "h_logo": home["team"].get("logo", "").replace("https://", "http://"),
                    "a_name": away["team"]["shortDisplayName"],
                    "a_logo": away["team"].get("logo", "").replace("https://", "http://"),
                    "channels": ["🎙️ المعلق العربي: يُحدد يوم المباراة"] + get_sats(t_code, "")
                })
    except Exception:
        pass

live_count = sum(1 for m in all_matches if m["state"] == "in")
today_count = sum(1 for m in all_matches if m["day"] == "today")
tom_count = sum(1 for m in all_matches if m["day"] == "tomorrow")

SVG = "data:image/svg+xml;utf8,<svg xmlns='http://w3.org' viewBox='0 0 64 64'><circle cx='32' cy='32' r='30' fill='%231e293b' stroke='%2338bdf8' stroke-width='3'/><text x='32' y='40' font-size='26' text-anchor='middle' fill='%23fff'>⚽</text></svg>"
cards = ""
for ev in all_matches:
    if ev["state"] == "in":
        st = f'<div class="live">● مباشر ({html.escape(ev["clock"])})</div>'
    elif ev["state"] == "post":
        st = '<div style="color:#94a3b8; font-size:16px; margin-top:4px;">انتهت</div>'
    else:
        st = '<div class="upcoming">قادمة</div>'

    cards += f'''<div class="match-card" style="display:flex;" data-day="{ev['day']}" data-state="{ev['state']}" data-title="{html.escape(ev['h_name'] + ' × ' + ev['a_name'])}" data-channels="{html.escape(json.dumps(ev['channels'], ensure_ascii=False))}" tabindex="0" onclick="openModal(this)"><div class="teams"><div class="team home"><span>{html.escape(ev['h_name'])}</span><img src="{html.escape(ev['h_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"></div><div class="center-col"><div class="league-top">{html.escape(ev['league'])}</div><div class="score-box"><div class="date-tag">{ev['date']}</div><div class="score">{html.escape(ev['score'])}</div>{st}</div></div><div class="team away"><img src="{html.escape(ev['a_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"><span>{html.escape(ev['a_name'])}</span></div></div></div>'''

if len(all_matches) > 0:
    with open("template.html", "r", encoding="utf-8") as f:
        tpl = f.read()
    out = (tpl.replace("__TIME__", now_gmt1.strftime("%H:%M"))
              .replace("__LIVE_COUNT__", str(live_count))
              .replace("__TODAY_COUNT__", str(today_count))
              .replace("__TOM_COUNT__", str(tom_count))
              .replace("__CARDS__", cards))
    with open("matches.html", "w", encoding="utf-8") as f:
        f.write(out)
    print(f"Success -> Live: {live_count}, Today: {today_count}, Tomorrow: {tom_count}")
