import requests
import json
from datetime import datetime
import pytz

# توقيت الجزائر
tz = pytz.timezone('Africa/Algiers')
today = datetime.now(tz).strftime('%Y-%m-%d')

# ضع مفتاح API-Football المجاني هنا
API_KEY = "ضع_مفتاح_API_الخاص_بك_هنا"

url = f"https://api-sports.io{today}&timezone=Africa/Algiers"
headers = {
    'x-apisports-key': API_KEY
}

# قاموس لترجمة أشهر الدوريات والقنوات الناقلة تلقائياً
LEAGUES_AR = {
    186: ("الرابطة الجزائرية الأولى", "ENTV / الشبابية"),
    39: ("الدوري الإنجليزي الممتاز", "beIN Sports 1"),
    140: ("الدوري الإسباني", "beIN Sports 3"),
    135: ("الدوري الإيطالي", "AD Sports Premium"),
    61: ("الدوري الفرنسي", "beIN Sports 4"),
    78: ("الدوري الألماني", "beIN Sports 5"),
    2: ("دوري أبطال أوروبا", "beIN Sports 1"),
    12: ("دوري أبطال أفريقيا", "beIN Sports 6"),
    307: ("دوري روشن السعودي", "SSC Sport")
}

try:
    response = requests.get(url, headers=headers, timeout=15)
    data = response.json()
    matches_list = []

    for item in data.get('response', []):
        league_id = item['league']['id']
        # التركيز على البطولات المهمة أو جلب الكل (هنا نجلب البطولات المحددة في القائمة + أي مباراة جارية)
        if league_id not in LEAGUES_AR:
            continue

        league_name, channel = LEAGUES_AR[league_id]
        status_short = item['fixture']['status']['short']
        elapsed = item['fixture']['status']['elapsed']
        match_time = datetime.fromisoformat(item['fixture']['date']).strftime('%H:%M')

        matches_list.append({
            "league": league_name,
            "league_logo": item['league']['logo'],
            "channel": channel,
            "time": match_time,
            "status": status_short,
            "elapsed": elapsed,
            "home_name": item['teams']['home']['name'],
            "home_logo": item['teams']['home']['logo'],
            "home_score": item['goals']['home'] if item['goals']['home'] is not None else "-",
            "away_name": item['teams']['away']['name'],
            "away_logo": item['teams']['away']['logo'],
            "away_score": item['goals']['away'] if item['goals']['away'] is not None else "-"
        })

    with open("matches.json", "w", encoding="utf-8") as f:
        json.dump({"updated_at": datetime.now(tz).strftime('%H:%M'), "matches": matches_list}, f, ensure_ascii=False, indent=2)

except Exception as e:
    print("Error:", e)
