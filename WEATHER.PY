import os
import requests
import vlc
import yt_dlp
from dotenv import load_dotenv
import time
import random
import sys
import threading

# ================= CONFIGURATION =================
ENV_PATH = "C:/Users/prem/Desktop/WeatherMusic/project.env"  # ✅ Updated path
MAX_RETRIES = 3
PLAYBACK_TIMEOUT = 60
DEFAULT_API_KEY = "3cfaad3d39bd2d9751f60be697262657"

# ================= CREATE .ENV IF MISSING =================
def create_env_file():
    try:
        os.makedirs(os.path.dirname(ENV_PATH), exist_ok=True)
        with open(ENV_PATH, "w") as f:
            f.write(f"OPENWEATHER_API_KEY={DEFAULT_API_KEY}\n")
        print(f"🆕 Created .env file at {ENV_PATH}")
    except Exception as e:
        print(f"❌ Failed to create .env file: {e}")
        return False
    return True

# ================= INITIALIZATION =================
def initialize():
    print(f"🔍 Loading environment from: {ENV_PATH}")
    if not os.path.exists(ENV_PATH):
        print("⚠️ .env file not found, creating one...")
        if not create_env_file():
            return False

    load_dotenv(ENV_PATH)
    api_key = os.getenv("OPENWEATHER_API_KEY")

    if not api_key:
        print("❌ Error: OPENWEATHER_API_KEY missing from .env file")
        return False

    if len(api_key) != 32:
        print("⚠️ Warning: API key length seems unusual (check if valid)")

    print("✅ Environment setup complete")
    return True

# ================= GEOCODE CITY =================
def get_city_coordinates(city_name):
    api_key = os.getenv("OPENWEATHER_API_KEY")
    geo_url = f"http://api.openweathermap.org/geo/1.0/direct?q={city_name}&limit=1&appid={api_key}"
    try:
        resp = requests.get(geo_url, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        if not data:
            print("❌ City not found")
            return None
        return data[0]['lat'], data[0]['lon'], data[0]['name'], data[0].get('country', '')
    except Exception as e:
        print(f"⚠️ Geocoding API error: {e}")
        return None

# ================= GET WEATHER =================
def get_weather(lat, lon, city_name):
    api_key = os.getenv("OPENWEATHER_API_KEY")
    weather_url = f"http://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={api_key}&units=metric"
    try:
        resp = requests.get(weather_url, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        weather_main = data["weather"][0]["main"].lower()
        weather_desc = data["weather"][0]["description"].lower()
        temp = data["main"]["temp"]

        print(f"\n☁️ Weather in {city_name}: {weather_desc}")
        print(f"🌡️ Temperature: {temp}°C")

        return {"main": weather_main, "description": weather_desc, "temperature": temp}
    except Exception as e:
        print(f"⚠️ Weather API error: {e}")
        return None

# ================= GENERATE MUSIC QUERY =================
def get_music_query(weather_data):
    if not weather_data:
        return random.choice([
            "relaxing instrumental music", "ambient background music",
            "calm piano melodies", "lofi chill beats"
        ])

    weather_type = weather_data['main']
    temp = weather_data['temperature']

    music_choices = {
        "rain": ["rainy day jazz", "lofi in the rain", "cozy rain music"],
        "clouds": ["cloudy day lo-fi", "moody chillhop", "soft piano for cloudy day"],
        "clear": ["sunny acoustic music", "bright morning chill", "happy sunny tunes"],
        "haze": ["soft lofi haze", "ambient haze music", "chill lofi background"],
        "fog": ["ambient fog music", "soft chill lofi", "quiet morning piano"],
        "snow": ["winter snow piano", "cozy fireplace music", "lofi snow day playlist"],
        "mist": ["calm misty morning music", "soft ambient lofi", "relaxing mist music"],
        "drizzle": ["light drizzle lofi", "rainy morning piano", "soft chill beats"]
    }

    if weather_type in music_choices:
        return random.choice(music_choices[weather_type])
    elif "cloud" in weather_type:
        return random.choice(music_choices["clouds"])
    elif "sun" in weather_type or "clear" in weather_type:
        return random.choice(music_choices["clear"])
    else:
        return random.choice([
            "relaxing instrumental music", "ambient background music", "lofi chill beats"
        ])

# ================= PLAY YOUTUBE =================
def play_youtube_song(query):
    if not query:
        print("❌ No search query provided")
        return

    for attempt in range(MAX_RETRIES):
        try:
            print(f"\n🔍 Searching YouTube (attempt {attempt + 1}): {query}")
            ydl_opts = {
                'format': 'bestaudio/best',
                'default_search': 'ytsearch',
                'quiet': True,
                'no_warnings': True,
                'noplaylist': True,
                'socket_timeout': 15,
                'source_address': '0.0.0.0',
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(f"ytsearch:{query}", download=False)
                if not info or not info.get('entries'):
                    print("❌ No results found")
                    return

                video = info['entries'][0]
                print(f"🎵 Found: {video['title']}")

                if 'url' in video:
                    play_stream(video['url'])
                    return
                else:
                    print("⚠️ No streaming URL available, retrying...")

        except KeyboardInterrupt:
            print("\n⏹ Playback stopped by user")
            break
        except Exception as e:
            print(f"❌ Attempt {attempt + 1} failed: {e}")
            if attempt < MAX_RETRIES - 1:
                print("🔄 Retrying...")
                time.sleep(2)

    print("❌ All attempts failed — try another city or search term.")

# ================= VLC STREAM WITH THREADING =================
def play_stream(url):
    def vlc_thread(url):
        try:
            instance = vlc.Instance('--no-xlib --quiet')
            player = instance.media_player_new()
            media = instance.media_new(url)
            player.set_media(media)
            player.play()

            while player.get_state() == vlc.State.Playing:
                time.sleep(0.5)

        except Exception as e:
            print(f"⚠️ Streaming error: {e}")

    t = threading.Thread(target=vlc_thread, args=(url,), daemon=True)
    t.start()

    try:
        while t.is_alive():
            t.join(timeout=1)
    except KeyboardInterrupt:
        print("\n⏹ Playback stopped by user")

# ================= MAIN LOOP =================
if __name__ == "__main__":
    if not initialize():
        sys.exit(1)

    try:
        while True:
            city_input = input("\n📍 Enter a city (or 'quit' to exit): ").strip()
            if city_input.lower() in ('quit', 'exit', 'q'):
                print("👋 Goodbye!")
                break

            coords = get_city_coordinates(city_input)
            if not coords:
                continue

            lat, lon, city_name, country = coords
            weather_data = get_weather(lat, lon, city_name)
            song_query = get_music_query(weather_data)
            play_youtube_song(song_query)

    except KeyboardInterrupt:
        print("\n👋 Program stopped")
