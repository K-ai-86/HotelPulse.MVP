
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report
)
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import OrdinalEncoder
from sklearn.model_selection import StratifiedGroupKFold
import joblib
from pathlib import Path

# 1. Carregar a base de dados
df = pd.read_csv("dados/hotels.csv")


# 2. Definir a variável que queremos prever
alvo = "is_canceled"


# 3. Excluir informações que não estarão disponíveis
# no momento da criação da reserva
colunas_excluir = [
    "is_canceled",
    "reservation_status",
    "reservation_status_date",
    "assigned_room_type",
    "booking_changes",
    "days_in_waiting_list",
    "required_car_parking_spaces",
    "total_of_special_requests"
]

X = df.drop(columns=colunas_excluir)
y = df[alvo]


# 4. Separar as variáveis numéricas
numericas = [
    "lead_time",
    "arrival_date_year",
    "arrival_date_week_number",
    "arrival_date_day_of_month",
    "stays_in_weekend_nights",
    "stays_in_week_nights",
    "adults",
    "children",
    "babies",
    "is_repeated_guest",
    "previous_cancellations",
    "previous_bookings_not_canceled",
    "adr"
]


# 5. Separar as variáveis categóricas
categoricas = [
    "hotel",
    "arrival_date_month",
    "meal",
    "country",
    "market_segment",
    "distribution_channel",
    "reserved_room_type",
    "deposit_type",
    "customer_type",
    "agent",
    "company"
]


# Padronizar todas as variáveis categóricas como texto
for coluna in categoricas:
    X[coluna] = X[coluna].map(
        lambda valor: str(valor) if pd.notna(valor) else np.nan
    )


# 6. Criar o tratamento das variáveis numéricas
pipeline_numerico = Pipeline(steps=[
    ("imputador", SimpleImputer(strategy="median")),
    ("escalonador", StandardScaler())
])


# 7. Criar o tratamento das variáveis categóricas
pipeline_categorico = Pipeline(steps=[
    ("imputador", SimpleImputer(
        strategy="constant",
        fill_value="Desconhecido"
    )),
    ("codificador", OneHotEncoder(handle_unknown="ignore"))
])


# 8. Juntar os tratamentos
# Cria o processador original
preprocessador = ColumnTransformer(transformers=[
    ("numericas", pipeline_numerico, numericas),
    ("categoricas", pipeline_categorico, categoricas)
])

# Pré-processador do Experimento 4 (sem company)

categoricas_sem_company = [
    coluna for coluna in categoricas
    if coluna != "company"
]

preprocessador_sem_company = ColumnTransformer(
    transformers=[
        ("num", pipeline_numerico, numericas),
        ("cat", pipeline_categorico, categoricas_sem_company)
    ]
)

# PRÉ-PROCESSADOR DO HISTGRADIENTBOOSTING

pipeline_categorico_hgb = Pipeline(steps=[
    ("imputador", SimpleImputer(
        strategy="constant",
        fill_value="Desconhecido"
    )),
    ("codificador", OrdinalEncoder(
        handle_unknown="use_encoded_value",
        unknown_value=-1
    ))
])

preprocessador_hgb = ColumnTransformer(
    transformers=[
        ("num", SimpleImputer(strategy="median"), numericas),
        ("cat", pipeline_categorico_hgb, categoricas)
    ]
)


# 9. Conferir a configuração
print("Base carregada:", df.shape)
print("Variáveis preditoras:", X.shape[1])
print("Variáveis numéricas:", len(numericas))
print("Variáveis categóricas:", len(categoricas))
print("Total de registros:", len(y))
print("\nPré-processador configurado com sucesso!")



# Dividir os dados em treino e teste
#X_treino, X_teste, y_treino, y_teste = train_test_split(
#    X,
#   y,
#    test_size=0.20,
#   random_state=42,
#   stratify=y
#)

# DIVISÃO DOS DADOS POR GRUPOS

grupos = pd.util.hash_pandas_object(
    X,
    index=False
)

divisor = StratifiedGroupKFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)

indices_treino, indices_teste = next(
    divisor.split(X, y, groups=grupos)
)

X_treino = X.iloc[indices_treino].copy()
X_teste = X.iloc[indices_teste].copy()

y_treino = y.iloc[indices_treino].copy()
y_teste = y.iloc[indices_teste].copy()

# VERIFICAÇÃO DE DUPLICAÇÕES ENTRE TREINO E TESTE

hash_treino = pd.util.hash_pandas_object(
    X_treino,
    index=False
)

hash_teste = pd.util.hash_pandas_object(
    X_teste,
    index=False
)

duplicacoes = set(hash_treino) & set(hash_teste)

print("\nVERIFICAÇÃO DE DUPLICAÇÕES")
print("Perfis repetidos entre treino e teste:", len(duplicacoes))

# EXPERIMENTO 5 — TREINAMENTO COM 50% DOS DADOS

X_treino_50 = X_treino.sample(
    frac=0.50,
    random_state=42
)

y_treino_50 = y_treino.loc[X_treino_50.index]

