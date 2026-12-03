
import pandas as pd
from datetime import date
import numpy as np
from pathlib import Path

# Catálogo de productos
PRODUCTS = [
    {
        "id_producto": "P-101",
        "nombre": "Agua embotellada",
        "categoria": "Bebidas",
        "precio_unitario": 12.00,
        "demanda_base": 90
    },
    {
        "id_producto": "P-102",
        "nombre": "Refresco",
        "categoria": "Bebidas",
        "precio_unitario": 18.50,
        "demanda_base": 110
    },
    {
        "id_producto": "P-103",
        "nombre": "Jugo",
        "categoria": "Bebidas",
        "precio_unitario": 16.00,
        "demanda_base": 65
    },
    {
        "id_producto": "P-104",
        "nombre": "Papas fritas",
        "categoria": "Botanas",
        "precio_unitario": 17.00,
        "demanda_base": 85
    },
    {
        "id_producto": "P-105",
        "nombre": "Galletas",
        "categoria": "Botanas",
        "precio_unitario": 14.50,
        "demanda_base": 75
    },
    {
        "id_producto": "P-106",
        "nombre": "Chocolate",
        "categoria": "Dulces",
        "precio_unitario": 22.00,
        "demanda_base": 55
    },
    {
        "id_producto": "P-107",
        "nombre": "Caramelos",
        "categoria": "Dulces",
        "precio_unitario": 8.00,
        "demanda_base": 100
    },
    {
        "id_producto": "P-108",
        "nombre": "Pan de caja",
        "categoria": "Alimentos",
        "precio_unitario": 38.00,
        "demanda_base": 45
    },
    {
        "id_producto": "P-109",
        "nombre": "Cereal",
        "categoria": "Alimentos",
        "precio_unitario": 52.00,
        "demanda_base": 35
    },
    {
        "id_producto": "P-110",
        "nombre": "Barras de granola",
        "categoria": "Alimentos",
        "precio_unitario": 25.00,
        "demanda_base": 50
    }
]

# Configuración del conjunto de datos
START_DATE = "2025-01-01"
END_DATE = "2025-12-31"

def generate_base_records():
    """Genera un registro por producto y día."""

    dates = pd.date_range(
        start=START_DATE,
        end=END_DATE,
        freq="D"
    )

    records = []

    for product in PRODUCTS:
        for current_date in dates:
            records.append({
                "fecha": current_date.strftime("%Y-%m-%d"),
                "id_producto": product["id_producto"],
                "categoria": product["categoria"],
                "precio_unitario": product["precio_unitario"],
                "promocion_activa": 0,
                "dia_semana": current_date.day_name(),
                "temperatura_media": 0.0,
                "ventas_unidades": 0
            })

    return pd.DataFrame(records)

def apply_sales_patterns(df):
    """Asigna promociones, temperaturas y ventas simuladas."""

    rng = np.random.default_rng(42)

    # Convertimos las fechas a formato datetime para calcular variables temporales
    dates = pd.to_datetime(df["fecha"])

    # Traducimos los días de la semana al español
    weekday_names = {
        0: "Lunes",
        1: "Martes",
        2: "Miércoles",
        3: "Jueves",
        4: "Viernes",
        5: "Sábado",
        6: "Domingo"
    }

    df["dia_semana"] = dates.dt.dayofweek.map(weekday_names)

    # Generamos una temperatura por día, compartida por todos los productos
    unique_dates = dates.drop_duplicates()
    day_of_year = unique_dates.dt.day_of_year

    seasonal_temperature = 22 + 5 * np.sin(
        2 * np.pi * (day_of_year - 80) / 365
    )

    daily_temperatures = (
        seasonal_temperature
        + rng.normal(0, 1.5, size=len(unique_dates))
    )

    temperature_map = dict(zip(unique_dates, daily_temperatures))

    df["temperatura_media"] = dates.map(temperature_map).round(1)

    # Generamos promociones aleatorias con una probabilidad del 12%
    df["promocion_activa"] = rng.binomial(
        1, 0.12, size=len(df)
    )

    # Obtenemos la demanda base de cada producto
    demand_map = {
        product["id_producto"]: product["demanda_base"]
        for product in PRODUCTS
    }

    base_demand = df["id_producto"].map(demand_map).to_numpy()

    # Factor según el día de la semana
    weekday_factors = {
        0: 1.00,
        1: 1.00,
        2: 1.05,
        3: 1.08,
        4: 1.20,
        5: 1.35,
        6: 1.25
    }

    weekday_factor = (
        dates.dt.dayofweek.map(weekday_factors).to_numpy()
    )

    # Factor de promoción: 30% más de demanda
    promotion_factor = np.where(
        df["promocion_activa"].to_numpy() == 1,
        1.30,
        1.00
    )

    # Influencia de la temperatura según la categoría
    temperature_difference = (
        df["temperatura_media"].to_numpy() - 22
    )

    temperature_factor = np.where(
        df["categoria"].to_numpy() == "Bebidas",
        1 + temperature_difference * 0.018,
        np.where(
            df["categoria"].to_numpy() == "Dulces",
            1 - temperature_difference * 0.008,
            1.0
        )
    )

    # Variación estacional moderada
    seasonal_factor = 1 + 0.08 * np.sin(
        2 * np.pi * (dates.dt.day_of_year.to_numpy() - 1) / 365
    )

    # Variación aleatoria para simular cambios naturales en la demanda
    random_factor = rng.normal(1.0, 0.12, size=len(df))
    random_factor = np.clip(random_factor, 0.65, 1.40)

    # Calculamos las unidades vendidas
    expected_sales = (
        base_demand
        * weekday_factor
        * promotion_factor
        * temperature_factor
        * seasonal_factor
        * random_factor
    )

    df["ventas_unidades"] = np.maximum(
        0,
        np.rint(expected_sales)
    ).astype(int)

    return df

