# Teste Técnico - Estágio Desenvolvedor Python

## Descrição do Projeto
Este projeto é uma solução de pipeline de dados completa, que se inicia com a extração de dados meteorológicos de diversas cidades brasileiras através da API do OpenWeatherMap. Os dados brutos são processados e transformados usando a biblioteca Pandas e, em seguida, uma análise textual é gerada por um modelo de linguagem (LLM) da OpenAI. O pipeline finaliza salvando os dados brutos e a análise do LLM em formatos persistentes como CSV, JSON e Excel, garantindo o acesso e a rastreabilidade das informações.  

## Como Executar o Código
Para rodar o projeto, siga os passos abaixo:

**1. Pré-requisitos**  
Certifique-se de ter o Python 3.8 ou superior instalado.

**2. Instalação das dependências**  
Crie um ambiente virtual e instale as bibliotecas necessárias.

```Bash
python -m venv .venv
source .venv/bin/activate  # No Windows, use `.venv\Scripts\activate`
pip install -r requirements.txt
```

**3. Configuração das chaves de API**  
Crie um arquivo .env na raiz do projeto e adicione sua chave de API da OpenWeatherMap e da OpenAI, conforme o exemplo:

```text
OPEN_WEATHER_MAP_API_KEY="sua_chave_aqui"
OPEN_API_API_KEY="sua_chave_aqui"
```

**4. Execução do Script**  
Na raiz do projeto, execute o arquivo main.py para iniciar o pipeline.

```Bash
python src/main.py
```

Ao final da execução, os arquivos de saída (.csv, .json, .xlsx) serão salvos no diretório **_reports/_** na raiz do projeto.

