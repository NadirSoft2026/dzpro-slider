import json
import os
import re
import shutil
import html as html_mod
from bs4 import BeautifulSoup

with open("matches.html", "r", encoding="utf-8") as f:
    soup = BeautifulSoup(f.read(), "html.parser")

if os.path.exists("matchStats"):
    shutil.rmtree("matchStats")
os.makedirs("matchStats", exist_ok=True)

top_matches_list = []

for idx, card in enumerate(soup.select(".match-card"), start=1001):
    state = card.get("data-state", "pre")
    channels_raw = json.loads(html_mod.unescape(card.get("data-channels", "[]")))

    league_el = card.select_one(".league-top")
    score_el = card.select_one(".score")
    home_span = card.select_one(".team.home span")
    away_span = card.select_one(".team.away span")
    status_el = card.select_one(".live, .upcoming")

    league = league_el.get_text(strip=True) if league_el else ""
    team1 = home_span.get_text(strip=True) if home_span else ""
    team2 = away_span.get_text(strip=True) if away_span else ""
    score_txt = score_el.get_text(strip=True) if score_el else ""
    status_txt = status_el.get_text(strip=True) if status_el else ""

    score1, score2 = 0, 0
    m_score = re.search(r'(\d+)\s*-\s*(\d+)', score_txt)
    if m_score:
        score1 = int(m_score.group(1))
        score2 = int(m_score.group(2))

    kickoff = ""
    m_time = re.search(r'(\d{1,2}:\d{2})', score_txt) or re.search(r'(\d{1,2}:\d{2})', status_txt)
    if m_time:
        kickoff = m_time.group(1)

    if state == "in":
        period = status_txt.replace("●", "").strip()
    elif state == "post":
        period = "انتهت"
    else:
        period = kickoff if kickoff else "لم تبدأ"

    top_matches_list.append({
        "Id": idx,
        "Period": period,
        "Kickoff": kickoff,
        "Score1": score1,
        "Score2": score2,
        "League": league,
        "Team1": team1,
        "Team2": team2
    })

    tv_info = []
    for ch_str in channels_raw:
        clean = ch_str.replace("📺", "").strip()
        orb_match = re.search(r'\(([^)]+)\)', clean)
        pos = orb_match.group(1) if orb_match else "7W"
        ch_name = re.sub(r'\([^)]+\)', '', clean).strip()
        if ch_name:
            tv_info.append({
                "Name": ch_name,
                "Frequencies": [
                    {
                        "Postition": pos
                    }
                ]
            })

    stats_payload = {
        "Id": idx,
        "TvInfo": tv_info
    }

    with open(f"matchStats/{idx}", "w", encoding="utf-8") as sf:
        json.dump(stats_payload, sf, ensure_ascii=False)

with open("topMatches", "w", encoding="utf-8") as f:
    json.dump(top_matches_list, f, ensure_ascii=False)

print(f"Generated topMatches ({len(top_matches_list)}) and matchStats/ files successfully.")
