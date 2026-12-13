"""Configuração lida do ambiente ou do arquivo .env, e constantes do negócio."""

import hashlib, os
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
PUBLICO = BASE / "public"


def carregar_env():
    arquivo = BASE / ".env"
    if arquivo.is_file():
        for linha in arquivo.read_text(encoding="utf-8").splitlines():
            chave, sep, valor = linha.partition("=")
            if sep and not chave.strip().startswith("#") and valor.strip():
                os.environ.setdefault(chave.strip(), valor.strip().strip('"'))


carregar_env()
DATABASE_URL = os.environ.get("DATABASE_URL", "")
SHOP_ID = os.environ.get("SHOP_ID", "")  # código para cadastrar barbeiros; vazio desliga o cadastro
TAXA = float(os.environ.get("TAXA", "0.20"))  # taxa da barbearia (20%)
PORT = int(os.environ.get("PORT", "8000"))
# Envio do código de confirmação; sem essas linhas o cadastro não pede código.
SMTP_HOST = os.environ.get("SMTP_HOST", "")
SMTP_PORT = int(os.environ.get("SMTP_PORT") or 587)
SMTP_USUARIO = os.environ.get("SMTP_USUARIO", "")
SMTP_SENHA = os.environ.get("SMTP_SENHA", "").replace(" ", "")  # o Google mostra em grupos

FUSO = "America/Sao_Paulo"
HORAS = [f"{h:02d}:{m}" for h in range(9, 18) for m in ("00", "30")]
ALFA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
SESSAO_HORAS = 8  # barbeiro
SESSAO_CLIENTE_HORAS = 24 * 30
VALIDADE_CODIGO_SEGUNDOS = 10 * 60  # o código vale nesta janela e na seguinte
MAX_ERROS_POR_EMAIL = 10  # erros de código para o mesmo e-mail, somando todos os IPs
MAX_ERROS, JANELA_SEGUNDOS = 5, 15 * 60  # tentativas erradas por IP antes de bloquear
# Sem coluna de código na lista de espera, o ID público leva uma assinatura para não ser adivinhado.
CHAVE_LISTA = hashlib.sha256(
    b"lista-de-espera|" + (os.environ.get("SEGREDO_LISTA") or DATABASE_URL).encode()
).digest()

SITUACOES = {
    "PENDENTE": "pendente",
    "CONFIRMADO": "confirmado",
    "CONCLUIDO": "concluído",
    "CANCELADO": "cancelado",
    "RECUSADO": "recusado",
    "FALTOU": "faltou",
}
ATIVOS = ["PENDENTE", "CONFIRMADO", "CONCLUIDO"]
PAGAMENTOS = {None: "aguardando", "LIBERADO": "liberado", "PAGO": "pago"}
