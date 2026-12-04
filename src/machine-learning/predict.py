
from pathlib import Path
import argparse
import json

import joblib
import numpy as np
import pandas as pd

from preprocessing import (
    create_features,
    FEATURE_COLUMNS
)


# RUTAS DEL PROYECTO

PROJECT_ROOT = Path(__file__).resolve().parents[2]

MODEL_PATH = PROJECT_ROOT / "models" / "best_model.joblib"

METADATA_PATH = (
    PROJECT_ROOT / "models" / "model_metadata.json"
)


# CARGA DEL MODELO

def load_model():

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            "No se encontro el modelo entrenado."
        )

    return joblib.load(MODEL_PATH)


# CARGA DE METADATOS

def load_metadata():

    if not METADATA_PATH.exists():
        raise FileNotFoundError(
            "No se encontraron los metadatos del modelo."
        )

    with open(
        METADATA_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


# VALIDACIÓN DE DATOS DE ENTRADA

def validate_input(
    fecha,
    promociones_activas,
    temperatura_media
):

    try:
        fecha = pd.to_datetime(
            fecha,
            format="%Y-%m-%d",
            errors="raise"
        )

    except (ValueError, TypeError) as error:
        raise ValueError(
            "La fecha ingresada no es valida. "
            "Utiliza el formato YYYY-MM-DD."
        ) from error

    if pd.isna(fecha):
        raise ValueError("La fecha no es valida.")

    try:
        promociones_activas = float(promociones_activas)
        temperatura_media = float(temperatura_media)

    except (ValueError, TypeError) as error:
        raise ValueError(
            "Las promociones y la temperatura deben ser numericas."
        ) from error

    if not np.isfinite(promociones_activas):
        raise ValueError(
            "La cantidad de promociones no es valida."
        )

    if not np.isfinite(temperatura_media):
        raise ValueError(
            "La temperatura no es valida."
        )

    if (
        promociones_activas < 0
        or promociones_activas % 1 != 0
    ):
        raise ValueError(
            "Las promociones deben ser un entero no negativo."
        )

    if not -50 <= temperatura_media <= 60:
        raise ValueError(
            "La temperatura debe estar entre -50 y 60 grados."
        )

    return (
        fecha.normalize(),
        int(promociones_activas),
        temperatura_media
    )


# GENERACIÓN DE PREDICCIONES

def predict_revenue(
    fecha,
    promociones_activas,
    temperatura_media
):

    fecha, promociones_activas, temperatura_media = (
        validate_input(
            fecha,
            promociones_activas,
            temperatura_media
        )
    )

    model = load_model()

    metadata = load_metadata()

    input_df = pd.DataFrame({
        "fecha": [fecha],
        "promociones_activas": [promociones_activas],
        "temperatura_media": [temperatura_media]
    })

    transformed_df = create_features(input_df)

    X = transformed_df[FEATURE_COLUMNS]

    if metadata["variables_predictoras"] != FEATURE_COLUMNS:
        raise ValueError(
            "Las variables no coinciden con los metadatos."
        )

    if model.n_features_in_ != len(FEATURE_COLUMNS):
        raise ValueError(
            "El modelo espera una cantidad diferente de variables."
        )

    if list(model.feature_names_in_) != FEATURE_COLUMNS:
        raise ValueError(
            "Las variables no coinciden con el modelo entrenado."
        )

    prediction = float(model.predict(X)[0])

    if not np.isfinite(prediction):
        raise ValueError(
            "El modelo genero una prediccion no valida."
        )

    warnings = []

    if promociones_activas > 5:
        warnings.append(
            "Promociones fuera del rango historico observado."
        )

    if not 13.7 <= temperatura_media <= 30.7:
        warnings.append(
            "Temperatura fuera del rango historico observado."
        )

    if prediction < 0:
        warnings.append(
            "El modelo produjo un ingreso negativo; "
            "la estimacion no es confiable."
        )

    result = {
        "fecha": str(fecha.date()),
        "promociones_activas": promociones_activas,
        "temperatura_media": temperatura_media,
        "ingreso_predicho": round(prediction, 2),
        "modelo": metadata["modelo"],
        "advertencias": warnings
    }

    return result


# INTERFAZ DE TERMINAL

def main():

    parser = argparse.ArgumentParser(
        description="Prediccion de ingresos diarios"
    )

    parser.add_argument(
        "--fecha",
        required=True,
        help="Fecha en formato YYYY-MM-DD"
    )

    parser.add_argument(
        "--promociones",
        required=True,
        type=int,
        help="Cantidad de promociones activas"
    )

    parser.add_argument(
        "--temperatura",
        required=True,
        type=float,
        help="Temperatura media estimada"
    )

    args = parser.parse_args()

    try:

        result = predict_revenue(
            args.fecha,
            args.promociones,
            args.temperatura
        )

        print("\nPREDICCION DE INGRESOS")
        print("------------------------------")

        print(f"Fecha: {result['fecha']}")

        print(
            f"Promociones: "
            f"{result['promociones_activas']}"
        )

        print(
            f"Temperatura: "
            f"{result['temperatura_media']} C"
        )

        print(f"Modelo: {result['modelo']}")

        print(
            f"Ingreso estimado: "
            f"${result['ingreso_predicho']:,.2f}"
        )

        for warning in result["advertencias"]:
            print(f"ADVERTENCIA: {warning}")

    except (ValueError, FileNotFoundError) as error:

        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
