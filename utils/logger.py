"""
logger.py
---------
Configuración centralizada de logging para todo el proyecto.
Usa un formato con colores en terminal y guarda también en archivo.
"""

import logging
import os
import sys
from datetime import datetime

# Códigos ANSI para colores en terminal
_COLORS = {
    "DEBUG":    "\033[36m",   # Cyan
    "INFO":     "\033[32m",   # Verde
    "WARNING":  "\033[33m",   # Amarillo
    "ERROR":    "\033[31m",   # Rojo
    "CRITICAL": "\033[35m",   # Magenta
    "RESET":    "\033[0m",
}


class ColorFormatter(logging.Formatter):
    """Formatter que agrega colores ANSI a los mensajes de terminal."""

    FMT = "%(asctime)s [%(levelname)-8s] %(name)s: %(message)s"
    DATE_FMT = "%H:%M:%S"

    def format(self, record: logging.LogRecord) -> str:
        color = _COLORS.get(record.levelname, _COLORS["RESET"])
        reset = _COLORS["RESET"]
        formatter = logging.Formatter(
            f"{color}{self.FMT}{reset}", datefmt=self.DATE_FMT
        )
        return formatter.format(record)


def get_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """
    Retorna un logger configurado con:
    - Handler de consola con colores
    - Handler de archivo (logs/scraper_YYYYMMDD.log)
    
    Args:
        name: Nombre del módulo/componente.
        level: Nivel mínimo de log (default INFO).
    
    Returns:
        logging.Logger configurado.
    """
    logger = logging.getLogger(f"scraper.{name}")

    if logger.handlers:
        return logger  # Ya configurado, evitar duplicados

    logger.setLevel(level)

    # Handler de consola
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(ColorFormatter())
    logger.addHandler(console_handler)

    # Handler de archivo
    os.makedirs("logs", exist_ok=True)
    log_file = os.path.join(
        "logs", f"scraper_{datetime.now().strftime('%Y%m%d')}.log"
    )
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s [%(levelname)-8s] %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )
    logger.addHandler(file_handler)
    logger.propagate = False

    return logger
