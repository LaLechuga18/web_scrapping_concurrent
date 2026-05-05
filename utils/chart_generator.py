"""
chart_generator.py
------------------
Genera gráficas de comparación entre ejecuciones
secuencial y concurrente usando matplotlib.

Produce una figura con 4 subplots:
  1. Tiempo total (barras)
  2. Throughput (URLs/s)
  3. Speedup alcanzado
  4. Distribución de latencias por URL (línea)
"""

import os
import matplotlib
matplotlib.use("Agg")          # Backend sin GUI (para tkinter thread-safety)
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from datetime import datetime

from utils.metrics import ScraperMetrics


# ── Paleta ──────────────────────────────────────────────────────────────
COLOR_SEQ  = "#E24B4A"   # Rojo coral — secuencial
COLOR_CON  = "#1D9E75"   # Verde teal — concurrente
COLOR_BG   = "#1a1a2e"
COLOR_CARD = "#16213e"
COLOR_TEXT = "#e2e8f0"
COLOR_GRID = "#2d3561"


def _apply_dark_theme():
    """Aplica tema oscuro a matplotlib."""
    plt.rcParams.update({
        "figure.facecolor":  COLOR_BG,
        "axes.facecolor":    COLOR_CARD,
        "axes.edgecolor":    COLOR_GRID,
        "axes.labelcolor":   COLOR_TEXT,
        "text.color":        COLOR_TEXT,
        "xtick.color":       COLOR_TEXT,
        "ytick.color":       COLOR_TEXT,
        "grid.color":        COLOR_GRID,
        "grid.linestyle":    "--",
        "grid.alpha":        0.5,
        "font.family":       "monospace",
    })


