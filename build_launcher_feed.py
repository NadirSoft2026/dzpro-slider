import json
import re
from bs4 import BeautifulSoup

# قراءة ملف matches.html الأصلي دون تعديله
with open("matches.html", "r", encoding="utf-8") as f:
    soup = BeautifulSoup(f.read(), "html.parser")

launcher_data = []
match_id = 1

# البحث عن بطاقات المباريات داخل الصفحة
# (يفحص كل عنصر يحتوي على صورتين لشعارات الفرق)
for card in soup.find_all(["div", "li", "article", "tr"]):
    imgs = card.find_all("img")
    if len(imgs) == 2:
        # تجنب التكرار إذا كان العنصر الأب يحتوي على نفس الصور
        if card.find_parent(lambda p: len(p.find_all("img")) == 2):
            continue

        texts = [t.strip() for t in card.stripped_strings if t.strip()]
        if len(texts) < 4:
            continue

        team1_logo = imgs[0].get("src", "")
        team2_logo = imgs[1].get("src", "")
        # إصلاح الروابط الناقصة إن وجدت
        if not team1_logo.endswith((".png", ".jpg", ".jpeg", ".webp")):
            team1_logo = ""
        if not team2_logo.endswith((".png", ".jpg", ".jpeg", ".webp")):
            team2_logo = ""

        # استخراج أسماء الفرق والبطولة والوقت
        team1_name = texts[0]
        team2_name = texts[-1]
        league_name = texts[1] if len(texts) > 2 else ""
        
        # البحث عن التوقيت والنتيجة
        full_text = " ".join(texts)
        time_match = re.search(r"(\d{1,2}/\d{1,2})\s*(\d{1,2}:\d{2})", full_text)
        kickoff = f"{time_match.group(1)} {time_match.group(2)}" if time_match else "none"

        score_match = re.search(r"(\d+)\s*-\s*(\d+)", full_text)
        score1 = int(score_match.group(1)) if score_match else 0
        score2 = int(score_match.group(2)) if score_match else 0
        status = 1 if ("جارية" in full_text or "مباشر" in full_text or score_match) else 0

        launcher_data.append({
            "id": match_id,
            "leagueLogo": "",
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

# حفظ الملف المتوافق مع اللانشر في نفس المستودع
with open("launcher_matches.json", "w", encoding="utf-8") as out:
    json.dump(launcher_data, out, ensure_ascii=False, indent=2)

print(f"تم توليد {len(launcher_data)} مباراة في launcher_matches.json بنجاح.")
