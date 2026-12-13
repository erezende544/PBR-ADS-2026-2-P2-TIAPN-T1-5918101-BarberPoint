"""Barber Point - back-end (Python 3 + PostgreSQL).
Serve o front-end estático e uma API JSON sobre o banco criado por db/03_ddl.sql.
Uso: defina DATABASE_URL (ambiente ou .env) e rode  python server.py  ->  http://localhost:8000
O código fica em api/ (regras e rotas) e public/ (telas).
"""

import sys
from http.server import ThreadingHTTPServer

from api.banco import conectar
from api.config import DATABASE_URL, PORT
from api.web import Pedido

if __name__ == "__main__":
    if not DATABASE_URL:
        sys.exit("Defina DATABASE_URL (variável de ambiente ou arquivo .env). Veja o README.")
    with conectar() as c:
        c.execute("SELECT 1 FROM tb_servico LIMIT 1")
    print(f"Barber Point em http://localhost:{PORT}")
    ThreadingHTTPServer(("0.0.0.0", PORT), Pedido).serve_forever()
