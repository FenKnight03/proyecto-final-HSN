from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_PATH = PROJECT_ROOT / "data" / "raw" / "sales_raw.csv"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "data" / "reports"
SALES_CLEAN_PATH = PROCESSED_DIR / "sales_clean.csv"
SALES_DAILY_PATH = PROCESSED_DIR / "sales_daily.csv"
REPORT_PATH = REPORTS_DIR / "data_quality_report.json"

REQUIRED_COLUMNS = [
    "fecha", "id_producto", "categoria", "precio_unitario",
    "promocion_activa", "dia_semana", "temperatura_media", "ventas_unidades",
]
NUMERIC_COLUMNS = [
    "precio_unitario", "promocion_activa", "temperatura_media", "ventas_unidades",
]
WEEKDAYS_ES = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]


def _parse_dates(values: pd.Series) -> pd.Series:
    """Parse the two supported source formats explicitly, then emit datetimes."""
    raw = values.astype("string").str.strip()
    parsed = pd.to_datetime(raw, format="%Y-%m-%d", errors="coerce")
    alternate = pd.to_datetime(raw, format="%d/%m/%Y", errors="coerce")
    return parsed.fillna(alternate)


def _quality_snapshot(df: pd.DataFrame) -> dict[str, Any]:
    return {
        "registros": int(len(df)),
        "columnas": list(df.columns),
        "tipos": {str(col): str(dtype) for col, dtype in df.dtypes.items()},
        "nulos_por_columna": {str(k): int(v) for k, v in df.isna().sum().items()},
        "duplicados_exactos": int(df.duplicated().sum()),
        "fechas_invalidas": int(_parse_dates(df["fecha"]).isna().sum()) if "fecha" in df else None,
        "precios_negativos": int((pd.to_numeric(df["precio_unitario"], errors="coerce") < 0).sum()) if "precio_unitario" in df else None,
        "ventas_negativas": int((pd.to_numeric(df["ventas_unidades"], errors="coerce") < 0).sum()) if "ventas_unidades" in df else None,
        "dias_semana_incorrectos": int((
            df["dia_semana"].astype("string") !=
            _parse_dates(df["fecha"]).dt.dayofweek.map(dict(enumerate(WEEKDAYS_ES))).astype("string")
        ).fillna(True).sum()) if {"dia_semana", "fecha"}.issubset(df.columns) else None,
    }


