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
SVG_NS = P_HTTP + "".join(["www.", "w3", ".org", "/2000/svg"])

BTOLAT_BASE = P_HTTPS + "".join(["www.", "btolat", ".com"])
ASGOAL_BASE = P_HTTPS + "".join(["as-goal", ".net"])

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ar,en;q=0.9"
}

ALLOWED_LEAGUES = [
    "الدوري الإنجليزي", "الدوري الانجليزي", "تشامبيونشيب", "دوري البطولة الإنجليزية",
    "الدوري الإسباني", "الدوري الاسباني", "الدوري الإيطالي", "الدوري الايطالي",
    "الدوري الألماني", "الدوري الالماني", "الدوري الفرنسي", "الدوري الهولندي",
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

REJECT_WORDS = ["الثانية", "الثالثة", "شباب", "ناشئين", "سيدات", "رديف", "ودية", "ليبيا", "العراق", "الأردن", "الاردن", "سوريا", "عمان", "اليمن", "لبنان", "البحرين", "الكويت", "الإمارات"]

def is_wanted_league(lg):
    if any(r in lg for r in REJECT_WORDS):
        return False
    return any(a in lg for a in ALLOWED_LEAGUES)

def slug_from_btolat_href(href):
    # مثال: /team/9238/leeds-united -> leeds-united
    if not href:
        return ""
    parts = [p for p in href.strip("/").split("/") if p and not p.isdigit() and p != "team"]
    return parts[-1].lower() if parts else ""

def resolve_en_names(href1, href2, ar1, ar2):
    """استنتاج الاسم الإنجليزي من رابط btolat ومطابقته مع صفحة المباراة في as-goal.net"""
    s1 = slug_from_btolat_href(href1)
    s2 = slug_from_btolat_href(href2)
    if not s1 or not s2:
        return ar1, ar2

    # استخراج الكلمة الأساسية لكل فريق (مثل leeds-united -> leeds)
    short1 = s1.replace("-united", "").replace("-city", "").replace("-fc", "").replace("al-", "")
    short2 = s2.replace("-united", "").replace("-city", "").replace("-fc", "").replace("al-", "")

    # تجربة بناء رابط المباراة في as-goal.net مباشرة
    slug_candidates = [f"{short1}-{short2}", f"{s1}-{s2}", f"{short2}-{short1}"]
    for m_slug in dict.fromkeys(slug_candidates):
        try:
            r = requests.get(f"{ASGOAL_BASE}/matches/{m_slug}/", headers=HEADERS, timeout=6)
            if r.status_code == 200 and "Match information" in r.text:
                soup = BeautifulSoup(r.text, "html.parser")
                en_found = []
                for el in soup.find_all(["div", "span", "p", "h2"]):
                    txt = el.get_text(" ", strip=True)
                    # البحث عن نمط: "ليدز يونايتد Leeds"
                    if re.search(r'[\u0600-\u06FF]', txt) and re.search(r'^[A-Za-z0-9\-\s]+$', re.sub(r'[\u0600-\u06FF]+', '', txt).strip()):
                        en_part = re.sub(r'[\u0600-\u06FF]+', '', txt).strip()
                        if 2 <= len(en_part) <= 25 and not any(w in en_part.lower() for w in ["league", "cup", "ended", "started", "penalties", "details", "stats", "lineup", "h2h", "round", "match", "channel", "stadium", "referee"]):
                            if en_part not in en_found:
                                en_found.append(en_part)
                    if len(en_found) >= 2:
                        return en_found[0], en_found[1]
        except Exception:
            pass

    # في حال عدم توفر الصفحة في as-goal، نأخذ الاسم الإنجليزي النظيف من رابط btolat نفسه
    en1 = " ".join(w.capitalize() for w in s1.split("-"))
    en2 = " ".join(w.capitalize() for w in s2.split("-"))
    return en1, en2

def get_sats(lg, pairs):
    sats = []
    for ch, comm in pairs:
        if comm and comm != "غير محدد":
            sats.append(f"🎙️ المعلق: {comm}")
        if ch and ch != "غير محدد":
            if "ثمانية" in ch or "thmanyah" in ch.lower() or "ssc" in ch.lower():
                orb = "(26°E / IPTV)"
            elif "أون" in ch or "اون" in ch or "الجزائرية" in ch or "المغربية" in ch or "الوطنية" in ch:
                orb = "(7°W)"
            else:
                orb = "(7°W / 26°E)"
            sats.append(f"📺 {ch} {orb}")

    if "الإنجليزي" in lg or "الانجليزي" in lg or "تشامبيونشيب" in lg:
        sats += ["🛰️ Canal+ Sport (13°E)", "🛰️ Sport 1 (4°W)", "🛰️ DAZN 1 PT (30°W)"]
    elif "الإسباني" in lg or "الاسباني" in lg:
        sats += ["🛰️ Movistar LaLiga (19.2°E)", "🛰️ Eleven Sports 1 (13°E)", "🛰️ ONE Sport (4°W)"]
    elif "الإيطالي" in lg or "الايطالي" in lg:
        sats += ["🛰️ Sky Sport Calcio (13°E)", "🛰️ Sport TV 2 (30°W)", "🛰️ ONE 2 Sport (4°W)"]
    elif "الفرنسي" in lg:
        sats += ["🛰️ DAZN 1 FR (19.2°E)", "🛰️ 5 Sport (4°W)"]
    elif "الألماني" in lg or "الالماني" in lg:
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

def to_gmt1(t):
    m = re.search(r'(\d{1,2}):(\d{2})\s*([مص]?)', t)
    if not m: return t
    h, mn, p = int(m.group(1)), int(m.group(2)), m.group(3)
    if p == "م" and h < 12: h += 12
    elif p == "ص" and h == 12: h = 0
    return f"{(h - 1) % 24:02d}:{mn:02d}"
def scrape_day(sc, dt_obj, day_key):
    d_param = dt_obj.strftime("%m.%d.%Y")
    lbl = dt_obj.strftime("%d/%m")
    items = []

    for getter in (lambda u: sc.get(u, headers=HEADERS, timeout=15), lambda u: requests.get(u, headers=HEADERS, timeout=15)):
        try:
            r = getter(f"{BTOLAT_BASE}/match-score?d={d_param}")
            if r.status_code == 200 and "match-footer" in r.text:
                soup = BeautifulSoup(r.text, "html.parser")
                for ft in soup.find_all("div", class_="match-footer"):
                    box = ft.parent
                    if not box:
                        continue
                    tms = box.find_all("a", class_="team")
                    if len(tms) < 2:
                        continue

                    h2 = box.find_previous("h2")
                    lg = h2.get_text(strip=True) if h2 else "مباراة"
                    if not is_wanted_league(lg):
                        continue

                    hn_ar = (tms[0].find("span") or tms[0]).get_text(strip=True)
                    an_ar = (tms[1].find("span") or tms[1]).get_text(strip=True)
                    href1 = tms[0].get("href", "")
                    href2 = tms[1].get("href", "")

                    # استنتاج الاسم الإنجليزي من رابط btolat ومطابقته مع as-goal.net
                    hn, an = resolve_en_names(href1, href2, hn_ar, an_ar)

                    img1, img2 = tms[0].find("img"), tms[1].find("img")
                    hi = ((img1.get("data-src") or img1.get("src") or "") if img1 else "").replace(P_HTTPS, P_HTTP)
                    ai = ((img2.get("data-src") or img2.get("src") or "") if img2 else "").replace(P_HTTPS, P_HTTP)
                    if hi.startswith("/"): hi = P_HTTP + "btolat.com" + hi
                    if ai.startswith("/"): ai = P_HTTP + "btolat.com" + ai

                    txt = box.get_text(" ", strip=True)
                    s1 = (box.find("div", class_="team1Score") or BeautifulSoup("", "html.parser")).get_text(strip=True)
                    s2 = (box.find("div", class_="team2Score") or BeautifulSoup("", "html.parser")).get_text(strip=True)
                    bdg = (box.find("span", class_="status-badge") or BeautifulSoup("", "html.parser")).get_text(strip=True)

                    if "تأجلت" in bdg or "تأجلت" in txt:
                        st, clk, score = "pre", "", "تأجلت"
                    elif "انتهت" in bdg or "انتهت" in txt:
                        st, clk, score = "post", "انتهت", f"{s1} - {s2}" if (s1 and s2) else "انتهت"
                    elif re.search(r"مباشر|\d+\s*'", bdg + txt):
                        st, clk, score = "in", bdg or "مباشر", f"{s1} - {s2}" if (s1 and s2) else "0 - 0"
                    else:
                        st, clk, score = "pre", "", to_gmt1(txt)

                    interps = [s.get_text(strip=True) for s in ft.find_all("span", class_="sc-interp") if s.get_text(strip=True)]
                    pairs = [(interps[i], interps[i + 1] if i + 1 < len(interps) else "غير محدد") for i in range(0, len(interps), 2)]
                    if not pairs:
                        pts = [p.strip() for p in ft.get_text("|", strip=True).split("|") if p.strip()]
                        if pts:
                            pairs = [(pts[0], pts[1] if len(pts) > 1 else "غير محدد")]

                    items.append({
                        "day": day_key, "league": lg, "state": st, "date": lbl,
                        "score": score, "clock": clk, "h_name": hn, "h_logo": hi,
                        "a_name": an, "a_logo": ai, "channels": get_sats(lg, pairs)
                    })
                break
        except Exception as e:
            print("Btolat err:", e)

    items.sort(key=lambda x: 0 if x["state"] == "in" else 1)
    return items

sc = cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False})
today_m = scrape_day(sc, now, "today")
time.sleep(1)
tom_m = scrape_day(sc, tom, "tomorrow")
all_m = today_m + tom_m

