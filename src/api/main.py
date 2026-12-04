from pathlib import Path
import sys

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = PROJECT_ROOT / "data" / "processed" / "sales_clean.csv"
ML_PATH = PROJECT_ROOT / "src" / "machine-learning"
sys.path.insert(0, str(ML_PATH))

from predict import (  # noqa: E402
    load_metadata,
    load_model,
    predict_revenue,
)
from preprocessing import FEATURE_COLUMNS  # noqa: E402


app = FastAPI(
    title="Sales Analysis and Prediction API",
    description=(
        "API REST para consultar ventas y generar predicciones diarias "
        "de ingresos mediante Machine Learning."
    ),
    version="1.0.0",
)


class PredictionRequest(BaseModel):
    fecha: str = Field(
        ...,
        description="Fecha en formato YYYY-MM-DD",
        examples=["2026-01-10"],
    )
    promociones_activas: int = Field(
        ...,
        ge=0,
        strict=True,
        description="Cantidad de promociones activas",
        examples=[3],
    )
    temperatura_media: float = Field(
        ...,
        ge=-50,
        le=60,
        allow_inf_nan=False,
        description="Temperatura media estimada en grados Celsius",
        examples=[24.0],
    )


class PredictionResponse(BaseModel):
    fecha: str
    promociones_activas: int
    temperatura_media: float
    ingreso_predicho: float
    modelo: str
    advertencias: list[str]


def load_sales_data() -> pd.DataFrame:
    """Load the processed product-level dataset used by sales endpoints."""
    if not DATA_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail="El archivo de ventas procesadas no está disponible.",
        )

    try:
        df = pd.read_csv(DATA_PATH, parse_dates=["fecha"])
    except (OSError, ValueError, pd.errors.ParserError) as error:
        raise HTTPException(
            status_code=500,
            detail="No se pudieron leer los datos de ventas procesados.",
        ) from error

    required_columns = {
        "fecha",
        "id_producto",
        "categoria",
        "ventas_unidades",
        "ingreso_total",
    }
    missing_columns = sorted(required_columns.difference(df.columns))
    if missing_columns:
        raise HTTPException(
            status_code=500,
            detail=f"El dataset procesado no contiene columnas requeridas: {missing_columns}.",
        )
    return df


@app.get("/")
def root():
    return {
        "servicio": app.title,
        "version": app.version,
        "documentacion": "/docs",
        "estado": "/health",
        "resumen_ventas": "/sales/summary",
        "informacion_modelo": "/model-info",
        "prediccion": "/predict",
    }


@app.get("/health")
def health():
    """Check that the prediction model and metadata are available and aligned."""
    try:
        model = load_model()
        metadata = load_metadata()
        if metadata["variables_predictoras"] != FEATURE_COLUMNS:
            raise ValueError("Metadatos incompatibles.")
        if model.n_features_in_ != len(FEATURE_COLUMNS):
            raise ValueError("Modelo incompatible.")
        if list(model.feature_names_in_) != FEATURE_COLUMNS:
            raise ValueError("Variables incompatibles.")
    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail="El modelo no se encuentra disponible o es incompatible.",
        ) from error

    return {
        "estado": "operativo",
        "modelo_disponible": True,
        "modelo": metadata["modelo"],
        "variables_predictoras": len(FEATURE_COLUMNS),
    }


@app.get("/sales/summary")
def sales_summary():
    """Return a summary of the processed sales dataset."""
    df = load_sales_data()
    if df.empty:
        raise HTTPException(
            status_code=404,
            detail="No hay registros de ventas disponibles.",
        )

    return {
        "total_registros": int(len(df)),
        "ingresos_totales": round(float(df["ingreso_total"].sum()), 2),
        "unidades_vendidas": round(float(df["ventas_unidades"].sum()), 2),
        "productos_unicos": int(df["id_producto"].nunique()),
        "categorias": sorted(df["categoria"].dropna().unique().tolist()),
        "fecha_inicio": df["fecha"].min().strftime("%Y-%m-%d"),
        "fecha_fin": df["fecha"].max().strftime("%Y-%m-%d"),
    }


@app.get("/model-info")
def model_info():
    try:
        return load_metadata()
    except (FileNotFoundError, OSError, ValueError) as error:
        raise HTTPException(
            status_code=503,
            detail="No se pudo recuperar la información del modelo.",
        ) from error


@app.post("/predict", response_model=PredictionResponse)
def predict(data: PredictionRequest):
    health()
    try:
        return predict_revenue(
            fecha=data.fecha,
            promociones_activas=data.promociones_activas,
            temperatura_media=data.temperatura_media,
        )
    except FileNotFoundError as error:
        raise HTTPException(
            status_code=503,
            detail="El modelo entrenado no está disponible.",
        ) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Ocurrió un error al generar la predicción.",
        ) from error
