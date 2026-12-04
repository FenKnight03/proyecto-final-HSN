# proyecto-final-HSC

# Sistema de Análisis y Predicción de Ventas con machine learning

## 1. Descripción general

Este proyecto consiste en diseñar un sistema que analice datos de ventas por medio de archivos CSV,
realice una limpieza de los datos y los utilice para crear predicciones acertadas mediante algoritmos
de aprendizaje automatico.

## 2. Estructura del proyecto

proyecto-final-HSN/
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── reports/
│
├── docs/
│   ├── arquitectura/
│   └── evidencia/
│
├── src/
│   ├── dashboard/
│   ├── data-process/
│   └── machine-learning/
│
├── tests/
│
├── .gitignore
├── README.md
└── requirements.txt

## 3. Módulos

- **Procesamiento de datos:** importación, limpieza, validación y transformación de los datos de ventas.
- **Dashboard:** visualización de indicadores y estadísticas de ventas.
- **Aprendizaje automático:** entrenamiento, evaluación y selección de modelos para la predicción de ingresos.
- **Despliegue:** configuración de docker, contenedores y servicios para ejecutar la aplicación.

## 4. Tecnologías

- Python
- Pandas
- Streamlit
- Plotly
- Scikit-learn
- FastAPI
- Docker y Docker Compose
- Git y GitHub

## 5. Ejecución local con Docker Compose

El proyecto se ejecuta localmente como dos servicios: `dashboard` (Streamlit) y `api` (FastAPI). Se requiere Docker Desktop con Docker Compose.

Desde la raíz del repositorio:

```powershell
docker compose config
docker compose up -d --build
docker compose ps
```

Abre el dashboard en <http://localhost:8501>. La API solo se expone dentro de la red de Compose como `http://api:8000`.

Para comprobar los servicios desde el contenedor del dashboard:

```powershell
docker compose exec dashboard python -c "import urllib.request; print(urllib.request.urlopen('http://api:8000/health').read().decode()); print(urllib.request.urlopen('http://api:8000/sales/summary').read().decode())"
```

Para solicitar una predicción:

```powershell
docker compose exec dashboard python -c "import json, urllib.request; payload=json.dumps({'fecha':'2026-01-10','promociones_activas':3,'temperatura_media':24.0}).encode(); req=urllib.request.Request('http://api:8000/predict', data=payload, headers={'Content-Type':'application/json'}, method='POST'); print(urllib.request.urlopen(req).read().decode())"
```

Para presentar la importación de un CSV raw, elige **Análisis de ventas** y luego **Importar CSV raw** en el panel del dashboard. El archivo cargado se limpia en memoria; no reemplaza los CSV de prueba.

Para detener y retirar contenedores y red (las imágenes construidas y los archivos del proyecto permanecen):

```powershell
docker compose down
```

`docker compose up -d --build` realiza un despliegue local reproducible. Publicar la aplicación en un servidor o nube requiere un destino de hosting y configuración adicional; hacer push del código a GitHub, por sí solo, no publica el servicio.

## 6. Problemas encontrados y soluciones

- El dashboard debe llamar a la API mediante `PREDICTION_API_URL=http://api:8000` dentro de Compose.
- La imagen de API incluye `models/` para que los endpoints de salud y predicción encuentren el modelo y sus metadatos.
- Compose espera a que el healthcheck de la API pase antes de iniciar el dashboard.
