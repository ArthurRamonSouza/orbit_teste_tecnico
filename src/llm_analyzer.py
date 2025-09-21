import os
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from openai.types.responses.response import Response
from openai import OpenAI, APIError, APIConnectionError, RateLimitError

script_dir: Path = Path(__file__).parent
project_root: Path = script_dir.parent
dotenv_path: Path = project_root / '.env'
load_dotenv(dotenv_path)

OPEN_API_API_KEY: str = os.environ.get("OPEN_API_API_KEY")

async def analize_weather_data(weather_data: str) -> str:
    """
    Analyzes weather data using an LLM and generates a structured report.

    This function sends a JSON string of weather data to the OpenAI API and returns
    a formatted meteorological analysis. It uses a one-shot prompting technique
    to ensure the output is consistent and follows a predefined structure.
    Error handling is included to manage common API issues like rate limits and
    connection errors.

    Args:
        weather_data: A JSON string containing weather data for multiple cities.

    Returns:
        A formatted string with the weather analysis report, or an error message
        if the API call fails.
    """
    model: str = "gpt-3.5-turbo"
    temperature: float = 0.2
    max_tokens: int = 500
    role: str = "Você é um analista de dados meteorológicos que realiza analise de dados JSON de diferentes cidades brasileiras e gera análises em português do Brasil."
    task: str = """
    Gerar um relatório claro, formal e conciso que responde às quatro seções a seguir:
    1. Resumo das condições atuais
    Resumo das condições de cada cidade. 
    2. Cidade com melhor/pior tempo
    3. Recomendações de atividades
    Recomendação para cidade.
    4. Tendência geral do clima
    """
    input_example = """
    [
      {
        "city_name": "São Paulo",
        "country": "BR",
        "temperature_celsius": 25.5,
        "feels_like_celsius": 25.0,
        "pressure": 1012,
        "humidity": 65,
        "weather_main": "Clear",
        "weather_category": "you_can_go_out",
        "weather_description": "clear sky",
        "wind_speed": 4.5,
        "rain_1h": 0.0,
        "snow_1h": 0.0
      },
      {
        "city_name": "Recife",
        "country": "BR",
        "temperature_celsius": 28.0,
        "feels_like_celsius": 32.5,
        "pressure": 1009,
        "humidity": 88,
        "weather_main": "Rain",
        "weather_category": "stay_at_home",
        "weather_description": "heavy intensity rain",
        "wind_speed": 8.2,
        "rain_1h": 12.5,
        "snow_1h": 0.0
      }
    ]
    """
    one_shot_example = """
    Análise Meteorológica

    1. Resumo das condições atuais
    As condições climáticas variam bastante entre as cidades analisadas. Em São Paulo, o tempo está limpo e agradável, 
    ideal para atividades ao ar livre. Já em Recife, a situação é de chuva intensa com ventos fortes, tornando o clima desconfortável e perigoso.

    2. Cidade com melhor/pior tempo
    Melhor tempo: São Paulo, com céu limpo, temperatura agradável e baixa probabilidade de precipitação.
    Pior tempo: Recife, devido à chuva de alta intensidade e ventos fortes, que representam riscos e prejudicam a locomoção.

    3. Recomendações de atividades
    São Paulo: Atividades ao ar livre, como caminhadas, passeios em parques e eventos externos, são altamente recomendadas.
    Recife: Recomenda-se evitar sair de casa. Atividades internas, como ir a um cinema, museu ou shoppings, são a melhor opção.

    4. Tendência geral do clima
    A tendência geral indica instabilidade. Áreas com alta umidade, como Recife, estão mais suscetíveis a eventos de chuva intensa, 
    enquanto o clima em regiões de menor umidade, como São Paulo, permanece estável e agradável.
    """
    prompt: str = f"""
    ROLE: 
    {role}

    TASK: 
    {task}

    INPUT EXAMPLE:
    ```json
    {input_example}
    ```

    OUTPUT EXAMPLE:
    {one_shot_example}
    """

    try:
        client: OpenAI = OpenAI(api_key=OPEN_API_API_KEY)
        response: Response = client.responses.create(model=model, max_output_tokens=max_tokens, instructions=prompt, input=weather_data, temperature=temperature)
        return response.output_text
    except RateLimitError:
        print("Error: API rate limit exceeded. Retrying in 30 seconds.")
        await asyncio.sleep(30)
        analysis: str = await analize_weather_data(weather_data)
        return analysis
        
    except (APIError, APIConnectionError) as e:
        print(f"API Error: {e}")
        return "Análise indisponível devido a um erro na conexão com o serviço de IA."

    except Exception as e:
        print(f"Unexpected Error: {e}")
        return "Análise indisponível."
 