import urllib.request, json, html, re, time
from datetime import datetime, timedelta, timezone
import cloudscraper
from bs4 import BeautifulSoup

gmt1 = timezone(timedelta(hours=1))
now = datetime.now(gmt1)
tom = now + timedelta(days=1)

BASE = "".join(["http://", "www.", "btolat", ".com"])
SEC = "".join(["https://", "www.", "btolat", ".com"])
HEADERS = {"Accept-Language": "ar,en;q=0.9", "Referer": SEC + "/"}

def get_sats(lg, ch):
    sats = [f"🇸🇦 {ch} (Nilesat 7°W / Es'hailSat 26°E / IPTV)"] if ch else []
    if "الجزائر" in lg: sats += ["🛰️ ENTV الأرضية / السادسة (Nilesat 7°W / IPTV)"]
    elif "الإنجليزي" in lg: sats += ["🛰️ Sport 1 / 2 (Amos 4°W)", "🛰️ Canal+ PL / Viaplay (Hotbird 13°E)", "🛰️ DAZN 1 PT (Hispasat 30°W)"]
    elif "الإسباني" in lg or "الاسباني" in lg: sats += ["🛰️ ONE Sport (Amos 4°W)", "🛰️ Eleven Sports 1 (Hotbird 13°E)", "🛰️ Movistar / DAZN (Astra 19.2°E)"]
    elif "الإيطالي" in lg or "الايطالي" in lg: sats += ["🛰️ ONE 2 Sport (Amos 4°W)", "🛰️ Sky Calcio (Hotbird 13°E)", "🛰️ Sport TV (Hispasat 30°W)"]
    elif "الفرنسي" in lg: sats += ["🛰️ 5 Sport (Amos 4°W)", "🛰️ Canal+ / DAZN FR (Astra 19.2°E)"]
    elif "الألماني" in lg or "الالماني" in lg: sats += ["🛰️ Sport 1 / 2 (Amos 4°W)", "🛰️ Sky Bundesliga (Astra 19.2°E)"]
    elif "أبطال" in lg or "ابطال" in lg: sats += ["🛰️ 5 Sport (Amos 4°W)", "🛰️ Canal+ / Polsat (Hotbird 13°E / Astra 19.2°E)"]
    elif "السعودي" in lg: sats += ["🛰️ SSC 1 HD (Badr 26°E عرب سات / IPTV)"]
    else: sats += ["🛰️ Nilesat 7°W / Astra 19.2°E / Hotbird 13°E / IPTV"]
    return sats

def to_gmt1(t):
    m = re.search(r'(\d{1,2}):(\d{2})\s*([مص]?)', t)
    if not m: return t
    h, mn, p = int(m.group(1)), int(m.group(2)), m.group(3)
    if p == "م" and h < 12: h += 12
    elif p == "ص" and h == 12: h = 0
    return f"{(h - 1) % 24:02d}:{mn:02d}"

def scrape_btolat(sc, d_param, day_key, lbl):
    items = []
    try:
        r = sc.get(f"{SEC}/match-score?d={d_param}", headers=HEADERS, timeout=15)
        if r.status_code != 200: return items
        soup = BeautifulSoup(r.text, "html.parser")
        for ft in soup.find_all("div", class_="match-footer"):
            box = ft.parent
            if not box: continue
            tms = box.find_all("a", class_="team")
            if len(tms) < 2: continue
            h2 = box.find_previous("h2")
            lg = h2.get_text(strip=True) if h2 else "مباراة"
            hn = (tms[0].find("span") or tms[0]).get_text(strip=True)
            an = (tms[1].find("span") or tms[1]).get_text(strip=True)
            hi = (tms[0].find("img").get("data-src") or tms[0].find("img").get("src") or "") if tms[0].find("img") else ""
            ai = (tms[1].find("img").get("data-src") or tms[1].find("img").get("src") or "") if tms[1].find("img") else ""
            if hi.startswith("/"): hi = BASE + hi
            if ai.startswith("/"): ai = BASE + ai

            txt = box.get_text(" ", strip=True)
            s1_el = box.find("div", class_="team1Score")
            s2_el = box.find("div", class_="team2Score")
            s1 = s1_el.get_text(strip=True) if s1_el else ""
            s2 = s2_el.get_text(strip=True) if s2_el else ""
            bdg_el = box.find("span", class_="status-badge")
            bdg = bdg_el.get_text(strip=True) if bdg_el else ""

            if "انتهت" in bdg or "انتهت" in txt:
                st, clk, score = "post", "انتهت", f"{s1} - {s2}" if (s1 != "" and s2 != "") else "انتهت"
            elif "مباشر" in bdg or "'" in bdg or "مباشر" in txt or "'" in txt:
                st, clk, score = "in", bdg or "مباشر", f"{s1} - {s2}" if (s1 != "" and s2 != "") else "0 - 0"
            else:
                st, clk, score = "pre", "", to_gmt1(txt)

            ch, comm = "", "غير محدد"
            interps = [s.get_text(strip=True) for s in ft.find_all("span", class_="sc-interp") if s.get_text(strip=True)]
            if len(interps) >= 1: ch = interps[0]
            if len(interps) >= 2: comm = interps[1]
            else:
                pts = [p.strip() for p in ft.get_text("|", strip=True).split("|") if p.strip()]
                if len(pts) >= 1: ch = pts[0]
                if len(pts) >= 2: comm = pts[1]

            chs = [f"🎙️ المعلق العربي: {comm}"] + get_sats(lg, ch)
            items.append({"day": day_key, "league": lg, "state": st, "date": lbl, "score": score, "clock": clk, "h_name": hn, "h_logo": hi.replace("https://", "http://"), "a_name": an, "a_logo": ai.replace("https://", "http://"), "channels": chs})
    except Exception as e:
        print("Btolat err:", e)
    return items

