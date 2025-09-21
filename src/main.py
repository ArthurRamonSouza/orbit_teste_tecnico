import aiohttp
import asyncio
import pandas as pd
from data_saver import *
from data_pipeline import *
from models import WeatherData
from types import CoroutineType
from typing import List, Optional
from llm_analyzer import analize_weather_data

async def main():
    cities_list: List[str] = [
        "João Pessoa", "Recife", "Porto Alegre", 
        "Santa catarina", "Manaus", "Rio Branco",
        "São Paulo", "Minas Gerais", "Brasília"
    ]

    weather_data_list: List[Optional[WeatherData]] = []

    async with aiohttp.ClientSession() as session:
        timeout: aiohttp.ClientTimeout = aiohttp.ClientTimeout(total=10) 
        requests: CoroutineType = [get_weather(city, session, timeout) for city in cities_list]
        weather_data_list = await asyncio.gather(*requests)
    
    cities_df: pd.DataFrame = pd.DataFrame(data.get_flattened_data() for data in weather_data_list if data is not None)
    print("Dados Brutos")
    print(cities_df.sample(n=5, random_state=22))
    print(cities_df.columns)

    convert_kelvin_to_celsius(cities_df)
    print("\nConvertendo Kelvin para Celsius")
    print(cities_df.sample(n=5, random_state=22))
    print(cities_df.columns)

    calculate_feels_like(cities_df)
    print("\nCalculando Sensação Térmica")
    print(cities_df.sample(n=5, random_state=22))
    print(cities_df.columns)

    categorize_weather_conditions(cities_df)
    print("\nCategorizando Condições Climáticas")
    print(cities_df.sample(n=5, random_state=22))
    print(cities_df.columns)

    df_for_llm: pd.DataFrame = preprare_for_llm(cities_df)
    print("\nPreparando Dados para LLM")
    print(df_for_llm.sample(n=5, random_state=22))
    print(df_for_llm.columns)

    data_for_llm: str = df_for_llm.to_json()

    llm_analysis: str = await analize_weather_data(data_for_llm)
    print("\nAnálise da LLM")
    print(llm_analysis)

    save_dataframe_in_csv(cities_df)
    save_data_in_xlsx(cities_df)
    save_analysis_in_json("OpenAI API", "gpt-3.5-turbo", 0.2, 500, llm_analysis)

if __name__ == "__main__":
    asyncio.run(main())
