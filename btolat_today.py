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
SVG_NS = P_HTTP + "".join(["www.", "w3", ".org", "/2000/svg"])

LEAGUES = [
    ("eng.1", "Premier League"),
    ("esp.1", "LaLiga"),
    ("ita.1", "Serie A"),
    ("ger.1", "Bundesliga"),
    ("fra.1", "Ligue 1"),
    ("uefa.champions", "UEFA Champions League"),
    ("uefa.europa", "UEFA Europa League"),
    ("ksa.1", "Saudi Pro League"),
    ("caf.nations", "Africa Cup of Nations"),
]

SAT_MAP = {
    "bein sports": "7°W / 26°E / 19.2°E",
    "ssc": "26°E (Badr)",
    "ad sports": "7°W / 26°E",
    "canal+": "19.2°E / 13°E",
    "movistar": "19.2°E (Astra)",
    "dazn": "19.2°E / 30°W",
    "sky sport": "19.2°E / 13°E / 28.2°E",
    "eleven sports": "13°E / 30°W",
    "polsat": "13°E (Hotbird)",
    "sport tv": "30°W (Hispasat)",
    "sport 1": "4°W / 19.2°E",
    "sport 2": "4°W",
    "5 sport": "4°W (Amos)",
    "one": "4°W (Amos)",
    "arena sport": "16°E / 1.9°E",
    "sport klub": "16°E (Eutelsat)",
    "tnt sports": "28.2°E (Astra)",
    "supersport": "36°E / 68.5°E",
    "entv": "7°W / 22°W",
    "programme national": "7°W / 22°W"
}

# القنوات والأقمار الرسمية لكل بطولة كبديل ذكي عند حظر LiveSoccerTV
LEAGUE_SATS = {
    "Premier League": [
        "🛰️ beIN Sports HD 1/2 (7°W / 26°E)",
        "🛰️ Sport 1 / Sport 2 (4°W Amos)",
        "🛰️ Canal+ Foot / PL (19.2°E / 13°E)",
        "🛰️ DAZN 1 PT (30°W Hispasat)"
    ],
    "LaLiga": [
        "🛰️ beIN Sports HD 1/3 (7°W / 26°E)",
        "🛰️ ONE Sport (4°W Amos)",
        "🛰️ Movistar LaLiga / DAZN (19.2°E)",
        "🛰️ Eleven Sports 1 (13°E Hotbird)"
    ],
    "Serie A": [
        "🛰️ AD Sports Premium 1 (7°W / IPTV)",
        "🛰️ ONE 2 Sport (4°W Amos)",
        "🛰️ Sky Sport Calcio (13°E Hotbird)",
        "🛰️ Sport TV 2 (30°W Hispasat)"
    ],
    "Bundesliga": [
        "🛰️ beIN Sports HD 5 (7°W / 26°E)",
        "🛰️ Sport 1 / Sport 2 (4°W Amos)",
        "🛰️ Sky Sport Bundesliga (19.2°E Astra)"
    ],
    "Ligue 1": [
        "🛰️ beIN Sports HD 4 (7°W / 26°E)",
        "🛰️ 5 Sport / 5 PLUS (4°W Amos)",
        "🛰️ DAZN 1 FR / Canal+ (19.2°E Astra)"
    ],
    "UEFA Champions League": [
        "🛰️ beIN Sports HD 1-9 (7°W / 26°E)",
        "🛰️ 5 Sport / 5 LIVE (4°W Amos)",
        "🛰️ Canal+ / Movistar (19.2°E Astra)",
        "🛰️ Polsat Sport Premium (13°E Hotbird)"
    ],
    "UEFA Europa League": [
        "🛰️ beIN Sports HD (7°W / 26°E)",
        "🛰️ Sport 1 / 5 Sport (4°W Amos)",
        "🛰️ Canal+ Foot / RTL (19.2°E Astra)"
    ],
    "Saudi Pro League": [
        "🛰️ SSC 1 HD / SSC Extra (26°E Badr / IPTV)",
        "🛰️ Canal+ Sport / Sport TV (13°E / 30°W)"
    ],
    "Africa Cup of Nations": [
        "🛰️ ENTV Programme National (7°W / 22°W)",
        "🛰️ beIN Sports MAX (7°W / 26°E)",
        "🛰️ Sport 1 / 5 Sport (4°W Amos)"
    ]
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
        r = sc.get(url, timeout=20)
        if r.status_code != 200:
            print(f"LiveSoccerTV blocked/status {r.status_code} for {date_str}")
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
    print(f"LiveSoccerTV fetched {len(lstv_map)} matches for {date_str}")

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

                # 1. محاولة جلب القنوات من LiveSoccerTV
                chs = find_channels_for_match(hn, an, lstv_map)

                # 2. إضافة قنوات الأقمار الخاصة بالبطولة إن لم ينجح LiveSoccerTV
                if not chs:
                    chs = list(LEAGUE_SATS.get(lg_name, []))
                    for b in comp.get("broadcasts", []):
                        for n in b.get("names", []):
                            chs.append(f"📺 {n} (USA/INT)")

                if not chs:
                    chs = ["🛰️ beIN Sports (7°W/26°E)", "🛰️ Sport 1/2 (4°W)", "🛰️ Canal+ / DAZN (19.2°E)"]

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
