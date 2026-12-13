"""Cria ou troca a senha de um barbeiro já cadastrado (os dos dados de teste não têm senha).
Uso: python scripts/definir_senha.py
"""
import getpass, secrets, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from api.banco import conectar, um
from api.config import DATABASE_URL
from api.seguranca import hash_senha

if not DATABASE_URL:
    sys.exit("Defina DATABASE_URL (variável de ambiente ou arquivo .env).")
email = input("E-mail do barbeiro: ").strip().lower()
senha = getpass.getpass("Nova senha (6+ caracteres): ")
if len(senha) < 6 or senha != getpass.getpass("Repita a senha: "):
    sys.exit("Senha curta ou diferente da repetição. Nada foi alterado.")
salt = secrets.token_hex(16)
with conectar() as c:
    r = um(c, """UPDATE tb_usuario SET ds_senha_hash = %s, ds_salt = %s, cd_login_movimentacao = 'definir_senha', ip_movimentacao = NULL
                  WHERE lower(ds_email) = %s AND id_barbeiro IS NOT NULL AND st_registro = 'ATIVO'
                  RETURNING id""", hash_senha(senha, salt), salt, email)
    if r:    # troca de senha encerra as sessões abertas
        c.execute("DELETE FROM tb_sessao WHERE id_usuario = %s", (r["id"],))
print("Senha definida." if r else "Nenhum barbeiro ativo com esse e-mail.")