SVG = f"data:image/svg+xml;utf8,<svg xmlns='{SVG_NS}' viewBox='0 0 64 64'><circle cx='32' cy='32' r='30' fill='%231e293b' stroke='%2338bdf8' stroke-width='3'/><text x='32' y='40' font-size='26' text-anchor='middle' fill='%23fff'>⚽</text></svg>"

cards = ""
for ev in all_m:
    st = f'<div class="live">● مباشر ({html.escape(ev["clock"])})</div>' if ev["state"] == "in" else ('<div style="color:#94a3b8;font-size:16px;margin-top:4px;">انتهت</div>' if ev["state"] == "post" else '<div class="upcoming">قادمة</div>')
    cards += f'''<div class="match-card" style="display:flex;" data-day="{ev['day']}" data-state="{ev['state']}" data-title="{html.escape(ev['h_name']+' × '+ev['a_name'])}" data-channels="{html.escape(json.dumps(ev['channels'], ensure_ascii=False))}" tabindex="0" onclick="openModal(this)"><div class="teams"><div class="team home"><span>{html.escape(ev['h_name'])}</span><img src="{html.escape(ev['h_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"></div><div class="center-col"><div class="league-top">{html.escape(ev['league'])}</div><div class="score-box"><div class="date-tag">{ev['date']}</div><div class="score">{html.escape(ev['score'])}</div>{st}</div></div><div class="team away"><img src="{html.escape(ev['a_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"><span>{html.escape(ev['a_name'])}</span></div></div></div>'''

print("Btolat+ASGoal Counts -> Live:", sum(1 for m in all_m if m["state"] == "in"), "Today:", len(today_m), "Tomorrow:", len(tom_m))
with open("template.html", "r", encoding="utf-8") as f:
    tpl = f.read()

out = (tpl.replace("__TIME__", now.strftime("%H:%M"))
          .replace("__LIVE_COUNT__", str(sum(1 for m in all_m if m["state"] == "in")))
          .replace("__TODAY_COUNT__", str(len(today_m)))
          .replace("__TOM_COUNT__", str(len(tom_m)))
          .replace("__CARDS__", cards if cards else '<div style="text-align:center;padding:30px;color:#94a3b8;">لا توجد مباريات حالياً.</div>'))

with open("matches.html", "w", encoding="utf-8") as f:
    f.write(out)
print("Successfully updated matches.html")
