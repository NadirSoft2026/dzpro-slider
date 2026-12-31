import json, html, re, time
from datetime import datetime, timedelta, timezone
import requests
from bs4 import BeautifulSoup

gmt1 = timezone(timedelta(hours=1))
now = datetime.now(gmt1)
tom = now + timedelta(days=1)

P_HTTP = "".join(["ht", "tp", "://"])
P_HTTPS = "".join(["ht", "tps", "://"])
SVG_NS = P_HTTP + "".join(["www.", "w3", ".org", "/2000/svg"])

S365_HOST = "".join(["webws.", "365scores", ".com"])
S365_PATH = "/web/games/allscores/?appTypeId=5&timezoneName=Africa/Algiers&userCountryId=131&sports=1"
S365_EN = P_HTTPS + S365_HOST + S365_PATH + "&langId=1"
S365_AR = P_HTTPS + S365_HOST + S365_PATH + "&langId=27"
ASGOAL_BASE = P_HTTPS + "".join(["as-goal", ".net"])
LOGO_CDN = P_HTTP + "".join(["imagecache.", "365scores", ".com"]) + "/image/upload/f_png,w_64,h_64,c_limit,q_auto:eco,dpr_2/v4/Competitors/"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ar,en;q=0.9"
}

ALLOWED_COUNTRIES_AR = {
    "إنجلترا", "انجلترا", "إسبانيا", "اسبانيا", "إيطاليا", "ايطاليا",
    "ألمانيا", "المانيا", "فرنسا", "هولندا",
    "السعودية", "الجزائر", "قطر", "تونس", "مصر", "المغرب",
    "أوروبا", "أفريقيا", "إفريقيا", "آسيا", "العالم", "دولي"
}

BANNED_WORDS = [
    "ليبيا", "الليبي", "العراق", "العراقي", "الأردن", "الأردني", "سوريا", "السوري",
    "عمان", "العماني", "اليمن", "اليمني", "لبنان", "البحرين", "الكويت", "الإمارات",
    "شباب", "ناشئين", "سيدات", "رديف", "ودية", "الدرجة الثانية", "الدرجة الثالثة",
    "libya", "iraq", "jordan", "syria", "oman", "yemen", "u19", "u21", "women", "youth", "friendly"
]

EURO_DOMESTIC_CUPS = ["كأس الاتحاد الإنجليزي", "كأس الرابطة", "كأس ملك إسبانيا", "كأس إيطاليا", "كأس ألمانيا", "كأس فرنسا", "كأس هولندا"]

def is_allowed_league(lg_ar, country_ar=""):
    full = f"{lg_ar} {country_ar}".lower()
    if any(b in full for b in BANNED_WORDS):
        return False
    if any(ec in lg_ar for ec in EURO_DOMESTIC_CUPS):
        return False
    if country_ar and not any(c in country_ar for c in ALLOWED_COUNTRIES_AR):
        return False
    allowed_names = [
        "الدوري الإنجليزي الممتاز", "تشامبيونشيب", "دوري البطولة الإنجليزية",
        "الدوري الإسباني", "الدوري الإيطالي", "الدوري الألماني", "الدوري الفرنسي", "الدوري الهولندي",
        "الدوري السعودي", "دوري روشن", "كأس الملك", "كأس خادم الحرمين", "السوبر السعودي",
        "الدوري الجزائري", "الرابطة المحترفة الجزائرية", "كأس الجزائر",
        "الدوري القطري", "دوري نجوم قطر", "كأس أمير قطر", "كأس قطر",
        "الدوري التونسي", "الرابطة التونسية", "كأس تونس",
        "الدوري المصري", "كأس مصر", "السوبر المصري",
        "الدوري المغربي", "البطولة الاحترافية", "كأس العرش",
        "أبطال أوروبا", "الدوري الأوروبي", "دوري المؤتمر", "أمم أوروبا", "دوري الأمم الأوروبية",
        "أبطال أفريقيا", "أبطال إفريقيا", "الكونفدرالية", "أمم أفريقيا", "أمم إفريقيا", "السوبر الأفريقي",
        "أبطال آسيا", "كأس آسيا", "النخبة الآسيوية",
        "كأس العالم", "مونديال", "إنتركونتيننتال"
    ]
    return any(n in lg_ar for n in allowed_names)

