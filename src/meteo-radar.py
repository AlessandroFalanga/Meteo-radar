"""
Meteo Radar
CLI e REST API per consultare il meteo e generare un grafico delle temperature orarie.
"""

import os
import re
from pathlib import Path
from datetime import datetime

import matplotlib
matplotlib.use("Agg")  # Compatibile con server senza interfaccia grafica
import matplotlib.pyplot as plt
import requests
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse


BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
REQUEST_TIMEOUT = 15

# Nominatim richiede uno User-Agent identificabile.
# Puoi personalizzarlo impostando la variabile d'ambiente METEO_USER_AGENT.
NOMINATIM_USER_AGENT = os.getenv(
    "METEO_USER_AGENT",
    "MeteoRadar/1.0 (https://github.com/your-username/Meteo-radar)"
)

CITY_COORDINATES = {
    "roma": (41.9028, 12.4964),
    "rome": (41.9028, 12.4964),
    "milano": (45.4642, 9.1900),
    "milan": (45.4642, 9.1900),
    "napoli": (40.8518, 14.2681),
    "naples": (40.8518, 14.2681),
    "torino": (45.0703, 7.6869),
    "turin": (45.0703, 7.6869),
    "firenze": (43.7696, 11.2558),
    "florence": (43.7696, 11.2558),
    "bologna": (44.4949, 11.3426),
    "venezia": (45.4408, 12.3155),
    "venice": (45.4408, 12.3155),
    "genova": (44.4056, 8.9463),
    "genoa": (44.4056, 8.9463),
    "palermo": (38.1157, 13.3615),
    "bari": (41.1171, 16.8719),
    "verona": (45.4384, 10.9916),
    "padova": (45.4064, 11.8768),
    "padua": (45.4064, 11.8768),
    "trieste": (45.6495, 13.7768),
    "parma": (44.8015, 10.3279),
    "cagliari": (39.2238, 9.1217),
}


