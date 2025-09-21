from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class Coord(BaseModel):
    lon: float
    lat: float


class Weather(BaseModel):
    id: int
    main: str
    description: str
    icon: str


class Main(BaseModel):
    temp: float
    feels_like: float
    temp_min: float
    temp_max: float
    pressure: int
    humidity: int
    sea_level: Optional[int] = None
    grnd_level: Optional[int] = None


class Wind(BaseModel):
    speed: float
    deg: int
    gust: Optional[float] = None


class Rain(BaseModel):
    in_1h: Optional[float] = Field(None, alias="1h")


class Snow(BaseModel):
    in_1h: Optional[float] = Field(None, alias="1h")


class Clouds(BaseModel):
    all: int


class Sys(BaseModel):
    type: Optional[int] = None
    id: Optional[int] = None
    country: str
    sunrise: int
    sunset: int


class WeatherData(BaseModel):
    coord: Coord
    weather: List[Weather]
    base: Optional[str] = None
    main: Main
    visibility: int
    wind: Wind
    rain: Optional[Rain] = None
    snow: Optional[Snow] = None
    clouds: Clouds
    dt: int
    sys: Optional[Sys] = None
    timezone: int
    id: Optional[int] = None
    name: str
    cod: int

    def get_flattened_data(self) -> Dict:
        """
        Converts the WeatherData object into a flattened dictionary,
        including all specified nested attributes.

        Returns:
            All attributes of the object as a Dict.
        """
        data = self.model_dump(by_alias=True)

        sys_data = data.get('sys', {})
        coord_data = data.get('coord', {})
        main_data = data.get('main', {})
        wind_data = data.get('wind', {})
        weather_data = data.get('weather', [])
        rain_data = data.get('rain', {})
        snow_data = data.get('snow', {})

        flattened_data = {
            'latitude': coord_data.get('lat', None),
            'longitude': coord_data.get('lon', None),
            'weather_id': weather_data[0].get('id') if weather_data else None,
            'weather_main': weather_data[0].get('main') if weather_data else None,
            'weather_description': weather_data[0].get('description') if weather_data else None,
            'weather_icon': weather_data[0].get('icon') if weather_data else None,
            'base': data.get('base', None),
            'temperature_kelvin': main_data.get('temp', None),
            'feels_like_kelvin': main_data.get('feels_like', None),
            'min_temp_kelvin': main_data.get('temp_min', None),
            'max_temp_kelvin': main_data.get('temp_max', None),
            'pressure': main_data.get('pressure', None),
            'humidity': main_data.get('humidity', None),
            'sea_level': main_data.get('sea_level', None),
            'ground_level': main_data.get('grnd_level', None),
            'visibility': data.get('visibility', None),
            'wind_speed': wind_data.get('speed', None),
            'wind_deg': wind_data.get('deg', 0.0),
            'wind_gust': wind_data.get('gust', None),
            'rain_1h': rain_data.get('1h', 0.0) if rain_data else 0.0,
            'snow_1h': snow_data.get('1h', 0.0) if snow_data else 0.0,
            'clouds': data.get('clouds', {}).get('all', None),
            'dt': data.get('dt', None),
            'sys_type': sys_data.get('type', None) if sys_data else None,
            'sys_id': sys_data.get('id', None) if sys_data else None,
            'country': sys_data.get('country', None) if sys_data else None,
            'sunrise': sys_data.get('sunrise', None) if sys_data else None,
            'sunset': sys_data.get('sunset', None) if sys_data else None,
            'timezone': data.get('timezone', None),
            'city_id': data.get('id', None),
            'city_name': data.get('name', None),
            'http_cod': data.get('cod', None),
        }
        return flattened_data