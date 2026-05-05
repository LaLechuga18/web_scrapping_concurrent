"""
url_lists.py
------------
Colecciones de URLs reales para las pruebas del scraper.
Organizadas por categoría y tamaño del conjunto.

Todas las URLs son sitios públicos y estables que no bloquean scrapers.
"""

# ── Conjunto PEQUEÑO (10 URLs) — para pruebas rápidas ──────────────────
URLS_SMALL = [
    "https://httpbin.org/get",
    "https://httpbin.org/headers",
    "https://httpbin.org/user-agent",
    "https://httpbin.org/ip",
    "https://httpbin.org/uuid",
    "https://httpbin.org/base64/SFRUUEJJTiBpcyBhd2Vzb21l",
    "https://httpbin.org/encoding/utf8",
    "https://httpbin.org/html",
    "https://httpbin.org/robots.txt",
    "https://httpbin.org/deny",
]

# ── Conjunto MEDIANO (25 URLs) — para comparativa estándar ─────────────
URLS_MEDIUM = [
    # Wikipedia (secciones cortas)
    "https://en.wikipedia.org/wiki/Python_(programming_language)",
    "https://en.wikipedia.org/wiki/Concurrent_computing",
    "https://en.wikipedia.org/wiki/Thread_(computing)",
    "https://en.wikipedia.org/wiki/Semaphore_(programming)",
    "https://en.wikipedia.org/wiki/Mutex",
    "https://en.wikipedia.org/wiki/Web_scraping",
    "https://en.wikipedia.org/wiki/HTTP",
    "https://en.wikipedia.org/wiki/Hypertext_Transfer_Protocol",
    "https://en.wikipedia.org/wiki/Beautiful_Soup_(HTML_parser)",
    "https://en.wikipedia.org/wiki/Producer%E2%80%93consumer_problem",
    # httpbin (respuestas rápidas y estables)
    "https://httpbin.org/get",
    "https://httpbin.org/html",
    "https://httpbin.org/json",
    "https://httpbin.org/encoding/utf8",
    "https://httpbin.org/uuid",
    "https://httpbin.org/headers",
    "https://httpbin.org/user-agent",
    "https://httpbin.org/ip",
    "https://httpbin.org/anything",
    "https://httpbin.org/robots.txt",
    # Books to Scrape (sitio diseñado para scraping)
    "https://books.toscrape.com/",
    "https://books.toscrape.com/catalogue/page-1.html",
    "https://books.toscrape.com/catalogue/page-2.html",
    "https://books.toscrape.com/catalogue/page-3.html",
    "https://books.toscrape.com/catalogue/page-4.html",
]

# ── Conjunto GRANDE (50 URLs) — para speedup dramático ─────────────────
URLS_LARGE = URLS_MEDIUM + [
    "https://books.toscrape.com/catalogue/page-5.html",
    "https://books.toscrape.com/catalogue/page-6.html",
    "https://books.toscrape.com/catalogue/page-7.html",
    "https://books.toscrape.com/catalogue/page-8.html",
    "https://books.toscrape.com/catalogue/page-9.html",
    "https://books.toscrape.com/catalogue/page-10.html",
    "https://books.toscrape.com/catalogue/page-11.html",
    "https://books.toscrape.com/catalogue/page-12.html",
    "https://books.toscrape.com/catalogue/page-13.html",
    "https://books.toscrape.com/catalogue/page-14.html",
    "https://en.wikipedia.org/wiki/Race_condition",
    "https://en.wikipedia.org/wiki/Deadlock",
    "https://en.wikipedia.org/wiki/Critical_section",
    "https://en.wikipedia.org/wiki/Monitor_(synchronization)",
    "https://en.wikipedia.org/wiki/Amdahl%27s_law",
    "https://en.wikipedia.org/wiki/Parallel_computing",
    "https://en.wikipedia.org/wiki/Multiprocessing",
    "https://en.wikipedia.org/wiki/Global_interpreter_lock",
    "https://en.wikipedia.org/wiki/Futures_and_promises",
    "https://en.wikipedia.org/wiki/Asynchronous_I/O",
    "https://httpbin.org/base64/SFRUUEJJTiBpcyBhd2Vzb21l",
    "https://httpbin.org/cookies",
    "https://httpbin.org/cache",
    "https://httpbin.org/etag/etag",
    "https://httpbin.org/response-headers?Content-Type=text/html",
]

# ── Conjunto CUSTOM — el usuario puede editar esta lista ───────────────
URLS_CUSTOM: list[str] = []

# ── Mapa por nombre ─────────────────────────────────────────────────────
URL_SETS = {
    "Pequeño (10)":  URLS_SMALL,
    "Mediano (25)":  URLS_MEDIUM,
    "Grande (50)":   URLS_LARGE,
    "Personalizado": URLS_CUSTOM,
}
