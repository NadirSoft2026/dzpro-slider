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
SCORES365_API = P_HTTPS + "".join(["webws.", "365scores", ".com", "/web/games/allscores/?appTypeId=5&langId=1&timezoneName=Africa/Algiers&userCountryId=131&sports=1"])
SCORES365_AR = P_HTTPS + "".join(["webws.", "365scores", ".com", "/web/games/allscores/?appTypeId=5&langId=27&timezoneName=Africa/Algiers&userCountryId=131&sports=1"])
LSTV_URL = P_HTTPS + "".join(["www.", "livesoccertv", ".com", "/schedules/"])
SVG_NS = P_HTTP + "".join(["www.", "w3", ".org", "/2000/svg"])

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*"
}

PRIORITY_LEAGUES = [
    "Premier League", "LaLiga", "Serie A", "Bundesliga", "Ligue 1",
    "UEFA Champions League", "UEFA Europa League", "Saudi Pro League",
    "EFL Championship", "Egyptian Premier League", "Egypt Cup",
    "Africa Cup of Nations", "Iraqi Stars League", "Jordanian Pro League"
]

SAT_MAP = {
    "bein sports": "7°W / 26°E",
    "ssc": "26°E",
    "thmanyah": "26°E",
    "ثمانية": "26°E",
    "on sport": "7°W",
    "ontime": "7°W",
    "أون سبورت": "7°W",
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
    "iraqiya": "7°W / 26°E",
    "jordan": "7°W / 26°E"
}

LEAGUE_SATS = {
    "Premier League": ["🛰️ beIN Sports HD 1 (7°W / 26°E)", "🛰️ Canal+ Sport (13°E)", "🛰️ Sport 1 (4°W)", "🛰️ DAZN 1 PT (30°W)"],
    "EFL Championship": ["🛰️ beIN Sports HD 2 (7°W / 26°E)", "🛰️ Sky Sports Football (28.2°E)", "🛰️ Sport 1 (4°W)"],
    "LaLiga": ["🛰️ beIN Sports HD 3 (7°W / 26°E)", "🛰️ Movistar LaLiga (19.2°E)", "🛰️ Eleven Sports 1 (13°E)", "🛰️ ONE Sport (4°W)"],
    "Serie A": ["🛰️ AD Sports Premium 1 (7°W / IPTV)", "🛰️ Sky Sport Calcio (13°E)", "🛰️ Sport TV 2 (30°W)", "🛰️ ONE 2 Sport (4°W)"],
    "Bundesliga": ["🛰️ beIN Sports HD 5 (7°W / 26°E)", "🛰️ Sky Sport Bundesliga (19.2°E)", "🛰️ Sport 2 (4°W)"],
    "Ligue 1": ["🛰️ beIN Sports HD 4 (7°W / 26°E)", "🛰️ DAZN 1 FR (19.2°E)", "🛰️ 5 Sport (4°W)"],
    "UEFA Champions League": ["🛰️ beIN Sports HD 1 (7°W / 26°E)", "🛰️ Canal+ Sport (13°E / 19.2°E)", "🛰️ Sport TV 1 (30°W)", "🛰️ 5 Sport (4°W)"],
    "Saudi Pro League": ["🛰️ SSC 1 HD (26°E)", "🛰️ Canal+ Sport (13°E)", "🛰️ Sport TV 1 (30°W)"],
    "Egypt Cup": ["🛰️ OnTime Sports 1 (7°W)"],
    "Egyptian Premier League": ["🛰️ OnTime Sports 1 (7°W)"],
    "Iraqi": ["🛰️ Al Iraqiya Sports (7°W / 26°E)"],
    "Jordan": ["🛰️ Jordan Sport HD (7°W / 26°E)"]
}

sc = cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False})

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
        r = sc.get(url, timeout=15)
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
    except Exception:
        pass
    return matches_channels

