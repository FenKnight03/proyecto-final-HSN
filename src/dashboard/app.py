
import hashlib
from io import BytesIO

import streamlit as st

from data_loader import load_uploaded_sales_data
from metrics import calculate_kpis
from prediction import render_prediction
from visualizations import (
    revenue_over_time,
    revenue_by_month,
    revenue_by_category,
    promotion_analysis,
    top_products,
    sales_heatmap,
)


# CONFIGURACIÓN DE LA PÁGINA

st.set_page_config(
    page_title="Análisis y predicción de ventas",
    page_icon="📊",
    layout="wide"
)

# El CSV importado es obligatorio para acceder a cualquiera de las secciones.
st.sidebar.header("Datos de ventas")
uploaded_file = st.sidebar.file_uploader(
    "Importa tu CSV de ventas",
    type=["csv"],
    help=(
        "El CSV debe incluir fecha, id_producto, categoria, precio_unitario, "
        "promocion_activa, dia_semana, temperatura_media y ventas_unidades. "
        "Se aceptan fechas YYYY-MM-DD y DD/MM/YYYY."
    ),
)

if uploaded_file is None:
    st.title("Análisis y predicción de ventas")
    st.info("Importa un CSV de ventas desde el panel lateral para comenzar.")
    st.stop()

try:
    uploaded_bytes = uploaded_file.getvalue()
    upload_key = hashlib.sha256(uploaded_bytes).hexdigest()
    if st.session_state.get("uploaded_sales_key") != upload_key:
        df, quality_report = load_uploaded_sales_data(
            BytesIO(uploaded_bytes)
        )
        st.session_state["uploaded_sales_key"] = upload_key
        st.session_state["uploaded_sales_df"] = df
        st.session_state["uploaded_sales_report"] = quality_report

    df = st.session_state["uploaded_sales_df"]
    quality_report = st.session_state["uploaded_sales_report"]
except (ImportError, ValueError) as error:
    st.error(f"No se pudo importar el archivo: {error}")
    st.stop()

if df.empty:
    st.warning("El CSV importado no contiene registros de ventas.")
    st.stop()

st.sidebar.caption(
    f"{uploaded_file.name} · "
    f"{quality_report['estado_inicial']['registros']:,} filas recibidas · "
    f"{len(df):,} filas después de limpiar"
)
with st.sidebar.expander("Ver resumen de limpieza"):
    st.json(quality_report["acciones"])

# NAVEGACIÓN DEL SISTEMA

st.sidebar.header("Navegación")

section = st.sidebar.radio(
    "Selecciona una sección",
    [
        "Análisis de ventas",
        "Predicción de ingresos"
    ]
)

if section == "Predicción de ingresos":

    render_prediction(df)

    st.stop()
st.title("Dashboard de análisis de ventas")

st.markdown(
    "Sistema de análisis y visualización de información comercial."
)


st.caption(f"Fuente: {uploaded_file.name}. El archivo se procesa en memoria.")

if df.empty:
    st.warning("El archivo no contiene registros.")
    st.stop()


# FILTROS INTERACTIVOS

st.sidebar.header("Filtros de análisis")

min_date = df["fecha"].min().date()
max_date = df["fecha"].max().date()

date_range = st.sidebar.date_input(
    "Periodo de análisis",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

categories = sorted(df["categoria"].unique())

selected_categories = st.sidebar.multiselect(
    "Categorías",
    options=categories,
    default=categories
)

products = sorted(df["id_producto"].unique())

selected_products = st.sidebar.multiselect(
    "Productos",
    options=products,
    default=products
)

if len(date_range) != 2:
    st.info("Selecciona una fecha inicial y una fecha final.")
    st.stop()

start_date, end_date = date_range


# APLICACIÓN DE FILTROS

filtered_df = df[
    (df["fecha"].dt.date >= start_date)
    & (df["fecha"].dt.date <= end_date)
    & (df["categoria"].isin(selected_categories))
    & (df["id_producto"].isin(selected_products))
].copy()

st.sidebar.write(
    f"Registros seleccionados: {len(filtered_df)}"
)

if filtered_df.empty:
    st.warning("No existen registros para los filtros seleccionados.")
    st.stop()


# INDICADORES CLAVE

st.header("Indicadores principales")

kpis = calculate_kpis(filtered_df)

col1, col2, col3 = st.columns(3)

col1.metric(
    "Ingresos totales",
    f"${kpis['ingresos_totales']:,.2f}"
)

col2.metric(
    "Unidades vendidas",
    f"{kpis['unidades_vendidas']:,}"
)

col3.metric(
    "Productos analizados",
    kpis["productos_analizados"]
)

col4, col5, col6 = st.columns(3)

col4.metric(
    "Ingreso promedio diario",
    f"${kpis['ingreso_promedio_diario']:,.2f}"
)

col5.metric(
    "Precio unitario promedio",
    f"${kpis['precio_promedio_unidad']:,.2f}"
)

col6.metric(
    "Ingresos con promoción",
    f"${kpis['ingresos_con_promocion']:,.2f}"
)

st.divider()


# VISUALIZACIONES

st.header("Análisis gráfico")

chart1, chart2 = st.columns(2)

with chart1:
    st.plotly_chart(
        revenue_over_time(filtered_df),
        width="stretch"
    )

with chart2:
    st.plotly_chart(
        revenue_by_month(filtered_df),
        width="stretch"
    )

chart3, chart4 = st.columns(2)

with chart3:
    st.plotly_chart(
        revenue_by_category(filtered_df),
        width="stretch"
    )

with chart4:
    st.plotly_chart(
        promotion_analysis(filtered_df),
        width="stretch"
    )

chart5, chart6 = st.columns(2)

with chart5:
    st.plotly_chart(
        top_products(filtered_df),
        width="stretch"
    )

with chart6:
    st.plotly_chart(
        sales_heatmap(filtered_df),
        width="stretch"
    )

st.divider()


# TABLA DE DATOS

st.header("Registros de ventas")

st.dataframe(
    filtered_df,
    width="stretch",
    hide_index=True
)


# EXPORTACIÓN DE REPORTES

st.header("Descargar reportes")

csv_data = filtered_df.to_csv(
    index=False
).encode("utf-8-sig")

excel_buffer = BytesIO()

filtered_df.to_excel(
    excel_buffer,
    index=False,
    engine="openpyxl"
)

download1, download2 = st.columns(2)

with download1:
    st.download_button(
        label="Descargar reporte CSV",
        data=csv_data,
        file_name="reporte_ventas.csv",
        mime="text/csv"
    )

with download2:
    st.download_button(
        label="Descargar reporte Excel",
        data=excel_buffer.getvalue(),
        file_name="reporte_ventas.xlsx",
        mime=(
            "application/vnd.openxmlformats-"
            "officedocument.spreadsheetml.sheet"
        )
    )
