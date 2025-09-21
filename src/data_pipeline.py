import os
import aiohttp
import numpy as np
import pandas as pd
from models import *
from pathlib import Path
from dotenv import load_dotenv
from typing import List, Optional

script_dir: Path = Path(__file__).parent
project_root: Path = script_dir.parent
dotenv_path: Path = project_root / '.env'
load_dotenv(dotenv_path)

OPEN_WEATHER_API_KEY: str = os.environ.get("OPEN_WEATHER_API_KEY")

async def get_weather(city_name: str, session: aiohttp.ClientSession, timeout: aiohttp.ClientTimeout) -> Optional[WeatherData]:
    """
    Get asynchronously the weather from a city using the OpenWeatherMap API.

    Args:
        session: aiohttp.ClientSession for making HTTP requests.
        city_name: The name of the city to fetch weather data for.

    Returns:
        A WeatherData object containing the parsed weather information,
        or None if the API request fails or the data cannot be processed.
    """
    api_url: str = f"https://api.openweathermap.org/data/2.5/weather?q={city_name}&appid={OPEN_WEATHER_API_KEY}"
    
    try:
        async with session.get(url=api_url, timeout=timeout) as res:
            res.raise_for_status()
            json_data = await res.json()

            coord: Coord = Coord(**json_data['coord'])
            weather_list: List[Weather] = [Weather(**item) for item in json_data.get('weather', [])]
            main: Main = Main(**json_data['main'])
            wind: Wind = Wind(**json_data['wind'])
            rain: Rain = Rain(**json_data['rain']) if 'rain' in json_data else None
            snow: Snow = Snow(**json_data['snow']) if 'snow' in json_data else None
            clouds: Clouds = Clouds(**json_data['clouds'])
            sys: Sys = Sys(**json_data['sys'])
    
            weather_data: WeatherData = WeatherData(
                coord=coord,
                weather=weather_list,
                main=main,
                visibility=json_data['visibility'],
                wind=wind,
                rain=rain,
                snow=snow,
                clouds=clouds,
                dt=json_data['dt'],
                sys=sys,
                timezone=json_data['timezone'],
                id=json_data['id'],
                name=json_data['name'],
                cod=json_data['cod']
            )
            return weather_data
        
    except aiohttp.ClientError as e:
        print(f"Error fetching data for {city_name}: {e}")
        return None
    except aiohttp.ServerTimeoutError as e:
        print(f"Server timeout for {city_name}: {e}")
        return None
    except KeyError as e:
        print(f"JSON parsing error for {city_name}: missing key {e}")
        return None
    except Exception as e:
        print(f"An unexpected error occurred for {city_name}: {e}")
        return None
    
def convert_kelvin_to_celsius(dataframe: pd.DataFrame) -> None:
    """
    Converts temperature columns from Kelvin to Celsius and adds them to the DataFrame.

    Args:
        dataframe: The Pandas DataFrame containing weather data in Kelvin.
    """
    kelvin_cols = ['temperature_kelvin', 'min_temp_kelvin', 'max_temp_kelvin']

    for col in kelvin_cols:
        new_col_name = col.replace('_kelvin', '_celsius')
        
        if col in dataframe.columns:
            dataframe[new_col_name] = dataframe[col] - 273.15

def calculate_feels_like(dataframe: pd.DataFrame) -> None:
    """
    Calculates the feels like using Wind Chill Index if the temperature in Celsius is less or equals to 10°C, keeps the feels like equals to the temperature if it is 
    between 11°C and 26.7°C and uses Heat Index if above 26.7°C. The calculated values are added to the DataFrame in a new column named 'feels_like_celsius'.

    Args:
        dataframe: The Pandas DataFrame with 'temperature_kevin', 'humidity' and 'wind_speed' columns.
    """

    temp_c: pd.Series = dataframe["temperature_celsius"]
    wind_kmh: pd.Series = dataframe["wind_speed"] * 3.6
    wind_kmh_10m: pd.Series = pow(wind_kmh, 0.16)

    wind_chill_c: pd.Series = (13.12 + 0.6215 * temp_c - 11.37 * wind_kmh_10m + 0.3965 * temp_c * wind_kmh_10m)

    c1: float = -8.78469
    c2: float = 1.61139
    c3: float = 2.33855
    c4: float = -0.14611
    c5: float = -0.0123089
    c6: float = -0.0164248
    c7: float = 0.0022117
    c8: float = 0.00072546
    c9: float = -0.000003582

    temp_c_squared: pd.Series = pow(temp_c, 2)
    humidity: pd.Series = dataframe["humidity"]
    humidity_squared: pd.Series = pow(humidity, 2)

    heat_index_c: pd.Series = (
        c1 + c2 * temp_c + c3 * humidity + c4 * temp_c * humidity + c5 * temp_c_squared + c6 * humidity_squared + 
        c7 * temp_c_squared * humidity + c8 * temp_c * humidity_squared + c9 * temp_c_squared * humidity_squared
    )

    dataframe["feels_like_celsius"] = np.select(
        [
            dataframe["temperature_celsius"] <= 10,
            (dataframe["temperature_celsius"] > 10) & (dataframe["temperature_celsius"] <= 26.7),
            dataframe["temperature_celsius"] > 26.7
        ],
        [
            wind_chill_c,
            dataframe["temperature_celsius"], 
            heat_index_c
        ]
    )

def categorize_weather_conditions(dataframe: pd.DataFrame) -> None:
    """
    Categorizes the weather conditions based on the 'weather_' column
    and adds a new 'weather_category' column to the DataFrame.

    Args:
        dataframe: The Pandas DataFrame with the 'weather_main' column.
    """

    dataframe["weather_category"] = np.select(
        [
            dataframe["weather_id"].isin([300, 301, 302, 321, 500, 501, 600, 601, 620, 800, 801, 802, 803, 804]),
            dataframe["weather_id"].isin([200, 201, 202, 210, 211, 310, 311, 312, 313, 314, 321, 502, 503, 504, 520, 521, 522, 531, 602, 611, 612, 613, 615, 616, 621, 701]),
            dataframe["weather_id"].isin([212, 221, 230, 231, 232, 511, 622, 711, 721, 731, 741, 751, 761, 762, 771, 781])
        ],
        [
            "you_can_go_out",
            "stay_at_home",
            "state_of_calamity"
        ],
        default="unknown"
    )

def preprare_for_llm(dataframe: pd.DataFrame) -> pd.DataFrame:
    """
    Selects the most relevant columns from the DataFrame for LLM analysis.

    Args:
        dataframe: The Pandas DataFrame with the weather data.

    Returns:
        A new weather DataFrame with a reduced set of columns.
    """
    relevant_columns: List[str] = [
        "city_name",
        "country",
        "temperature_celsius",
        "feels_like_celsius",
        "pressure",
        "humidity",
        "weather_main",
        "weather_category",
        "weather_description",
        "wind_speed",
        "rain_1h",
        "snow_1h",
    ]
    return dataframe[relevant_columns]