# EXPERIMENTO 4 — REMOÇÃO DA VARIÁVEL COMPANY

X_treino_sem_company = X_treino.drop(columns=["company"])
X_teste_sem_company = X_teste.drop(columns=["company"])


# Conferir a divisão
print("\nDIVISÃO DOS DADOS")
print("Treino:", X_treino.shape)
print("Teste:", X_teste.shape)

print("\nDistribuição no treino:")
print(y_treino.value_counts(normalize=True).mul(100).round(2))

print("\nDistribuição no teste:")
print(y_teste.value_counts(normalize=True).mul(100).round(2))

# Criar o primeiro modelo: Regressão Logística
modelo_logistico = Pipeline(steps=[
    ("preprocessador", preprocessador),
    ("modelo", LogisticRegression(max_iter=3000, random_state=42))
])

# Treinar o modelo somente com os dados de treino
modelo_logistico.fit(X_treino, y_treino)

print("\nRegressão Logística treinada com sucesso!")

# FAZER PREVISÕES NO CONJUNTO DE TESTE
previsoes = modelo_logistico.predict(X_teste)

# CALCULAR MÉTRICAS
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report
)

acuracia = accuracy_score(y_teste, previsoes)
precisao = precision_score(y_teste, previsoes)
recall = recall_score(y_teste, previsoes)
f1 = f1_score(y_teste, previsoes)

print("\nAVALIAÇÃO DA REGRESSÃO LOGÍSTICA")
print(f"Acurácia: {acuracia:.4f}")
print(f"Precisão: {precisao:.4f}")
print(f"Recall: {recall:.4f}")
print(f"F1-score: {f1:.4f}")

print("\nMATRIZ DE CONFUSÃO")
print(confusion_matrix(y_teste, previsoes))

print("\nRELATÓRIO DE CLASSIFICAÇÃO")
print(classification_report(y_teste, previsoes))

# EXPERIMENTO 2 - ÁRVORE DE DECISÃO

modelo_arvore = Pipeline(steps=[
    ("preprocessador", preprocessador),
    ("modelo", DecisionTreeClassifier(
        max_depth=10,
        min_samples_leaf=20,
        class_weight="balanced",
        random_state=42
    ))
])

# TREINAMENTO
modelo_arvore.fit(X_treino, y_treino)

print("\nÁRVORE DE DECISÃO TREINADA COM SUCESSO!")

# PREVISÕES
previsoes_arvore = modelo_arvore.predict(X_teste)

# AVALIAÇÃO
print("\nAVALIAÇÃO DA ÁRVORE DE DECISÃO")

print(f"Acurácia: {accuracy_score(y_teste, previsoes_arvore):.4f}")
print(f"Precisão: {precision_score(y_teste, previsoes_arvore):.4f}")
print(f"Recall: {recall_score(y_teste, previsoes_arvore):.4f}")
print(f"F1-score: {f1_score(y_teste, previsoes_arvore):.4f}")

print("\nMATRIZ DE CONFUSÃO")
print(confusion_matrix(y_teste, previsoes_arvore))

print("\nRELATÓRIO DE CLASSIFICAÇÃO")
print(classification_report(y_teste, previsoes_arvore))

# EXPERIMENTO 3 — RANDOM FOREST

modelo_floresta = Pipeline(steps=[
    ("preprocessador", preprocessador),
    ("modelo", RandomForestClassifier(
        n_estimators=100,
        max_depth=15,
        min_samples_leaf=10,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1
    ))
])

modelo_floresta.fit(X_treino, y_treino)

previsoes_floresta = modelo_floresta.predict(X_teste)

print("\nEXPERIMENTO 3 — RANDOM FOREST")
print("Acurácia:", accuracy_score(y_teste, previsoes_floresta))
print("Precisão:", precision_score(y_teste, previsoes_floresta))
print("Recall:", recall_score(y_teste, previsoes_floresta))
print("F1:", f1_score(y_teste, previsoes_floresta))
print("Matriz de confusão:")
print(confusion_matrix(y_teste, previsoes_floresta))

# EXPERIMENTO 4 — ÁRVORE DE DECISÃO SEM COMPANY

modelo_arvore_sem_company = Pipeline(steps=[
    ("preprocessador", preprocessador_sem_company),
    ("modelo", DecisionTreeClassifier(
        max_depth=10,
        min_samples_leaf=20,
        class_weight="balanced",
        random_state=42
    ))
])

modelo_arvore_sem_company.fit(
    X_treino_sem_company,
    y_treino
)

previsoes_sem_company = modelo_arvore_sem_company.predict(
    X_teste_sem_company
)

print("\nEXPERIMENTO 4 — ÁRVORE SEM COMPANY")
print("Acurácia:", accuracy_score(y_teste, previsoes_sem_company))
print("Precisão:", precision_score(y_teste, previsoes_sem_company))
print("Recall:", recall_score(y_teste, previsoes_sem_company))
print("F1:", f1_score(y_teste, previsoes_sem_company))
print("Matriz de confusão:")
print(confusion_matrix(y_teste, previsoes_sem_company))