sc = cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False})
today_m = scrape_btolat(sc, now.strftime("%m.%d.%Y"), "today", now.strftime("%d/%m"))
time.sleep(2)
tom_m = scrape_btolat(sc, tom.strftime("%m.%d.%Y"), "tomorrow", tom.strftime("%d/%m"))
all_m = today_m + tom_m

SVG = "data:image/svg+xml;utf8,<svg xmlns='http://w3.org' viewBox='0 0 64 64'><circle cx='32' cy='32' r='30' fill='%231e293b' stroke='%2338bdf8' stroke-width='3'/><text x='32' y='40' font-size='26' text-anchor='middle' fill='%23fff'>⚽</text></svg>"
cards = ""
for ev in all_m:
    st = f'<div class="live">● مباشر ({html.escape(ev["clock"])})</div>' if ev["state"] == "in" else ('<div style="color:#94a3b8;font-size:16px;margin-top:4px;">انتهت</div>' if ev["state"] == "post" else '<div class="upcoming">قادمة</div>')
    cards += f'''<div class="match-card" style="display:flex;" data-day="{ev['day']}" data-state="{ev['state']}" data-title="{html.escape(ev['h_name']+' × '+ev['a_name'])}" data-channels="{html.escape(json.dumps(ev['channels'], ensure_ascii=False))}" tabindex="0" onclick="openModal(this)"><div class="teams"><div class="team home"><span>{html.escape(ev['h_name'])}</span><img src="{html.escape(ev['h_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"></div><div class="center-col"><div class="league-top">{html.escape(ev['league'])}</div><div class="score-box"><div class="date-tag">{ev['date']}</div><div class="score">{html.escape(ev['score'])}</div>{st}</div></div><div class="team away"><img src="{html.escape(ev['a_logo'] or SVG)}" onerror="this.onerror=null;this.src='{SVG}';"><span>{html.escape(ev['a_name'])}</span></div></div></div>'''

