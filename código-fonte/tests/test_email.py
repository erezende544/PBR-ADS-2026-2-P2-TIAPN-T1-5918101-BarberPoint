"""Código de confirmação enviado por e-mail."""

import unittest
from unittest import mock

from api import contas, seguranca
from api.erros import Erro

from test_regras import BancoFalso

DADOS = {
    "nome": "Ana",
    "telefone": "31900000000",
    "senha": "segredo1",
    "forma": "Pix",
}
FORMA = {"id": 1, "nm_nome": "Pix"}


class CadastroComCodigo(unittest.TestCase):
    def setUp(self):
        seguranca.erros_por_chave.clear()
        self.correio = mock.patch.object(contas, "correio").start()
        self.correio.ligado.return_value = True
        self.addCleanup(mock.patch.stopall)

    def cadastrar(self, banco, **extra):
        return contas.cadastrar_cliente(banco, DADOS | {"email": "ana@example.com"} | extra, "ip")

    def gravou(self, banco):
        return any("INSERT" in sql for sql, _ in banco.comandos)

    def test_sem_codigo_so_envia_e_nao_cria_conta(self):
        banco = BancoFalso(FORMA, None)
        status, corpo = self.cadastrar(banco)
        self.assertEqual((status, corpo), (202, {"validar": "ana@example.com"}))
        self.correio.enviar_codigo.assert_called_once_with(
            "ana@example.com", seguranca.codigo_do_email("ana@example.com")
        )
        self.assertFalse(self.gravou(banco))

    def test_codigo_errado_nao_cria_conta(self):
        banco = BancoFalso(FORMA, None)
        certo = seguranca.codigo_do_email("ana@example.com")
        with self.assertRaises(Erro):
            self.cadastrar(banco, codigo=f"{(int(certo) + 1) % 1_000_000:06d}")
        self.assertFalse(self.gravou(banco))

    def test_codigo_certo_cria_conta_validada(self):
        banco = BancoFalso(FORMA, None, {"id": 5}, {"id": 9})
        codigo = seguranca.codigo_do_email("ana@example.com")
        status = self.cadastrar(banco, codigo=codigo)[0]
        self.assertEqual(status, 200)
        usuario = next(a for sql, a in banco.comandos if "INSERT INTO tb_usuario" in sql)
        self.assertIs(usuario[-1], True)  # grava a data da validação

    def test_codigo_vence_depois_de_duas_janelas(self):
        with mock.patch.object(seguranca.time, "time", return_value=1_000_000):
            codigo = seguranca.codigo_do_email("ana@example.com")
        with mock.patch.object(seguranca.time, "time", return_value=1_000_000 + 25 * 60):
            self.assertFalse(seguranca.codigo_confere("ana@example.com", codigo))

    def test_limita_os_envios_para_o_mesmo_email(self):
        for n in range(5):
            contas.validar_contato(BancoFalso(None), "ana@example.com", None, f"ip{n}")
        with self.assertRaises(Erro) as e:
            contas.validar_contato(BancoFalso(None), "ana@example.com", None, "ip9")
        self.assertEqual(e.exception.status, 429)

    def barbeiro(self, banco, **extra):
        dados = DADOS | {"email": "beto@example.com", "shop": "loja", "servicos": [2]} | extra
        with mock.patch.object(contas, "SHOP_ID", "loja"):
            return contas.cadastrar_barbeiro(banco, dados, "ip")

    def test_barbeiro_sem_codigo_nao_cria_conta(self):
        banco = BancoFalso([{"id": 2}], None)
        self.assertEqual(self.barbeiro(banco)[0], 202)
        self.assertFalse(self.gravou(banco))

    def test_barbeiro_grava_so_os_servicos_marcados(self):
        banco = BancoFalso([{"id": 2}], None, {"id": 7}, {"id": 9})
        codigo = seguranca.codigo_do_email("beto@example.com")
        self.assertEqual(self.barbeiro(banco, codigo=codigo)[0], 200)
        args = next(a for sql, a in banco.comandos if "INSERT INTO tb_barbeiro_servico" in sql)
        self.assertEqual(args[-1], [2])

    def test_barbeiro_sem_servico_e_recusado(self):
        with self.assertRaises(Erro):
            self.barbeiro(BancoFalso(), servicos=[])
        self.correio.enviar_codigo.assert_not_called()

    def errar(self, ip, email="ana@example.com"):
        certo = seguranca.codigo_do_email(email)
        errado = f"{(int(certo) + 1) % 1_000_000:06d}"
        with self.assertRaises(Erro) as e:
            contas.validar_contato(BancoFalso(None), email, errado, ip)
        return e.exception.status

    def test_sexto_codigo_errado_do_mesmo_ip_e_bloqueado(self):
        self.assertEqual([self.errar("ip", f"a{n}@example.com") for n in range(6)], [400] * 5 + [429])

    def test_limite_de_codigo_por_email_vale_entre_ips(self):
        status = [self.errar(f"ip{n}") for n in range(11)]
        self.assertEqual(status, [400] * 10 + [429])

    def test_codigo_de_um_email_nao_vale_para_outro(self):
        codigo = seguranca.codigo_do_email("ana@example.com")
        self.assertFalse(seguranca.codigo_confere("bia@example.com", codigo))

    def test_limita_os_envios_do_mesmo_ip(self):
        for n in range(5):
            contas.validar_contato(BancoFalso(None), f"a{n}@example.com", None, "ip")
        with self.assertRaises(Erro):
            contas.validar_contato(BancoFalso(None), "z@example.com", None, "ip")

    def test_variacoes_do_mesmo_endereco_dividem_o_limite(self):
        variacoes = ["ana@gmail.com", "a.na@gmail.com", "ana+1@gmail.com", "an.a+2@googlemail.com", "a.n.a@gmail.com"]
        for n, email in enumerate(variacoes):
            contas.validar_contato(BancoFalso(None), email, None, f"ip{n}")
        with self.assertRaises(Erro):
            contas.validar_contato(BancoFalso(None), "ana+3@gmail.com", None, "ip9")

    def test_email_ja_cadastrado_tambem_conta_no_limite(self):
        status = []
        for _ in range(6):
            with self.assertRaises(Erro) as e:
                contas.validar_contato(BancoFalso({"?": 1}), "ana@example.com", None, "ip")
            status.append(e.exception.status)
        self.assertEqual(status, [409] * 5 + [429])
        for codigo in (None, "000000"):
            with self.assertRaises(Erro) as e:
                contas.validar_contato(BancoFalso(None), "novo@example.com", codigo, "ip")
            self.assertEqual(e.exception.status, 429)

    def test_enderecos_que_o_envio_reescreveria_sao_recusados(self):
        for email in ("ana(1)@example.com", "x:ana@example.com", "ana@(a)example.com", "():@x.com"):
            with self.assertRaises(Erro, msg=email):
                self.cadastrar(BancoFalso(), email=email)
        self.correio.enviar_codigo.assert_not_called()

    def test_caracteres_validos_continuam_aceitos(self):
        for email in ("ana&bia@example.com", "ana.o'neil+x@sub.example.com"):
            self.assertTrue(contas.EMAIL.match(email), email)

    def test_dois_enderecos_no_mesmo_campo_sao_recusados(self):
        with self.assertRaises(Erro):
            self.cadastrar(BancoFalso(), email="a@x.com,b@y.com")
        self.correio.enviar_codigo.assert_not_called()


if __name__ == "__main__":
    unittest.main()
