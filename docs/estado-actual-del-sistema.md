# Estado actual del sistema

**Fecha de revisión:** 2026-12-04  
**Rama revisada:** `feature/docker-deployment`  
**Commit base revisado:** `aded6b7` (`corrigiendo errores de merge, se agregan otra vez los endpoints de data processing y se consolidan las rutas de ventas y predicción en una sola app FastAPI`)

## Resumen ejecutivo

El proyecto ya tiene una aplicación Streamlit para consultar ventas, importar y limpiar un CSV raw en memoria y solicitar predicciones diarias mediante una API REST. `src/api/main.py` reúne los endpoints de resumen de ventas y de predicción en una sola app FastAPI. También contiene los artefactos del modelo y configuración de dos servicios Docker Compose. La configuración fue construida y ejecutada localmente con éxito según la evidencia recibida.

La configuración resultante pasa `docker compose config`; `docker compose up -d --build` construyó ambas imágenes, dejó la API `Healthy` e inició el dashboard. Desde el contenedor dashboard respondieron correctamente `/health` y `/sales/summary`, con 3,650 registros y $5,778,049.50 de ingresos. En esta sesión también respondió `POST /predict` desde el contenedor dashboard con una predicción de $19,785.47 y sin advertencias. La página principal del dashboard cargó los datos procesados y mostró los indicadores; la interacción automatizada con la opción de predicción no cambió de sección, por lo que falta confirmar ese recorrido manualmente. Compose quedó levantado al cierre de las pruebas.

## Capacidades presentes

### Procesamiento de datos

- `src/data-process/process-data.py` lee el archivo de prueba `data/raw/sales_raw.csv` cuando se ejecuta como script.
- El proceso valida las columnas esperadas, elimina duplicados exactos, acepta fechas `YYYY-MM-DD` y `DD/MM/YYYY`, recalcula `dia_semana`, imputa temperaturas y ventas faltantes, recupera precios inválidos con la mediana del producto y valida los resultados.
- Produce `data/processed/sales_clean.csv`, `data/processed/sales_daily.csv` y `data/reports/data_quality_report.json`.
- El dashboard también importa un CSV desde su interfaz y aplica la misma rutina de limpieza en memoria. Esta carga no reemplaza el CSV raw del repositorio ni escribe los resultados cargados a disco.
- El formato de importación espera los ocho encabezados acordados: `fecha`, `id_producto`, `categoria`, `precio_unitario`, `promocion_activa`, `dia_semana`, `temperatura_media` y `ventas_unidades`.
- El upload se procesa desde Streamlit; no se encontró un endpoint REST que reciba un raw y ejecute la limpieza. La ruta nueva `/sales/summary` consulta el dataset procesado y entrega indicadores agregados.

### Dashboard

- `src/dashboard/app.py` ofrece secciones de análisis y predicción.
- El análisis trabaja con `sales_clean.csv` local o con un CSV raw cargado por el usuario.
- Tiene filtros por fecha, categoría y producto; presenta KPIs de ingreso, unidades, productos, ingreso diario, precio e ingresos con promoción; incluye seis gráficos, tabla de registros y exportación filtrada a CSV y Excel.
- La sección de predicción consulta la API para mostrar disponibilidad y métricas del modelo, recibir fecha, promociones activas y temperatura, y presentar el ingreso predicho y posibles advertencias.

### Machine learning y API

- El modelo usa `data/processed/sales_daily.csv` y predice `ingreso_total` diario.
- `src/machine-learning/train.py` compara regresión lineal, Random Forest, HistGradientBoosting y un regresor base; usa validación temporal, elige por MAE y guarda el modelo y sus metadatos.
- Ya existen `models/best_model.joblib` y `models/model_metadata.json`. Los metadatos registran un modelo de regresión lineal, 292 días de entrenamiento entre 2025-01-01 y 2025-10-19, MAE de 540.74, RMSE de 733.93 y R² de 0.8223.
- `src/api/main.py` expone `/`, `/health`, `/sales/summary`, `/model-info` y `POST /predict` con validación de entradas y comprobaciones de compatibilidad del modelo. Los endpoints están consolidados en una sola instancia `FastAPI`; antes había dos asignaciones a `app`, por lo que las rutas de ventas quedaban fuera de la instancia servida por Uvicorn.
- Las predicciones usan fecha, cantidad de promociones y temperatura. El modelo se entrenó con datos sintéticos históricos de 2025; la carga raw actual del dashboard no reentrena ni cambia ese modelo.

### Docker

- `dockerfile` construye el dashboard Streamlit en el puerto 8501.
- `dockerfile.api` construye la API FastAPI en el puerto 8000.
- `compose.yaml` declara los servicios `dashboard` y `api` en una red privada. Publica el puerto del dashboard y expone internamente el de la API. Los cambios locales fijan `PREDICTION_API_URL=http://api:8000`, esperan el healthcheck de la API e incluyen un healthcheck que valida la disponibilidad del modelo.
- Compose monta `./data` en ambos contenedores; la API recibe ese volumen en modo de solo lectura.
- `dockerfile.api` ahora copia `models/` a la imagen para que `/health` pueda cargar modelo y metadatos tras una reconstrucción limpia.
- La reconstrucción completa pasó en el entorno del usuario; la salida mostró ambas imágenes como `Built`, API como `Healthy` y dashboard como `Started`.
- `docker compose down` se ejecutó al finalizar esa comprobación. Para volver a abrir la demo local se debe ejecutar `docker compose up -d` y visitar `http://localhost:8501`.

