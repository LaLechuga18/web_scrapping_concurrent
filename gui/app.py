"""
app.py
------
Interfaz gráfica del Web Scraper Concurrente.

Diseño: Dark industrial — fondo profundo, acentos teal/coral,
tipografía monospace, paneles de vidrio esmerilado.

Layout:
  ┌─────────────────────────────────────────────────────┐
  │  HEADER: título + estado                            │
  ├──────────────┬──────────────────────────────────────┤
  │  PANEL IZQ   │  PANEL DER                           │
  │  Configuración│  Log en tiempo real                │
  │  ─────────── │  ───────────────────────────────── │
  │  [Ejecutar]  │  Feed de URLs procesadas            │
  ├──────────────┴──────────────────────────────────────┤
  │  PANEL INFERIOR: Métricas comparativas              │
  └─────────────────────────────────────────────────────┘
"""

import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
from PIL import Image, ImageTk
import queue

# Asegurar que el root del proyecto está en el path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from core.sequential_scraper import run_sequential
from core.concurrent_scraper import ConcurrentScraper
from utils.metrics import ScraperMetrics
from utils.chart_generator import generate_comparison_chart
from utils.url_lists import URL_SETS, URLS_MEDIUM
from utils.logger import get_logger

logger = get_logger("gui")

# ── Paleta de colores ────────────────────────────────────────────────────
C = {
    "bg":         "#0d1117",
    "surface":    "#161b22",
    "surface2":   "#1c2128",
    "border":     "#30363d",
    "teal":       "#1D9E75",
    "teal_light": "#2DC88F",
    "coral":      "#E24B4A",
    "coral_light":"#FF6B6A",
    "amber":      "#F9CB42",
    "text":       "#e6edf3",
    "text_muted": "#8b949e",
    "text_dim":   "#484f58",
    "success":    "#3fb950",
    "warning":    "#d29922",
    "error":      "#f85149",
    "info":       "#58a6ff",
}

FONT_MONO  = ("Cascadia Code", 10) if sys.platform == "win32" else ("Courier", 10)
FONT_MONO_SM = (FONT_MONO[0], 9)
FONT_TITLE = ("Segoe UI", 18, "bold") if sys.platform == "win32" else ("Helvetica", 18, "bold")
FONT_LABEL = ("Segoe UI", 10)       if sys.platform == "win32" else ("Helvetica", 10)
FONT_BOLD  = ("Segoe UI", 10, "bold") if sys.platform == "win32" else ("Helvetica", 10, "bold")


