<<<<<<< HEAD
# 🌦️ Meteo Radar

Python CLI app and REST API that shows the current weather for a city and generates
a matplotlib chart of the hourly temperature trend over the last 24 hours.

## ✨ Features

- **Current weather**: temperature, wind speed and direction, weather code, and update time
- **24-hour stats**: min, max, and average temperature
- **Matplotlib chart**: hourly temperature trend with an average line, saved to `output/temperature.png`
- **Built-in geocoding**: dictionary of ~20 Italian cities (Italian and English names) with automatic fallback via the [OpenStreetMap Nominatim](https://nominatim.org/) API for any other city worldwide
- **REST API with FastAPI**: two ready-to-use endpoints

## 🛠️ Tech Stack

| Library | Purpose |
|---|---|
| [requests](https://pypi.org/project/requests/) | HTTP calls to the APIs |
| [matplotlib](https://matplotlib.org/) | temperature chart generation |
| [FastAPI](https://fastapi.tiangolo.com/) | REST endpoint exposure |
| [uvicorn](https://www.uvicorn.org/) | ASGI server for the API |

Weather data provided by [Open-Meteo](https://open-meteo.com/) (free, no API key required).
Geocoding fallback: [Nominatim](https://nominatim.openstreetmap.org/).

## 📦 Installation

```bash
git clone https://github.com/<your-username>/Meteo-radar.git
cd Meteo-radar

python -m venv .env
source .env/bin/activate        # on Windows: .env\Scripts\activate

pip install -r requirements.txt
```

## 🚀 Usage

### Interactive mode (CLI)

```bash
python Meteo-radar.py
```

```
Insert the city name (e.g.: Roma, Milano, Napoli): Napoli

==================================================
CURRENT WEATHER
==================================================
City: Napoli
Temperature: 17.1°C
Wind speed: 16.9 km/h
...
Chart saved as: output/temperature.png
```

If you enter nothing, Rome is used as the default city.

### REST API mode

Rename the file to `meteo_radar.py` first (dashes are not valid in Python module names), then:

```bash
uvicorn meteo_radar:app --reload --port 8000
```

| Endpoint | Description |
|---|---|
| `GET /meteo/{city}` | current weather + stats + chart path (JSON) |
| `GET /plot/{city}` | returns the chart PNG image directly |

Example: <http://localhost:8000/meteo/napoli> · <http://localhost:8000/plot/napoli>

Interactive API docs (Swagger) are available at `/docs`.

## 🏙️ Offline-supported cities

Roma, Milano, Napoli, Torino, Firenze, Bologna, Venezia, Genova, Palermo,
Bari, Verona, Padova, Trieste, Parma, Cagliari (both Italian and English names).
For any other city, Nominatim is queried automatically.

## 📁 Project Structure

```
Meteo-radar/
├── Meteo-radar.py        # main script
├── requirements.txt      # dependencies
├── .gitignore
└── output/               # generated charts (created automatically)
    └── temperature.png
```
=======
# Meteo-radar
Python Script for weather estimation by Italian region
>>>>>>> 8c059ceecdc3d7889bd7c68408a31a6997de9ae6
