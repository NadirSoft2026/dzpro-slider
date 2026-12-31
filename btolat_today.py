import json, html, re
from datetime import datetime, timedelta, timezone
import requests
from bs4 import BeautifulSoup

tz_dz = timezone(timedelta(hours=1))
now_dt = datetime.now(tz_dz)
tom_dt = now_dt + timedelta(days=1)

API_365 = "https://365scores.com"
YK_BASE = "https://yallakora.com"
LOGO_CDN = "http://365scores.com"
REQ_HDR = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0.0.0 Safari/537.36"}

SKIP_LEAGUES = ["division 3", "division 4", "liga alef", "liga bet", "u19", "u21", "youth", "women"]
TOP_LEAGUES = ["Premier League", "LaLiga", "Serie A", "Bundesliga", "Ligue 1", "Champions League", "Europa League", "Saudi", "Championship", "Egyptian", "Egypt Cup", "Africa Cup", "Botola", "Algeria", "Iraqi", "Jordan"]

CLUB_NAMES = {
    "arsenal": "ارسنال", "liverpool": "ليفربول", "man city": "مانشستر سيتي", "man united": "مانشستر يونايتد",
    "chelsea": "تشيلسي", "tottenham": "توتنهام", "real madrid": "ريال مدريد", "barcelona": "برشلونة",
    "atletico": "اتلتيكو مدريد", "inter": "انتر", "milan": "ميلان", "juventus": "يوفنتوس",
    "napoli": "نابولي", "roma": "روما", "bayern": "بايرن", "dortmund": "دورتموند", "psg": "باريس",
    "hilal": "الهلال", "nassr": "النصر", "ittihad": "الاتحاد", "ahli": "الاهلي", "ettifaq": "الاتفاق",
    "fayha": "الفيحاء", "taawoun": "التعاون", "kholood": "الخلود", "hazem": "الحزم", "fateh": "الفتح",
    "pyramids": "بيراميدز", "zamalek": "الزمالك", "enppi": "انبي", "ahly": "الاهلي", "algeria": "الجزائر", "egypt": "مصر", "morocco": "المغرب", "tunisia": "تونس"
}

SAT_ORBITS = {
    "bein": "7°W / 26°E", "ssc": "26°E", "thmanyah": "26°E", "ثمانية": "26°E",
    "on sport": "7°W", "ontime": "7°W", "أون": "7°W", "اون": "7°W", "ad sports": "7°W / 26°E",
    "canal+ sport": "13°E / 19.2°E", "canal+": "19.2°E / 13°E", "movistar": "19.2°E",
    "dazn": "19.2°E / 30°W", "sky sport": "19.2°E / 13°E", "eleven": "13°E / 30°W",
    "polsat": "13°E", "sport tv": "30°W", "sport 1": "4°W / 19.2°E", "sport 2": "4°W",
    "5 sport": "4°W", "one": "4°W", "arena": "16°E", "tnt": "28.2°E", "entv": "7°W / 22°W"
}

def norm_ar(s):
    return s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه").replace("ى", "ي").strip()

def fetch_yk_comms(dt_obj):
    out = []
    try:
        res = requests.get(f"{YK_BASE}{dt_obj.strftime('%m/%d/%Y')}", headers=REQ_HDR, timeout=15)
        if res.status_code != 200: return out
        doc = BeautifulSoup(res.text, "html.parser")
        for card in doc.select("div.item.finish, div.item.now, div.item.soon"):
            t_a = card.select_one(".teamA p")
            t_b = card.select_one(".teamB p")
            ch_el = card.select_one(".channel")
            if not t_a or not t_b: continue
            teams_txt = norm_ar(f"{t_a.get_text()} {t_b.get_text()}")
            ch_txt = ch_el.get_text(" ", strip=True) if ch_el else ""
            comm_txt = ""
            for sp in card.find_all(["span", "div"]):
                val = sp.get_text(strip=True)
                if "معلق" in val and len(val) < 40:
                    comm_txt = val.replace("المعلق :", "").replace("معلق :", "").strip()
            if ch_txt or comm_txt:
                out.append({"teams": teams_txt, "ch": ch_txt, "comm": comm_txt})
    except Exception as err:
        print("YK error:", err)
    return out
def tag_sat(ch_name):
    clean = re.sub(r'\s+', ' ', ch_name).strip(" -|•")
    low = clean.lower()
    for k, orb in SAT_ORBITS.items():
        if k in low: return f"🛰️ {clean} ({orb})"
    return f"📺 {clean}"