def norm_ar(s):
    s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه").replace("ى", "ي")
    return re.sub(r'\bال', '', s).strip()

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

def fetch_asgoal_commentators(dt_obj):
    """جلب أسماء المعلقين والقنوات العربية من as-goal.net"""
    as_data = []
    d_str = dt_obj.strftime("%Y-%m-%d")
    urls_to_try = [f"{ASGOAL_BASE}/matches/?date={d_str}", f"{ASGOAL_BASE}/"]
    match_links = []

    for u in urls_to_try:
        try:
            r = requests.get(u, headers=HEADERS, timeout=12)
            if r.status_code != 200:
                continue
            soup = BeautifulSoup(r.text, "html.parser")
            for a in soup.select("a[href*='/matches/']"):
                href = a.get("href", "")
                if href and href.rstrip("/") != f"{ASGOAL_BASE}/matches" and "/matches/" in href:
                    full_u = ASGOAL_BASE + href if href.startswith("/") else href
                    title_txt = norm_ar(a.get_text(" ", strip=True))
                    if len(title_txt) > 5 and full_u not in [x[0] for x in match_links]:
                        match_links.append((full_u, title_txt))
            if match_links:
                break
        except Exception as e:
            print("AS-Goal list err:", e)

    # سحب المعلق والقناة من صفحة كل مباراة (بحد أقصى 25 مباراة لتسريع التنفيذ)
    for m_url, m_title in match_links[:25]:
        try:
            rm = requests.get(m_url, headers=HEADERS, timeout=8)
            if rm.status_code != 200:
                continue
            msoup = BeautifulSoup(rm.text, "html.parser")
            page_txt = msoup.get_text("\n", strip=True)
            comm, ch = "", ""
            # البحث عن سطر المعلّق Commentator
            m_comm = re.search(r'المعلّق\s*Commentator\s*([^\n\r]+)', page_txt)
            if not m_comm:
                m_comm = re.search(r'المعلق\s*:?\s*([^\n\r]+)', page_txt)
            if m_comm:
                # تنظيف الاسم العربي للمعلق (إزالة الاسم الإنجليزي المكرر بجانبه إن وجد)
                raw_c = m_comm.group(1).strip()
                ar_only = re.findall(r'[\u0600-\u06FF\s]+', raw_c)
                comm = "".join(ar_only).strip() if ar_only else raw_c

            m_ch = re.search(r'القناة الناقلة\s*Channel\s*([^\n\r]+)', page_txt)
            if m_ch:
                raw_ch = m_ch.group(1).strip()
                ar_ch = re.findall(r'[\u0600-\u06FF0-9\s]+', raw_ch)
                ch = "".join(ar_ch).strip() if ar_ch else raw_ch

            if comm or ch:
                as_data.append({"title": m_title, "url": m_url.lower(), "comm": comm, "ch": ch})
        except Exception:
            pass

    print(f"AS-Goal fetched {len(as_data)} commentators")
    return as_data

def find_asgoal_info(hn_ar, an_ar, hn_en, an_en, as_data):
    h_c, a_c = norm_ar(hn_ar), norm_ar(an_ar)
    h_slug = hn_en.lower().replace(" ", "-")
    a_slug = an_en.lower().replace(" ", "-")

    for item in as_data:
        if (h_c and h_c in item["title"]) and (a_c and a_c in item["title"]):
            return item
        if (len(h_slug) >= 3 and h_slug in item["url"]) and (len(a_slug) >= 3 and a_slug in item["url"]):
            return item
    for item in as_data:
        if (h_c and len(h_c) >= 4 and h_c in item["title"]) or (a_c and len(a_c) >= 4 and a_c in item["title"]):
            return item
    return None

