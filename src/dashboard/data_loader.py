
from pathlib import Path

import pandas as pd


# Ruta principal del proyecto
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Ubicación esperada del archivo procesado
DATA_PATH = PROJECT_ROOT / "data" / "processed" / "sales_clean.csv"


# Columnas que debe contener el conjunto de datos
REQUIRED_COLUMNS = [
    "fecha",
    "id_producto",
    "categoria",
    "precio_unitario",
    "promocion_activa",
    "dia_semana",
    "temperatura_media",
    "ventas_unidades",
]


def load_sales_data(file_path=DATA_PATH):
    """
    Carga el archivo CSV de ventas y valida su estructura.
    Calcula el ingreso total de cada registro.
    """

    file_path = Path(file_path)

    # Comprobar que el archivo exista
    if not file_path.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo de ventas: {file_path}"
        )

    # Importar CSV
    df = pd.read_csv(file_path)

    # Comprobar columnas necesarias
    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Faltan columnas obligatorias: {missing_columns}"
        )

    # Conservar las columnas necesarias
    df = df[REQUIRED_COLUMNS].copy()

    # Convertir fecha
    df["fecha"] = pd.to_datetime(
        df["fecha"], errors="coerce"
    )

    # Convertir variables numéricas
    numeric_columns = [
        "precio_unitario",
        "promocion_activa",
        "temperatura_media",
        "ventas_unidades",
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        )

    # Validar registros incompletos o inválidos
    if df[REQUIRED_COLUMNS].isnull().any().any():
        raise ValueError(
            "El archivo contiene valores nulos o formatos inválidos."
        )

    # Validar valores numéricos
    if (df["precio_unitario"] < 0).any():
        raise ValueError("Existen precios negativos.")

    if (df["ventas_unidades"] < 0).any():
        raise ValueError("Existen cantidades negativas.")

    if not df["promocion_activa"].isin([0, 1]).all():
        raise ValueError(
            "promocion_activa solamente debe contener 0 o 1."
        )

    # Calcular ingresos
    df["ingreso_total"] = (
        df["precio_unitario"] * df["ventas_unidades"]
    )

    # Ordenar registros cronológicamente
    df = df.sort_values("fecha").reset_index(drop=True)

    return df
