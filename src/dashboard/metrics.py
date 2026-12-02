
def calculate_kpis(df):
    """
    Calcula los indicadores principales del análisis de ventas.
    """

    total_revenue = df["ingreso_total"].sum()

    total_units = df["ventas_unidades"].sum()

    total_products = df["id_producto"].nunique()

    total_days = df["fecha"].dt.date.nunique()

    average_daily_revenue = (
        total_revenue / total_days if total_days > 0 else 0
    )

    average_unit_price = df["precio_unitario"].mean()

    promotional_revenue = df.loc[
        df["promocion_activa"] == 1,
        "ingreso_total"
    ].sum()

    return {
        "ingresos_totales": total_revenue,
        "unidades_vendidas": total_units,
        "productos_analizados": total_products,
        "ingreso_promedio_diario": average_daily_revenue,
        "precio_promedio_unidad": average_unit_price,
        "ingresos_con_promocion": promotional_revenue
    }
