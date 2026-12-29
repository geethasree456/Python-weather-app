import os
import time
from datetime import datetime, timezone

import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("OPENWEATHER_KEY")
BASE_URL = "https://api.openweathermap.org/data/2.5/"
CACHE_SECONDS = 600
cache = {}


def fetch(endpoint, city):
    """Call the API and return the JSON, or None if something goes wrong."""
    key = (endpoint, city.lower())
    if key in cache and time.time() - cache[key][0] < CACHE_SECONDS:
        return cache[key][1]
    params = {"q": city, "appid": API_KEY, "units": "metric"}
    try:
        response = requests.get(BASE_URL + endpoint, params=params, timeout=10)
        if response.status_code == 404:
            print("City not found. Check the spelling.")
            return None
        if response.status_code == 401:
            print("Bad API key. New keys can take a couple of hours to work.")
            return None
        if response.status_code != 200:
            print("API error:", response.status_code)
            return None
        data = response.json()
    except requests.exceptions.RequestException:
        # The error text is not printed because it can contain the API key
        print("Network problem. Check your connection.")
        return None
    cache[key] = (time.time(), data)
    return data


def description_of(item):
    weather = item.get("weather") or [{}]
    return weather[0].get("description", "N/A").title()


def show_current(data):
    main = data.get("main", {})
    country = data.get("sys", {}).get("country", "")
    print(f"\n=== {data.get('name', 'Unknown')}, {country} ===")
    print(f"Temperature : {main.get('temp', 'N/A')} °C")
    print(f"Humidity    : {main.get('humidity', 'N/A')} %")
    print(f"Condition   : {description_of(data)}")
    print(f"Wind speed  : {data.get('wind', {}).get('speed', 'N/A')} m/s")


def daily_forecast(data):
    """Pick the entry closest to noon (city time) for each day."""
    offset = data.get("city", {}).get("timezone", 0)
    days = {}
    for item in data.get("list", []):
        local = datetime.fromtimestamp(item["dt"] + offset, tz=timezone.utc)
        date = local.strftime("%Y-%m-%d")
        gap = abs(local.hour - 12)
        if date not in days or gap < days[date][0]:
            days[date] = (gap, item)
    return [(date, item) for date, (gap, item) in sorted(days.items())][:5]


def show_forecast(data):
    print(f"\n{'Date':<12}{'Temp (°C)':<12}Condition")
    print("-" * 40)
    for date, item in daily_forecast(data):
        temp = item.get("main", {}).get("temp", "N/A")
        print(f"{date:<12}{str(temp):<12}{description_of(item)}")


def main():
    if not API_KEY:
        print("API key missing. Add OPENWEATHER_KEY to a .env file.")
        return
    print("=== Weather App ===")
    while True:
        city = input("\nCity (press Enter to quit): ").strip()
        if not city:
            print("Goodbye!")
            break
        current = fetch("weather", city)
        if current:
            show_current(current)
            forecast = fetch("forecast", city)
            if forecast:
                show_forecast(forecast)


if __name__ == "__main__":
    main()