def generate_comparison_chart(
    seq_metrics: ScraperMetrics,
    con_metrics: ScraperMetrics,
    output_dir: str = "results",
    show: bool = False,
) -> str:
    """
    Genera la figura comparativa y la guarda en PNG.

    Args:
        seq_metrics: Métricas de la ejecución secuencial.
        con_metrics: Métricas de la ejecución concurrente.
        output_dir: Carpeta de salida.
        show: Si True, abre la ventana de matplotlib (solo en entornos con GUI).

    Returns:
        Ruta absoluta del PNG generado.
    """
    _apply_dark_theme()
    os.makedirs(output_dir, exist_ok=True)

    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    fig.suptitle(
        "Web Scraper Concurrente — Comparativa de Desempeño",
        fontsize=14, fontweight="bold", color=COLOR_TEXT, y=0.98
    )
    fig.patch.set_facecolor(COLOR_BG)

    # ── Subplot 1: Tiempo total ─────────────────────────────────────────
    ax1 = axes[0, 0]
    bars = ax1.bar(
        ["Secuencial", "Concurrente"],
        [seq_metrics.total_time, con_metrics.total_time],
        color=[COLOR_SEQ, COLOR_CON],
        width=0.45, zorder=3, edgecolor="none"
    )
    for bar, val in zip(bars, [seq_metrics.total_time, con_metrics.total_time]):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.3,
            f"{val:.2f}s",
            ha="center", va="bottom", fontsize=11, fontweight="bold",
            color=COLOR_TEXT
        )
    ax1.set_title("Tiempo Total", color=COLOR_TEXT, fontsize=11)
    ax1.set_ylabel("Segundos", color=COLOR_TEXT)
    ax1.grid(axis="y", zorder=0)
    ax1.set_ylim(0, max(seq_metrics.total_time, con_metrics.total_time) * 1.25)

    # ── Subplot 2: Throughput ───────────────────────────────────────────
    ax2 = axes[0, 1]
    bars2 = ax2.bar(
        ["Secuencial", "Concurrente"],
        [seq_metrics.throughput, con_metrics.throughput],
        color=[COLOR_SEQ, COLOR_CON],
        width=0.45, zorder=3, edgecolor="none"
    )
    for bar, val in zip(bars2, [seq_metrics.throughput, con_metrics.throughput]):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.1,
            f"{val:.1f}",
            ha="center", va="bottom", fontsize=11, fontweight="bold",
            color=COLOR_TEXT
        )
    ax2.set_title("Throughput (URLs/segundo)", color=COLOR_TEXT, fontsize=11)
    ax2.set_ylabel("URLs / s", color=COLOR_TEXT)
    ax2.grid(axis="y", zorder=0)
    ax2.set_ylim(0, max(seq_metrics.throughput, con_metrics.throughput) * 1.3)

    # ── Subplot 3: Speedup ──────────────────────────────────────────────
    ax3 = axes[1, 0]
    speedup = con_metrics.speedup or (
        seq_metrics.total_time / con_metrics.total_time
        if con_metrics.total_time > 0 else 1.0
    )
    color_speedup = "#F9CB42" if speedup >= 2 else "#EF9F27"
    bar_sp = ax3.bar(
        ["Speedup"], [speedup],
        color=color_speedup, width=0.3, zorder=3, edgecolor="none"
    )
    ax3.axhline(y=1, color=COLOR_SEQ, linestyle="--", linewidth=1.5,
                label="baseline (1x)", zorder=4)
    ax3.text(
        0, speedup + 0.05,
        f"{speedup:.2f}x más rápido",
        ha="center", va="bottom", fontsize=12, fontweight="bold",
        color=color_speedup
    )
    ax3.set_title("Speedup (secuencial / concurrente)", color=COLOR_TEXT, fontsize=11)
    ax3.set_ylabel("Factor de mejora", color=COLOR_TEXT)
    ax3.legend(facecolor=COLOR_CARD, edgecolor=COLOR_GRID, labelcolor=COLOR_TEXT)
    ax3.grid(axis="y", zorder=0)
    ax3.set_ylim(0, max(speedup * 1.3, 2.0))

    # ── Subplot 4: Latencia por URL ─────────────────────────────────────
    ax4 = axes[1, 1]
    seq_lat = seq_metrics.elapsed_per_url
    con_lat = con_metrics.elapsed_per_url

    x_seq = np.arange(len(seq_lat))
    x_con = np.arange(len(con_lat))

    ax4.plot(x_seq, seq_lat, color=COLOR_SEQ, linewidth=1.2,
             alpha=0.8, label="Secuencial")
    ax4.fill_between(x_seq, seq_lat, alpha=0.15, color=COLOR_SEQ)

    ax4.plot(x_con, con_lat, color=COLOR_CON, linewidth=1.2,
             alpha=0.8, label="Concurrente")
    ax4.fill_between(x_con, con_lat, alpha=0.15, color=COLOR_CON)

    ax4.axhline(y=seq_metrics.avg_latency, color=COLOR_SEQ,
                linestyle=":", linewidth=1, alpha=0.7)
    ax4.axhline(y=con_metrics.avg_latency, color=COLOR_CON,
                linestyle=":", linewidth=1, alpha=0.7)

    ax4.set_title("Latencia por URL", color=COLOR_TEXT, fontsize=11)
    ax4.set_xlabel("N° URL", color=COLOR_TEXT)
    ax4.set_ylabel("Segundos", color=COLOR_TEXT)
    ax4.legend(facecolor=COLOR_CARD, edgecolor=COLOR_GRID, labelcolor=COLOR_TEXT)
    ax4.grid(zorder=0)

    # ── Footer ──────────────────────────────────────────────────────────
    stats_text = (
        f"URLs: {seq_metrics.processed}  |  "
        f"Éxito seq: {seq_metrics.success_rate:.0f}%  |  "
        f"Éxito con: {con_metrics.success_rate:.0f}%  |  "
        f"Avg latencia seq: {seq_metrics.avg_latency:.3f}s  |  "
        f"Avg latencia con: {con_metrics.avg_latency:.3f}s"
    )
    fig.text(0.5, 0.01, stats_text, ha="center", fontsize=8.5,
             color="#94a3b8", style="italic")

    plt.tight_layout(rect=[0, 0.04, 1, 0.96])

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = os.path.join(output_dir, f"comparativa_{timestamp}.png")
    plt.savefig(out_path, dpi=150, bbox_inches="tight",
                facecolor=COLOR_BG, edgecolor="none")

    if show:
        plt.show()
    plt.close(fig)

    return os.path.abspath(out_path)
