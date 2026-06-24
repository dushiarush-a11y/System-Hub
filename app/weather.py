import json
import urllib.parse
import urllib.request


def fetch_weather(city: str, lat: float | None = None, lon: float | None = None) -> dict:
    try:
        if lat is None or lon is None:
            geo_url = (
                "https://geocoding-api.open-meteo.com/v1/search?"
                + urllib.parse.urlencode({"name": city, "count": 1, "language": "en", "format": "json"})
            )
            with urllib.request.urlopen(geo_url, timeout=8) as response:
                geo = json.loads(response.read().decode())
            results = geo.get("results") or []
            if not results:
                return {"available": False, "error": f"City not found: {city}"}
            lat = results[0]["latitude"]
            lon = results[0]["longitude"]
            city = results[0].get("name", city)

        weather_url = (
            "https://api.open-meteo.com/v1/forecast?"
            + urllib.parse.urlencode(
                {
                    "latitude": lat,
                    "longitude": lon,
                    "current": "temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m",
                    "timezone": "auto",
                }
            )
        )
        with urllib.request.urlopen(weather_url, timeout=8) as response:
            data = json.loads(response.read().decode())

        current = data.get("current", {})
        code = int(current.get("weather_code", 0))
        return {
            "available": True,
            "city": city,
            "temp_c": current.get("temperature_2m"),
            "humidity": current.get("relative_humidity_2m"),
            "wind_kmh": current.get("wind_speed_10m"),
            "description": _weather_description(code),
        }
    except Exception as error:
        return {"available": False, "error": str(error)}


def _weather_description(code: int) -> str:
    mapping = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Foggy",
        48: "Icy fog",
        51: "Light drizzle",
        61: "Rain",
        63: "Moderate rain",
        65: "Heavy rain",
        71: "Snow",
        80: "Rain showers",
        95: "Thunderstorm",
    }
    return mapping.get(code, "Mixed conditions")
