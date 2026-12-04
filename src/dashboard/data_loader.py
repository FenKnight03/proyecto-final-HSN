
import importlib.util
from pathlib import Path

import pandas as pd


# Ruta principal del proyecto
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Ubicación esperada del archivo procesado
DATA_PATH = PROJECT_ROOT / "data" / "processed" / "sales_clean.csv"
PROCESSOR_PATH = PROJECT_ROOT / "src" / "data-process" / "process-data.py"


# Columnas base del conjunto de datos procesado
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
INCOME_COLUMN = "ingreso_total"
_PROCESSOR_MODULE = None


def _validate_sales_dataframe(df):
    """Validate the dashboard contract and return normalized sales rows."""
    if df.empty:
        raise ValueError("El archivo no contiene registros de ventas.")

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

    # El ingreso es parte del contrato nuevo; se acepta que falte en CSV antiguos.
    has_income_column = INCOME_COLUMN in df.columns
    selected_columns = REQUIRED_COLUMNS + ([INCOME_COLUMN] if has_income_column else [])
    df = df[selected_columns].copy()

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
    if has_income_column:
        numeric_columns.append(INCOME_COLUMN)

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

    calculated_income = df["precio_unitario"] * df["ventas_unidades"]
    if has_income_column:
        if (df[INCOME_COLUMN] < 0).any():
            raise ValueError("Existen ingresos negativos.")
        inconsistent_income = (df[INCOME_COLUMN] - calculated_income).abs() > 0.01
        if inconsistent_income.any():
            raise ValueError(
                "ingreso_total no coincide con precio_unitario por ventas_unidades."
            )
    else:
        df[INCOME_COLUMN] = calculated_income

    if not df["promocion_activa"].isin([0, 1]).all():
        raise ValueError(
            "promocion_activa solamente debe contener 0 o 1."
        )

    # Ordenar registros cronológicamente
    df = df.sort_values("fecha").reset_index(drop=True)

    return df


def load_sales_data(file_path=DATA_PATH):
    """Load the project's processed CSV and validate the dashboard contract."""
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"No se encontró el archivo de ventas: {file_path}")
    return _validate_sales_dataframe(pd.read_csv(file_path))


def _get_processor_module():
    """Load the processor script, whose directory name contains a hyphen."""
    global _PROCESSOR_MODULE
    if _PROCESSOR_MODULE is None:
        spec = importlib.util.spec_from_file_location("sales_data_processor", PROCESSOR_PATH)
        if spec is None or spec.loader is None:
            raise ImportError(f"No se pudo cargar el módulo de procesamiento: {PROCESSOR_PATH}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _PROCESSOR_MODULE = module
    return _PROCESSOR_MODULE


def load_uploaded_sales_data(uploaded_file):
    """Clean an uploaded raw CSV in memory and return rows plus quality details."""
    try:
        raw_df = pd.read_csv(uploaded_file)
    except (UnicodeDecodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as error:
        raise ValueError(f"No se pudo leer el CSV cargado: {error}") from error

    processor = _get_processor_module()
    cleaned_df, report = processor.clean_sales_data(raw_df)
    report["archivo_origen"] = getattr(uploaded_file, "name", "CSV cargado desde el dashboard")
    return _validate_sales_dataframe(cleaned_df), report