def build_sats(lg, ch_ar, comm_ar, tv_list):
    sats = []
    if comm_ar and "غير محدد" not in comm_ar:
        sats.append(f"🎙️ المعلق: {comm_ar}")
    if ch_ar and "غير محدد" not in ch_ar:
        orb = "(7°W)" if ("أون" in ch_ar or "اون" in ch_ar or "الجزائرية" in ch_ar or "المغربية" in ch_ar or "الوطنية" in ch_ar) else "(7°W / 26°E)"
        sats.append(f"📺 {ch_ar} {orb}")

    for t in tv_list:
        low = t.lower()
        if "bein" in low or "بي" in low: sats.append(f"🛰️ {t} (7°W / 26°E)")
        elif "ssc" in low or "ثمانية" in low: sats.append(f"🛰️ {t} (26°E)")
        elif "on" in low or "أون" in low: sats.append(f"🛰️ {t} (7°W)")
        elif "canal" in low: sats.append(f"🛰️ {t} (13°E / 19.2°E)")
        elif "sport tv" in low: sats.append(f"🛰️ {t} (30°W)")
        elif "dazn" in low: sats.append(f"🛰️ {t} (19.2°E / 30°W)")
        else: sats.append(f"📺 {t}")

    if "الإنجليزي" in lg or "تشامبيونشيب" in lg:
        sats += ["🛰️ Canal+ Sport (13°E)", "🛰️ Sport 1 (4°W)", "🛰️ DAZN 1 PT (30°W)"]
    elif "الإسباني" in lg:
        sats += ["🛰️ Movistar LaLiga (19.2°E)", "🛰️ Eleven Sports 1 (13°E)", "🛰️ ONE Sport (4°W)"]
    elif "الإيطالي" in lg:
        sats += ["🛰️ Sky Sport Calcio (13°E)", "🛰️ Sport TV 2 (30°W)", "🛰️ ONE 2 Sport (4°W)"]
    elif "الفرنسي" in lg:
        sats += ["🛰️ DAZN 1 FR (19.2°E)", "🛰️ 5 Sport (4°W)"]
    elif "الألماني" in lg:
        sats += ["🛰️ Sky Sport Bundesliga (19.2°E)", "🛰️ Sport 2 (4°W)"]
    elif "الهولندي" in lg:
        sats += ["🛰️ ESPN NL (19.2°E / 23.5°E)", "🛰️ Sport TV (30°W)"]
    elif "السعودي" in lg or "الملك" in lg:
        sats += ["🛰️ SSC 1 HD (26°E)", "🛰️ Canal+ Sport (13°E)", "🛰️ Sport TV 1 (30°W)"]
    elif "الجزائري" in lg or "الجزائر" in lg:
        sats += ["🛰️ ENTV Programme National (7°W / 22°W)"]
    elif "المصري" in lg or "مصر" in lg:
        sats += ["🛰️ OnTime Sports 1 (7°W)"]
    elif "المغربي" in lg or "الاحترافية" in lg or "العرش" in lg:
        sats += ["🛰️ Arryadia HD (7°W / 13°E / 26°E)"]
    elif "التونسي" in lg or "تونس" in lg:
        sats += ["🛰️ Watania 1 / 2 (7°W / 26°E)"]
    elif "القطري" in lg or "نجوم" in lg or "الأمير" in lg:
        sats += ["🛰️ Alkass One HD (7°W / 26°E)"]
    else:
        sats += ["🛰️ beIN Sports HD (7°W / 26°E)", "🛰️ Canal+ Sport (13°E / 19.2°E)", "🛰️ Sport TV 1 (30°W)"]

    return list(dict.fromkeys(sats))

