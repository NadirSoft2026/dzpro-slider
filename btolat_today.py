import json, html, re
from datetime import datetime, timedelta, timezone
import requests

gmt1 = timezone(timedelta(hours=1))
now = datetime.now(gmt1)
tom = now + timedelta(days=1)

P_HTTP = "".join(["ht", "tp", "://"])
P_HTTPS = "".join(["ht", "tps", "://"])
S365_HOST = "".join(["webws.", "365scores", ".com"])
S365_PATH = "/web/games/allscores/?appTypeId=5&timezoneName=Africa/Algiers&userCountryId=131&sports=1"
S365_EN = P_HTTPS + S365_HOST + S365_PATH + "&langId=1"
S365_AR = P_HTTPS + S365_HOST + S365_PATH + "&langId=27"

IMG_HOST = "".join(["imagecache.", "365scores", ".com"])
IMG_PATH = "/image/upload/f_png,w_64,h_64,c_limit,q_auto:eco,dpr_2/v4/Competitors/"
LOGO_CDN = P_HTTP + IMG_HOST + IMG_PATH
SVG_NS = P_HTTP + "".join(["www.", "w3", ".org", "/2000/svg"])

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*"
}

IGNORE_LEAGUES = ["division 3", "division 4", "liga alef", "liga bet", "u19", "u21", "youth", "women"]
PRIORITY_LEAGUES = [
    "Premier League", "LaLiga", "Serie A", "Bundesliga", "Ligue 1",
    "Champions League", "Europa League", "Saudi", "Championship",
    "Egyptian", "Egypt Cup", "Africa Cup", "Botola", "Algeria", "Iraqi", "Jordan"
]

SAT_MAP = {
    "bein": "7°W / 26°E", "ssc": "26°E", "thmanyah": "26°E", "ثمانية": "26°E",
    "on sport": "7°W", "ontime": "7°W", "أون": "7°W", "اون": "7°W", "ad sports": "7°W / 26°E",
    "canal+ sport": "13°E / 19.2°E", "canal+": "19.2°E / 13°E", "movistar": "19.2°E",
    "dazn": "19.2°E / 30°W", "sky sport": "19.2°E / 13°E", "eleven": "13°E / 30°W",
    "polsat": "13°E", "sport tv": "30°W", "sport 1": "4°W / 19.2°E", "sport 2": "4°W",
    "5 sport": "4°W", "one": "4°W", "arena": "16°E", "tnt": "28.2°E", "entv": "7°W / 22°W",
    "iraqiya": "7°W / 26°E", "العراقية": "7°W / 26°E", "jordan": "7°W / 26°E", "الأردن": "7°W / 26°E"
}

LEAGUE_SATS = {
    "Premier League": ["🛰️ beIN Sports HD 1 (7°W / 26°E)", "🛰️ Canal+ Sport (13°E)", "🛰️ Sport 1 (4°W)", "🛰️ DAZN 1 PT (30°W)"],
    "Championship": ["🛰️ beIN Sports HD 2 (7°W / 26°E)", "🛰️ Sky Sports Football (28.2°E)", "🛰️ Sport 1 (4°W)"],
    "LaLiga": ["🛰️ beIN Sports HD 3 (7°W / 26°E)", "🛰️ Movistar LaLiga (19.2°E)", "🛰️ Eleven Sports 1 (13°E)", "🛰️ ONE Sport (4°W)"],
    "Serie A": ["🛰️ AD Sports Premium 1 (7°W / IPTV)", "🛰️ Sky Sport Calcio (13°E)", "🛰️ Sport TV 2 (30°W)", "🛰️ ONE 2 Sport (4°W)"],
    "Bundesliga": ["🛰️ beIN Sports HD 5 (7°W / 26°E)", "🛰️ Sky Sport Bundesliga (19.2°E)", "🛰️ Sport 2 (4°W)"],
    "Ligue 1": ["🛰️ beIN Sports HD 4 (7°W / 26°E)", "🛰️ DAZN 1 FR (19.2°E)", "🛰️ 5 Sport (4°W)"],
    "Champions League": ["🛰️ beIN Sports HD 1 (7°W / 26°E)", "🛰️ Canal+ Sport (13°E / 19.2°E)", "🛰️ Sport TV 1 (30°W)", "🛰️ 5 Sport (4°W)"],
    "Saudi": ["🛰️ SSC 1 HD (26°E)", "🛰️ Canal+ Sport (13°E)", "🛰️ Sport TV 1 (30°W)"],
    "Egypt": ["🛰️ OnTime Sports 1 (7°W)"],
    "Iraqi": ["🛰️ Al Iraqiya Sports (7°W / 26°E)"],
    "Jordan": ["🛰️ Jordan Sport HD (7°W / 26°E)"]
}
def format_ch(name):
    clean = re.sub(r'\s+', ' ', str(name)).strip(" -|•")
    low = clean.lower()
    for k, orb in SAT_MAP.items():
        if k in low:
            return f"🛰️ {clean} ({orb})"
    return f"📺 {clean}"

def get_official_abbr(comp):
    sym = comp.get("symbolicName", "").strip()
    if sym and len(sym) <= 4:
        return sym.upper()
    url_slug = comp.get("nameForURL", "")
    if url_slug:
        parts = [p for p in url_slug.split("-") if p.lower() not in {"fc", "sc", "al", "el", "club"}]
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][:2]).upper()
        if parts:
            return parts[0][:3].upper()
    return comp.get("name", "TBD")[:3].upper()

