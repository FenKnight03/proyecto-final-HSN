
from pathlib import Path
import sys

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


# RUTAS DEL PROYECTO

PROJECT_ROOT = Path(__file__).resolve().parents[2]

ML_PATH = PROJECT_ROOT / "src" / "machine-learning"

sys.path.insert(0, str(ML_PATH))


# IMPORTACIÓN DEL MÓDULO DE MACHINE LEARNING

from predict import (
    predict_revenue,
    load_model,
    load_metadata
)

from preprocessing import FEATURE_COLUMNS


# CONFIGURACIÓN DE FASTAPI

app = FastAPI(
    title="API de analisis y prediccion de ventas",
    description=(
        "Servicio REST para generar predicciones "
        "de ingresos diarios mediante Machine Learning."
    ),
    version="1.0.0"
)


# ESQUEMA DE DATOS DE ENTRADA

class PredictionRequest(BaseModel):

    fecha: str = Field(
        ...,
        description="Fecha en formato YYYY-MM-DD",
        examples=["2026-01-10"]
    )

    promociones_activas: int = Field(
        ...,
        ge=0,
        strict=True,
        description="Cantidad de promociones activas",
        examples=[3]
    )

    temperatura_media: float = Field(
        ...,
        ge=-50,
        le=60,
        allow_inf_nan=False,
        description="Temperatura media estimada en grados Celsius",
        examples=[24.0]
    )


# ESQUEMA DE DATOS DE SALIDA

class PredictionResponse(BaseModel):

    fecha: str

    promociones_activas: int

    temperatura_media: float

    ingreso_predicho: float

    modelo: str

    advertencias: list[str]


# ENDPOINT PRINCIPAL

@app.get("/")
def root():

    return {
        "servicio": "API de prediccion de ventas",
        "version": "1.0.0",
        "documentacion": "/docs",
        "estado": "/health",
        "informacion_modelo": "/model-info",
        "prediccion": "/predict"
    }


# ENDPOINT DE ESTADO DEL SERVICIO

@app.get("/health")
def health():

    try:

        model = load_model()

        metadata = load_metadata()

        if metadata["variables_predictoras"] != FEATURE_COLUMNS:
            raise ValueError("Metadatos incompatibles.")

        if model.n_features_in_ != len(FEATURE_COLUMNS):
            raise ValueError("Modelo incompatible.")

        if list(model.feature_names_in_) != FEATURE_COLUMNS:
            raise ValueError("Variables incompatibles.")

        return {
            "estado": "operativo",
            "modelo_disponible": True,
            "modelo": metadata["modelo"],
            "variables_predictoras": len(FEATURE_COLUMNS)
        }

    except Exception as error:

        raise HTTPException(
            status_code=503,
            detail="El modelo no se encuentra disponible."
        ) from error


# ENDPOINT DE INFORMACIÓN DEL MODELO

@app.get("/model-info")
def model_info():

    try:

        return load_metadata()

    except Exception as error:

        raise HTTPException(
            status_code=503,
            detail="No se pudo recuperar la informacion del modelo."
        ) from error


# ENDPOINT DE PREDICCIÓN

@app.post(
    "/predict",
    response_model=PredictionResponse
)
def predict(data: PredictionRequest):

    # Comprobar disponibilidad y compatibilidad del modelo
    health()

    try:

        result = predict_revenue(
            fecha=data.fecha,
            promociones_activas=data.promociones_activas,
            temperatura_media=data.temperatura_media
        )

        return result

    except FileNotFoundError as error:

        raise HTTPException(
            status_code=503,
            detail="El modelo entrenado no esta disponible."
        ) from error

    except ValueError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail="Ocurrio un error al generar la prediccion."
        ) from error
