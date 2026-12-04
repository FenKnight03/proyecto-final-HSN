# Estado actual del sistema

**Fecha de revisión:** 2026-12-04  
**Rama revisada:** `feature/docker-deployment`  
**Commit revisado:** `0fa3d1c` (`Merge branch 'dev' into feature/docker-deployment`)

## Resumen ejecutivo

El proyecto ya tiene una aplicación Streamlit para consultar ventas, importar y limpiar un CSV raw en memoria y solicitar predicciones diarias mediante una API REST. `src/api/main.py` reúne ahora los endpoints de resumen de ventas y de predicción en una sola app FastAPI. También contiene los artefactos del modelo y configuración de dos servicios Docker. Los cambios de integración descritos abajo están en el working tree y todavía requieren commit.

La primera versión de Compose no pasaba la URL interna al dashboard ni incluía el modelo en la imagen de API. Esos dos puntos ya se corrigieron en los cambios locales de `compose.yaml` y `dockerfile.api`; también se agregó un healthcheck y dependencia por salud. El usuario confirmó que los contenedores actuales se alcanzan entre sí y que el endpoint `/health` responde. En esta revisión, además, se comprobaron los endpoints directamente en el entorno local. No se pudo reconstruir Docker desde esta sesión porque el comando Docker no está disponible aquí; falta validar una construcción limpia y el healthcheck de Compose con los cambios actuales.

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

## Comparación con el estado objetivo

| Capacidad | Estado actual | Pendiente para considerarla integrada |
| --- | --- | --- |
| Importar y limpiar datos de prueba | Implementado por script y upload en dashboard | Validar archivos reales externos, mensajes de error y variaciones del esquema |
| Visualizar/consultar ventas | Implementado con filtros, KPIs, gráficos y descargas | Verificación funcional y de presentación con datasets variados |
| Entrenar y guardar modelo | Implementado; artefacto y metadatos presentes | Validar reproducibilidad y relevancia de métricas con los datos disponibles |
| Solicitar predicción | Endpoint REST e interfaz Streamlit implementados | La URL interna está configurada localmente; falta verificar tras reconstruir |
| Dos contenedores | Dockerfiles y Compose presentes; el usuario confirmó conectividad actual | Se añadieron copia del modelo y healthchecks; falta rebuild limpio y smoke test |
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
| Pruebas | `tests/` no contiene archivos. Se comprobaron localmente health, resumen, predicción y rutas registradas; el usuario confirmó que sus contenedores actuales se comunican. | Falta una reconstrucción limpia y verificación integrada del Compose actualizado. |

## Fase de desarrollo

El proyecto está en la **fase de integración y estabilización previa al despliegue**. Los módulos principales existen, y las inconsistencias de URL interna y empaquetado del modelo ya están corregidas en el working tree. El usuario comprobó la red entre contenedores y la respuesta del endpoint `/health`. Falta reconstruir y comprobar el Compose con los cambios actuales, probar la ruta `/sales/summary` dentro del contenedor y confirmar si hace falta un endpoint REST para procesar raws.

## Plan de acción propuesto

1. **Aclarar el alcance del servicio de procesamiento.** Confirmar si `GET /sales/summary` satisface el endpoint de datos o se requiere una ruta REST que reciba y limpie un raw. El objetivo de despliegue actual declara dos servicios: dashboard y API.
2. **Reconstruir los servicios con la configuración actual.** Ejecutar `docker compose config`, `docker compose up -d --build` y comprobar que el dashboard recibe `PREDICTION_API_URL` y que el modelo/metadata están en la imagen.
3. **Probar las rutas integradas.** Consultar `/health`, `/sales/summary`, `/model-info` y `POST /predict` desde el contenedor dashboard y desde la interfaz.
4. **Depurar los módulos por separado.** Revisar casos válidos e inválidos de limpieza, contrato de `sales_daily.csv`, validación del modelo, errores HTTP y comportamiento del dashboard cuando la API no está disponible.
5. **Probar la integración local.** Verificar filtros, upload raw y exportaciones junto con predicción desde la interfaz.
6. **Probar datos externos representativos.** Usar archivos sin datos sensibles y comparar columnas, fechas, separadores, codificación, vacíos, duplicados y rango de variables con el contrato actual.
7. **Cerrar con evidencia y commits por hito.** Registrar comandos, resultados y limitaciones; actualizar README/guía de ejecución y hacer un commit después de que cada hito integrado esté revisado.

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
