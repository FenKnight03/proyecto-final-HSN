
from pathlib import Path

import numpy as np
import pandas as pd


# RUTAS DEL PROYECTO

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = (
    PROJECT_ROOT / "data" / "processed" / "sales_daily.csv"
)


# CONFIGURACIÓN DEL MODELO

TARGET_COLUMN = "ingreso_total"

FEATURE_COLUMNS = [
    "mes",
    "dia_mes",
    "dia_semana",
    "es_fin_semana",
    "mes_sin",
    "mes_cos",
    "dia_semana_sin",
    "dia_semana_cos",
    "promociones_activas",
    "temperatura_media"
]

REQUIRED_COLUMNS = [
    "fecha",
    "ingreso_total",
    "promociones_activas",
    "temperatura_media"
]


# CARGA Y VALIDACIÓN DE DATOS

def load_daily_data(file_path=DATA_PATH):
    df = pd.read_csv(file_path)

    missing_columns = [
        column for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Faltan columnas: {missing_columns}"
        )

    if df.empty:
        raise ValueError("El dataset esta vacio.")

    df["fecha"] = pd.to_datetime(
        df["fecha"], errors="raise"
    ).dt.normalize()

    numeric_columns = [
        "ingreso_total",
        "promociones_activas",
        "temperatura_media"
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column], errors="raise"
        )

    if df[REQUIRED_COLUMNS].isnull().any().any():
        raise ValueError("Existen valores nulos.")

    if not np.isfinite(df[numeric_columns].to_numpy()).all():
        raise ValueError("Existen valores no finitos.")

    if df["fecha"].duplicated().any():
        raise ValueError("Existen fechas duplicadas.")

    if (df["ingreso_total"] < 0).any():
        raise ValueError("Existen ingresos negativos.")

    promotions = df["promociones_activas"]

    if (promotions < 0).any() or (promotions % 1 != 0).any():
        raise ValueError("Existen cantidades de promociones invalidas.")

    df = df.sort_values("fecha").reset_index(drop=True)

    expected_dates = pd.date_range(
        df["fecha"].min(),
        df["fecha"].max(),
        freq="D"
    )

    if len(expected_dates.difference(df["fecha"])) > 0:
        raise ValueError("Existen dias faltantes.")

    return df


# TRANSFORMACIÓN DE VARIABLES

def create_features(df):
    df = df.copy()

    df["fecha"] = pd.to_datetime(
        df["fecha"], errors="raise"
    )

    df["mes"] = df["fecha"].dt.month

    df["dia_mes"] = df["fecha"].dt.day

    df["dia_semana"] = df["fecha"].dt.day_of_week

    df["es_fin_semana"] = (
        df["dia_semana"] >= 5
    ).astype(int)

    # Representación cíclica del mes

    df["mes_sin"] = np.sin(
        2 * np.pi * (df["mes"] - 1) / 12
    )

    df["mes_cos"] = np.cos(
        2 * np.pi * (df["mes"] - 1) / 12
    )

    # Representación cíclica del día de la semana

    df["dia_semana_sin"] = np.sin(
        2 * np.pi * df["dia_semana"] / 7
    )

    df["dia_semana_cos"] = np.cos(
        2 * np.pi * df["dia_semana"] / 7
    )

    return df


# SEPARACIÓN DE VARIABLES

def prepare_dataset(df):
    df = create_features(df)

    X = df[FEATURE_COLUMNS].copy()

    y = df[TARGET_COLUMN].copy()

    return X, y


# DIVISIÓN CRONOLÓGICA

def split_dataset(X, y, test_size=0.20):

    if not 0 < test_size < 1:
        raise ValueError("test_size debe estar entre 0 y 1.")

    split_index = int(len(X) * (1 - test_size))

    if split_index == 0 or split_index >= len(X):
        raise ValueError("No hay suficientes registros.")

    X_train = X.iloc[:split_index].copy()

    X_test = X.iloc[split_index:].copy()

    y_train = y.iloc[:split_index].copy()

    y_test = y.iloc[split_index:].copy()

    return X_train, X_test, y_train, y_test


# EJECUCIÓN PRINCIPAL

def main():
    print("INICIANDO PREPARACION DE DATOS")

    df = load_daily_data()

    X, y = prepare_dataset(df)

    X_train, X_test, y_train, y_test = split_dataset(X, y)

    print(f"\nRegistros totales: {len(df)}")

    print(f"Variables predictoras: {len(FEATURE_COLUMNS)}")

    print(f"Variable objetivo: {TARGET_COLUMN}")

    print("\nVARIABLES PREDICTORAS")

    for column in FEATURE_COLUMNS:
        print(f"- {column}")

    print("\nPRIMEROS REGISTROS TRANSFORMADOS")

    print(X.head().to_string())

    print("\nDIMENSIONES DE LOS CONJUNTOS")

    print(f"X_train: {X_train.shape}")
    print(f"X_test: {X_test.shape}")
    print(f"y_train: {y_train.shape}")
    print(f"y_test: {y_test.shape}")

    print("\nPERIODO DE ENTRENAMIENTO")

    print(
        df.loc[X_train.index, "fecha"].min().date(),
        "a",
        df.loc[X_train.index, "fecha"].max().date()
    )

    print("\nPERIODO DE PRUEBAS")

    print(
        df.loc[X_test.index, "fecha"].min().date(),
        "a",
        df.loc[X_test.index, "fecha"].max().date()
    )

    print("\nVALORES NULOS EN VARIABLES PREDICTORAS")

    print(X.isnull().sum())

    print("\nPREPARACION DE DATOS FINALIZADA")


if __name__ == "__main__":
    main()
