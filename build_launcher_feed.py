import json
import re
from bs4 import BeautifulSoup

with open("matches.html", "r", encoding="utf-8") as f:
    soup = BeautifulSoup(f.read(), "html.parser")

launcher_data = []
match_id = 1

for card in soup.find_all(["div", "li", "article", "tr"]):
    imgs = card.find_all("img")
    if len(imgs) == 2:
        if card.find_parent(lambda p: len(p.find_all("img")) == 2):
            continue

        # استخراج روابط الشعارات مع قبول ?v=... وتحويل http إلى https
        team1_logo = imgs[0].get("src", "").replace("http://", "https://")
        team2_logo = imgs[1].get("src", "").replace("http://", "https://")
        if team1_logo.endswith("/teamslogo/"):
            team1_logo = ""
        if team2_logo.endswith("/teamslogo/"):
            team2_logo = ""

        # استخراج أسماء الفرق من alt الصور أو النصوص المنفصلة
        t1_alt = imgs[0].get("alt", "").strip()
        t2_alt = imgs[1].get("alt", "").strip()

        texts = [t.strip() for t in card.stripped_strings if t.strip()]
        if len(texts) < 3:
            continue

        team1_name = t1_alt if t1_alt else texts[0]
        team2_name = t2_alt if t2_alt else texts[-1]
        league_name = texts[1] if len(texts) > 2 else ""

        full_text = " ".join(texts)
        time_match = re.search(r"(\d{1,2}/\d{1,2})\s*(\d{1,2}:\d{2})", full_text)
        kickoff = f"{time_match.group(1)} {time_match.group(2)}" if time_match else "none"

        score_match = re.search(r"(\d+)\s*-\s*(\d+)", full_text)
        score1 = int(score_match.group(1)) if score_match else 0
        score2 = int(score_match.group(2)) if score_match else 0
        status = 1 if ("جارية" in full_text or "مباشر" in full_text or score_match) else 0

        launcher_data.append({
            "id": match_id,
            "leagueLogo": "https://wikimedia.org",
            "team1Logo": team1_logo,
            "team2Logo": team2_logo,
            "status": status,
            "team1Ar": team1_name,
            "team2Ar": team2_name,
            "team1En": team1_name,
            "team2En": team2_name,
            "kickoff": kickoff,
            "score1": score1,
            "score2": score2,
            "channel": league_name
        })
        match_id += 1

with open("launcher_matches.json", "w", encoding="utf-8") as out:
    json.dump(launcher_data, out, ensure_ascii=False, indent=2)