def get_365scores_games(dt_obj, day_key, lbl):
    """جلب جميع المباريات العالمية والعربية (بما فيها كأس مصر والعراق والأردن والسعودي) مع القنوات والمعلقين"""
    d_str = dt_obj.strftime("%d/%m/%Y")
    url_en = f"{SCORES365_API}&startDate={d_str}&endDate={d_str}"
    url_ar = f"{SCORES365_AR}&startDate={d_str}&endDate={d_str}"
    results = []
    ar_tv_map = {}

    # 1. جلب أسماء القنوات والمعلقين بالعربية
    try:
        r_ar = requests.get(url_ar, headers=HEADERS, timeout=15)
        if r_ar.status_code == 200:
            d_ar = r_ar.json()
            tv_dict = {t["id"]: t["name"] for t in d_ar.get("tvNetworks", [])}
            for g in d_ar.get("games", []):
                gid = g.get("id")
                chs = []
                for tv_id in g.get("tvNetworks", []):
                    if tv_id in tv_dict:
                        chs.append(tv_dict[tv_id])
                ar_tv_map[gid] = chs
    except Exception as e:
        print("365 AR err:", e)

    # 2. جلب المباريات باللغة الإنجليزية
    try:
        r = requests.get(url_en, headers=HEADERS, timeout=15)
        if r.status_code != 200:
            print("365 EN status:", r.status_code)
            return results
        data = r.json()
        comps = {c["id"]: c["name"] for c in data.get("competitions", [])}
        tv_en = {t["id"]: t["name"] for t in data.get("tvNetworks", [])}

        for g in data.get("games", []):
            gid = g.get("id")
            lg_name = comps.get(g.get("competitionId"), "Football")
            h_comp = g.get("homeCompetitor", {})
            a_comp = g.get("awayCompetitor", {})

            hn = h_comp.get("name", "Home")
            an = a_comp.get("name", "Away")
            hi = f"http://365scores.com{h_comp.get('id', 0)}"
            ai = f"http://365scores.com{a_comp.get('id', 0)}"

            st_group = g.get("statusGroup", 2)  # 2=pre, 3=in (live), 4=post (FT)
            st_text = g.get("shortStatusText") or g.get("statusText") or ""
            s1 = int(h_comp.get("score", 0)) if h_comp.get("score", -1) >= 0 else 0
            s2 = int(a_comp.get("score", 0)) if a_comp.get("score", -1) >= 0 else 0

            raw_time = g.get("startTime", "")
            match_time = ""
            if raw_time:
                try:
                    dt_parsed = datetime.fromisoformat(raw_time)
                    match_time = dt_parsed.astimezone(gmt1).strftime("%H:%M")
                except Exception:
                    match_time = raw_time[11:16]

            if st_group == 4:
                st, clk, score = "post", "FT", f"{s1} - {s2}"
            elif st_group == 3:
                st, clk, score = "in", st_text or "LIVE", f"{s1} - {s2}"
            else:
                st, clk, score = "pre", "", match_time

            chs = []
            # إضافة القنوات العربية
            for c_ar in ar_tv_map.get(gid, []):
                chs.append(format_channel_with_sat(c_ar))
            # إضافة القنوات الأجنبية
            for tv_id in g.get("tvNetworks", []):
                if tv_id in tv_en:
                    chs.append(format_channel_with_sat(tv_en[tv_id]))

            results.append({
                "day": day_key, "league": lg_name, "state": st,
                "date": lbl, "score": score, "clock": clk,
                "h_name": hn, "h_logo": hi, "a_name": an, "a_logo": ai,
                "channels": list(dict.fromkeys(chs))
            })
    except Exception as e:
        print("365 EN err:", e)

    print(f"365Scores fetched {len(results)} games for {d_str}")
    return results

def scrape_all(dt_obj, day_key):
    lbl = dt_obj.strftime("%d/%m")
    lstv_map = get_livesoccertv_channels(dt_obj)
    items = get_365scores_games(dt_obj, day_key, lbl)

    for it in items:
        # إكمال القنوات من LiveSoccerTV أو خريطة البطولات
        h_key = it["h_name"].lower().split()[0]
        a_key = it["a_name"].lower().split()[0]
        for title, l_chs in lstv_map.items():
            if h_key in title and a_key in title:
                it["channels"].extend(l_chs)
                break

        if not it["channels"]:
            for k_lg, v_sats in LEAGUE_SATS.items():
                if k_lg.lower() in it["league"].lower():
                    it["channels"].extend(v_sats)
                    break

        if not it["channels"]:
            it["channels"] = [
                "🛰️ beIN Sports (7°W / 26°E)",
                "🛰️ Canal+ Sport (13°E)",
                "🛰️ Sport TV (30°W)"
            ]
        it["channels"] = list(dict.fromkeys(it["channels"]))
        it["prio"] = 0 if any(p.lower() in it["league"].lower() for p in PRIORITY_LEAGUES) else 1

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
