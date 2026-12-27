import json
import re
from bs4 import BeautifulSoup

with open("matches.html", "r", encoding="utf-8") as f:
    soup = BeautifulSoup(f.read(), "html.parser")

matches_list = []
match_id = 1

for card in soup.find_all(["div", "li", "article", "tr"]):
    imgs = card.find_all("img")
    if len(imgs) == 2:
        if card.find_parent(lambda p: len(p.find_all("img")) == 2):
            continue

        t1_logo = imgs[0].get("src", "").replace("http://", "https://")
        t2_logo = imgs[1].get("src", "").replace("http://", "https://")
        if t1_logo.endswith("/teamslogo/"): t1_logo = ""
        if t2_logo.endswith("/teamslogo/"): t2_logo = ""

        texts = [t.strip() for t in card.stripped_strings if t.strip()]
        if len(texts) < 3:
            continue

        t1_name = imgs[0].get("alt", "").strip() or texts[0]
        t2_name = imgs[1].get("alt", "").strip() or texts[-1]
        league_name = texts[1] if len(texts) > 2 else ""

        full_text = " ".join(texts)
        time_match = re.search(r"(\d{1,2}/\d{1,2})\s*(\d{1,2}:\d{2})", full_text)
        kickoff = f"{time_match.group(1)} {time_match.group(2)}" if time_match else "none"

        score_match = re.search(r"(\d+)\s*-\s*(\d+)", full_text)
        score1 = int(score_match.group(1)) if score_match else 0
        score2 = int(score_match.group(2)) if score_match else 0
        period = 1 if ("جارية" in full_text or "مباشر" in full_text or score_match) else 0

        # نفس أسماء الحقول الأصلية للانشر
        matches_list.append({
            "Id": match_id,
            "League": league_name,
            "LeagueLogo": "",
            "Team1": t1_name,
            "Team2": t2_name,
            "Team1Logo": t1_logo,
            "Team2Logo": t2_logo,
            "Period": period,
            "Kickoff": kickoff,
            "Score1": score1,
            "Score2": score2
        })
        match_id += 1

with open("topMatches", "w", encoding="utf-8") as out:
    json.dump({"matches": matches_list}, out, ensure_ascii=False, indent=2)