def inject_data_errors(df):
    """Introduce errores controlados en una copia del dataset."""

    corrupted_df = df.copy()

    rng = np.random.default_rng(2025)

    # Seleccionamos índices distintos para cada tipo de error
    indices = rng.permutation(corrupted_df.index)

    # 1. Valores nulos: 15 temperaturas y 15 cantidades
    null_temperature = indices[0:15]
    null_sales = indices[15:30]

    corrupted_df.loc[
        null_temperature, "temperatura_media"
    ] = np.nan

    corrupted_df.loc[
        null_sales, "ventas_unidades"
    ] = np.nan

    # 2. Precios negativos
    invalid_prices = indices[30:45]

    corrupted_df.loc[
        invalid_prices, "precio_unitario"
    ] = -10.0

    # 3. Cantidades negativas
    invalid_sales = indices[45:60]

    corrupted_df.loc[
        invalid_sales, "ventas_unidades"
    ] = -5

    # 4. Fechas con formatos diferentes
    inconsistent_dates = indices[60:90]

    corrupted_df.loc[
        inconsistent_dates, "fecha"
    ] = pd.to_datetime(
        corrupted_df.loc[inconsistent_dates, "fecha"]
    ).dt.strftime("%d/%m/%Y")

    # 5. Días de la semana incorrectos
    invalid_weekdays = indices[90:120]

    corrupted_df.loc[
        invalid_weekdays, "dia_semana"
    ] = "Día incorrecto"

    # 6. Agregar 20 registros duplicados
    duplicate_indices = rng.choice(
        corrupted_df.index,
        size=20,
        replace=False
    )

    duplicates = corrupted_df.loc[duplicate_indices]

    corrupted_df = pd.concat(
        [corrupted_df, duplicates],
        ignore_index=True
    )

    return corrupted_df

if __name__ == "__main__":
    df = generate_base_records()
    df = apply_sales_patterns(df)

    print("Primeros registros:")
    print(df.head())

    print("\nInformación del conjunto:")
    print(df.info())

    print("\nTotal de registros:", len(df))
    print("Productos:", df["id_producto"].nunique())
    print("Fechas:", df["fecha"].nunique())

    print("\nEstadísticas de ventas:")
    print(df["ventas_unidades"].describe())
    
    print("\nPromociones:")
    print(df["promocion_activa"].value_counts())
    
    print("\nTemperatura:")
    print(df["temperatura_media"].describe())
    
    print("\nVentas promedio por categoría:")
    print(df.groupby("categoria")["ventas_unidades"].mean())

    # Directorio raíz del proyecto
    PROJECT_ROOT = Path(__file__).resolve().parents[2]

    # Ruta de salida
    OUTPUT_PATH = PROJECT_ROOT / "data" / "raw" / "sales_raw.csv"

    # Crear directorio si no existe
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Exportar datos
    raw_df = inject_data_errors(df)

    raw_df.to_csv(
        OUTPUT_PATH,
        index=False,
        encoding="utf-8"
    )

    print("\nDataset original con errores:")
    print("Total de registros:", len(raw_df))
    print("Valores nulos:", raw_df.isnull().sum().sum())
    print("Registros duplicados:", raw_df.duplicated().sum())

    print(f"\nDataset guardado en: {OUTPUT_PATH}")