
from pathlib import Path
import json
import joblib
import sklearn

import pandas as pd
import plotly.express as px

from sklearn.base import clone
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import (
    RandomForestRegressor,
    HistGradientBoostingRegressor
)
from sklearn.model_selection import (
    TimeSeriesSplit,
    cross_validate
)
from sklearn.metrics import (
    mean_absolute_error,
    root_mean_squared_error,
    r2_score
)

from preprocessing import (
    load_daily_data,
    prepare_dataset,
    split_dataset,
    FEATURE_COLUMNS,
    TARGET_COLUMN
)


# RUTAS DEL PROYECTO

PROJECT_ROOT = Path(__file__).resolve().parents[2]

REPORTS_PATH = (
    PROJECT_ROOT / "data" / "reports" / "machine-learning"
)

REPORTS_PATH.mkdir(parents=True, exist_ok=True)
MODELS_PATH = PROJECT_ROOT / "models"

MODELS_PATH.mkdir(parents=True, exist_ok=True)


# CONFIGURACIÓN

RANDOM_STATE = 42

N_SPLITS = 5


# DEFINICIÓN DE MODELOS

def get_models():
    return {
        "Linear Regression": LinearRegression(),

        "Random Forest": RandomForestRegressor(
            n_estimators=200,
            max_depth=8,
            min_samples_leaf=3,
            random_state=RANDOM_STATE,
            n_jobs=-1
        ),

        "HistGradientBoosting": HistGradientBoostingRegressor(
            max_iter=200,
            learning_rate=0.05,
            max_depth=5,
            min_samples_leaf=10,
            early_stopping=False,
            random_state=RANDOM_STATE
        ),

        "Dummy Regressor": DummyRegressor(
            strategy="mean"
        )
    }


# VALIDACIÓN CRUZADA TEMPORAL

def compare_models(models, X_train, y_train):

    time_split = TimeSeriesSplit(
        n_splits=N_SPLITS
    )

    scoring = {
        "mae": "neg_mean_absolute_error",
        "rmse": "neg_root_mean_squared_error",
        "r2": "r2"
    }

    results = []

    for name, model in models.items():

        print(f"\nEvaluando modelo: {name}")

        scores = cross_validate(
            model,
            X_train,
            y_train,
            cv=time_split,
            scoring=scoring,
            n_jobs=1,
            error_score="raise"
        )

        result = {
            "modelo": name,
            "MAE": -scores["test_mae"].mean(),
            "RMSE": -scores["test_rmse"].mean(),
            "R2": scores["test_r2"].mean(),
            "MAE_std": scores["test_mae"].std()
        }

        results.append(result)

        print(f"MAE: {result['MAE']:.4f}")
        print(f"RMSE: {result['RMSE']:.4f}")
        print(f"R2: {result['R2']:.4f}")

    results_df = pd.DataFrame(results)

    results_df = results_df.sort_values(
        "MAE"
    ).reset_index(drop=True)

    return results_df


# SELECCIÓN AUTOMÁTICA DEL MODELO

def select_best_model(results_df, models):

    candidates = results_df[
        results_df["modelo"] != "Dummy Regressor"
    ]

    best_result = candidates.loc[
        candidates["MAE"].idxmin()
    ]

    best_name = best_result["modelo"]

    best_model = clone(models[best_name])

    return best_name, best_model


# EVALUACIÓN FINAL

def evaluate_model(model, X_test, y_test):

    predictions = model.predict(X_test)

    metrics = {
        "MAE": mean_absolute_error(
            y_test, predictions
        ),

        "RMSE": root_mean_squared_error(
            y_test, predictions
        ),

        "R2": r2_score(
            y_test, predictions
        )
    }

    return metrics, predictions


# EXPORTACIÓN DE MÉTRICAS

def export_results(results_df, final_results):

    results_df.to_csv(
        REPORTS_PATH / "comparacion_modelos.csv",
        index=False,
        encoding="utf-8-sig"
    )

    final_results.to_csv(
        REPORTS_PATH / "evaluacion_final.csv",
        index=False,
        encoding="utf-8-sig"
    )


# GRÁFICA COMPARATIVA

def generate_comparison_chart(results_df):

    fig = px.bar(
        results_df,
        x="modelo",
        y=["MAE", "RMSE"],
        barmode="group",
        title="Comparacion de modelos de Machine Learning",
        labels={
            "modelo": "Modelo",
            "value": "Error promedio",
            "variable": "Metrica"
        }
    )

    fig.write_html(
        REPORTS_PATH / "comparacion_modelos.html",
        include_plotlyjs="directory"
    )


