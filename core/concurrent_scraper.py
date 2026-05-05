"""
concurrent_scraper.py
---------------------
Versión CONCURRENTE del scraper usando ThreadPoolExecutor.

Técnicas aplicadas:
- ThreadPoolExecutor (pool de hilos)
- threading.Semaphore (limita requests simultáneos)
- threading.Lock (protege escrituras compartidas)
- Queue implícita en el executor (modelo productor-consumidor)
"""

import time
import threading
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from bs4 import BeautifulSoup

from utils.logger import get_logger
from utils.metrics import ScraperMetrics

logger = get_logger("concurrent")


class ConcurrentScraper:
    """
    Scraper concurrente basado en ThreadPoolExecutor + Semaphore.

    El Semaphore actúa como válvula: aunque el pool puede tener
    N workers activos, solo `max_concurrent` de ellos pueden
    tener una conexión HTTP abierta al mismo tiempo.
    Esto evita saturar el servidor destino y cumple la parte
    de sincronización requerida por el proyecto.
    """

    def __init__(self, max_workers: int = 10, max_concurrent: int = 8,
                 timeout: int = 10):
        """
        Args:
            max_workers: Tamaño del pool de hilos.
            max_concurrent: Máximo de requests HTTP simultáneos (semáforo).
            timeout: Tiempo límite por request en segundos.
        """
        self.max_workers = max_workers
        self.timeout = timeout

        # SEMÁFORO: Limita cuántos hilos hacen I/O al mismo tiempo
        self._semaphore = threading.Semaphore(max_concurrent)

        # MUTEX: Protege el conteo de progreso compartido entre hilos
        self._progress_lock = threading.Lock()
        self._completed = 0

        self._session: requests.Session | None = None

    def _build_session(self) -> requests.Session:
        """Construye una sesión HTTP compartida (thread-safe en requests)."""
        session = requests.Session()
        adapter = requests.adapters.HTTPAdapter(
            pool_connections=self.max_workers,
            pool_maxsize=self.max_workers + 4,
        )
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        session.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (compatible; WebScraperConcurrente/1.0; "
                "+https://github.com/sebas/web_scraper)"
            )
        })
        return session

    def _fetch_one(self, url: str) -> dict:
        """
        Worker function: descarga y parsea una URL.
        Adquiere el semáforo antes de hacer el request
        y lo libera al terminar (patrón RAII con context manager).
        """
        result = {
            "url": url,
            "status": None,
            "title": "",
            "word_count": 0,
            "elapsed": 0.0,
            "error": None,
            "thread_id": threading.get_ident(),
        }
        start = time.perf_counter()

        # SINCRONIZACIÓN: Semáforo controla acceso concurrente a la red
        with self._semaphore:
            try:
                response = self._session.get(url, timeout=self.timeout)
                response.raise_for_status()
                soup = BeautifulSoup(response.text, "html.parser")

                result["status"] = response.status_code
                result["title"] = (
                    soup.title.string.strip() if soup.title else "Sin título"
                )
                result["word_count"] = len(
                    soup.get_text(separator=" ", strip=True).split()
                )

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

    def run(self, urls: list[str],
            progress_callback=None) -> ScraperMetrics:
        """
        Ejecuta el scraping concurrente.

        Args:
            urls: Lista de URLs a procesar.
            progress_callback: Función opcional (completadas, total, resultado).

        Returns:
            ScraperMetrics con resultados y tiempos.
        """
        metrics = ScraperMetrics(mode="concurrent", total=len(urls))
        self._completed = 0
        self._session = self._build_session()

        logger.info(
            f"[CONCURRENTE] Iniciando con {self.max_workers} workers | "
            f"Semáforo: {self._semaphore._value} slots"
        )
        metrics.start()

        # ThreadPoolExecutor: gestiona el pool de hilos automáticamente
        with ThreadPoolExecutor(
            max_workers=self.max_workers,
            thread_name_prefix="scraper-worker"
        ) as executor:

            # Submits todos los jobs al pool (no bloquea)
            future_to_url = {
                executor.submit(self._fetch_one, url): url
                for url in urls
            }

            # as_completed(): itera conforme terminan (no en orden de envío)
            for future in as_completed(future_to_url):
                result = future.result()
                metrics.add_result(result)

                # MUTEX: Actualiza contador de forma thread-safe
                with self._progress_lock:
                    self._completed += 1
                    completed = self._completed

                logger.debug(
                    f"[{completed}/{len(urls)}] "
                    f"hilo={result['thread_id']} | "
                    f"{result['url'][:50]} → {result['status']}"
                )

                if progress_callback:
                    progress_callback(completed, len(urls), result)

        metrics.stop()
        self._session.close()

        logger.info(
            f"[CONCURRENTE] Completado en {metrics.total_time:.2f}s | "
            f"Éxitos: {metrics.success_count} | Errores: {metrics.error_count}"
        )
        return metrics
