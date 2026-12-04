
import os

import requests
import streamlit as st


# CONFIGURACIÓN DE LA API

API_URL = os.getenv(
    "PREDICTION_API_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

REQUEST_TIMEOUT = 10


# COMUNICACIÓN CON FASTAPI

def api_request(method, endpoint, payload=None):

    try:

        response = requests.request(
            method=method,
            url=f"{API_URL}{endpoint}",
            json=payload,
            timeout=REQUEST_TIMEOUT
        )

    except requests.exceptions.Timeout as error:

        raise RuntimeError(
            "El servicio de prediccion tardo demasiado en responder."
        ) from error

    except requests.exceptions.ConnectionError as error:

        raise RuntimeError(
            "No se pudo conectar con el servicio de prediccion."
        ) from error

    except requests.exceptions.RequestException as error:

        raise RuntimeError(
            "Ocurrio un error de comunicacion con la API."
        ) from error

    try:

        data = response.json()

    except ValueError as error:

        raise RuntimeError(
            "La API devolvio una respuesta no valida."
        ) from error

    if not response.ok:

        detail = data.get(
            "detail",
            "Error desconocido del servicio."
        ) if isinstance(data, dict) else data

        if isinstance(detail, list):

            detail = "; ".join(
                str(item.get("msg", "Dato invalido"))
                for item in detail
            )

        raise RuntimeError(
            f"Error HTTP {response.status_code}: {detail}"
        )

    return data


# CONSULTAR ESTADO DEL SERVICIO

def get_api_health():

    return api_request(
        "GET",
        "/health"
    )


# CONSULTAR INFORMACIÓN DEL MODELO

def get_model_info():

    return api_request(
        "GET",
        "/model-info"
    )


# SOLICITAR UNA PREDICCIÓN

def request_prediction(
    fecha,
    promociones_activas,
    temperatura_media
):

    payload = {
        "fecha": fecha.isoformat(),
        "promociones_activas": int(promociones_activas),
        "temperatura_media": float(temperatura_media)
    }

    return api_request(
        "POST",
        "/predict",
        payload
    )


# INTERFAZ DE PREDICCIÓN

def render_prediction(sales_df):

    st.header("Predicción de ingresos diarios")

    st.markdown(
        "Genera una estimación de ingresos mediante "
        "el modelo de Machine Learning seleccionado "
        "automáticamente durante el entrenamiento."
    )

    st.info(
        "El modelo permanece entrenado con datos sintéticos de 2025. "
        "Las fechas, promociones y temperaturas se toman del CSV importado; "
        "el archivo no reentrena ni recalibra el modelo. "
        "Por eso, esta estimación todavía refleja el patrón aprendido "
        "con los datos sintéticos."
    )

    # ESTADO DEL SERVICIO

    try:

        health = get_api_health()

        metadata = get_model_info()

    except RuntimeError as error:

        st.error(str(error))

        st.button("Reintentar conexión")

        return

    if not health.get("modelo_disponible", False):

        st.error(
            "El modelo de predicción no está disponible."
        )

        return

    st.success(
        "Servicio de predicción disponible."
    )

    # INFORMACIÓN DEL MODELO

    st.subheader("Modelo seleccionado")

    st.write(
        f"**Algoritmo:** {metadata['modelo']}"
    )

    st.write(
        f"**Criterio de selección:** "
        f"{metadata['criterio_seleccion']}"
    )

    st.write(
        f"**Registros de entrenamiento:** "
        f"{metadata['registros_entrenamiento']}"
    )

    st.write(
        f"**Periodo de entrenamiento:** "
        f"{metadata['fecha_inicio_entrenamiento']} al "
        f"{metadata['fecha_fin_entrenamiento']}"
    )

    # MÉTRICAS DE EVALUACIÓN

    metrics = metadata["metricas_prueba"]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "MAE",
        f"${metrics['MAE']:,.2f}"
    )

    col2.metric(
        "RMSE",
        f"${metrics['RMSE']:,.2f}"
    )

    col3.metric(
        "R²",
        f"{metrics['R2']:.4f}"
    )

    st.caption(
        "Métricas obtenidas con el conjunto de prueba "
        "del dataset histórico."
    )

    st.divider()

    # Los predictores se derivan exclusivamente de los registros importados.
    daily_inputs = sales_df.groupby("fecha", as_index=False).agg(
        ingreso_real=("ingreso_total", "sum"),
        promociones_activas=("promocion_activa", "sum"),
        temperatura_media=("temperatura_media", "mean"),
    ).sort_values("fecha")

    st.subheader("Estimar ingresos con el CSV importado")
    st.caption(
        "Selecciona un día presente en el archivo. La predicción usa la fecha, "
        "las promociones y la temperatura agregadas de ese día."
    )

    selected_date = st.selectbox(
        "Fecha del CSV",
        options=daily_inputs["fecha"].tolist(),
        format_func=lambda value: value.strftime("%Y-%m-%d"),
        key="prediction_csv_date",
    )
    selected_row = daily_inputs.loc[
        daily_inputs["fecha"] == selected_date
    ].iloc[0]

    feature_col1, feature_col2 = st.columns(2)
    feature_col1.metric(
        "Promociones en el CSV",
        int(selected_row["promociones_activas"]),
    )
    feature_col2.metric(
        "Temperatura media del CSV",
        f"{selected_row['temperatura_media']:.1f} °C",
    )

    submitted = st.button(
        "Predecir ingresos para esta fecha",
        key="predict_imported_date",
    )

    # RESULTADOS

    if submitted:

        try:

            with st.spinner("Generando predicción..."):

                result = request_prediction(
                    selected_date.date(),
                    int(selected_row["promociones_activas"]),
                    float(selected_row["temperatura_media"]),
                )

        except RuntimeError as error:

            st.error(str(error))

            return

        st.divider()

        st.subheader("Resultado para los datos importados")

        result_col1, result_col2 = st.columns(2)
        result_col1.metric(
            "Ingreso predicho",
            f"${result['ingreso_predicho']:,.2f}"
        )
        result_col2.metric(
            "Ingreso observado en el CSV",
            f"${selected_row['ingreso_real']:,.2f}"
        )

        st.write(
            f"**Fecha:** {result['fecha']}"
        )

        st.write(
            f"**Modelo utilizado:** {result['modelo']}"
        )

        for warning in result["advertencias"]:

            st.warning(warning)

        st.caption(
            "La predicción es una estimación estadística "
            "y no garantiza los ingresos reales."
        )