# EXPERIMENTO 5 — ÁRVORE COM 50% DOS DADOS

modelo_arvore_50 = Pipeline(steps=[
    ("preprocessador", preprocessador),
    ("modelo", DecisionTreeClassifier(
        max_depth=10,
        min_samples_leaf=20,
        class_weight="balanced",
        random_state=42
    ))
])

modelo_arvore_50.fit(X_treino_50, y_treino_50)

previsoes_arvore_50 = modelo_arvore_50.predict(X_teste)

print("\nEXPERIMENTO 5 — ÁRVORE COM 50% DO TREINO")
print("Acurácia:", accuracy_score(y_teste, previsoes_arvore_50))
print("Precisão:", precision_score(y_teste, previsoes_arvore_50))
print("Recall:", recall_score(y_teste, previsoes_arvore_50))
print("F1:", f1_score(y_teste, previsoes_arvore_50))
print("Matriz de confusão:")
print(confusion_matrix(y_teste, previsoes_arvore_50))

# EXPERIMENTO 6 — HISTGRADIENTBOOSTING

modelo_hgb = Pipeline(steps=[
    ("preprocessador", preprocessador_hgb),
    ("modelo", HistGradientBoostingClassifier(
        max_iter=150,
        learning_rate=0.1,
        max_leaf_nodes=31,
        l2_regularization=1.0,
        random_state=42,
        class_weight="balanced"
    ))
])

modelo_hgb.fit(X_treino, y_treino)

# IMPORTÂNCIA DAS VARIÁVEIS
from sklearn.inspection import permutation_importance

importancia = permutation_importance(
    modelo_hgb,
    X_treino,
    y_treino,
    scoring="recall",
    n_repeats=5,
    random_state=42,
    n_jobs=-1
)

ranking = pd.DataFrame({
    "Variavel": X_treino.columns,
    "Importancia": importancia.importances_mean
})

ranking = ranking.sort_values(
    by="Importancia",
    ascending=False
)

print("\nIMPORTÂNCIA DAS VARIÁVEIS")
print(ranking.to_string(index=False))

previsoes_hgb = modelo_hgb.predict(X_teste)

print("\nEXPERIMENTO 6 — HISTGRADIENTBOOSTING")
print("Acurácia:", accuracy_score(y_teste, previsoes_hgb))
print("Precisão:", precision_score(y_teste, previsoes_hgb))
print("Recall:", recall_score(y_teste, previsoes_hgb))
print("F1:", f1_score(y_teste, previsoes_hgb))
print("Matriz de confusão:")
print(confusion_matrix(y_teste, previsoes_hgb))
# SALVAR O MODELO FINAL DO HOTELPULSE

pasta_modelos = Path(__file__).resolve().parent / "modelos"

pasta_modelos.mkdir(exist_ok=True)

caminho_modelo = pasta_modelos / "hotelpulse_hgb.joblib"

joblib.dump(modelo_hgb, caminho_modelo)

print("\nMODELO SALVO COM SUCESSO!")
print("Local:", caminho_modelo)


# EXPERIMENTO COMPLEMENTAR — HISTGRADIENTBOOSTING COM 8 VARIÁVEIS

variaveis_8 = [
    "market_segment",
    "agent",
    "country",
    "customer_type",
    "lead_time",
    "adr",
    "previous_cancellations",
    "deposit_type"
]

numericas_8 = [
    "lead_time",
    "adr",
    "previous_cancellations"
]

categoricas_8 = [
    "market_segment",
    "agent",
    "country",
    "customer_type",
    "deposit_type"
]

# Separar somente as oito variáveis
X_treino_8 = X_treino[variaveis_8].copy()
X_teste_8 = X_teste[variaveis_8].copy()

# Criar pré-processador específico
preprocessador_hgb_8 = ColumnTransformer(
    transformers=[
        ("num", SimpleImputer(strategy="median"), numericas_8),
        ("cat", pipeline_categorico_hgb, categoricas_8)
    ]
)

# Criar novo modelo
modelo_hgb_8 = Pipeline(steps=[
    ("preprocessador", preprocessador_hgb_8),
    ("modelo", HistGradientBoostingClassifier(
        max_iter=150,
        learning_rate=0.1,
        max_leaf_nodes=31,
        l2_regularization=1.0,
        random_state=42,
        class_weight="balanced"
    ))
])

# Treinar
modelo_hgb_8.fit(X_treino_8, y_treino)

# Prever
previsoes_hgb_8 = modelo_hgb_8.predict(X_teste_8)

# Avaliar
print("\nHISTGRADIENTBOOSTING — 8 VARIÁVEIS")

print("Acurácia:", accuracy_score(y_teste, previsoes_hgb_8))
print("Precisão:", precision_score(y_teste, previsoes_hgb_8))
print("Recall:", recall_score(y_teste, previsoes_hgb_8))
print("F1-score:", f1_score(y_teste, previsoes_hgb_8))

print("\nMatriz de confusão:")
print(confusion_matrix(y_teste, previsoes_hgb_8))
