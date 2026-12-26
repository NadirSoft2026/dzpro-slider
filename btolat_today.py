import json, html, re, time
from datetime import datetime, timedelta, timezone
import cloudscraper
from bs4 import BeautifulSoup

gmt1 = timezone(timedelta(hours=1))
now_gmt1 = datetime.now(gmt1)
today_param = now_gmt1.strftime("%m.%d.%Y")
today_label = now_gmt1.strftime("%d/%m")

tom_dt = now_gmt1 + timedelta(days=1)
tom_param = tom_dt.strftime("%m.%d.%Y")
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


def translate_espn_slug(ev):
    raw = str(ev.get("links", [{}])[0].get("href", "")) + " " + str(ev.get("season", {}).get("slug", ""))
    r = raw.lower()
    if "premier-league" in r or "eng.1" in r: return "الدوري الإنجليزي", "eng"
    if "championship" in r or "eng.2" in r: return "دوري الدرجة الأولى الإنجليزي", "eng"
    if "laliga" in r or "esp.1" in r: return "الدوري الإسباني", "esp"
    if "serie-a" in r or "ita.1" in r: return "الدوري الإيطالي", "ita"
    if "serie-b" in r or "ita.2" in r: return "الدوري الإيطالي B", "ita"
    if "bundesliga" in r or "ger.1" in r: return "الدوري الألماني", "ger"
    if "ligue-1" in r or "fra.1" in r: return "الدوري الفرنسي", "fra"
    if "primeira-liga" in r or "por.1" in r: return "الدوري البرتغالي", "por"
    if "scottish" in r or "sco.1" in r: return "الدوري الأسكتلندي", "sco"
    if "belgian" in r or "bel.1" in r: return "الدوري البلجيكي", "bel"
    if "afc-champions" in r or "afc" in r: return "دوري أبطال آسيا", "afc"
    if "champions-league" in r or "uefa.champions" in r: return "دوري أبطال أوروبا", "ucl"
    if "saudi" in r or "ksa.1" in r: return "الدوري السعودي", "ksa"
    if "algeria" in r or "alg.1" in r: return "الرابطة الجزائرية", "alg"
    if "friendly" in r: return "مباراة ودية دولية", "other"
    return "بطولة دولية", "other"

def parse_btolat_today(scraper, date_param, date_label):
    items = []
    try:
        domain = "".join(["https://", "www.", "btolat", ".com"])
        url = f"{domain}/match-score?d={date_param}"
        resp = scraper.get(url, timeout=15)
        if resp.status_code != 200:
            print("Btolat status:", resp.status_code)
            return items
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

            footer_parts = [p.strip() for p in footer.get_text(" | ", strip=True).split("|") if p.strip()]
            ch = footer_parts[0] if len(footer_parts) >= 1 else ""
            comm = footer_parts[1] if len(footer_parts) >= 2 else "غير محدد بعد"

            items.append({
                "day": "today", "league": league, "state": state,
                "date": date_label, "score": sc, "clock": clock,
                "h_name": hn, "h_logo": hi.replace("https://", "http://"),
                "a_name": an, "a_logo": ai.replace("https://", "http://"),
                "channels": [f"🎙️ المعلق العربي: {comm}"] + get_sats(code, ch)
            })
    except Exception as e:
        print("Btolat error:", e)
    return items

def fetch_espn_tomorrow_all(tom_yyyymmdd, date_label):
    import urllib.request
    items = []
    seen = set()
    try:
        host = "https://site.api." + "espn" + ".com"
        url = f"{host}/apis/site/v2/sports/soccer/all/scoreboard?dates={tom_yyyymmdd}&limit=100"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            for ev in data.get("events", []):
                ev_id = ev.get("id")
                if ev_id in seen: continue
                seen.add(ev_id)
                dt = datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(gmt1)
                league_ar, code = translate_espn_slug(ev)
                comp = ev["competitions"][0]
                c0, c1 = comp["competitors"][0], comp["competitors"][1]
                home = c0 if c0["homeAway"] == "home" else c1
                away = c0 if c0["homeAway"] == "away" else c1
                items.append({
                    "day": "tomorrow", "league": league_ar, "state": "pre",
                    "date": date_label, "score": dt.strftime("%H:%M"), "clock": "",
                    "h_name": home["team"]["shortDisplayName"],
                    "h_logo": home["team"].get("logo", "").replace("https://", "http://"),
                    "a_name": away["team"]["shortDisplayName"],
                    "a_logo": away["team"].get("logo", "").replace("https://", "http://"),
                    "channels": ["🎙️ المعلق العربي: يُحدد يوم المباراة"] + get_sats(code, "")
                })
    except Exception as e:
        print("ESPN tomorrow error:", e)
    return items

scraper = cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False})
today_items = parse_btolat_today(scraper, today_param, today_label)
tom_items = fetch_espn_tomorrow_all(tom_dt.strftime("%Y%m%d"), tom_label)

all_matches = today_items + tom_items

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
