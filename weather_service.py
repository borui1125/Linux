import json
import urllib.request
import urllib.parse

LATITUDE = 23.966
LONGITUDE = 120.969
LOCATION = "埔里"


def weather_description(code):
    if code == 0:
        return "晴天"
    if code in (1, 2):
        return "晴時多雲"
    if code == 3:
        return "陰天"
    if code in (45, 48):
        return "有霧"
    if code in (51, 53, 55, 56, 57):
        return "毛毛雨"
    if code in (61, 63, 65, 66, 67):
        return "下雨"
    if code in (80, 81, 82):
        return "陣雨"
    if code in (95, 96, 99):
        return "雷雨"
    if code in (71, 73, 75, 77, 85, 86):
        return "降雪"

    return "天氣狀態不明"


def get_weather():
    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "current": (
            "temperature_2m,"
            "apparent_temperature,"
            "weather_code"
        ),
        "daily": (
            "temperature_2m_max,"
            "temperature_2m_min,"
            "precipitation_probability_max"
        ),
        "timezone": "Asia/Taipei",
        "forecast_days": 1
    }

    url = (
        "https://api.open-meteo.com/v1/forecast?"
        + urllib.parse.urlencode(params)
    )

    with urllib.request.urlopen(url, timeout=10) as response:
        data = json.load(response)

    current = data["current"]
    daily = data["daily"]

    return {
        "location": LOCATION,
        "temperature": current["temperature_2m"],
        "feels_like": current["apparent_temperature"],
        "weather": weather_description(
            current["weather_code"]
        ),
        "max_temp": daily["temperature_2m_max"][0],
        "min_temp": daily["temperature_2m_min"][0],
        "rain_probability":
            daily["precipitation_probability_max"][0]
    }


def get_weather_text():
    try:
        w = get_weather()

        text = (
            f"老大，目前{w['location']}"
            f"天氣為{w['weather']}，"
            f"氣溫{round(w['temperature'])}度，"
            f"體感溫度{round(w['feels_like'])}度。"
            f"今天最低溫{round(w['min_temp'])}度，"
            f"最高溫{round(w['max_temp'])}度。"
        )

        rain = w["rain_probability"]

        if rain is not None:
            text += f"今日最高降雨機率為百分之{rain}。"

            if rain >= 40:
                text += "出門記得攜帶雨傘。"

        if w["feels_like"] < 18:
            text += "目前天氣偏冷，記得多穿一件衣服。"
        elif w["feels_like"] >= 30:
            text += "天氣炎熱，記得補充水分。"

        if w["max_temp"] - w["min_temp"] >= 8:
            text += "今天日夜溫差較大，請注意保暖。"

        return text

    except Exception as error:
        print("天氣查詢失敗：", error, flush=True)
        return "老大，目前無法取得天氣資訊。"


def speak_weather():
    from tts_service import speak
    speak(get_weather_text())


if __name__ == "__main__":
    speak_weather()
