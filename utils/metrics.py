"""
metrics.py
----------
Clase ScraperMetrics: registra y calcula todas las métricas
de desempeño para comparar ejecuciones secuenciales vs concurrentes.
"""

import time
import csv
import os
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class ScraperMetrics:
    """
    Contenedor de métricas para una ejecución del scraper.

    Atributos calculados:
        - total_time: tiempo real de pared (wall-clock)
        - throughput: URLs procesadas por segundo
        - avg_latency: tiempo promedio por URL
        - speedup: cuántas veces más rápido vs. secuencial (se asigna externamente)
        - success_rate: porcentaje de URLs sin error
    """

    mode: str           # "sequential" o "concurrent"
    total: int          # Total de URLs a procesar
    results: list = field(default_factory=list)

    _start_time: Optional[float] = field(default=None, repr=False)
    _end_time: Optional[float] = field(default=None, repr=False)

    # Se asigna desde fuera al comparar ambas ejecuciones
    speedup: float = 0.0

    def start(self):
        """Marca el inicio de la ejecución."""
        self._start_time = time.perf_counter()

    def stop(self):
        """Marca el fin de la ejecución."""
        self._end_time = time.perf_counter()

    def add_result(self, result: dict):
        """Agrega el resultado de una URL procesada."""
        self.results.append(result)

    # ── Propiedades calculadas ──────────────────────────────────────────

    @property
    def total_time(self) -> float:
        """Tiempo total en segundos."""
        if self._start_time is None or self._end_time is None:
            return 0.0
        return round(self._end_time - self._start_time, 4)

    @property
    def processed(self) -> int:
        """Cantidad de URLs procesadas."""
        return len(self.results)

    @property
    def success_count(self) -> int:
        """URLs procesadas sin error."""
        return sum(1 for r in self.results if r.get("error") is None)

    @property
    def error_count(self) -> int:
        """URLs con algún error."""
        return sum(1 for r in self.results if r.get("error") is not None)

    @property
    def success_rate(self) -> float:
        """Porcentaje de éxito (0.0 – 100.0)."""
        if self.processed == 0:
            return 0.0
        return round(self.success_count / self.processed * 100, 2)

    @property
    def throughput(self) -> float:
        """URLs por segundo."""
        if self.total_time == 0:
            return 0.0
        return round(self.processed / self.total_time, 2)

    @property
    def avg_latency(self) -> float:
        """Latencia promedio por URL (segundos)."""
        if not self.results:
            return 0.0
        return round(
            sum(r["elapsed"] for r in self.results) / len(self.results), 4
        )

    @property
    def min_latency(self) -> float:
        if not self.results:
            return 0.0
        return round(min(r["elapsed"] for r in self.results), 4)

    @property
    def max_latency(self) -> float:
        if not self.results:
            return 0.0
        return round(max(r["elapsed"] for r in self.results), 4)

    @property
    def elapsed_per_url(self) -> list[float]:
        """Lista de tiempos individuales por URL."""
        return [r["elapsed"] for r in self.results]

    # ── Exportación ─────────────────────────────────────────────────────

    def to_dict(self) -> dict:
        """Resumen serializable de las métricas."""
        return {
            "mode": self.mode,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "total_urls": self.total,
            "processed": self.processed,
            "success_count": self.success_count,
            "error_count": self.error_count,
            "success_rate": self.success_rate,
            "total_time_s": self.total_time,
            "throughput_url_s": self.throughput,
            "avg_latency_s": self.avg_latency,
            "min_latency_s": self.min_latency,
            "max_latency_s": self.max_latency,
            "speedup": self.speedup,
        }

    def save_csv(self, output_dir: str = "results") -> str:
        """
        Guarda los resultados detallados en un CSV.
        Retorna la ruta del archivo generado.
        """
        os.makedirs(output_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(output_dir, f"{self.mode}_{timestamp}.csv")

        fieldnames = ["url", "status", "title", "word_count", "elapsed", "error"]
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(self.results)

        return path

    def __repr__(self) -> str:
        return (
            f"ScraperMetrics(mode={self.mode!r}, "
            f"urls={self.processed}/{self.total}, "
            f"time={self.total_time}s, "
            f"throughput={self.throughput} urls/s, "
            f"speedup={self.speedup}x)"
        )
