"""Envio do código de confirmação por e-mail (SMTP)."""

import smtplib, ssl, sys
from email.message import EmailMessage

from .config import SMTP_HOST, SMTP_PORT, SMTP_SENHA, SMTP_USUARIO
from .erros import Erro


def ligado():
    """Sem SMTP no .env o cadastro não pede código."""
    return bool(SMTP_HOST and SMTP_USUARIO and SMTP_SENHA)


def enviar_codigo(destino, codigo):
    mensagem = EmailMessage()
    mensagem["Subject"] = "Seu código da Barber Point"
    mensagem["From"] = SMTP_USUARIO
    mensagem["To"] = destino
    mensagem.set_content(
        f"Seu código de confirmação é {codigo}.\n\n"
        "Ele vale por até 20 minutos. Se você não pediu este código, ignore este e-mail."
    )
    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as servidor:
            servidor.starttls(context=ssl.create_default_context())
            servidor.login(SMTP_USUARIO, SMTP_SENHA)
            servidor.send_message(mensagem, to_addrs=[destino])
    except (OSError, smtplib.SMTPException) as e:
        print(f"Erro no envio de e-mail: {type(e).__name__}", file=sys.stderr)
        raise Erro(502, "Não foi possível enviar o e-mail. Tente de novo.")