def scrape_day(dt_obj, day_key):
    d_fmt = dt_obj.strftime("%d/%m/%Y")
    lbl = dt_obj.strftime("%d/%m")
    as_data = fetch_asgoal_commentators(dt_obj)
    en_info = {}

    try:
        r_en = requests.get(f"{S365_EN}&startDate={d_fmt}&endDate={d_fmt}", headers=HEADERS, timeout=15).json()
        for g in r_en.get("games", []):
            for side in ("homeCompetitor", "awayCompetitor"):
                c = g.get(side, {})
                if c.get("id"):
                    en_info[c["id"]] = (get_official_abbr(c), c.get("nameForURL", ""))
    except Exception:
        pass

    items = []
    try:
        r_ar = requests.get(f"{S365_AR}&startDate={d_fmt}&endDate={d_fmt}", headers=HEADERS, timeout=15).json()
        countries = {ct["id"]: ct["name"] for ct in r_ar.get("countries", [])}
        comps = {}
        for c in r_ar.get("competitions", []):
            comps[c["id"]] = (c["name"], countries.get(c.get("countryId"), ""))
        tv_ar = {t["id"]: t["name"] for t in r_ar.get("tvNetworks", [])}

        for g in r_ar.get("games", []):
            lg_ar, country_ar = comps.get(g.get("competitionId"), ("مباراة", ""))
            if not is_allowed_league(lg_ar, country_ar):
                continue

            hc, ac = g.get("homeCompetitor", {}), g.get("awayCompetitor", {})
            hid, aid = hc.get("id"), ac.get("id")
            hn_ar, an_ar = hc.get("name", ""), ac.get("name", "")
            hn, h_url = en_info.get(hid, (get_official_abbr(hc), ""))
            an, a_url = en_info.get(aid, (get_official_abbr(ac), ""))

            sg = g.get("statusGroup", 2)
            s1, s2 = max(0, int(hc.get("score", 0))), max(0, int(ac.get("score", 0)))
            tm = datetime.fromisoformat(g["startTime"]).astimezone(gmt1).strftime("%H:%M") if g.get("startTime") else ""

            if sg == 4: st, clk, score = "post", "انتهت", f"{s1} - {s2}"
            elif sg == 3: st, clk, score = "in", g.get("shortStatusText") or "مباشر", f"{s1} - {s2}"
            else: st, clk, score = "pre", "", tm

            as_match = find_asgoal_info(hn_ar, an_ar, h_url, a_url, as_data)
            ch_ar = as_match["ch"] if as_match else ""
            comm_ar = as_match["comm"] if as_match else ""
            tv_list = [tv_ar[tid] for tid in g.get("tvNetworks", []) if tid in tv_ar]

            items.append({
                "day": day_key, "league": lg_ar, "state": st, "date": lbl,
                "score": score, "clock": clk, "h_name": hn, "h_logo": f"{LOGO_CDN}{hid or 0}",
                "a_name": an, "a_logo": f"{LOGO_CDN}{aid or 0}",
                "channels": build_sats(lg_ar, ch_ar, comm_ar, tv_list)
            })
    except Exception as e:
        print("365 AR err:", e)

    items.sort(key=lambda x: 0 if x["state"] == "in" else 1)
    return items

today_m = scrape_day(now, "today")
tom_m = scrape_day(tom, "tomorrow")
all_m = today_m + tom_m

SVG = f"data:image/svg+xml;utf8,<svg xmlns='{SVG_NS}' viewBox='0 0 64 64'><circle cx='32' cy='32' r='30' fill='%231e293b' stroke='%2338bdf8' stroke-width='3'/><text x='32' y='40' font-size='26' text-anchor='middle' fill='%23fff'>⚽</text></svg>"

cards = ""
for ev in all_m:
    st = f'<div class="live">● مباشر ({html.escape(ev["clock"])})</div>' if ev["state"] == "in" else ('<div style="color:#94a3b8;font-size:16px;margin-top:4px;">انتهت</div>' if ev["state"] == "post" else '<div class="upcoming">قادمة</div>')
    cards += f'''<div class="match-card" style="display:flex;" data-day="{ev['day']}" data-state="{ev['state']}" data-title="{html.escape(ev['h_name']+' × '+ev['a_name'])}" data-channels="{html.escape(json.dumps(ev['channels'], ensure_ascii=False))}" tabindex="0" onclick="openModal(this)"><div class="teams"><div class="team home"><span>{html.escape(ev['h_name'])}</span><img src="{html.escape(ev['h_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"></div><div class="center-col"><div class="league-top">{html.escape(ev['league'])}</div><div class="score-box"><div class="date-tag">{ev['date']}</div><div class="score">{html.escape(ev['score'])}</div>{st}</div></div><div class="team away"><img src="{html.escape(ev['a_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"><span>{html.escape(ev['a_name'])}</span></div></div></div>'''

print("Counts -> Live:", sum(1 for m in all_m if m["state"] == "in"), "Today:", len(today_m), "Tomorrow:", len(tom_m))
with open("template.html", "r", encoding="utf-8") as f:
    tpl = f.read()

out = (tpl.replace("__TIME__", now.strftime("%H:%M"))
          .replace("__LIVE_COUNT__", str(sum(1 for m in all_m if m["state"] == "in")))
          .replace("__TODAY_COUNT__", str(len(today_m)))
          .replace("__TOM_COUNT__", str(len(tom_m)))
          .replace("__CARDS__", cards if cards else '<div style="text-align:center;padding:30px;color:#94a3b8;">لا توجد مباريات في البطولات المحددة حالياً.</div>'))

with open("matches.html", "w", encoding="utf-8") as f:
    f.write(out)
print("Successfully updated matches.html")
