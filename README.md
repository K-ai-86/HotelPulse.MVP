# HotelPulse MVP

Plataforma de inteligência hoteleira com foco em Revenue Management e previsão de cancelamento de reservas.

## 1. Arquitetura do projeto

### Módulo de Revenue Management

```text
DADOS DO HOTEL   CONCORRÊNCIA
        └───────┬───────┘
              SQLite
                  ↓
            Python/Pandas
                  ↓
         MOTOR DE REVENUE
                  ↓
           RECOMENDAÇÃO
                  ↓
             Dashboard
```

### Módulo de previsão de cancelamentos

```text
BASE DE RESERVAS
       ↓
PRÉ-PROCESSAMENTO
       ↓
TREINAMENTO DOS MODELOS
       ↓
MODELO HISTGRADIENTBOOSTING
       ↓
APLICATIVO STREAMLIT
       ↓
PROBABILIDADE DE CANCELAMENTO
       ↓
HISTÓRICO DE PREVISÕES
```

## 2. Módulo de Revenue Management

O módulo de Revenue Management realiza análise de desempenho hoteleiro, acompanhamento da concorrência, classificação de demanda e geração de recomendações tarifárias.

### Como executar

```bash
# Instalar dependências
pip install -r requirements.txt

# Rodar o pipeline principal
python main.py

# Abrir o dashboard
streamlit run dashboard/app.py
```

Por padrão, utiliza SQLite local (`hotelpulse.db`). Para produção, é possível configurar PostgreSQL por meio da variável de ambiente `DATABASE_URL`.

## 3. Módulo de previsão de cancelamentos

O módulo de previsão utiliza técnicas de Machine Learning para estimar a probabilidade de uma reserva ser cancelada.

### Base de dados

- **Nome:** Hotel Booking Demand
- **Fonte:** Dataset público disponível no GitHub.
- **Registros:** 119.390 reservas.
- **Variáveis originais:** 32 colunas.
- **Variável-alvo:** `is_canceled`.
- **Tipo de problema:** Classificação binária.

A variável-alvo representa:
- `0`: reserva não cancelada.
- `1`: reserva cancelada.

### Experimentos

Foram realizados seis experimentos, utilizando três algoritmos principais:

- Regressão Logística.
- Árvore de Decisão.
- Random Forest.
- HistGradientBoosting.

Foram avaliadas diferentes configurações de dados e modelos, utilizando o mesmo conjunto de teste.

O modelo HistGradientBoosting foi selecionado por apresentar o melhor resultado geral em acurácia e F1-score entre os seis experimentos.

### Resultados do modelo selecionado

| Métrica | Resultado |
|---|---:|
| Acurácia | 80,46% |
| Precisão | 69,11% |
| Recall | 85,43% |
| F1-score | 76,41% |

### Como executar a previsão

Com o terminal aberto na pasta principal do projeto:

```bash
# Instalar dependências
pip install -r requirements.txt

# Abrir o aplicativo de previsão
py -m streamlit run previsao_cancelamento.py
```

O aplicativo utiliza o modelo previamente treinado e salvo em:

`modelos/hotelpulse_hgb.joblib`

O usuário informa os dados de uma reserva e o sistema apresenta a classificação prevista e a probabilidade estimada de cancelamento.

As previsões realizadas são registradas em `registros_previsoes.csv`.

### Treinamento do modelo

Para preparar os dados e executar os experimentos novamente:

```bash
py preparar_dados.py
```

Esse procedimento gera o modelo treinado utilizado pelo aplicativo de previsão.

**Observação:** não é necessário executar o treinamento toda vez que o aplicativo for aberto. O modelo salvo pode ser carregado diretamente.

## 4. Estrutura do projeto

| Pasta/arquivo | Responsabilidade |
|---|---|
| `db/` | Estrutura e conexão com o banco de dados |
| `ingestion/` | Entrada de dados do hotel e concorrência |
| `engine/` | Motor de Revenue Management |
| `dashboard/` | Dashboard do módulo de Revenue Management |
| `dados/hotels.csv` | Base de dados Hotel Booking Demand |
| `modelos/hotelpulse_hgb.joblib` | Modelo treinado de previsão |
| `preparar_dados.py` | Pré-processamento e execução dos experimentos |
| `previsao_cancelamento.py` | Aplicativo de previsão de cancelamentos |
| `registros_previsoes.csv` | Histórico das previsões realizadas |
| `requirements.txt` | Dependências do projeto |
| `main.py` | Execução do pipeline principal |

## 5. Tecnologias utilizadas

- Python
- Pandas
- NumPy
- Scikit-learn
- Streamlit
- SQLAlchemy
- SQLite
- Plotly
- Joblib

## 6. Considerações

O HotelPulse reúne dois módulos complementares:

1. **Revenue Management:** análise de desempenho e recomendações para apoiar decisões comerciais e tarifárias.
2. **Previsão de cancelamentos:** aplicação de Machine Learning para estimar riscos de cancelamento de reservas.

As previsões são estimativas produzidas pelo modelo, destinadas a apoiar a tomada de decisão, e não garantias de que uma reserva será ou não cancelada.