# GRÁFICA DE VALORES REALES Y PREDICCIONES

def generate_prediction_chart(
    dates, y_test, predictions
):

    prediction_df = pd.DataFrame({
        "fecha": dates.to_numpy(),
        "ingreso_real": y_test.to_numpy(),
        "ingreso_predicho": predictions
    })

    prediction_df["error_absoluto"] = (
        prediction_df["ingreso_real"]
        - prediction_df["ingreso_predicho"]
    ).abs()

    prediction_df.to_csv(
        REPORTS_PATH / "predicciones_prueba.csv",
        index=False,
        encoding="utf-8-sig"
    )

    fig = px.line(
        prediction_df,
        x="fecha",
        y=["ingreso_real", "ingreso_predicho"],
        title="Ingresos reales contra ingresos predichos",
        labels={
            "fecha": "Fecha",
            "value": "Ingresos",
            "variable": "Serie"
        }
    )

    fig.write_html(
        REPORTS_PATH / "predicciones_prueba.html",
        include_plotlyjs="directory"
    )


# EJECUCIÓN PRINCIPAL

def main():

    print("INICIANDO ENTRENAMIENTO DE MODELOS")

    df = load_daily_data()

    X, y = prepare_dataset(df)

    X_train, X_test, y_train, y_test = split_dataset(
        X, y
    )

    print(f"\nRegistros de entrenamiento: {len(X_train)}")
    print(f"Registros de prueba: {len(X_test)}")

    models = get_models()

    results_df = compare_models(
        models,
        X_train,
        y_train
    )

    print("\nCOMPARACION DE MODELOS")
    print(results_df.round(4).to_string(index=False))

    best_name, best_model = select_best_model(
        results_df,
        models
    )

    print(f"\nMEJOR MODELO SELECCIONADO: {best_name}")

    best_model.fit(X_train, y_train)

    metrics, predictions = evaluate_model(
        best_model,
        X_test,
        y_test
    )

    print("\nEVALUACION FINAL DEL MODELO")

    for name, value in metrics.items():
        print(f"{name}: {value:.4f}")

    # Evaluación del modelo de referencia

    baseline = clone(models["Dummy Regressor"])

    baseline.fit(X_train, y_train)

    baseline_metrics, _ = evaluate_model(
        baseline,
        X_test,
        y_test
    )

    print("\nEVALUACION DEL MODELO DE REFERENCIA")

    for name, value in baseline_metrics.items():
        print(f"{name}: {value:.4f}")

    final_results = pd.DataFrame([
        {
            "modelo": best_name,
            **metrics
        },
        {
            "modelo": "Dummy Regressor",
            **baseline_metrics
        }
    ])

    export_results(
        results_df,
        final_results
    )

    generate_comparison_chart(results_df)

    generate_prediction_chart(
        df.loc[X_test.index, "fecha"],
        y_test,
        predictions
    )
    
    save_model(
    best_model,
    best_name,
    metrics,
    df.loc[X_train.index, "fecha"]
)

    print("\nENTRENAMIENTO FINALIZADO")
    print(f"Reportes generados en: {REPORTS_PATH}")


# ALMACENAMIENTO DEL MODELO

def save_model(best_model, best_name, metrics, training_dates):

    model_path = MODELS_PATH / "best_model.joblib"

    joblib.dump(best_model, model_path)

    metadata = {
        "modelo": best_name,
        "tipo": "regresion",
        "variable_objetivo": TARGET_COLUMN,
        "variables_predictoras": FEATURE_COLUMNS,
        "criterio_seleccion": "Menor MAE en validacion temporal",
        "dataset": "sales_daily.csv",
        "registros_entrenamiento": len(training_dates),
        "fecha_inicio_entrenamiento": str(
            training_dates.min().date()
        ),
        "fecha_fin_entrenamiento": str(
            training_dates.max().date()
        ),
        "version_scikit_learn": sklearn.__version__,
        "version_joblib": joblib.__version__,
        "metricas_prueba": {
            name: float(value)
            for name, value in metrics.items()
        }
    }

    metadata_path = MODELS_PATH / "model_metadata.json"

    with open(metadata_path, "w", encoding="utf-8") as file:
        json.dump(
            metadata,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\nMODELO ALMACENADO CORRECTAMENTE")
    print(f"Modelo: {model_path}")
    print(f"Metadatos: {metadata_path}")


if __name__ == "__main__":
    main()
