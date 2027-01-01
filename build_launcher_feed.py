import json
import html as html_mod
from datetime import datetime, timedelta, timezone
from bs4 import BeautifulSoup

gmt1 = timezone(timedelta(hours=1))
now = datetime.now(gmt1)

with open("matches.html", "r", encoding="utf-8") as f:
    soup = BeautifulSoup(f.read(), "html.parser")

feed = []
for card in soup.select(".match-card"):
    day = card.get("data-day", "today")
    state = card.get("data-state", "pre")
    title = card.get("data-title", "")
    channels = json.loads(html_mod.unescape(card.get("data-channels", "[]")))

    league_el = card.select_one(".league-top")
    score_el = card.select_one(".score")
    date_el = card.select_one(".date-tag")
    home_span = card.select_one(".team.home span")
    away_span = card.select_one(".team.away span")
    home_img = card.select_one(".team.home img")
    away_img = card.select_one(".team.away img")

    status_label = "LIVE" if state == "in" else ("FT" if state == "post" else "Upcoming")

    feed.append({
        "day": day,
        "state": state,
        "status": status_label,
        "league": league_el.get_text(strip=True) if league_el else "",
        "title": title,
        "home": home_span.get_text(strip=True) if home_span else "",
        "home_logo": home_img.get("src", "") if home_img else "",
        "away": away_span.get_text(strip=True) if away_span else "",
        "away_logo": away_img.get("src", "") if away_img else "",
        "score": score_el.get_text(strip=True) if score_el else "",
        "date": date_el.get_text(strip=True) if date_el else "",
        "channels": channels
    })

output = {
    "updated_at": now.strftime("%Y-%m-%d %H:%M"),
    "timezone": "GMT+1",
    "count": len(feed),
    "matches": feed
}

with open("topMatches", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print("Generated topMatches with", len(feed), "matches.")   