def clean_sales_data(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean input rows and return the clean rows plus a before/after report."""
    missing = [col for col in REQUIRED_COLUMNS if col not in raw_df.columns]
    if missing:
        raise ValueError(f"Faltan columnas obligatorias en sales_raw.csv: {missing}")

    report: dict[str, Any] = {
        "archivo_origen": str(RAW_PATH),
        "columnas_esperadas": REQUIRED_COLUMNS,
        "columnas_faltantes": [],
        "estado_inicial": _quality_snapshot(raw_df),
        "acciones": {},
    }
    df = raw_df[REQUIRED_COLUMNS].copy()

    before = len(df)
    df = df.drop_duplicates().copy()
    report["acciones"]["duplicados_eliminados"] = int(before - len(df))

    # Convert types before applying product-level statistical imputations.
    original_dates = df["fecha"].copy()
    df["fecha"] = _parse_dates(original_dates)
    invalid_dates = int(df["fecha"].isna().sum())
    if invalid_dates:
        raise ValueError(f"Hay {invalid_dates} fechas vacías o con formato no admitido.")
    report["acciones"]["fechas_normalizadas"] = int(
        (original_dates.astype("string").str.strip() != df["fecha"].dt.strftime("%Y-%m-%d")).sum()
    )
    original_weekdays = df["dia_semana"].copy()
    df["dia_semana"] = df["fecha"].dt.dayofweek.map(dict(enumerate(WEEKDAYS_ES)))
    report["acciones"]["dias_semana_recalculados"] = int(
        (original_weekdays.astype("string") != df["dia_semana"].astype("string")).sum()
    )

    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Invalid negative values become missing, then are imputed from the same product.
    null_prices = int(df["precio_unitario"].isna().sum())
    null_sales = int(df["ventas_unidades"].isna().sum())
    null_temperatures = int(df["temperatura_media"].isna().sum())
    negative_prices = int((df["precio_unitario"] < 0).sum())
    df.loc[df["precio_unitario"] < 0, "precio_unitario"] = pd.NA
    negative_sales = int((df["ventas_unidades"] < 0).sum())
    df.loc[df["ventas_unidades"] < 0, "ventas_unidades"] = pd.NA

    price_medians = df.groupby("id_producto", dropna=False)["precio_unitario"].transform("median")
    df["precio_unitario"] = df["precio_unitario"].fillna(price_medians)
    sales_medians = df.groupby("id_producto", dropna=False)["ventas_unidades"].transform("median")
    df["ventas_unidades"] = df["ventas_unidades"].fillna(sales_medians)
    temp_median = df["temperatura_media"].median()
    df["temperatura_media"] = df["temperatura_media"].fillna(temp_median)

    report["acciones"].update({
        "precios_negativos_recuperados": negative_prices,
        "precios_nulos_imputados": null_prices,
        "ventas_negativas_convertidas_a_nulo": negative_sales,
        "ventas_nulas_imputadas": null_sales + negative_sales,
        "temperaturas_nulas_imputadas": null_temperatures,
        "criterio_imputacion_precio_y_ventas": "mediana del mismo producto",
        "criterio_imputacion_temperatura": "mediana global",
    })

    if df[["id_producto", "categoria", "promocion_activa"]].isna().any().any():
        raise ValueError("Hay nulos en identificador, categoría o promoción; no se pueden imputar con seguridad.")
    if df["precio_unitario"].isna().any() or df["ventas_unidades"].isna().any():
        raise ValueError("No hay valores válidos del producto para imputar precio o ventas.")
    if df["temperatura_media"].isna().any():
        raise ValueError("No hay temperaturas válidas para calcular la mediana.")
    if not df["promocion_activa"].isin([0, 1]).all():
        raise ValueError("promocion_activa debe contener solamente 0 o 1.")

    df["precio_unitario"] = df["precio_unitario"].astype(float)
    df["ventas_unidades"] = df["ventas_unidades"].astype(float)
    df["promocion_activa"] = df["promocion_activa"].astype(int)
    df["temperatura_media"] = df["temperatura_media"].astype(float)
    df["ingreso_total"] = df["precio_unitario"] * df["ventas_unidades"]
    df = df.sort_values(["fecha", "id_producto"], kind="stable").reset_index(drop=True)

    if df[REQUIRED_COLUMNS].isna().any().any() or df.duplicated().any():
        raise ValueError("La validación final detectó nulos o duplicados.")
    if (df["precio_unitario"] < 0).any() or (df["ventas_unidades"] < 0).any():
        raise ValueError("La validación final detectó precios o ventas negativas.")

    report["estado_final"] = _quality_snapshot(df)
    report["estado_final"]["nulos_columnas_obligatorias"] = int(df[REQUIRED_COLUMNS].isna().sum().sum())
    report["estado_final"]["ingresos_negativos"] = int((df["ingreso_total"] < 0).sum())
    return df, report


def aggregate_daily(clean_df: pd.DataFrame) -> pd.DataFrame:
    """Build one daily row with sales, promotion, temperature and weekday metrics."""
    daily = clean_df.groupby("fecha", as_index=False, sort=True).agg(
        ingreso_total=("ingreso_total", "sum"),
        unidades_totales=("ventas_unidades", "sum"),
        productos_registrados=("id_producto", "nunique"),
        promociones_activas=("promocion_activa", "sum"),
        temperatura_media=("temperatura_media", "mean"),
        dia_semana=("dia_semana", "first"),
    )
    daily["ingreso_total"] = daily["ingreso_total"].round(2)
    daily["temperatura_media"] = daily["temperatura_media"].round(2)
    daily["unidades_totales"] = daily["unidades_totales"].round(2)
    return daily


def process_sales(raw_path: Path = RAW_PATH) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    raw_df = pd.read_csv(raw_path)
    clean_df, report = clean_sales_data(raw_df)
    daily_df = aggregate_daily(clean_df)
    report["archivos_generados"] = {
        "sales_clean": str(SALES_CLEAN_PATH),
        "sales_daily": str(SALES_DAILY_PATH),
        "reporte_calidad": str(REPORT_PATH),
    }
    report["resumen_diario"] = {
        "registros": int(len(daily_df)),
        "fecha_inicio": daily_df["fecha"].min().strftime("%Y-%m-%d"),
        "fecha_fin": daily_df["fecha"].max().strftime("%Y-%m-%d"),
    }
    return clean_df, daily_df, report


def main() -> None:
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"No se encontró el archivo de entrada: {RAW_PATH}")
    clean_df, daily_df, report = process_sales()
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(SALES_CLEAN_PATH, index=False, encoding="utf-8", date_format="%Y-%m-%d")
    daily_df.to_csv(SALES_DAILY_PATH, index=False, encoding="utf-8", date_format="%Y-%m-%d")
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Datos por producto: {SALES_CLEAN_PATH} ({len(clean_df)} filas)")
    print(f"Datos diarios: {SALES_DAILY_PATH} ({len(daily_df)} filas)")
    print(f"Reporte de calidad: {REPORT_PATH}")


if __name__ == "__main__":
    main()