def scrape_day(dt_obj, day_key):
    d_fmt = dt_obj.strftime("%d/%m/%Y")
    lbl = dt_obj.strftime("%d/%m")
    ar_tv = {}
    try:
        r_ar = requests.get(f"{S365_AR}&startDate={d_fmt}&endDate={d_fmt}", headers=HEADERS, timeout=15).json()
        tv_map = {t["id"]: t["name"] for t in r_ar.get("tvNetworks", [])}
        for g in r_ar.get("games", []):
            ar_tv[g["id"]] = [tv_map[i] for i in g.get("tvNetworks", []) if i in tv_map]
    except Exception:
        pass

    items = []
    try:
        r_en = requests.get(f"{S365_EN}&startDate={d_fmt}&endDate={d_fmt}", headers=HEADERS, timeout=15).json()
        comps = {c["id"]: c["name"] for c in r_en.get("competitions", [])}
        tv_en = {t["id"]: t["name"] for t in r_en.get("tvNetworks", [])}

        for g in r_en.get("games", []):
            lg = comps.get(g.get("competitionId"), "Football")
            if any(x in lg.lower() for x in IGNORE_LEAGUES):
                continue

            hc = g.get("homeCompetitor", {})
            ac = g.get("awayCompetitor", {})
            hn = get_official_abbr(hc)
            an = get_official_abbr(ac)
            hi = f"{LOGO_CDN}{hc.get('id', 0)}"
            ai = f"{LOGO_CDN}{ac.get('id', 0)}"

            sg = g.get("statusGroup", 2)
            s1 = max(0, int(hc.get("score", 0)))
            s2 = max(0, int(ac.get("score", 0)))
            tm = datetime.fromisoformat(g["startTime"]).astimezone(gmt1).strftime("%H:%M") if g.get("startTime") else ""

            if sg == 4:
                st, clk, score = "post", "FT", f"{s1} - {s2}"
            elif sg == 3:
                st, clk, score = "in", g.get("shortStatusText") or "LIVE", f"{s1} - {s2}"
            else:
                st, clk, score = "pre", "", tm

            chs = []
            for c in ar_tv.get(g["id"], []):
                chs.append(format_ch(c))
            for tid in g.get("tvNetworks", []):
                if tid in tv_en:
                    chs.append(format_ch(tv_en[tid]))

            if not chs:
                for k_lg, v_sats in LEAGUE_SATS.items():
                    if k_lg.lower() in lg.lower():
                        chs.extend(v_sats)
                        break
            if not chs:
                chs = ["🛰️ beIN Sports (7°W / 26°E)", "🛰️ Canal+ Sport (13°E)", "🛰️ Sport TV (30°W)"]

            prio = 0 if any(p.lower() in lg.lower() for p in PRIORITY_LEAGUES) else 1
            items.append({
                "prio": prio, "day": day_key, "league": lg, "state": st,
                "date": lbl, "score": score, "clock": clk,
                "h_name": hn, "h_logo": hi, "a_name": an, "a_logo": ai,
                "channels": list(dict.fromkeys(chs))
            })
    except Exception as e:
        print("365 API err:", e)

    items.sort(key=lambda x: (0 if x["state"] == "in" else 1, x["prio"]))
    return items

today_m = scrape_day(now, "today")
tom_m = scrape_day(tom, "tomorrow")
all_m = today_m + tom_m

SVG = f"data:image/svg+xml;utf8,<svg xmlns='{SVG_NS}' viewBox='0 0 64 64'><circle cx='32' cy='32' r='30' fill='%231e293b' stroke='%2338bdf8' stroke-width='3'/><text x='32' y='40' font-size='26' text-anchor='middle' fill='%23fff'>⚽</text></svg>"

cards = ""
for ev in all_m:
    st = f'<div class="live">● LIVE ({html.escape(ev["clock"])})</div>' if ev["state"] == "in" else ('<div style="color:#94a3b8;font-size:16px;margin-top:4px;">FT</div>' if ev["state"] == "post" else '<div class="upcoming">Upcoming</div>')
    cards += f'''<div class="match-card" style="display:flex;" data-day="{ev['day']}" data-state="{ev['state']}" data-title="{html.escape(ev['h_name']+' vs '+ev['a_name'])}" data-channels="{html.escape(json.dumps(ev['channels'], ensure_ascii=False))}" tabindex="0" onclick="openModal(this)"><div class="teams"><div class="team home"><span>{html.escape(ev['h_name'])}</span><img src="{html.escape(ev['h_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"></div><div class="center-col"><div class="league-top">{html.escape(ev['league'])}</div><div class="score-box"><div class="date-tag">{ev['date']}</div><div class="score">{html.escape(ev['score'])}</div>{st}</div></div><div class="team away"><img src="{html.escape(ev['a_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"><span>{html.escape(ev['a_name'])}</span></div></div></div>'''

print("Counts -> Live:", sum(1 for m in all_m if m["state"] == "in"), "Today:", len(today_m), "Tomorrow:", len(tom_m))
with open("template.html", "r", encoding="utf-8") as f:
    tpl = f.read()

out = (tpl.replace("__TIME__", now.strftime("%H:%M"))
          .replace("__LIVE_COUNT__", str(sum(1 for m in all_m if m["state"] == "in")))
          .replace("__TODAY_COUNT__", str(len(today_m)))
          .replace("__TOM_COUNT__", str(len(tom_m)))
          .replace("__CARDS__", cards if cards else '<div style="text-align:center;padding:30px;color:#94a3b8;">No matches found.</div>'))

with open("matches.html", "w", encoding="utf-8") as f:
    f.write(out)
print("Successfully updated matches.html")
