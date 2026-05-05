"""
sequential_scraper.py
---------------------
Versión SECUENCIAL del scraper.
Procesa una URL a la vez, sin hilos ni concurrencia.
Sirve como línea base para comparar métricas.
"""

import time
import requests
from bs4 import BeautifulSoup
from utils.logger import get_logger
from utils.metrics import ScraperMetrics

logger = get_logger("sequential")


def fetch_url(url: str, session: requests.Session, timeout: int = 10) -> dict:
    """
    Descarga y parsea una sola URL.
    Retorna un dict con los datos extraídos o error.
    """
    start = time.perf_counter()
    result = {
        "url": url,
        "status": None,
        "title": "",
        "word_count": 0,
        "elapsed": 0.0,
        "error": None,
    }

    try:
        response = session.get(url, timeout=timeout)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        result["status"] = response.status_code
        result["title"] = soup.title.string.strip() if soup.title else "Sin título"
        body_text = soup.get_text(separator=" ", strip=True)
        result["word_count"] = len(body_text.split())

    except requests.exceptions.Timeout:
        result["error"] = "Timeout"
        result["status"] = 0
    except requests.exceptions.ConnectionError:
        result["error"] = "ConnectionError"
        result["status"] = 0
    except requests.exceptions.HTTPError as e:
        result["error"] = f"HTTPError {e.response.status_code}"
        result["status"] = e.response.status_code
    except Exception as e:
        result["error"] = str(e)
        result["status"] = 0
    finally:
        result["elapsed"] = round(time.perf_counter() - start, 4)

    return result


def run_sequential(urls: list[str], timeout: int = 10,
                   progress_callback=None) -> ScraperMetrics:
    """
    Ejecuta el scraping de forma secuencial.
    
    Args:
        urls: Lista de URLs a procesar.
        timeout: Tiempo límite por request en segundos.
        progress_callback: Función opcional que recibe (completadas, total, resultado).
    
    Returns:
        ScraperMetrics con todos los resultados y tiempos.
    """
    metrics = ScraperMetrics(mode="sequential", total=len(urls))
    metrics.start()

    session = requests.Session()
    session.headers.update({
        "User-Agent": (
            "Mozilla/5.0 (compatible; WebScraperConcurrente/1.0; "
            "+https://github.com/sebas/web_scraper)"
        )
    })

    logger.info(f"[SECUENCIAL] Iniciando scraping de {len(urls)} URLs")

    for i, url in enumerate(urls):
        logger.debug(f"[{i+1}/{len(urls)}] Procesando: {url}")
        result = fetch_url(url, session, timeout)
        metrics.add_result(result)

        if progress_callback:
            progress_callback(i + 1, len(urls), result)

    metrics.stop()
    session.close()

    logger.info(
        f"[SECUENCIAL] Completado en {metrics.total_time:.2f}s | "
        f"Éxitos: {metrics.success_count} | Errores: {metrics.error_count}"
    )
    return metrics
