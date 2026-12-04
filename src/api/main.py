from pathlib import Path

import pandas as pd
from fastapi import FastAPI, HTTPException

app = FastAPI(
    title="Sales Analysis API",
    description="API para consultar información del sistema de análisis y predicción de ventas.",
    version="1.0.0",
)

# Ruta principal del proyecto
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Archivo de datos procesados
DATA_PATH = PROJECT_ROOT / "data" / "processed" / "sales_clean.csv"


def load_sales_data():
    """Carga los datos de ventas procesados."""
    if not DATA_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail="El archivo de ventas procesadas no está disponible.",
        )

    try:
        return pd.read_csv(DATA_PATH, parse_dates=["fecha"])
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Error al leer los datos: {error}",
        )


@app.get("/")
def root():
    """Endpoint principal."""
    return {
        "message": "Sales Analysis API",
        "status": "running",
        "version": "1.0.0",
    }


@app.get("/health")
def health_check():
    """Comprueba que el servicio está disponible."""
    return {"status": "healthy"}


@app.get("/sales/summary")
def sales_summary():
    """Devuelve un resumen general de las ventas."""
    df = load_sales_data()

    if df.empty:
        raise HTTPException(
            status_code=404,
            detail="No hay registros de ventas disponibles.",
        )

    return {
        "total_registros": int(len(df)),
        "ingresos_totales": round(float(df["ingreso_total"].sum()), 2),
        "unidades_vendidas": int(df["ventas_unidades"].sum()),
        "productos_unicos": int(df["id_producto"].nunique()),
        "categorias": sorted(df["categoria"].dropna().unique().tolist()),
        "fecha_inicio": df["fecha"].min().strftime("%Y-%m-%d"),
        "fecha_fin": df["fecha"].max().strftime("%Y-%m-%d"),
    }