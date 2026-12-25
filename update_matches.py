import urllib.request
import json
from datetime import datetime, timedelta, timezone

HOST = "https://espn.com"
LEAGUES = [
    ("alg.1", "الرابطة الجزائرية", "ENTV"),
    ("eng.1", "الدوري الإنجليزي", "beIN Sports 1"),
    ("esp.1", "الدوري الإسباني", "beIN Sports 3"),
    ("ita.1", "الدوري الإيطالي", "AD Sports"),
    ("fra.1", "الدوري الفرنسي", "beIN Sports 4"),
    ("ger.1", "الدوري الألماني", "beIN Sports 5"),
    ("uefa.champions", "أبطال أوروبا", "beIN Sports 1"),
    ("caf.champions", "أبطال أفريقيا", "beIN Sports 6"),
    ("ksa.1", "الدوري السعودي", "SSC"),
    ("mar.1", "الدوري المغربي", "Arryadia"),
    ("egy.1", "الدوري المصري", "OnTime Sports"),
    ("all", "بطولات عالمية", "beIN Sports")
]

# توقيت الجزائر الثابت GMT+1
gmt1 = timezone(timedelta(hours=1))
now_gmt1 = datetime.now(gmt1)
today_str = now_gmt1.strftime("%Y-%m-%d")
tomorrow_str = (now_gmt1 + timedelta(days=1)).strftime("%Y-%m-%d")

dates = [today_str.replace("-", ""), tomorrow_str.replace("-", "")]
seen_ids = set()
matches = []

for d in dates:
    for code, league_name, channel in LEAGUES:
        try:
            url = f"{HOST}{code}/scoreboard?dates={d}"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                for ev in data.get("events", []):
                    ev_id = ev.get("id")
                    if ev_id in seen_ids:
                        continue
                    
                    ev_dt = datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(gmt1)
                    ev_date_str = ev_dt.strftime("%Y-%m-%d")
                    state = ev["status"]["type"]["state"]

                    tag = ""
                    if ev_date_str == today_str or state == "in":
                        tag = "today"
                    elif ev_date_str == tomorrow_str:
                        tag = "tomorrow"

                    if tag:
                        seen_ids.add(ev_id)
                        comp = ev["competitions"][0]
                        c0, c1 = comp["competitors"][0], comp["competitors"][1]
                        home = c0 if c0["homeAway"] == "home" else c1
                        away = c0 if c0["homeAway"] == "away" else c1

                        matches.append({
                            "day": tag,
                            "league": league_name,
                            "channel": channel,
                            "time": ev_dt.strftime("%H:%M"),
                            "state": state,
                            "clock": ev["status"].get("displayClock", ""),
                            "home_name": home["team"]["shortDisplayName"],
                            "home_logo": home["team"].get("logo", ""),
                            "home_score": home.get("score", "0"),
                            "away_name": away["team"]["shortDisplayName"],
                            "away_logo": away["team"].get("logo", ""),
                            "away_score": away.get("score", "0")
                        })
        except Exception:
            pass

with open("matches.json", "w", encoding="utf-8") as f:
    json.dump({"updated": now_gmt1.strftime("%H:%M"), "matches": matches}, f, ensure_ascii=False)
