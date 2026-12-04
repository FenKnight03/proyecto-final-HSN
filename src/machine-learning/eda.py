
from pathlib import Path

import pandas as pd
import plotly.express as px


# RUTAS DEL PROYECTO

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = (
    PROJECT_ROOT / "data" / "processed" / "sales_daily.csv"
)

REPORTS_PATH = PROJECT_ROOT / "data" / "reports" / "eda"

REPORTS_PATH.mkdir(parents=True, exist_ok=True)


# CARGA DE DATOS

def load_daily_data():
    df = pd.read_csv(DATA_PATH)

    df["fecha"] = pd.to_datetime(
        df["fecha"], errors="raise"
    )

    df = df.sort_values("fecha").reset_index(drop=True)

    return df


# ESTADÍSTICAS DESCRIPTIVAS

def generate_statistics(df):
    statistics = df.describe(include="all")

    statistics.to_csv(
        REPORTS_PATH / "estadisticas_descriptivas.csv",
        encoding="utf-8-sig"
    )

    print("\nESTADISTICAS DESCRIPTIVAS")
    print(statistics.to_string())

    print("\nVALORES NULOS")
    print(df.isnull().sum())

    print("\nREGISTROS DUPLICADOS")
    print(df.duplicated().sum())


# EVOLUCIÓN DE INGRESOS

def revenue_evolution(df):
    fig = px.line(
        df,
        x="fecha",
        y="ingreso_total",
        title="Evolucion de ingresos diarios",
        labels={
            "fecha": "Fecha",
            "ingreso_total": "Ingresos"
        }
    )

    fig.write_html(
        REPORTS_PATH / "evolucion_ingresos.html",
        include_plotlyjs="directory"    
    )


# DISTRIBUCIÓN DE INGRESOS

def revenue_distribution(df):
    fig = px.histogram(
        df,
        x="ingreso_total",
        nbins=25,
        title="Distribucion de ingresos diarios",
        labels={
            "ingreso_total": "Ingresos diarios"
        }
    )

    fig.write_html(
        REPORTS_PATH / "distribucion_ingresos.html",
        include_plotlyjs="directory"
    )


# ANÁLISIS POR DÍA DE LA SEMANA

def weekday_analysis(df):
    weekdays = [
        "Lunes",
        "Martes",
        "Miércoles",
        "Jueves",
        "Viernes",
        "Sábado",
        "Domingo"
    ]

    result = (
        df.groupby("dia_semana")["ingreso_total"]
        .mean()
        .reindex(weekdays)
        .reset_index()
    )

    fig = px.bar(
        result,
        x="dia_semana",
        y="ingreso_total",
        title="Ingreso promedio por dia de la semana",
        labels={
            "dia_semana": "Dia de la semana",
            "ingreso_total": "Ingreso promedio"
        }
    )

    fig.write_html(
        REPORTS_PATH / "ingresos_dia_semana.html",
        include_plotlyjs="directory"
    )


# ANÁLISIS DE PROMOCIONES

def promotion_analysis(df):
    fig = px.box(
        df,
        x="promociones_activas",
        y="ingreso_total",
        title="Relacion entre promociones e ingresos",
        labels={
            "promociones_activas": "Promociones activas",
            "ingreso_total": "Ingresos diarios"
        }
    )

    fig.write_html(
        REPORTS_PATH / "analisis_promociones.html",
        include_plotlyjs="directory"
    )


# ANÁLISIS DE TEMPERATURA

def temperature_analysis(df):
    fig = px.scatter(
        df,
        x="temperatura_media",
        y="ingreso_total",
        title="Relacion entre temperatura e ingresos",
        labels={
            "temperatura_media": "Temperatura media (C)",
            "ingreso_total": "Ingresos diarios"
        }
    )

    fig.write_html(
        REPORTS_PATH / "analisis_temperatura.html",
        include_plotlyjs="directory"
    )


# MATRIZ DE CORRELACIÓN

def correlation_analysis(df):
    columns = [
        "ingreso_total",
        "unidades_totales",
        "promociones_activas",
        "temperatura_media"
    ]

    correlation = df[columns].corr()

    correlation.to_csv(
        REPORTS_PATH / "matriz_correlacion.csv",
        encoding="utf-8-sig"
    )

    fig = px.imshow(
        correlation,
        text_auto=".2f",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        title="Matriz de correlacion"
    )

    fig.write_html(
        REPORTS_PATH / "matriz_correlacion.html",
        include_plotlyjs="directory"
    )

    print("\nMATRIZ DE CORRELACION")
    print(correlation.to_string())


# EJECUCIÓN PRINCIPAL

def main():
    print("INICIANDO ANALISIS EXPLORATORIO DE DATOS")

    df = load_daily_data()

    print(f"\nRegistros analizados: {len(df)}")
    print(f"Columnas disponibles: {len(df.columns)}")
    print(f"Fecha inicial: {df['fecha'].min()}")
    print(f"Fecha final: {df['fecha'].max()}")

    generate_statistics(df)
    revenue_evolution(df)
    revenue_distribution(df)
    weekday_analysis(df)
    promotion_analysis(df)
    temperature_analysis(df)
    correlation_analysis(df)

    print("\nANALISIS EXPLORATORIO FINALIZADO")
    print(f"Reportes generados en: {REPORTS_PATH}")


if __name__ == "__main__":
    main()
