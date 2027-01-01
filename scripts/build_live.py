#!/usr/bin/env python3
"""Redraw the header from the current weather and the skyline from GitHub contributions.

Runs every half hour from .github/workflows/live.yml. Each image is only replaced once its
data has arrived, so if a service is down the previous image simply stays.

    python3 scripts/build_live.py            # needs GITHUB_TOKEN
    python3 scripts/build_live.py --offline  # starter images without any data
"""
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

from scene import THEMES, room, skyline
from svgkit import ASSETS, HERE

CONFIG = json.loads((HERE / "config.json").read_text())
CALENDAR = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
  totalContributions weeks{contributionDays{contributionCount}}}}}}"""

# WMO weather codes, as used by Open-Meteo.
CODES = [((0, 1), "clear", "Clear"), ((2,), "partly", "Partly cloudy"), ((3,), "cloudy", "Cloudy"), ((45, 48), "fog", "Foggy"),
         (range(51, 58), "rain", "Drizzle"), ((*range(61, 68), *range(80, 83)), "rain", "Rain"),
         ((*range(71, 78), 85, 86), "snow", "Snow"), (range(95, 100), "storm", "Thunderstorm")]


def get_json(url, params=None, body=None, headers=None):
    if params:
        url += "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, json.dumps(body).encode() if body else None, headers or {})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def read_weather(current, sunrise, sunset):
    """Turn an Open-Meteo reading into what the scene needs."""
    kind, label = next((k, name) for codes, k, name in CODES if current["weather_code"] in codes)
    now, rise, fall = (datetime.fromisoformat(t) for t in (current["time"], sunrise, sunset))
    phase = "day" if current["is_day"] else "night"
    if kind in ("clear", "partly"):
        for moment, name in ((rise, "Sunrise"), (fall, "Sunset")):
            if abs(now - moment) <= timedelta(minutes=35):
                phase, label = "dusk", name if kind == "clear" else label
    if kind == "clear" and phase != "dusk":
        label = "Sunny" if phase == "day" else "Clear night"
    # Rounded so the image only changes when something visible changes.
    wind = min((5, 15, 30, 45), key=lambda w: abs(w - current["wind_speed_10m"]))
    return dict(kind=kind, phase=phase, label=label, wind=wind, temp=round(current["temperature_2m"]))


def fetch_weather(city, country):
    query = {"name": city, "count": 1} | ({"countryCode": country} if country else {})
    places = get_json("https://geocoding-api.open-meteo.com/v1/search", query).get("results")
    if not places:
        raise ValueError("the city in scripts/config.json was not found")
    data = get_json("https://api.open-meteo.com/v1/forecast", {
        "latitude": places[0]["latitude"], "longitude": places[0]["longitude"], "timezone": "auto", "forecast_days": 1,
        "current": "temperature_2m,weather_code,is_day,wind_speed_10m", "daily": "sunrise,sunset"})
    return read_weather(data["current"], data["daily"]["sunrise"][0], data["daily"]["sunset"][0])


def fetch_contributions(user):
    data = get_json("https://api.github.com/graphql", body={"query": CALENDAR, "variables": {"login": user}},
                    headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"})
    if data.get("errors"):
        raise ValueError(data["errors"][0]["message"])
    calendar = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return calendar["totalContributions"], [[d["contributionCount"] for d in w["contributionDays"]] for w in calendar["weeks"]]


def write(name, draw):
    images = {theme: draw(theme) for theme in THEMES}
    for theme, image in images.items():
        (ASSETS / f"{name}-{theme}.svg").write_text(image)


def update_header():
    if not CONFIG["city"]:
        print("::notice::No city set in scripts/config.json, so the header was left alone")
        return
    weather = fetch_weather(CONFIG["city"], CONFIG["country_code"])
    write("header", lambda theme: room(theme, weather))


def update_activity():
    total, weeks = fetch_contributions(CONFIG["user"])
    write("activity", lambda theme: skyline(theme, total, weeks))


def main():
    if "--offline" in sys.argv:
        write("header", lambda theme: room(theme, None))
        write("activity", lambda theme: skyline(theme, 0, None))
        return
    for name, update in (("weather", update_header), ("contributions", update_activity)):
        try:
            update()
        except Exception as error:  # keep the old image and still try the other one
            print(f"::warning::Could not update {name}: {type(error).__name__}: {error}")


if __name__ == "__main__":
    main()