## 1. Consumo de API e Pipeline de Dados 📊
## 1.1 OpenWeatherMap API
**Endpoint utilizado:** [https://api.openweathermap.org/data/2.5/weather](https://api.openweathermap.org/data/2.5/weather)  
**Cidades escolhidas:** João Pessoa, Recife, Porto Alegre, Santa catarina, Manaus, Rio Branco, São Paulo, Minas Gerais e Brasília  

## 1.2 Pipeline ELT (data_pipeline.py)
### 1.2.1 Fase de Extração
A partir da [Documentação do Endpoint](https://openweathermap.org/current), podemos ver que as chamadas para a API podem ser realizadas de diversas formas. A função Built-in mais adequada para o teste recebe **2 parâmetros de consulta**:  
1. **city name:** nome da cidade 
2. **appid:** chave da API

Exemplo de chamada para a API, passando as coordenadas geográficas de **João Pessoa**:  
_api.openweathermap.org/data/2.5/weather?q=**João Pessoa**&appid=**exemplo_chave_api**_

_OBS: Nenhum dos 3 parâmetros de consulta opcionais **(lang, mode e units)** serão utilizados no projeto._  

Pela documentação, vemos que o retorno padrão da API é um objeto **JSON** com as informações sobre o tempo e outros dados da cidade escolhida.  
Retorno esperado:  
```json
{
    "coord": {
        "lon": -34.8631,
        "lat": -7.115
    },
    "weather": [
        {
            "id": 803,
            "main": "Clouds",
            "description": "broken clouds",
            "icon": "04d"
        }
    ],
    "base": "stations",
    "main": {
        "temp": 302.28,
        "feels_like": 304.09,
        "temp_min": 302.28,
        "temp_max": 302.28,
        "pressure": 1017,
        "humidity": 58,
        "sea_level": 1017,
        "grnd_level": 1012
    },
    "visibility": 10000,
    "wind": {
        "speed": 6.69,
        "deg": 110
    },
    "clouds": {
        "all": 75
    },
    "dt": 1758377069,
    "sys": {
        "type": 1,
        "id": 8391,
        "country": "BR",
        "sunrise": 1758355802,
        "sunset": 1758399345
    },
    "timezone": -10800,
    "id": 3397277,
    "name": "João Pessoa",
    "cod": 200
}
```

Pensando em *performance*, a biblioteca **aiohttp** e métodos *assíncronos* foram utilizados na função **_get_weather_** para evitar o travamento das *threads* ao esperar uma resposta da API externa, sendo possível realizar todas as requisições simultaneamente.

### 1.2.2 Fase de Carregamento e Transformação
Os dados extraídos da API são carregados em um **pandas.DataFrame**, estrutura de dados extremamente poderosa e eficiente, e as seguintes transformações são aplicadas:  

**1. Converção das temperaturas de Kelvin para Celsius**  
As seguintes colunas medidas em **Kevin** foram calculadas para **Celsius**:  
*temperature_kelvin* → *temperature_celsius*  
*min_temp_kelvin*  → *min_temp_celsius*  
*max_temp_kelvin*  → *max_temp_celsius*  

**Fórmula utilizada:** *°C = K - 273,15*  

Para cada coluna em Kelvin, uma em Celsius foi criada no DataFrame por meio da função **_convert_kelvin_to_celsius_**.  

**2. Calculo da sensação térmica**  
Para este cáculo foram utilizados o [**Índice de Wind Chill**](https://www.ipma.pt/pt/enciclopedia/amb.atmosfera/index.bioclima/index.html?page=wc_calcula.xml), para temperaturas menores ou iguais a 10°C, [**Índice de Calor**](https://www.wpc.ncep.noaa.gov/html/heatindex_equation.shtml) para as temperaturas maiores ou iguais que 26,7°C e, caso a temperatura esteja entre 10°C e 26.7°C, a sensação térmica simplesmente será igual ao valor da temperatura. Os valores calculados foram  adicionados em uma nova coluna nomeada *feels_like_celsius*. 

 Ao final podemos comparar os valores calculados pela funçã **_calculate_feels_like_** com os valores *feels_like_kelvin*, retornados pela API. 

**3. Categorização das condições climáticas**  
A API já fornece uma categoria para os climas, porém outras categorias mais gerais foram criadas em cima das existentes:  

**nova condição climática = código condição climática existente**  
*you_can_go_out* = [300, 301, 302, 321, 500, 501, 600, 601, 620, 80x]  
*stay_at_home* = [200, 201, 202, 210, 211, 310, 311, 312, 313, 314, 321, 502, 503, 504, 520, 521, 522, 531, 602, 611, 612, 613, 615, 616, 621, 701])  
*state_of_calamity* = [212, 221, 230, 231, 232, 511, 622, 711, 721, 731, 741, 751, 761, 762, 771, 781]

A função responsável por esta etapa de categorização é a **_categorize_weather_conditions_**.  

**4. Seleção de dados para o LLM**  
Um novo passo foi adicionado a fim de reduzir a quantidade de dados que será processada pelo LLM na etapa seguinte. A remoção de colunas consideradas não relevantes
para o modelo visa manter a estrutura de dados menor e mais concisa, permitindo que o modelo gere um resultado interessante com menos tokens para processar.  

Para isto, a função **_preprare_for_llm_** foi criada, recebendo o DataFrame original e retornando um novo DataFrame reduzido.  

## 2. Integração com LLM 🤖 (llm_analyzer.py) 
### 2.1 Escolha do LLM
Visando uma análise e um teste rápido e fácil do código, bastando criar um arquivo **.env** com as chaves das APIs utilizadas, a sugestão de utilizar a API da OpenAI e seus modelos de LLM foi acatada. *(Embora eu goste de usar modelos locais com o Ollama 🦙😃)*

A escolha do modelo **GPT-3.5 Turbo** representa um equilíbrio entre performance, latência e custo. Ele é eficiente para a tarefa de análise e resumo de dados, oferecendo respostas rápidas e precisas sem a necessidade de modelos mais caros e complexos, como os modelos mais recentes.  

### 2.2 Análise com LLM
Para a tarefa de análise meteorológica, foram utilizadas as seguintes configurações, buscando otimizar a qualidade da resposta e o custo da operação:

* **temperature (0.2):** Para controlar a aleatoriedade da resposta do modelo. Um valor baixo (próximo de 0) foi escolhido para garantir que a análise seja consistente e o modelo evite alucinar adicionanndo informações não presentes nos dados.

* **max_tokens (500):** A quantidade máxima de tokens na resposta foi limitado para controlar o tamanho da análise, evitando respostas longas e mantendo o foco nas informações essenciais. Isso ajuda a reduzir o custo por requisição.

* **One-Shot Prompting:** Técnica de engenharia de prompt utilizada para obter resultados mais consistentes e no formato desejado.

```text
Análise Meteorológica

    1. Resumo das condições atuais
    ...

    2. Cidade com melhor/pior tempo
    ...

    3. Recomendações de atividades
    ...

    4. Tendência geral do clima
    ...
```
* **Role-Playing (Role):** O prompt define um papel *"Você é um analista de dados meteorológicos que realiza analise de dados JSON de diferentes cidades brasileiras e gera análises em português do Brasil."*, o que ajuda a direcionar o estilo e o tom da resposta. O modelo se comporta como um especialista no assunto, oferecendo uma análise mais precisa e profissional.

* **Instrução Clara (Task):** A tarefa é detalhada em um formato conciso e estruturado, listando exatamente as quatro seções que o relatório deve conter. Isso elimina a ambiguidade e ajuda o modelo a focar nas informações essenciais.  

O método responsável por gerar a análise é o **_analize_weather_data_**.

### 2.3 Exemplo de Relatório Gerado
```text
Análise Meteorológica


1. Resumo das condições atuais
As condições climáticas variam entre as cidades analisadas. Em João Pessoa e Recife, o tempo está com nuvens dispersas e quebradas, respectivamente, indicando condições favoráveis para atividades ao ar livre. Porto Alegre e Santa Catarina apresentam chuva moderada e nuvens carregadas, sugerindo cautela ao sair. Manaus, Rio Branco, São Paulo, Minas Gerais e Brasília têm céu claro ou parcialmente nublado, com ventos suaves, permitindo diversas atividades.

2. Cidade com melhor/pior tempo
Melhor tempo: Rio Branco, São Paulo, Minas Gerais e Brasília, com céu claro ou parcialmente nublado, ideais para atividades ao ar livre.
Pior tempo: Porto Alegre e Santa Catarina, devido à chuva moderada e nuvens carregadas, que podem limitar atividades externas.

3. Recomendações de atividades
João Pessoa e Recife: Atividades ao ar livre são recomendadas devido às condições favoráveis de nuvens dispersas e quebradas.
Porto Alegre e Santa Catarina: Recomenda-se cautela ao sair devido à chuva moderada e nuvens carregadas.
Manaus, Rio Branco, São Paulo, Minas Gerais e Brasília: Excelente clima para diversas atividades ao ar livre, como caminhadas e passeios.

4. Tendência geral do clima
A tendência geral mostra uma diversidade de condições climáticas. Regiões como Porto Alegre e Santa Catarina estão sujeitas a chuvas, enquanto áreas como Rio Branco, São Paulo, Minas Gerais e Brasília permanecem com tempo estável e agradável, favorecendo atividades ao ar livre.
```

## 3. Persistência e Estruuturação (data_saver.py)
### **3.1 Salvamento dos dados**
A aplicação salva os resultados em três formatos distintos para garantir acessibilidade e integridade: CSV (**_save_dataframe_in_csv_**), JSON (**_save_analysis_in_json_**) e Excel (**_save_data_in_xlsx_**). Todos os arquivos são armazenados em um diretório dedicado chamado *reports*, localizado na raiz do projeto.

## 4. Exemplo de Saída do Programa
```text 
Dados Brutos
   latitude  longitude  weather_id weather_main weather_description weather_icon  base  ...  country     sunrise      sunset  timezone  city_id       city_name  http_cod
8  -15.7797   -47.9297         802       Clouds    scattered clouds          03d  None  ...       BR  1758445319  1758488854    -10800  3469058        Brasília       200
1   -8.0539   -34.8811         802       Clouds    scattered clouds          03d  None  ...       BR  1758442175  1758485736    -10800  3390760          Recife       200
3  -27.0000   -50.0000         804       Clouds     overcast clouds          04d  None  ...       BR  1758445831  1758489335    -10800  3450387  Santa Catarina       200
2  -30.0331   -51.2300         803       Clouds       broken clouds          04d  None  ...       BR  1758446129  1758489628    -10800  3452925    Porto Alegre       200
6  -23.5475   -46.6361         800        Clear           clear sky          01d  None  ...       BR  1758445020  1758488532    -10800  3448439       São Paulo       200

[5 rows x 32 columns]
Index(['latitude', 'longitude', 'weather_id', 'weather_main',
       'weather_description', 'weather_icon', 'base', 'temperature_kelvin',
       'feels_like_kelvin', 'min_temp_kelvin', 'max_temp_kelvin', 'pressure',
       'humidity', 'sea_level', 'ground_level', 'visibility', 'wind_speed',
       'wind_deg', 'wind_gust', 'rain_1h', 'snow_1h', 'clouds', 'dt',
       'sys_type', 'sys_id', 'country', 'sunrise', 'sunset', 'timezone',
       'city_id', 'city_name', 'http_cod'],
      dtype='object')

Convertendo Kelvin para Celsius
   latitude  longitude  weather_id weather_main weather_description  ...       city_name http_cod  temperature_celsius  min_temp_celsius  max_temp_celsius
8  -15.7797   -47.9297         802       Clouds    scattered clouds  ...        Brasília      200                28.54             28.51             30.35
1   -8.0539   -34.8811         802       Clouds    scattered clouds  ...          Recife      200                29.02             29.02             29.02
3  -27.0000   -50.0000         804       Clouds     overcast clouds  ...  Santa Catarina      200                23.30             23.30             23.30
2  -30.0331   -51.2300         803       Clouds       broken clouds  ...    Porto Alegre      200                18.93             18.75             19.20
6  -23.5475   -46.6361         800        Clear           clear sky  ...       São Paulo      200                29.28             28.75             30.94

[5 rows x 35 columns]
Index(['latitude', 'longitude', 'weather_id', 'weather_main',
       'weather_description', 'weather_icon', 'base', 'temperature_kelvin',
       'feels_like_kelvin', 'min_temp_kelvin', 'max_temp_kelvin', 'pressure',
       'humidity', 'sea_level', 'ground_level', 'visibility', 'wind_speed',
       'wind_deg', 'wind_gust', 'rain_1h', 'snow_1h', 'clouds', 'dt',
       'sys_type', 'sys_id', 'country', 'sunrise', 'sunset', 'timezone',
       'city_id', 'city_name', 'http_cod', 'temperature_celsius',
       'min_temp_celsius', 'max_temp_celsius'],
      dtype='object')

Calculando Sensação Térmica
   latitude  longitude  weather_id weather_main weather_description  ... http_cod temperature_celsius  min_temp_celsius  max_temp_celsius  feels_like_celsius
8  -15.7797   -47.9297         802       Clouds    scattered clouds  ...      200               28.54             28.51             30.35           27.799513
1   -8.0539   -34.8811         802       Clouds    scattered clouds  ...      200               29.02             29.02             29.02           31.887931
3  -27.0000   -50.0000         804       Clouds     overcast clouds  ...      200               23.30             23.30             23.30           23.300000
2  -30.0331   -51.2300         803       Clouds       broken clouds  ...      200               18.93             18.75             19.20           18.930000
6  -23.5475   -46.6361         800        Clear           clear sky  ...      200               29.28             28.75             30.94           29.425429

[5 rows x 36 columns]
Index(['latitude', 'longitude', 'weather_id', 'weather_main',
       'weather_description', 'weather_icon', 'base', 'temperature_kelvin',
       'feels_like_kelvin', 'min_temp_kelvin', 'max_temp_kelvin', 'pressure',
       'humidity', 'sea_level', 'ground_level', 'visibility', 'wind_speed',
       'wind_deg', 'wind_gust', 'rain_1h', 'snow_1h', 'clouds', 'dt',
       'sys_type', 'sys_id', 'country', 'sunrise', 'sunset', 'timezone',
       'city_id', 'city_name', 'http_cod', 'temperature_celsius',
       'min_temp_celsius', 'max_temp_celsius', 'feels_like_celsius'],
      dtype='object')

Categorizando Condições Climáticas
   latitude  longitude  weather_id weather_main weather_description  ... temperature_celsius min_temp_celsius  max_temp_celsius  feels_like_celsius  weather_category
8  -15.7797   -47.9297         802       Clouds    scattered clouds  ...               28.54            28.51             30.35           27.799513    you_can_go_out      
1   -8.0539   -34.8811         802       Clouds    scattered clouds  ...               29.02            29.02             29.02           31.887931    you_can_go_out      
3  -27.0000   -50.0000         804       Clouds     overcast clouds  ...               23.30            23.30             23.30           23.300000    you_can_go_out      
2  -30.0331   -51.2300         803       Clouds       broken clouds  ...               18.93            18.75             19.20           18.930000    you_can_go_out      
6  -23.5475   -46.6361         800        Clear           clear sky  ...               29.28            28.75             30.94           29.425429    you_can_go_out      

[5 rows x 37 columns]
Index(['latitude', 'longitude', 'weather_id', 'weather_main',
       'weather_description', 'weather_icon', 'base', 'temperature_kelvin',
       'feels_like_kelvin', 'min_temp_kelvin', 'max_temp_kelvin', 'pressure',
       'humidity', 'sea_level', 'ground_level', 'visibility', 'wind_speed',
       'wind_deg', 'wind_gust', 'rain_1h', 'snow_1h', 'clouds', 'dt',
       'sys_type', 'sys_id', 'country', 'sunrise', 'sunset', 'timezone',
       'city_id', 'city_name', 'http_cod', 'temperature_celsius',
       'min_temp_celsius', 'max_temp_celsius', 'feels_like_celsius',
       'weather_category'],
      dtype='object')

Preparando Dados para LLM
        city_name country  temperature_celsius  feels_like_celsius  pressure  humidity weather_main weather_category weather_description  wind_speed  rain_1h  snow_1h
8        Brasília      BR                28.54           27.799513      1012        35       Clouds   you_can_go_out    scattered clouds        3.60      0.0      0.0     
1          Recife      BR                29.02           31.887931      1017        65       Clouds   you_can_go_out    scattered clouds        5.66      0.0      0.0     
3  Santa Catarina      BR                23.30           23.300000      1009        83       Clouds   you_can_go_out     overcast clouds        0.49      0.0      0.0     
2    Porto Alegre      BR                18.93           18.930000      1007        95       Clouds   you_can_go_out       broken clouds        7.72      0.0      0.0     
6       São Paulo      BR                29.28           29.425429      1012        45        Clear   you_can_go_out           clear sky        7.72      0.0      0.0     
Index(['city_name', 'country', 'temperature_celsius', 'feels_like_celsius',
       'pressure', 'humidity', 'weather_main', 'weather_category',
       'weather_description', 'wind_speed', 'rain_1h', 'snow_1h'],
      dtype='object')

Análise da LLM
Análise Meteorológica

1. Resumo das condições atuais
As condições climáticas variam entre as cidades analisadas. Em João Pessoa, Recife, Porto Alegre, Santa Catarina, Manaus, Rio Branco, São Paulo, Minas Gerais e Brasília, as temperaturas estão entre 18.93°C e 31.34°C. A umidade varia de 30% a 95%, e a pressão atmosférica varia de 1007 a 1017 hPa. As condições climáticas predominantes são nuvens em diferentes formas, com destaque para céu claro em Rio Branco.

2. Cidade com melhor/pior tempo
Melhor tempo: Rio Branco, com céu claro e temperatura agradável.
Pior tempo: Porto Alegre, devido à alta umidade e presença de nuvens, o que pode deixar o clima mais frio e úmido.

3. Recomendações de atividades
Rio Branco: Aproveite o dia ensolarado para atividades ao ar livre, como caminhadas e passeios em parques.
Porto Alegre: Atividades internas, como visitas a museus ou cinemas, são mais indicadas devido ao clima mais frio e úmido.

4. Tendência geral do clima
A tendência geral mostra uma diversidade de condições climáticas. Cidades com céu claro, como Rio Branco e São Paulo, tendem a ter um clima mais estável e agradável, enquanto locais com nuvens e alta umidade, como Porto Alegre, podem apresentar variações de temperatura e sensação térmica.
```

## 5. Melhorias Futuras
* **Testes Automatizados:** Implementar testes unitários para as funções de transformação de dados e testes de integração para as chamadas de API.

* **Integração com Banco de Dados:** Adicionar método de persistência dos dados em um banco de dados (SQL ou NoSQL).

* **Aplicação de Cache:** Um sistemma de cache pode ser utiilizado para evitar consultas repetidas em curto espaço de tempo.

* **Monitoramento e Logs:** Implementar um sistema de log detalhado para monitoraramento da execução do pipeline.

* **Tratamento de Cidades Inexistentes:** O pipeline pode ser aprimorado para lidar com nomes de cidades que não são encontrados pela API, evitando erros e permitindo a continuação da execução.

## Referências
* [OpenWeather Documentation](https://openweathermap.org/current)  
* [OpenAI Documentataion](https://platform.openai.com/docs/guides/)  
* [Pandas Documentation](https://pandas.pydata.org/docs/)