def get_coordinates(city: str) -> tuple[float, float]:
    """Restituisce le coordinate di una città, usando Nominatim se necessario."""
    if not city or not city.strip():
        raise ValueError("Il nome della città non può essere vuoto.")

    city_clean = city.strip()
    city_lower = city_clean.casefold()

    if city_lower in CITY_COORDINATES:
        return CITY_COORDINATES[city_lower]

    headers = {"User-Agent": NOMINATIM_USER_AGENT}
    params = {"q": city_clean, "format": "jsonv2", "limit": 1}

    try:
        response = requests.get(
            NOMINATIM_URL,
            params=params,
            headers=headers,
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        results = response.json()
    except requests.RequestException as exc:
        raise RuntimeError(f"Errore durante la geocodifica della città: {exc}") from exc
    except ValueError as exc:
        raise RuntimeError("Nominatim ha restituito una risposta non valida.") from exc

    if not results:
        raise ValueError(f"Nessuna coordinata trovata per la città '{city_clean}'.")

    try:
        return float(results[0]["lat"]), float(results[0]["lon"])
    except (KeyError, TypeError, ValueError) as exc:
        raise RuntimeError("Coordinate non valide ricevute da Nominatim.") from exc


def get_weather(lat: float, lon: float) -> dict:
    """Scarica meteo corrente e temperature orarie, includendo il giorno passato."""
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,wind_speed_10m,wind_direction_10m,weather_code",
        "hourly": "temperature_2m",
        "past_days": 1,
        "forecast_days": 1,
        "timezone": "auto",
    }

    try:
        response = requests.get(
            OPEN_METEO_URL,
            params=params,
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as exc:
        raise RuntimeError(f"Errore durante il recupero dei dati meteo: {exc}") from exc
    except ValueError as exc:
        raise RuntimeError("Open-Meteo ha restituito una risposta non valida.") from exc

    if "current" not in data or "hourly" not in data:
        raise RuntimeError("La risposta di Open-Meteo non contiene i dati attesi.")

    return data


def get_last_24_hours(hourly_data: dict, current_time: str | None = None):
    """Seleziona fino a 24 valori orari, escludendo le ore future."""
    times = hourly_data.get("time", [])
    temperatures = hourly_data.get("temperature_2m", [])

    if not times or not temperatures or len(times) != len(temperatures):
        raise ValueError("Dati orari delle temperature mancanti o non coerenti.")

    pairs = [
        (time_value, temperature)
        for time_value, temperature in zip(times, temperatures)
        if temperature is not None
        and (current_time is None or time_value <= current_time)
    ]

    pairs = pairs[-24:]
    if not pairs:
        raise ValueError("Non sono disponibili temperature orarie valide.")

    return [item[0] for item in pairs], [item[1] for item in pairs]


def _city_filename(city: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", city.strip()).strip("_").lower()
    return f"temperature_{slug or 'city'}.png"


def plot_temperature(hourly_data: dict, city: str = "city",
                     current_time: str | None = None) -> str:
    """Genera e salva il grafico delle temperature delle ultime 24 ore."""
    times, temperatures = get_last_24_hours(hourly_data, current_time)

    labels = []
    for time_value in times:
        try:
            labels.append(datetime.fromisoformat(time_value).strftime("%d/%m %H:%M"))
        except ValueError:
            labels.append(time_value)

    output_path = OUTPUT_DIR / _city_filename(city)
    average = sum(temperatures) / len(temperatures)

    fig, ax = plt.subplots(figsize=(12, 6))
    try:
        ax.plot(labels, temperatures, marker="o", linewidth=2, label="Temperatura")
        ax.axhline(
            y=average,
            linestyle="--",
            alpha=0.7,
            label=f"Media: {average:.1f} °C",
        )
        ax.set_xlabel("Data e ora")
        ax.set_ylabel("Temperatura (°C)")
        ax.set_title(f"Andamento della temperatura - {city.title()}")
        ax.tick_params(axis="x", rotation=45)
        ax.grid(True, alpha=0.3)
        ax.legend()
        fig.tight_layout()
        fig.savefig(output_path, dpi=120)
    finally:
        plt.close(fig)

    return str(output_path)


def build_weather_result(city: str) -> dict:
    """Recupera i dati, calcola le statistiche e genera il grafico."""
    latitude, longitude = get_coordinates(city)
    weather = get_weather(latitude, longitude)

    current = weather["current"]
    hourly = weather["hourly"]
    times, temperatures = get_last_24_hours(hourly, current.get("time"))
    chart_path = plot_temperature(hourly, city, current.get("time"))

    return {
        "city": city,
        "latitude": latitude,
        "longitude": longitude,
        "current_weather": current,
        "statistics_last_24_hours": {
            "minimum_temperature": min(temperatures),
            "maximum_temperature": max(temperatures),
            "average_temperature": round(sum(temperatures) / len(temperatures), 2),
            "number_of_hourly_values": len(temperatures),
        },
        "temperature_plot": chart_path,
        "hourly_data_from": times[0],
        "hourly_data_to": times[-1],
    }


app = FastAPI(
    title="Meteo Radar API",
    description="API per consultare il meteo corrente e generare grafici delle temperature.",
    version="1.0.0",
)


@app.get("/meteo/{city}")
def meteo_city(city: str):
    """Restituisce meteo corrente, statistiche e percorso del grafico."""
    try:
        return build_weather_result(city)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/plot/{city}")
def plot_only(city: str):
    """Genera e restituisce direttamente il grafico PNG."""
    try:
        result = build_weather_result(city)
        return FileResponse(
            result["temperature_plot"],
            media_type="image/png",
            filename=_city_filename(city),
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


def main():
    city = input("Inserisci il nome della città: ").strip()
    if not city:
        print("Nessuna città inserita")

    try:
        result = build_weather_result(city)
        current = result["current_weather"]
        stats = result["statistics_last_24_hours"]

        print("\n" + "=" * 50)
        print("METEO ATTUALE")
        print("=" * 50)
        print(f"Città: {city}")
        print(f"Temperatura: {current.get('temperature_2m', 'N/D')} °C")
        print(f"Velocità vento: {current.get('wind_speed_10m', 'N/D')} km/h")
        print(f"Direzione vento: {current.get('wind_direction_10m', 'N/D')}°")
        print(f"Codice meteo: {current.get('weather_code', 'N/D')}")
        print(f"Ora aggiornamento: {current.get('time', 'N/D')}")

        print("\nSTATISTICHE DELLE ULTIME 24 ORE")
        print(f"Minima: {stats['minimum_temperature']:.1f} °C")
        print(f"Massima: {stats['maximum_temperature']:.1f} °C")
        print(f"Media: {stats['average_temperature']:.1f} °C")
        print(f"\nGrafico salvato in: {result['temperature_plot']}")

        print("\nPer avviare l'API esegui in un altro terminale:")
        print("uvicorn meteo_radar:app --reload --port 8000")
        print("Documentazione API: http://127.0.0.1:8000/docs")

    except (ValueError, RuntimeError) as exc:
        print(f"\nERRORE: {exc}")
        print("Controlla la connessione internet e il nome della città.")


if __name__ == "__main__":
    main()
