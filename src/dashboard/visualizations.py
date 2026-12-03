
import pandas as pd
import plotly.express as px


def revenue_over_time(df):
    """Ingresos diarios."""

    daily = (
        df.groupby("fecha", as_index=False)["ingreso_total"]
        .sum()
    )

    return px.line(
        daily,
        x="fecha",
        y="ingreso_total",
        title="Evolución diaria de ingresos",
        markers=True,
        labels={
            "fecha": "Fecha",
            "ingreso_total": "Ingresos ($)"
        }
    )


def revenue_by_month(df):
    """Ingresos agrupados por mes."""

    monthly = df.copy()
    monthly["mes"] = monthly["fecha"].dt.strftime("%Y-%m")

    monthly = (
        monthly.groupby("mes", as_index=False)["ingreso_total"]
        .sum()
    )

    return px.bar(
        monthly,
        x="mes",
        y="ingreso_total",
        title="Ingresos por mes",
        labels={
            "mes": "Mes",
            "ingreso_total": "Ingresos ($)"
        }
    )


def revenue_by_category(df):
    """Distribución de ingresos por categoría."""

    category = (
        df.groupby("categoria", as_index=False)["ingreso_total"]
        .sum()
    )

    return px.pie(
        category,
        names="categoria",
        values="ingreso_total",
        title="Ingresos por categoría",
        hole=0.4
    )


def promotion_analysis(df):
    """Comparación de ingresos con y sin promoción."""

    promotion = df.copy()

    promotion["tipo_promocion"] = promotion[
        "promocion_activa"
    ].map({
        0: "Sin promoción",
        1: "Con promoción"
    })

    result = (
        promotion.groupby(
            "tipo_promocion",
            as_index=False
        )["ingreso_total"].sum()
    )

    return px.bar(
        result,
        x="tipo_promocion",
        y="ingreso_total",
        title="Ingresos según promociones",
        labels={
            "tipo_promocion": "Tipo de promoción",
            "ingreso_total": "Ingresos ($)"
        }
    )


def top_products(df):
    """Productos con más unidades vendidas."""

    products = (
        df.groupby("id_producto", as_index=False)
        ["ventas_unidades"].sum()
        .sort_values("ventas_unidades", ascending=False)
    )

    return px.bar(
        products,
        x="ventas_unidades",
        y="id_producto",
        orientation="h",
        title="Productos más vendidos",
        labels={
            "id_producto": "Producto",
            "ventas_unidades": "Unidades vendidas"
        }
    )


def sales_heatmap(df):
    """Mapa de calor por día de la semana y mes."""

    heatmap = df.copy()

    heatmap["mes"] = heatmap["fecha"].dt.strftime("%Y-%m")

    weekdays = [
        "Lunes",
        "Martes",
        "Miercoles",
        "Jueves",
        "Viernes",
        "Sabado",
        "Domingo"
    ]

    heatmap["dia_semana"] = (
        heatmap["fecha"].dt.dayofweek.map(
            lambda day: weekdays[day]
        )
    )

    pivot = heatmap.pivot_table(
        index="dia_semana",
        columns="mes",
        values="ventas_unidades",
        aggfunc="sum",
        fill_value=0
    )

    pivot = pivot.reindex(weekdays)

    return px.imshow(
        pivot,
        labels={
            "x": "Mes",
            "y": "Día de la semana",
            "color": "Unidades vendidas"
        },
        title="Comportamiento de ventas",
        aspect="auto"
    )