html_out = f'''<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Cache-Control" content="no-cache"><meta http-equiv="refresh" content="90"><title>المباريات (GMT+1)</title><style>*{{box-sizing:border-box;margin:0;padding:0;font-family:sans-serif}}body{{background:#080b12;color:#fff;padding:18px}}.top-header{{display:flex;justify-content:center;align-items:center;gap:15px;margin-bottom:16px}}.top-header h1{{font-size:25px;color:#38bdf8}}.update-time{{font-size:16px;color:#94a3b8;background:#151c2c;padding:6px 14px;border-radius:8px}}.tabs-bar{{display:flex;justify-content:center;gap:16px;background:#111827;padding:14px;border-radius:16px;margin:0 auto 20px auto;max-width:980px}}.tab-btn{{flex:1;background:#1e293b;color:#e2e8f0;border:3px solid transparent;padding:14px;border-radius:12px;font-weight:bold;font-size:20px;cursor:pointer}}.tab-btn.live-btn{{color:#fca5a5}}.tab-btn.active{{background:#e50914;color:#fff;border-color:#ff4d57}}.tab-btn:focus,.tab-btn:hover{{border-color:#38bdf8;outline:none}}.match-card{{background:#131b2e;border:4px solid #1e293b;border-radius:16px;padding:18px 24px;margin:0 auto 14px auto;max-width:980px;align-items:center;justify-content:center;cursor:pointer}}.match-card:focus,.match-card:hover{{border-color:#ff1e2d;background:#26121b;outline:none}}.teams{{width:100%;display:flex;align-items:center;justify-content:center;gap:22px}}.team{{width:38%;display:flex;align-items:center;gap:16px;font-weight:bold;font-size:23px}}.team.home{{justify-content:flex-end;text-align:left}}.team.away{{justify-content:flex-start;text-align:right}}.team img{{width:62px;height:62px;object-fit:contain}}.center-col{{display:flex;flex-direction:column;align-items:center;min-width:195px;gap:6px}}.league-top{{font-size:14px;font-weight:bold;color:#38bdf8;background:#0f172a;padding:4px 14px;border-radius:20px}}.score-box{{background:#080b12;padding:10px 22px;border-radius:12px;text-align:center;width:100%;border:2px solid #1e293b}}.date-tag{{font-size:13px;color:#94a3b8}}.score{{font-size:26px;font-weight:bold}}.live{{color:#ff4757;font-size:16px;font-weight:bold;margin-top:4px}}.upcoming{{color:#2ed573;font-size:16px;font-weight:bold;margin-top:4px}}.modal-overlay{{display:none;position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,.88);z-index:999;align-items:center;justify-content:center;padding:20px}}.modal-box{{background:#131b2e;border:3px solid #38bdf8;border-radius:16px;width:100%;max-width:680px;padding:24px;text-align:center}}.modal-title{{font-size:24px;margin-bottom:6px;font-weight:bold}}.modal-sub{{font-size:17px;color:#38bdf8;margin-bottom:18px;font-weight:bold}}.channels-list{{display:flex;flex-direction:column;gap:10px;max-height:58vh;overflow-y:auto}}.ch-item{{background:#1e293b;border:2px solid #334155;padding:13px 18px;border-radius:12px;font-size:18px;font-weight:bold;text-align:right}}.ch-item.comm-item{{background:#271a38;border-color:#fbbf24;color:#fde68a}}.close-btn{{margin-top:18px;background:#e50914;color:#fff;border:3px solid #ff4d57;padding:12px 24px;border-radius:10px;font-size:19px;font-weight:bold;width:100%;cursor:pointer}}.close-btn:focus{{outline:none;background:#ff1e2d}}</style></head><body><div class="top-header"><h1>⚽ دليل المباريات والمعلقين والأقمار</h1><div class="update-time">تحديث: {now.strftime("%H:%M")} (GMT+1)</div></div><div class="tabs-bar"><button class="tab-btn live-btn active" id="btn-live" tabindex="0" onclick="filterTab('live',this)">● الجارية الآن ({sum(1 for m in all_m if m["state"]=="in")})</button><button class="tab-btn" id="btn-today" tabindex="0" onclick="filterTab('today',this)">📅 مباريات اليوم ({len(today_m)})</button><button class="tab-btn" id="btn-tomorrow" tabindex="0" onclick="filterTab('tomorrow',this)">⏳ مباريات الغد ({len(tom_m)})</button></div><div id="matches-container"><p id="empty-msg" style="display:none;text-align:center;padding:40px;font-size:21px;color:#94a3b8">لا توجد مباريات في هذا القسم حالياً.</p>{cards}</div><div class="modal-overlay" id="channels-modal" onclick="closeModal()"><div class="modal-box" onclick="event.stopPropagation()"><div class="modal-title" id="modal-match-title"></div><div class="modal-sub">📡 المعلق العربي والقنوات والأقمار الصناعية:</div><div class="channels-list" id="modal-channels-list"></div><button class="close-btn" id="modal-close-btn" tabindex="0" onclick="closeModal()">إغلاق والعودة للمباريات ✖</button></div></div><script>var lastCard=null;function filterTab(t,b){{var btns=document.querySelectorAll('.tab-btn');for(var i=0;i<btns.length;i++)btns[i].classList.remove('active');b.classList.add('active');var cs=document.querySelectorAll('.match-card'),c=0;for(var i=0;i<cs.length;i++){{var st=cs[i].getAttribute('data-state'),d=cs[i].getAttribute('data-day'),s=(t==='live')?(st==='in'):(d===t);cs[i].style.display=s?'flex':'none';if(s)c++;}}document.getElementById('empty-msg').style.display=(c===0)?'block':'none';}}function openModal(el){{lastCard=el;document.getElementById('modal-match-title').innerText=el.getAttribute('data-title');var l=JSON.parse(el.getAttribute('data-channels')||'[]'),bx=document.getElementById('modal-channels-list');bx.innerHTML='';for(var i=0;i<l.length;i++){{var d=document.createElement('div');d.className=(i===0)?'ch-item comm-item':'ch-item';d.innerText=l[i];bx.appendChild(d);}}document.getElementById('channels-modal').style.display='flex';document.getElementById('modal-close-btn').focus();}}function closeModal(){{document.getElementById('channels-modal').style.display='none';if(lastCard)lastCard.focus();}}window.onload=function(){{filterTab('live',document.getElementById('btn-live'));if(document.getElementById('empty-msg').style.display==='block')filterTab('today',document.getElementById('btn-today'));}};</script></body></html>'''

print("Counts -> Today:", len(today_m), "Tomorrow:", len(tom_m))
if len(all_m) > 0:
    with open("matches.html", "w", encoding="utf-8") as f:
        f.write(html_out)
