import json
import os
import re
import shutil
import html as html_mod
from bs4 import BeautifulSoup

with open("matches.html", "r", encoding="utf-8") as f:
    soup = BeautifulSoup(f.read(), "html.parser")

# تنظيف وإعادة إنشاء مجلد matchStats بأمان
if os.path.isfile("matchStats") or os.path.islink("matchStats"):
    os.remove("matchStats")
elif os.path.isdir("matchStats"):
    shutil.rmtree("matchStats")
os.makedirs("matchStats", exist_ok=True)

top_matches_list = []
launcher_feed = []

for i, card in enumerate(soup.select(".match-card")):
    match_id = 1001 + i
    simple_id = 1 + i

    state = card.get("data-state", "pre")
    channels_raw = json.loads(html_mod.unescape(card.get("data-channels", "[]")))

    league_el = card.select_one(".league-top")
    score_el = card.select_one(".score")
    date_el = card.select_one(".date-tag")
    status_el = card.select_one(".live, .upcoming")
    home_span = card.select_one(".team.home span")
    away_span = card.select_one(".team.away span")
    home_img = card.select_one(".team.home img")
    away_img = card.select_one(".team.away img")

    league = league_el.get_text(strip=True) if league_el else ""
    team1 = home_span.get_text(strip=True) if home_span else ""
    team2 = away_span.get_text(strip=True) if away_span else ""
    date_txt = date_el.get_text(strip=True) if date_el else ""
    score_txt = score_el.get_text(strip=True) if score_el else ""
    status_txt = status_el.get_text(strip=True) if status_el else ""

    logo1 = (home_img.get("src", "") if home_img else "").replace("http://", "https://")
    logo2 = (away_img.get("src", "") if away_img else "").replace("http://", "https://")

    score1, score2 = 0, 0
    m_score = re.search(r'(\d+)\s*-\s*(\d+)', score_txt)
    if m_score:
        score1 = int(m_score.group(1))
        score2 = int(m_score.group(2))

    m_time = re.search(r'(\d{1,2}:\d{2})', score_txt) or re.search(r'(\d{1,2}:\d{2})', status_txt)
    kickoff_time = m_time.group(1) if m_time else ""

    if state == "in":
        st_code = 1
        # تنظيف نص الحالة المباشرة لتجنب ظهور (') فارغة
        clean_live = status_txt.replace("●", "").replace("(')", "").strip()
        period = clean_live if clean_live else "مباشر"
        launcher_kickoff = "none"
    elif state == "post":
        st_code = 2
        period = "انتهت"
        launcher_kickoff = f"{date_txt} {kickoff_time or '00:00'}".strip()
    else:
        st_code = 0
        period = kickoff_time if kickoff_time else "لم تبدأ"
        launcher_kickoff = f"{date_txt} {kickoff_time or '00:00'}".strip()

    # 1. إضافة إلى topMatches
    top_matches_list.append({
        "Id": match_id,
        "Period": period,
        "Kickoff": kickoff_time,
        "Score1": score1,
        "Score2": score2,
        "League": league,
        "Team1": team1,
        "Team2": team2
    })

    # 2. إنشاء ملف matchStats/{match_id}
    tv_info = []
    for ch_str in channels_raw:
        clean = ch_str.replace("📺", "").strip()
        orb_match = re.search(r'\(([^)]+)\)', clean)
        pos = orb_match.group(1) if orb_match else "7W"
        ch_name = re.sub(r'\([^)]+\)', '', clean).strip()
        if ch_name:
            tv_info.append({
                "Name": ch_name,
                "Frequencies": [{"Postition": pos}]
            })

    with open(f"matchStats/{match_id}", "w", encoding="utf-8") as sf:
        json.dump({"Id": match_id, "TvInfo": tv_info}, sf, ensure_ascii=False)

    # 3. إضافة إلى launcher_matches.json
    launcher_feed.append({
        "id": simple_id,
        "leagueLogo": "https://wikimedia.org",
        "team1Logo": logo1,
        "team2Logo": logo2,
        "status": st_code,
        "team1Ar": team1,
        "team2Ar": team2,
        "team1En": team1,
        "team2En": team2,
        "kickoff": launcher_kickoff,
        "score1": score1,
        "score2": score2,
        "channel": league
    })

with open("topMatches", "w", encoding="utf-8") as f:
    json.dump(top_matches_list, f, ensure_ascii=False)

with open("launcher_matches.json", "w", encoding="utf-8") as f:
    json.dump(launcher_feed, f, ensure_ascii=False, indent=2)

print(f"Success: Generated topMatches ({len(top_matches_list)}), matchStats/, and launcher_matches.json.")