class WebScraperApp(tk.Tk):
    """Ventana principal de la aplicación."""

    def __init__(self):
        super().__init__()
        self.title("Web Scraper Concurrente")
        self.geometry("1100x750")
        self.minsize(950, 650)
        self.configure(bg=C["bg"])
        self._configure_styles()

        # Estado compartido entre hilos
        self._gui_queue: queue.Queue = queue.Queue()
        self._running = False
        self._seq_metrics: ScraperMetrics | None = None
        self._con_metrics: ScraperMetrics | None = None
        self._last_chart_path: str | None = None

        # Variables de configuración
        self.var_url_set    = tk.StringVar(value="Mediano (25)")
        self.var_workers    = tk.IntVar(value=10)
        self.var_semaphore  = tk.IntVar(value=8)
        self.var_timeout    = tk.IntVar(value=10)
        self.var_mode       = tk.StringVar(value="Ambos")
        self.var_custom_urls = tk.StringVar(value="")

        self._build_ui()
        self._start_queue_poll()

    # ── Estilos ttk ─────────────────────────────────────────────────────

    def _configure_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure("TFrame",        background=C["bg"])
        style.configure("Surface.TFrame", background=C["surface"])
        style.configure("Surface2.TFrame", background=C["surface2"])

        style.configure("TLabel",
            background=C["bg"], foreground=C["text"],
            font=FONT_LABEL)
        style.configure("Muted.TLabel",
            background=C["surface"], foreground=C["text_muted"],
            font=FONT_MONO_SM)
        style.configure("Title.TLabel",
            background=C["bg"], foreground=C["text"],
            font=FONT_TITLE)

        style.configure("TScale",
            background=C["surface"], troughcolor=C["border"],
            sliderlength=18)

        style.configure("TCombobox",
            fieldbackground=C["surface2"], background=C["surface2"],
            foreground=C["text"], selectbackground=C["teal"],
            arrowcolor=C["teal"])
        style.map("TCombobox",
            fieldbackground=[("readonly", C["surface2"])],
            foreground=[("readonly", C["text"])])

        style.configure("TProgressbar",
            troughcolor=C["border"], background=C["teal"],
            borderwidth=0, lightcolor=C["teal"], darkcolor=C["teal"])

        style.configure("TNotebook",
            background=C["bg"], tabmargins=[2, 4, 0, 0])
        style.configure("TNotebook.Tab",
            background=C["surface"], foreground=C["text_muted"],
            padding=[12, 6], font=FONT_BOLD)
        style.map("TNotebook.Tab",
            background=[("selected", C["surface2"])],
            foreground=[("selected", C["teal"])])

    # ── Construcción de la UI ────────────────────────────────────────────

    def _build_ui(self):
        # Header
        self._build_header()

        # Contenido principal: izquierda + derecha
        main = ttk.Frame(self, style="TFrame")
        main.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        main.columnconfigure(0, weight=0, minsize=280)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)

        self._build_left_panel(main)
        self._build_right_panel(main)

        # Panel inferior: métricas
        self._build_metrics_panel()

    def _build_header(self):
        hdr = tk.Frame(self, bg=C["surface"], height=60)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        # Dot decorativo
        canvas = tk.Canvas(hdr, width=12, height=12,
                           bg=C["surface"], highlightthickness=0)
        canvas.create_oval(1, 1, 11, 11, fill=C["teal"], outline="")
        canvas.pack(side="left", padx=(20, 8), pady=20)

        tk.Label(hdr, text="Web Scraper Concurrente",
                 bg=C["surface"], fg=C["text"],
                 font=FONT_TITLE).pack(side="left", pady=14)

        tk.Label(hdr, text="v1.0 — Sistemas Concurrentes",
                 bg=C["surface"], fg=C["text_muted"],
                 font=FONT_MONO_SM).pack(side="left", padx=12, pady=18)

        # Estado del sistema
        self.lbl_status = tk.Label(hdr, text="● LISTO",
                                   bg=C["surface"], fg=C["success"],
                                   font=FONT_BOLD)
        self.lbl_status.pack(side="right", padx=20)

    def _build_left_panel(self, parent):
        frame = tk.Frame(parent, bg=C["surface"],
                         highlightbackground=C["border"],
                         highlightthickness=1)
        frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=4)

        self._section_title(frame, "CONFIGURACIÓN")

        # ── Conjunto de URLs ────────────────────────────────────────────
        self._label(frame, "Conjunto de URLs")
        combo_urls = ttk.Combobox(frame, textvariable=self.var_url_set,
                                  values=list(URL_SETS.keys()),
                                  state="readonly", width=26)
        combo_urls.pack(fill="x", padx=12, pady=(2, 8))
        combo_urls.bind("<<ComboboxSelected>>", self._on_url_set_change)

        # Info de cantidad
        self.lbl_url_count = tk.Label(frame, text="25 URLs seleccionadas",
                                       bg=C["surface"], fg=C["teal"],
                                       font=FONT_MONO_SM)
        self.lbl_url_count.pack(padx=12, anchor="w")

        # ── Modo de ejecución ───────────────────────────────────────────
        self._separator(frame)
        self._label(frame, "Modo de ejecución")
        for mode in ("Ambos", "Solo Secuencial", "Solo Concurrente"):
            tk.Radiobutton(
                frame, text=mode, variable=self.var_mode, value=mode,
                bg=C["surface"], fg=C["text"], selectcolor=C["surface2"],
                activebackground=C["surface"], activeforeground=C["teal"],
                font=FONT_LABEL
            ).pack(anchor="w", padx=16)

        # ── Parámetros concurrentes ─────────────────────────────────────
        self._separator(frame)
        self._label(frame, "Parámetros del pool")

        self._slider(frame, "Workers (hilos)", self.var_workers, 1, 20)
        self._slider(frame, "Semáforo (slots I/O)", self.var_semaphore, 1, 20)
        self._slider(frame, "Timeout (s)", self.var_timeout, 3, 30)

        # ── Botones de acción ───────────────────────────────────────────
        self._separator(frame)

        self.btn_run = tk.Button(
            frame, text="▶  EJECUTAR SCRAPER",
            bg=C["teal"], fg="white", font=FONT_BOLD,
            relief="flat", cursor="hand2", padx=10, pady=10,
            activebackground=C["teal_light"], activeforeground="white",
            command=self._on_run
        )
        self.btn_run.pack(fill="x", padx=12, pady=(8, 4))

        self.btn_chart = tk.Button(
            frame, text="📊  VER GRÁFICA",
            bg=C["surface2"], fg=C["text_muted"], font=FONT_BOLD,
            relief="flat", cursor="hand2", padx=10, pady=8,
            activebackground=C["border"], activeforeground=C["text"],
            command=self._on_view_chart, state="disabled"
        )
        self.btn_chart.pack(fill="x", padx=12, pady=4)

        self.btn_export = tk.Button(
            frame, text="💾  EXPORTAR CSV",
            bg=C["surface2"], fg=C["text_muted"], font=FONT_BOLD,
            relief="flat", cursor="hand2", padx=10, pady=8,
            activebackground=C["border"], activeforeground=C["text"],
            command=self._on_export_csv, state="disabled"
        )
        self.btn_export.pack(fill="x", padx=12, pady=(4, 12))

    def _build_right_panel(self, parent):
        frame = tk.Frame(parent, bg=C["surface"],
                         highlightbackground=C["border"],
                         highlightthickness=1)
        frame.grid(row=0, column=1, sticky="nsew", pady=4)
        frame.rowconfigure(1, weight=1)
        frame.columnconfigure(0, weight=1)

        # Header del panel
        hdr = tk.Frame(frame, bg=C["surface2"])
        hdr.grid(row=0, column=0, sticky="ew")
        tk.Label(hdr, text="FEED EN TIEMPO REAL",
                 bg=C["surface2"], fg=C["text_muted"],
                 font=FONT_MONO_SM).pack(side="left", padx=12, pady=6)
        self.lbl_feed_count = tk.Label(hdr, text="0 / 0",
                                        bg=C["surface2"], fg=C["teal"],
                                        font=FONT_MONO_SM)
        self.lbl_feed_count.pack(side="right", padx=12)

        # Barra de progreso
        self.progressbar = ttk.Progressbar(frame, mode="determinate",
                                            style="TProgressbar")
        self.progressbar.grid(row=1, column=0, sticky="ew", padx=1)
        self.progressbar["value"] = 0

        # Log feed
        self.feed = scrolledtext.ScrolledText(
            frame,
            bg=C["bg"], fg=C["text"],
            font=FONT_MONO_SM,
            relief="flat", wrap="none",
            state="disabled",
            insertbackground=C["teal"],
            selectbackground=C["teal"],
        )
        self.feed.grid(row=2, column=0, sticky="nsew", padx=2, pady=(2, 2))
        frame.rowconfigure(2, weight=1)

        # Tags de colores para el feed
        self.feed.tag_config("ok",      foreground=C["success"])
        self.feed.tag_config("err",     foreground=C["error"])
        self.feed.tag_config("warn",    foreground=C["warning"])
        self.feed.tag_config("info",    foreground=C["info"])
        self.feed.tag_config("header",  foreground=C["teal"], font=(FONT_MONO[0], 10, "bold"))
        self.feed.tag_config("dim",     foreground=C["text_dim"])
        self.feed.tag_config("url",     foreground=C["amber"])

    def _build_metrics_panel(self):
        outer = tk.Frame(self, bg=C["surface"],
                         highlightbackground=C["border"],
                         highlightthickness=1, height=130)
        outer.pack(fill="x", padx=12, pady=(0, 12))
        outer.pack_propagate(False)

        self._section_title(outer, "MÉTRICAS COMPARATIVAS", side="left", padx=12)

        # Grid de métricas
        grid = tk.Frame(outer, bg=C["surface"])
        grid.pack(fill="both", expand=True, padx=12, pady=(0, 8))

        self._metric_labels = {}
        metrics_defs = [
            ("Tiempo total",    "total_time",    "s"),
            ("Throughput",      "throughput",    "URLs/s"),
            ("Latencia prom.",  "avg_latency",   "s"),
            ("Tasa de éxito",   "success_rate",  "%"),
            ("Speedup",         "speedup",       "x"),
            ("URLs procesadas", "processed",     ""),
        ]

        for col, (label, key, unit) in enumerate(metrics_defs):
            card = tk.Frame(grid, bg=C["surface2"],
                            highlightbackground=C["border"],
                            highlightthickness=1)
            card.grid(row=0, column=col, padx=4, pady=4, sticky="nsew")
            grid.columnconfigure(col, weight=1)

            tk.Label(card, text=label.upper(), bg=C["surface2"],
                     fg=C["text_dim"], font=(FONT_MONO[0], 7)).pack(pady=(6, 0))

            seq_var = tk.StringVar(value="—")
            con_var = tk.StringVar(value="—")

            tk.Label(card, textvariable=seq_var, bg=C["surface2"],
                     fg=C["coral_light"], font=(FONT_MONO[0], 12, "bold")).pack()
            tk.Label(card, text="secuencial", bg=C["surface2"],
                     fg=C["text_dim"], font=(FONT_MONO[0], 7)).pack()

            tk.Label(card, textvariable=con_var, bg=C["surface2"],
                     fg=C["teal_light"], font=(FONT_MONO[0], 12, "bold")).pack()
            tk.Label(card, text="concurrente", bg=C["surface2"],
                     fg=C["text_dim"], font=(FONT_MONO[0], 7)).pack(pady=(0, 6))

            self._metric_labels[key] = (seq_var, con_var, unit)

    # ── Widgets helpers ──────────────────────────────────────────────────

    def _section_title(self, parent, text, side="top", padx=12):
        lbl = tk.Label(parent, text=text, bg=C["surface"],
                       fg=C["teal"], font=(FONT_MONO[0], 8, "bold"))
        if side == "top":
            lbl.pack(anchor="w", padx=padx, pady=(10, 4))
        else:
            lbl.pack(side="left", padx=padx, pady=8)

    def _label(self, parent, text):
        tk.Label(parent, text=text, bg=C["surface"],
                 fg=C["text_muted"], font=FONT_MONO_SM).pack(
            anchor="w", padx=12, pady=(8, 0))

    def _separator(self, parent):
        tk.Frame(parent, bg=C["border"], height=1).pack(
            fill="x", padx=12, pady=8)

    def _slider(self, parent, label, var, from_, to):
        row = tk.Frame(parent, bg=C["surface"])
        row.pack(fill="x", padx=12, pady=2)

        tk.Label(row, text=label, bg=C["surface"],
                 fg=C["text_muted"], font=FONT_MONO_SM, width=20,
                 anchor="w").pack(side="left")

        val_lbl = tk.Label(row, textvariable=var, bg=C["surface"],
                            fg=C["amber"], font=FONT_MONO_SM, width=3)
        val_lbl.pack(side="right")

        scale = ttk.Scale(row, from_=from_, to=to, variable=var,
                          orient="horizontal",
                          command=lambda v, vr=var: vr.set(int(float(v))))
        scale.pack(side="left", fill="x", expand=True, padx=4)

    # ── Eventos ──────────────────────────────────────────────────────────

    def _on_url_set_change(self, event=None):
        key = self.var_url_set.get()
        urls = URL_SETS.get(key, [])
        self.lbl_url_count.config(text=f"{len(urls)} URLs seleccionadas")

    def _on_run(self):
        if self._running:
            return
        self._clear_feed()
        self._reset_metrics_display()
        self._seq_metrics = None
        self._con_metrics = None
        self._last_chart_path = None
        self.btn_chart.config(state="disabled")
        self.btn_export.config(state="disabled")

        url_key = self.var_url_set.get()
        urls = URL_SETS.get(url_key, URLS_MEDIUM)
        if not urls:
            messagebox.showwarning("Sin URLs",
                "El conjunto 'Personalizado' está vacío.\n"
                "Edita utils/url_lists.py para agregar URLs.")
            return

        mode = self.var_mode.get()
        workers   = self.var_workers.get()
        semaphore = self.var_semaphore.get()
        timeout   = self.var_timeout.get()

        self._running = True
        self._set_status("● EJECUTANDO", C["warning"])
        self.btn_run.config(state="disabled", text="⏳ Ejecutando...")
        self.progressbar["maximum"] = len(urls) * (2 if mode == "Ambos" else 1)
        self.progressbar["value"] = 0

        thread = threading.Thread(
            target=self._run_scraping,
            args=(urls, mode, workers, semaphore, timeout),
            daemon=True
        )
        thread.start()

    def _on_view_chart(self):
        if self._last_chart_path and os.path.exists(self._last_chart_path):
            try:
                import subprocess, sys
                if sys.platform == "darwin":
                    subprocess.call(["open", self._last_chart_path])
                elif sys.platform == "win32":
                    os.startfile(self._last_chart_path)
                else:
                    subprocess.call(["xdg-open", self._last_chart_path])
            except Exception:
                messagebox.showinfo("Ruta de la gráfica",
                                    f"Guardada en:\n{self._last_chart_path}")
        else:
            messagebox.showinfo("Sin gráfica", "Ejecuta el scraper primero.")

    def _on_export_csv(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv"), ("Todos", "*.*")],
            title="Guardar resultados CSV"
        )
        if not path:
            return
        try:
            if self._seq_metrics:
                self._seq_metrics.save_csv(os.path.dirname(path))
            if self._con_metrics:
                self._con_metrics.save_csv(os.path.dirname(path))
            messagebox.showinfo("Exportado", f"CSV guardado en:\n{os.path.dirname(path)}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # ── Lógica de scraping (hilo background) ────────────────────────────

    def _run_scraping(self, urls, mode, workers, semaphore, timeout):
        """
        Corre en un hilo secundario para no bloquear la GUI.
        Comunica resultados a la GUI mediante _gui_queue.
        """
        total_steps = len(urls) * (2 if mode == "Ambos" else 1)
        progress_done = [0]

        def progress(completed, total, result):
            progress_done[0] += 1
            self._gui_queue.put(("progress", progress_done[0], total_steps, result))

        try:
            # ── SECUENCIAL ───────────────────────────────────────────────
            if mode in ("Ambos", "Solo Secuencial"):
                self._gui_queue.put(("header", "── MODO SECUENCIAL ──────────────────────"))
                seq = run_sequential(urls, timeout=timeout,
                                     progress_callback=progress)
                self._seq_metrics = seq
                self._gui_queue.put(("section_done", "seq", seq))

            # ── CONCURRENTE ──────────────────────────────────────────────
            if mode in ("Ambos", "Solo Concurrente"):
                self._gui_queue.put(("header", "── MODO CONCURRENTE ─────────────────────"))
                scraper = ConcurrentScraper(
                    max_workers=workers,
                    max_concurrent=semaphore,
                    timeout=timeout,
                )
                con = scraper.run(urls, progress_callback=progress)
                self._con_metrics = con
                self._gui_queue.put(("section_done", "con", con))

            # ── SPEEDUP ──────────────────────────────────────────────────
            if self._seq_metrics and self._con_metrics:
                if self._con_metrics.total_time > 0:
                    self._con_metrics.speedup = round(
                        self._seq_metrics.total_time / self._con_metrics.total_time, 2
                    )

            # ── GRÁFICA ──────────────────────────────────────────────────
            if self._seq_metrics and self._con_metrics:
                chart_path = generate_comparison_chart(
                    self._seq_metrics, self._con_metrics,
                    output_dir=os.path.join(ROOT_DIR, "results")
                )
                self._last_chart_path = chart_path
                self._gui_queue.put(("chart_ready", chart_path))

        except Exception as e:
            self._gui_queue.put(("error", str(e)))
        finally:
            self._gui_queue.put(("done",))

    # ── Poll de cola GUI ─────────────────────────────────────────────────

    def _start_queue_poll(self):
        self.after(80, self._poll_queue)

    def _poll_queue(self):
        try:
            while True:
                msg = self._gui_queue.get_nowait()
                self._handle_queue_msg(msg)
        except queue.Empty:
            pass
        self.after(80, self._poll_queue)

    def _handle_queue_msg(self, msg):
        kind = msg[0]

        if kind == "progress":
            _, done, total, result = msg
            self.progressbar["value"] = done
            self.lbl_feed_count.config(text=f"{done} / {total}")
            self._append_feed_result(result)

        elif kind == "header":
            self._append_feed(f"\n{msg[1]}\n", tag="header")

        elif kind == "section_done":
            _, which, metrics = msg
            self._append_feed(
                f"\n  ✓ Completado en {metrics.total_time:.2f}s | "
                f"Éxitos: {metrics.success_count} | "
                f"Errores: {metrics.error_count} | "
                f"Throughput: {metrics.throughput} URLs/s\n",
                tag="ok"
            )
            self._update_metrics_display()

        elif kind == "chart_ready":
            _, path = msg
            self._append_feed(f"\n  📊 Gráfica guardada: {path}\n", tag="info")
            self._update_metrics_display()

        elif kind == "error":
            self._append_feed(f"\n  ✗ ERROR: {msg[1]}\n", tag="err")

        elif kind == "done":
            self._running = False
            self._set_status("● LISTO", C["success"])
            self.btn_run.config(state="normal", text="▶  EJECUTAR SCRAPER")
            if self._last_chart_path:
                self.btn_chart.config(state="normal",
                                      bg=C["amber"], fg=C["bg"])
            if self._seq_metrics or self._con_metrics:
                self.btn_export.config(state="normal",
                                       bg=C["surface"], fg=C["text"])

    # ── Actualización de métricas ────────────────────────────────────────

    def _update_metrics_display(self):
        def fmt(val, unit, decimals=2):
            if isinstance(val, float):
                return f"{val:.{decimals}f}{unit}"
            return f"{val}{unit}"

        fields = {
            "total_time":   ("total_time",   "s",     2),
            "throughput":   ("throughput",   " u/s",  1),
            "avg_latency":  ("avg_latency",  "s",     3),
            "success_rate": ("success_rate", "%",     1),
            "speedup":      ("speedup",      "x",     2),
            "processed":    ("processed",    "",      0),
        }

        for key, (attr, unit, dec) in fields.items():
            seq_var, con_var, _ = self._metric_labels[key]

            if self._seq_metrics:
                v = getattr(self._seq_metrics, attr)
                seq_var.set(fmt(v, unit, dec))
            if self._con_metrics:
                v = getattr(self._con_metrics, attr)
                con_var.set(fmt(v, unit, dec))

    def _reset_metrics_display(self):
        for key in self._metric_labels:
            seq_var, con_var, _ = self._metric_labels[key]
            seq_var.set("—")
            con_var.set("—")

    # ── Feed helpers ─────────────────────────────────────────────────────

    def _append_feed(self, text, tag=None):
        self.feed.config(state="normal")
        if tag:
            self.feed.insert("end", text, tag)
        else:
            self.feed.insert("end", text)
        self.feed.see("end")
        self.feed.config(state="disabled")

    def _append_feed_result(self, result: dict):
        url   = result["url"][:55].ljust(55)
        status = str(result.get("status") or "—").rjust(4)
        elapsed = f"{result['elapsed']:.3f}s"
        err   = result.get("error")

        if err:
            line = f"  ✗ {url}  {status}  {elapsed}  [{err}]\n"
            self._append_feed(line, tag="err")
        else:
            words = str(result.get("word_count", 0)).rjust(6)
            line = f"  ✓ {url}  {status}  {elapsed}  {words} palabras\n"
            self._append_feed(line, tag="ok")

    def _clear_feed(self):
        self.feed.config(state="normal")
        self.feed.delete("1.0", "end")
        self.feed.config(state="disabled")
        self.lbl_feed_count.config(text="0 / 0")

    def _set_status(self, text, color):
        self.lbl_status.config(text=text, fg=color)


# ── Entry point ──────────────────────────────────────────────────────────

def main():
    app = WebScraperApp()
    app.mainloop()


if __name__ == "__main__":
    main()
