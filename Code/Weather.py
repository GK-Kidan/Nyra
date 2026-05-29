import requests
import geocoder
from datetime import datetime
from Backbone import say

WMO_CODES = {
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
    r = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 1, "language": "en", "format": "json"}
    )
    results = r.json().get("results")
    if not results:
        return None, None
    
    return results[0]["latitude"], results[0]["longitude"]

def _Weather(lat, lon):
    now = datetime.now()
    current_hour = now.hour

    r = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": lat,
            "longitude": lon,
            "current": ["temperature_2m", "precipitation", "weathercode", "windspeed_10m"],
            "hourly": ["temperature_2m", "precipitation_probability", "weathercode"],
            "forecast_days": 1,
            "timezone": "auto"
        }
    )
    data = r.json()

    # Current Weather
    cur = data["current"]
    temp = cur["temperature_2m"]
    rain_mm = cur["precipitation"]
    desc = WMO_CODES.get(cur["weathercode"], "Unknown")
    wind = cur["windspeed_10m"]

    # Next hour
    hours = data["hourly"]
    next_idx = min(current_hour + 1, 23)
    next_temp = hours["temperature_2m"][next_idx]
    next_desc = WMO_CODES.get(hours["weathercode"][next_idx], "Unknown")
    next_rain_prob = hours["precipitation_probability"][next_idx]

    say(
        f"The weather is {desc}, at {int(temp)} degrees celsius, "
        f"with {int(rain_mm)} millimetres of rain currently. "
        f"In the next hour expect {next_desc} at {int(next_temp)} degrees, "
        f"with a {next_rain_prob} percent chance of rain."
    )

def _Run(City=None):
    if City and City.strip():
        lat, lon = Coordinates(City)
        if lat is None:
            return f"Couldn't find weather for {City}."
    else:
        g = geocoder.ip('me')
        lat, lon = g.latlng

    say(_Weather(lat, lon))
