import requests

from datetime import datetime

import Backbone as Core

# geocoder is imported lazily — only the IP-location fallback needs it

Weather_Codes = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Foggy",
    48: "Icy fog",
    51: "Light drizzle",
    53: "Drizzle",
    55: "Heavy drizzle",
    61: "Light rain",
    63: "Rain",
    65: "Heavy rain",
    71: "Light snow",
    73: "Snow",
    75: "Heavy snow",
    80: "Rain showers",
    81: "Heavy rain showers",
    95: "Thunderstorm",
    99: "Thunderstorm with hail"
}

def Coordinates(city):
    try:
        r = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1, "language": "en", "format": "json"},
            timeout=8,
        )
        results = r.json().get("results")

        if not results:
            return None, None
        return results[0]["latitude"], results[0]["longitude"]

    except Exception:
        return None, None

def Weather(lat, lon):
    try:
        r = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "current": ["temperature_2m", "precipitation", "weathercode", "windspeed_10m"],
                "hourly": ["temperature_2m", "precipitation_probability", "weathercode"],
                "forecast_days": 2,   # 2 days so "next hour" still exists at 11 PM
                "timezone": "auto",
            },
            timeout=8,
        )
        data = r.json()

        Current = data["current"]
        Temperature = Current["temperature_2m"]
        Rain = Current["precipitation"]
        Description = Weather_Codes.get(Current["weathercode"], "Unknown")

        Upcoming = data["hourly"]
        Next_ID = datetime.now().hour + 1          # index 24 is valid with 48 hourly entries
        Next_temp = Upcoming["temperature_2m"][Next_ID]
        Next_desc = Weather_Codes.get(Upcoming["weathercode"][Next_ID], "Unknown")
        Next_rain_chances = Upcoming["precipitation_probability"][Next_ID] or 0

        rain_now = (
            f"with {int(Rain)} millimetres of rain currently"
            if Rain else "with no rain currently"
        )

        Core.say(
            f"The weather is {Description}, at {int(Temperature)} degrees celsius, "
            f"{rain_now}. "
            f"In the next hour expect {Next_desc} at {int(Next_temp)} degrees, "
            f"with a {int(Next_rain_chances)} percent chance of rain."
        )
    except Exception as e:
        print(f"[Weather] error: {e}")
        Core.say("I couldn't reach the weather service")

def _Run(City=None):
    if City and City.strip():
        lat, lon = Coordinates(City)
        if lat is None:
            Core.say(f"I couldn't find weather for {City}")
            return
    else:
        try:
            import geocoder
            lat, lon = geocoder.ip("me").latlng
        except Exception:
            Core.say("I couldn't work out your location")
            return

    Weather(lat, lon)