## Comparación con el estado objetivo

| Capacidad | Estado actual | Pendiente para considerarla integrada |
| --- | --- | --- |
| Importar y limpiar datos de prueba | Implementado por script y upload en dashboard | Validar archivos reales externos, mensajes de error y variaciones del esquema |
| Visualizar/consultar ventas | Implementado con filtros, KPIs, gráficos y descargas | Verificación funcional y de presentación con datasets variados |
| Entrenar y guardar modelo | Implementado; artefacto y metadatos presentes | Validar reproducibilidad y relevancia de métricas con los datos disponibles |
| Solicitar predicción | `POST /predict` desde el contenedor dashboard devolvió $19,785.47 para 2026-01-10 (3 promociones, 24 °C); dashboard analítico cargó los datos | Confirmar manualmente el formulario y resultado en la sección de predicción |
| Dos contenedores | Build Compose exitoso; API Healthy; dashboard Started; `/health` y `/sales/summary` accesibles entre servicios | Reabrir la demo cuando se vaya a presentar; guardar la evidencia/comandos |
| API para datos | `GET /sales/summary` consulta el CSV procesado | Confirmar si se requiere además un endpoint que reciba y limpie un raw; el upload actual es de Streamlit |

## Conflictos y riesgos identificados

| Prioridad | Hallazgo | Efecto probable |
| --- | --- | --- |
| Resuelto en working tree | `compose.yaml` pasa `PREDICTION_API_URL=http://api:8000`. | Evita que el dashboard use `127.0.0.1` dentro de su propio contenedor. |
| Resuelto en working tree | `dockerfile.api` copia `models/`. | Una reconstrucción debería contener modelo y metadatos; falta verificarla con Docker. |
| Resuelto en working tree | Compose espera que la API esté healthy antes de iniciar dashboard. | El endpoint `/health` valida la carga y compatibilidad del modelo. |
| Alcance por confirmar | Existe `GET /sales/summary`, pero no una ruta que procese un archivo raw. | Aclarar si se necesita procesamiento por REST además del upload disponible en Streamlit. |
| Datos de prueba | El modelo declara entrenamiento con ventas sintéticas de un año y variables agregadas diarias. | Las métricas describen el dataset de prueba y no acreditan desempeño con datos comerciales externos. |
| Contrato de importación | El upload exige nombres exactos de ocho columnas y tipos/formats esperados. | CSV externos con otros encabezados o convenciones necesitan mapeo o normalización previa. |
| Pruebas | `tests/` no contiene archivos. Se verificaron config/build/up, healthcheck, `/health`, `/sales/summary`, `POST /predict` desde Compose y carga de la vista analítica. | Revisar manualmente el formulario de predicción en navegador y probar un CSV externo de ejemplo. |

## Fase de desarrollo

El proyecto ya alcanzó un **despliegue local funcional de prueba con Docker Compose**: ambas imágenes se construyeron, la API pasó healthcheck, el dashboard arrancó y los endpoints de salud, resumen y predicción respondieron desde el otro contenedor. La vista analítica del dashboard cargó y presentó los indicadores. Para cerrar el hito de demostración falta validar manualmente el flujo del formulario de predicción en la interfaz. Esto no equivale a una publicación pública: el repositorio no configura hosting, dominio, TLS, registro de imágenes ni CI/CD.

## Plan de acción propuesto

1. **Cerrar la comprobación de interfaz.** En `http://localhost:8501`, abrir “Predicción de ingresos”, generar una predicción y verificar el resultado visible. El POST del servicio ya está confirmado.
2. **Revisar la demo local.** Probar análisis, upload raw y predicción; dejar Compose levantado durante la presentación.
3. **Promover código a `main`.** La rama local/remota `main` todavía apunta al commit inicial y es antecesora de `feature/docker-deployment`; se puede integrar mediante fast-forward o pull request. Hacer push a `main` publica el código en Git, pero no despliega la aplicación por sí solo.
4. **Definir si se requiere publicación remota.** Si el entregable pide una URL pública, decidir proveedor/host y configurar registro de imágenes, variables, persistencia, dominio y TLS. Si basta la demostración del proyecto, Compose local cubre el despliegue solicitado.
5. **Cerrar con evidencia y commits por hito.** Guardar salidas de comprobación y actualizar README cuando cambie el flujo.

## Diagrama del flujo actual y el objetivo inmediato

```mermaid
flowchart LR
  Raw[CSV raw de prueba o cargado en UI] --> Clean[process-data.py / limpieza en memoria]
  Clean --> Detail[sales_clean.csv]
  Clean --> Daily[sales_daily.csv]
  Clean --> Report[Reporte de calidad]
  Detail --> Dashboard[Dashboard: análisis y filtros]
  Daily --> Train[Entrenamiento ML]
  Train --> Model[Modelo y metadatos]
  Model --> API[API FastAPI: predicción<br/>modelos copiados a la imagen]
  Dashboard -->|PREDICTION_API_URL=http://api:8000| API
  API --> Prediction[Predicciones presentadas en dashboard]
```
