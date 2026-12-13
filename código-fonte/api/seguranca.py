"""Senhas, limite de tentativas e ID assinado da lista de espera."""

import hashlib, hmac, secrets, threading, time

from .config import CHAVE_LISTA, JANELA_SEGUNDOS, MAX_ERROS, VALIDADE_CODIGO_SEGUNDOS
from .erros import Erro

erros_por_chave, trava_erros = {}, threading.Lock()


def contar_tentativa(chave, maximo=MAX_ERROS):
    """Conta a tentativa antes de conferir, para pedidos em paralelo não passarem do limite."""
    with trava_erros:
        agora = time.monotonic()
        recentes = [t for t in erros_por_chave.get(chave, []) if agora - t < JANELA_SEGUNDOS]
        erros_por_chave[chave] = recentes
        if len(recentes) >= maximo:
            raise Erro(429, "Muitas tentativas erradas. Aguarde 15 minutos.")
        recentes.append(agora)


def tentativa_certa(chave):
    # Descarta só esta: acertar uma conta própria não zera os erros contra as outras.
    with trava_erros:
        if erros_por_chave.get(chave):
            erros_por_chave[chave].pop()


def hash_senha(senha, salt):
    return hashlib.pbkdf2_hmac("sha256", senha.encode(), bytes.fromhex(salt), 120_000).hex()


def senha_confere(senha, usuario):
    try:
        return secrets.compare_digest(
            usuario["ds_senha_hash"], hash_senha(senha, usuario["ds_salt"])
        )
    except ValueError:  # usuários dos dados de teste não têm hash válido
        return False


def id_publico(n):
    return f"{n}.{hmac.new(CHAVE_LISTA, str(n).encode(), hashlib.sha256).hexdigest()[:20]}"


def id_da_lista(publico):
    n = publico.partition(".")[0]
    if not n.isdigit() or not hmac.compare_digest(id_publico(int(n)).encode(), publico.encode()):
        raise Erro(404, "Item não encontrado.")
    return int(n)


def codigo_do_email(email, janela=None):
    """Código de 6 dígitos calculado do e-mail e do horário: não precisa ser guardado."""
    if janela is None:
        janela = int(time.time() // VALIDADE_CODIGO_SEGUNDOS)
    resumo = hmac.new(CHAVE_LISTA, f"codigo|{email}|{janela}".encode(), hashlib.sha256).digest()
    return f"{int.from_bytes(resumo[:4], 'big') % 1_000_000:06d}"


def codigo_confere(email, codigo):
    agora = int(time.time() // VALIDADE_CODIGO_SEGUNDOS)
    return any(
        hmac.compare_digest(codigo_do_email(email, janela).encode(), codigo.encode())
        for janela in (agora, agora - 1)
    )