def build_day(dt_obj, day_tag):
    d_fmt = dt_obj.strftime("%d/%m/%Y")
    lbl = dt_obj.strftime("%d/%m")
    yk_list = fetch_yk_comms(dt_obj)
    ar_tv = {}
    try:
        r_ar = requests.get(f"{API_365}&langId=27&startDate={d_fmt}&endDate={d_fmt}", headers=REQ_HDR, timeout=15).json()
        tv_map = {t["id"]: t["name"] for t in r_ar.get("tvNetworks", [])}
        for g in r_ar.get("games", []):
            ar_tv[g["id"]] = [tv_map[i] for i in g.get("tvNetworks", []) if i in tv_map]
    except Exception: pass

    games = []
    try:
        r_en = requests.get(f"{API_365}&langId=1&startDate={d_fmt}&endDate={d_fmt}", headers=REQ_HDR, timeout=15).json()
        comps = {c["id"]: c["name"] for c in r_en.get("competitions", [])}
        tv_en = {t["id"]: t["name"] for t in r_en.get("tvNetworks", [])}

        for g in r_en.get("games", []):
            lg = comps.get(g.get("competitionId"), "Football")
            if any(x in lg.lower() for x in SKIP_LEAGUES): continue
            hc, ac = g.get("homeCompetitor", {}), g.get("awayCompetitor", {})
            hn, an = hc.get("name", "Home"), ac.get("name", "Away")
            hi, ai = f"{LOGO_CDN}{hc.get('id', 0)}", f"{LOGO_CDN}{ac.get('id', 0)}"
            sg = g.get("statusGroup", 2)
            s1, s2 = max(0, int(hc.get("score", 0))), max(0, int(ac.get("score", 0)))
            tm = datetime.fromisoformat(g["startTime"]).astimezone(tz_dz).strftime("%H:%M") if g.get("startTime") else ""

            if sg == 4: st, clk, sc_txt = "post", "FT", f"{s1} - {s2}"
            elif sg == 3: st, clk, sc_txt = "in", g.get("shortStatusText") or "LIVE", f"{s1} - {s2}"
            else: st, clk, sc_txt = "pre", "", tm

            chs = []
            h_ar = next((v for k, v in CLUB_NAMES.items() if k in hn.lower()), "")
            a_ar = next((v for k, v in CLUB_NAMES.items() if k in an.lower()), "")
            for yk in yk_list:
                if (h_ar and h_ar in yk["teams"]) or (a_ar and a_ar in yk["teams"]):
                    if yk["comm"]: chs.append(f"🎙️ {yk['comm']}")
                    if yk["ch"]: chs.append(tag_sat(yk["ch"]))
                    break

            for c in ar_tv.get(g["id"], []): chs.append(tag_sat(c))
            for tid in g.get("tvNetworks", []):
                if tid in tv_en: chs.append(tag_sat(tv_en[tid]))
            if not chs:
                chs = ["🛰️ beIN Sports (7°W / 26°E)", "🛰️ Canal+ Sport (13°E)", "🛰️ Sport TV (30°W)"]

            prio = 0 if any(p.lower() in lg.lower() for p in TOP_LEAGUES) else 1
            games.append({"prio": prio, "day": day_tag, "league": lg, "state": st, "date": lbl, "score": sc_txt, "clock": clk, "h_name": hn, "h_logo": hi, "a_name": an, "a_logo": ai, "channels": list(dict.fromkeys(chs))})
    except Exception as err:
        print("365 error:", err)

    games.sort(key=lambda x: (0 if x["state"] == "in" else 1, x["prio"]))
    return games

today_m = build_day(now_dt, "today")
tom_m = build_day(tom_dt, "tomorrow")
all_m = today_m + tom_m

BALL_SVG = "data:image/svg+xml;utf8,<svg xmlns='http://w3.org' viewBox='0 0 64 64'><circle cx='32' cy='32' r='30' fill='%231e293b' stroke='%2338bdf8' stroke-width='3'/><text x='32' y='40' font-size='26' text-anchor='middle' fill='%23fff'>⚽</text></svg>"
cards = ""
for ev in all_m:
    st_el = f'<div class="live">● LIVE ({html.escape(ev["clock"])})</div>' if ev["state"] == "in" else ('<div style="color:#94a3b8;font-size:16px;margin-top:4px;">FT</div>' if ev["state"] == "post" else '<div class="upcoming">Upcoming</div>')
    cards += f'<div class="match-card" style="display:flex;" data-day="{ev["day"]}" data-state="{ev["state"]}" data-title="{html.escape(ev["h_name"]+" vs "+ev["a_name"])}" data-channels="{html.escape(json.dumps(ev["channels"], ensure_ascii=False))}" tabindex="0" onclick="openModal(this)"><div class="teams"><div class="team home"><span>{html.escape(ev["h_name"])}</span><img src="{html.escape(ev["h_logo"])}" onerror="this.onerror=null;this.src=\'{BALL_SVG}\';"></div><div class="center-col"><div class="league-top">{html.escape(ev["league"])}</div><div class="score-box"><div class="date-tag">{ev["date"]}</div><div class="score">{html.escape(ev["score"])}</div>{st_el}</div></div><div class="team away"><img src="{html.escape(ev["a_logo"])}" onerror="this.onerror=null;this.src=\'{BALL_SVG}\';"><span>{html.escape(ev["a_name"])}</span></div></div></div>'

with open("template.html", "r", encoding="utf-8") as f: tpl = f.read()
out = tpl.replace("__TIME__", now_dt.strftime("%H:%M")).replace("__LIVE_COUNT__", str(sum(1 for m in all_m if m["state"] == "in"))).replace("__TODAY_COUNT__", str(len(today_m))).replace("__TOM_COUNT__", str(len(tom_m))).replace("__CARDS__", cards)
with open("matches.html", "w", encoding="utf-8") as f: f.write(out)
print("Done:", len(today_m), len(tom_m))
