#!/usr/bin/env python3
"""
main.py
-------
Punto de entrada del proyecto.

Uso:
    python main.py            → Abre la GUI
    python main.py --cli      → Modo consola (sin GUI)
    python main.py --help     → Ayuda
"""

import sys
import os

# Asegurar que el root del proyecto está en el path
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT_DIR)


def run_gui():
    """Lanza la interfaz gráfica."""
    from gui.app import main
    main()


def run_cli():
    """
    Modo consola: ejecuta secuencial + concurrente sobre el conjunto mediano
    e imprime un resumen de métricas.
    """
    from core.sequential_scraper import run_sequential
    from core.concurrent_scraper import ConcurrentScraper
    from utils.url_lists import URLS_MEDIUM
    from utils.chart_generator import generate_comparison_chart

    print("\n" + "═" * 60)
    print("  Web Scraper Concurrente — Modo CLI")
    print("═" * 60)

    urls = URLS_MEDIUM
    print(f"\n  URLs a procesar: {len(urls)}")

    print("\n  [1/2] Ejecutando SECUENCIAL...")
    seq = run_sequential(urls, timeout=10)

    print("\n  [2/2] Ejecutando CONCURRENTE (10 workers)...")
    scraper = ConcurrentScraper(max_workers=10, max_concurrent=8, timeout=10)
    con = scraper.run(urls)

    if con.total_time > 0:
        con.speedup = round(seq.total_time / con.total_time, 2)

    print("\n" + "═" * 60)
    print("  RESULTADOS")
    print("═" * 60)
    print(f"  {'':20} {'Secuencial':>15} {'Concurrente':>15}")
    print(f"  {'─'*50}")
    print(f"  {'Tiempo total':20} {seq.total_time:>14.2f}s {con.total_time:>14.2f}s")
    print(f"  {'Throughput':20} {seq.throughput:>13.2f}/s {con.throughput:>13.2f}/s")
    print(f"  {'Latencia promedio':20} {seq.avg_latency:>13.3f}s {con.avg_latency:>13.3f}s")
    print(f"  {'Tasa de éxito':20} {seq.success_rate:>13.1f}% {con.success_rate:>13.1f}%")
    print(f"  {'Speedup':20} {'—':>15} {con.speedup:>14.2f}x")
    print("═" * 60)

    chart_path = generate_comparison_chart(seq, con, output_dir="results")
    print(f"\n  ✓ Gráfica guardada en: {chart_path}")

    seq.save_csv("results")
    con.save_csv("results")
    print("  ✓ CSVs exportados en: results/\n")


if __name__ == "__main__":
    if "--cli" in sys.argv:
        run_cli()
    elif "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__)
    else:
        run_gui()
