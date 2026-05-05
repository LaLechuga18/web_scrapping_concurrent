# Web Scraper Concurrente
### Proyecto — Sistemas Concurrentes y Paralelos

---

## Descripción

Sistema de web scraping que compara el desempeño de dos versiones:

| Versión | Técnica | Módulo |
|---------|---------|--------|
| **Secuencial** | Un hilo, una URL a la vez | `core/sequential_scraper.py` |
| **Concurrente** | `ThreadPoolExecutor` + `Semaphore` + `Lock` | `core/concurrent_scraper.py` |

---

## Estructura del proyecto

```
web_scraper_concurrente/
│
├── main.py                      ← Punto de entrada (GUI o CLI)
├── requirements.txt
│
├── core/
│   ├── sequential_scraper.py    ← Scraper secuencial (baseline)
│   └── concurrent_scraper.py    ← Scraper con hilos y semáforos
│
├── gui/
│   └── app.py                   ← Interfaz gráfica (tkinter)
│
├── utils/
│   ├── metrics.py               ← Clase ScraperMetrics
│   ├── chart_generator.py       ← Generación de gráficas matplotlib
│   ├── url_lists.py             ← Conjuntos de URLs de prueba
│   └── logger.py                ← Logging centralizado con colores
│
├── results/                     ← CSVs y gráficas generadas (auto-creado)
└── logs/                        ← Archivos de log diarios (auto-creado)
```

---

## Técnicas de concurrencia aplicadas

| Técnica | Dónde | Propósito |
|---------|-------|-----------|
| `threading.Thread` | `gui/app.py` | Separar la GUI del scraping |
| `ThreadPoolExecutor` | `concurrent_scraper.py` | Pool de workers I/O-bound |
| `threading.Semaphore` | `concurrent_scraper.py` | Limitar requests HTTP simultáneos |
| `threading.Lock` | `concurrent_scraper.py` | Proteger contador de progreso compartido |
| `queue.Queue` | `gui/app.py` | Comunicación thread-safe GUI ↔ backend |
| `concurrent.futures.as_completed()` | `concurrent_scraper.py` | Iterar resultados conforme llegan |

---

## Instalación y uso

```bash
# 1. Clonar / descomprimir el proyecto
cd web_scraper_concurrente

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Ejecutar con GUI
python main.py

# 4. Ejecutar en modo consola
python main.py --cli
```

---

## Métricas registradas

- **Tiempo total** (wall-clock)
- **Throughput** (URLs procesadas por segundo)
- **Latencia promedio/mín/máx** por URL
- **Tasa de éxito** (%)
- **Speedup** = t_secuencial / t_concurrente

---

## Resultados esperados

Con 25 URLs y 10 workers, el speedup típico es de **5x – 8x**.  
Con 50 URLs y 10 workers, puede alcanzar **8x – 12x** dependiendo de la red.

El factor limitante es la Ley de Amdahl: la parte secuencial
(parseo HTML, escritura) no se paraleliza, pero el I/O de red (≈ 90%)
sí, por lo que la mejora es significativa.

---

## Archivos generados

Después de ejecutar:
- `results/sequential_YYYYMMDD_HHMMSS.csv`
- `results/concurrent_YYYYMMDD_HHMMSS.csv`
- `results/comparativa_YYYYMMDD_HHMMSS.png`
- `logs/scraper_YYYYMMDD.log`
