# Bitácora: procesamiento de datos y despliegue local

**Fecha:** 2026-12-04  
**Rama:** `feature/docker-deployment`  
**Propósito:** registrar el flujo de datos, la integración entre el dashboard y la API de predicción, y las comprobaciones realizadas con Docker Compose.

## Resultado de esta sesión

El sistema puede levantarse localmente con dos servicios Docker Compose. La API pasó su healthcheck y contestó las consultas desde el contenedor del dashboard. En esta sesión se solicitó una predicción mediante `POST /predict` desde dicho contenedor y se recibió una respuesta válida:

```json
{
  "fecha": "2026-01-10",
  "promociones_activas": 3,
  "temperatura_media": 24.0,
  "ingreso_predicho": 19785.47,
  "modelo": "Linear Regression",
  "advertencias": []
}
```

También se abrió `http://localhost:8501`: la vista de análisis cargó 3,650 registros, mostró KPIs (incluido el ingreso total de $5,778,049.50), filtros, gráficos y tabla. La selección automatizada de “Predicción de ingresos” no activó el cambio de sección; por ello el endpoint está probado dentro de Compose, pero el formulario y resultado visual todavía necesitan confirmación manual en el navegador.

## Módulo de procesamiento

El punto de entrada es `src/data-process/process-data.py`. Como script, lee `data/raw/sales_raw.csv`; sus funciones también se reutilizan para limpiar CSVs cargados desde el dashboard sin escribirlos como nuevos archivos.

El módulo sigue este flujo:

1. Comprueba el esquema de ocho columnas requeridas y toma una fotografía inicial de tipos, nulos, duplicados, fechas y valores anómalos.
2. Elimina copias de filas completamente idénticas.
3. Convierte fechas `YYYY-MM-DD` o `DD/MM/YYYY` a fechas uniformes y recalcula `dia_semana` desde la fecha.
4. Convierte campos numéricos. Los precios negativos y nulos se recuperan con la mediana válida del mismo producto; ventas negativas se vuelven nulas y se imputan con la mediana de ventas del producto; temperaturas nulas se imputan con la mediana global.
5. Valida obligatoriedad, límites y ausencia de duplicados/nulos remanentes en los campos obligatorios.
6. Calcula `ingreso_total = precio_unitario × ventas_unidades` y construye una fila diaria por fecha.
7. Exporta los archivos de prueba y el reporte de calidad.

### Contratos de salida

- `data/processed/sales_clean.csv`: granularidad producto-fecha. Conserva las columnas raw normalizadas y añade `ingreso_total`; es la fuente de consulta del dashboard.
- `data/processed/sales_daily.csv`: una fila por fecha con `fecha`, `ingreso_total`, `unidades_totales`, `productos_registrados`, `promociones_activas`, `temperatura_media` y `dia_semana`; es la serie usada por el entrenamiento del modelo.
- `data/reports/data_quality_report.json`: compara la calidad inicial con la final y registra acciones de limpieza y resumen diario.

Los CSV que se suben por la interfaz se limpian en memoria, no reemplazan `sales_raw.csv` y no generan estos artefactos persistentes. Los archivos versionados son datos demostrativos; una fuente externa real debe respetar los encabezados esperados o requerirá un mapeo del esquema.

## Integración con dashboard, API y modelo

- `src/dashboard/app.py` presenta análisis de ventas y una sección de predicción. El análisis filtra datos por fechas, categorías y productos, presenta indicadores, gráficos y tabla, y permite exportar resultados.
- `src/dashboard/data_loader.py` carga los datos procesados por defecto o limpia un CSV subido en memoria.
- `src/dashboard/prediction.py` consulta la API usando `PREDICTION_API_URL`; muestra disponibilidad y métricas del modelo, envía fecha, promociones activas y temperatura, y presenta ingreso estimado y advertencias.
- `src/api/main.py` contiene en una sola instancia FastAPI las rutas `/`, `/health`, `/sales/summary`, `/model-info` y `POST /predict`. La consolidación evita perder rutas al sobrescribir la variable `app`.
- El módulo ML entrena con agregados diarios y el artefacto publicado por el proyecto. Importar un CSV en el dashboard no reentrena el modelo: la predicción continúa usando el modelo entrenado con los datos de prueba disponibles.

