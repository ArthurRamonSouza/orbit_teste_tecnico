# Teste Técnico - Estágio Desenvolvedor Python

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

## Referências
* [OpenWeather Documentation](https://openweathermap.org/current)  
* [OpenAI Documentataion](https://platform.openai.com/docs/guides/)  
* [Pandas Documentation](https://pandas.pydata.org/docs/)