## Despliegue local con Docker Compose

`compose.yaml` coordina dos servicios:

| Servicio | Función | Acceso |
| --- | --- | --- |
| `dashboard` | Streamlit, presentación y solicitudes desde la interfaz | Puerto del host `8501` |
| `api` | FastAPI, consulta de resumen y predicción ML | Puerto `8000` dentro de la red Compose; DNS interno `api` |

El dashboard recibe `PREDICTION_API_URL=http://api:8000`. La API lleva un healthcheck y el dashboard espera a que esté saludable antes de iniciar. `dockerfile.api` copia los artefactos `models/` a la imagen. Ambos servicios montan `./data` en `/app/data`; para el API el volumen es de solo lectura. El dashboard publica `8501:8501`; el API solo se expone en la red privada de Compose.

Comandos habituales desde la raíz:

```powershell
docker compose config
docker compose up -d --build
docker compose ps
```

Dashboard: `http://localhost:8501`. La API se consulta internamente como `http://api:8000`; dentro del contenedor dashboard `localhost` señalaría al dashboard mismo, no al servicio API.

Smoke test de predicción confirmado en esta sesión:

```powershell
docker compose exec dashboard python -c "import json, urllib.request; payload=json.dumps({'fecha':'2026-01-10','promociones_activas':3,'temperatura_media':24.0}).encode(); request=urllib.request.Request('http://api:8000/predict', data=payload, headers={'Content-Type':'application/json'}, method='POST'); print(urllib.request.urlopen(request, timeout=15).read().decode())"
```

Antes de esta prueba también se verificaron el estado `/health` y el resumen `/sales/summary` desde dashboard. Compose permanece levantado para permitir una revisión manual de la UI. `docker compose down` retira los contenedores y la red, pero conserva las imágenes y los archivos del proyecto.

## Qué significa “despliegue” en este entregable

El proyecto ya tiene un despliegue **local** reproducible para una demostración: los servicios se construyen y ejecutan en Docker Desktop y se comunican por la red privada de Compose. El usuario puede abrir el dashboard en su máquina.

Esto no publica una aplicación accesible por Internet. No hay un host remoto, dominio, TLS, registro remoto de imágenes ni automatización CI/CD configurados. Hacer `push` a una rama de GitHub solo actualiza el repositorio; no despliega los contenedores por sí mismo. Para la presentación local, basta con tener Docker Desktop activo y ejecutar `docker compose up -d --build`.

## Próximas comprobaciones y foco

1. Desde el navegador, cambiar a “Predicción de ingresos”, confirmar estado/métricas del modelo y enviar el formulario; registrar el resultado visible.
2. Probar la carga de un CSV externo representativo, incluyendo un esquema válido y al menos un error de esquema, para verificar feedback de UI.
3. Revisar casos límite del procesamiento (producto sin ningún precio/venta válida, temperatura totalmente nula, fechas inválidas) y decidir si los rechazos actuales son los mensajes esperados.
4. Ejecutar una revisión funcional repetible del análisis, API y predicción en el entorno Docker. Actualmente no hay suite de archivos en `tests/`.
5. Integrar la rama `feature/docker-deployment` en `main` según el flujo acordado y confirmar la rama que se usará para entregar. El estado de Git al escribir esta nota se registra aparte; no se hizo push ni publicación remota en esta sesión.

## Historial de Git observado

Al inicio de esta documentación, `feature/docker-deployment` estaba en `c2200c3` (`docs: document local Docker deployment`) y `origin/feature/docker-deployment` en `aded6b7`. Esta bitácora y la actualización del estado del sistema quedan como cambios de documentación locales; deben revisarse y confirmarse mediante un commit antes de integrar la rama. La rama `main` no fue modificada ni se hizo push.
