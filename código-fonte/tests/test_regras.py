"""Regras que dá para conferir sem banco: senha, limite, ID da lista, horários e ações."""

import unittest
from datetime import date

from api import agendamentos, contas, horarios, seguranca
from api.erros import Erro


class BancoFalso:
    """Responde às consultas com o que o teste combinou e guarda o que foi gravado."""

    def __init__(self, *respostas):
        self.respostas, self.comandos = list(respostas), []

    def execute(self, sql, args=()):
        self.comandos.append((sql, args))
        return self

    def fetchall(self):
        return self.respostas.pop(0)

    def fetchone(self):
        return self.respostas.pop(0)


class Seguranca(unittest.TestCase):
    def test_sexta_tentativa_errada_e_bloqueada(self):
        for _ in range(5):
            seguranca.contar_tentativa("teste-limite")
        with self.assertRaises(Erro) as e:
            seguranca.contar_tentativa("teste-limite")
        self.assertEqual(e.exception.status, 429)

    def test_id_da_lista_adulterado_nao_vale(self):
        publico = seguranca.id_publico(7)
        self.assertEqual(seguranca.id_da_lista(publico), 7)
        with self.assertRaises(Erro):
            seguranca.id_da_lista("8" + publico[1:])

    def test_senha_confere_so_com_a_certa(self):
        salt = "ab" * 16
        usuario = {"ds_salt": salt, "ds_senha_hash": seguranca.hash_senha("certa1", salt)}
        self.assertTrue(seguranca.senha_confere("certa1", usuario))
        self.assertFalse(seguranca.senha_confere("errada", usuario))


class Horarios(unittest.TestCase):
    def test_separa_ocupado_de_fora_do_expediente(self):
        banco = BancoFalso([{"ini": "09:00", "fim": "12:00"}], [{"ini": "10:00", "fim": "11:00"}])
        h = horarios.horarios_do_dia(banco, 1, date(2026, 12, 14))
        self.assertEqual(h["ocupados"], ["10:00", "10:30"])
        self.assertIn("12:00", h["fora"])
        self.assertNotIn("09:00", h["fora"])

    def test_data_invalida(self):
        with self.assertRaises(Erro):
            horarios.validar_data("31/12/2026")


class Acoes(unittest.TestCase):
    def test_cliente_nao_cancela_agendamento_de_outro(self):
        banco = BancoFalso()
        alheio = {"id": 1, "cliente_id": 2, "status": "pendente"}
        with self.assertRaises(Erro) as e:
            agendamentos.cancelar_pelo_cliente(banco, alheio, 3, ("a@example.com", "ip"))
        self.assertEqual(e.exception.status, 404)
        self.assertEqual(banco.comandos, [])

    def test_so_conclui_o_que_foi_confirmado(self):
        banco = BancoFalso()
        with self.assertRaises(Erro):
            agendamentos.acao_do_barbeiro(
                banco, {"id": 1, "status": "pendente"}, "concluir", None, (None, "ip")
            )
        self.assertEqual(banco.comandos, [])

    def test_concluir_libera_o_pagamento(self):
        banco = BancoFalso()
        agendamentos.acao_do_barbeiro(
            banco, {"id": 1, "status": "confirmado"}, "concluir", None, (None, "ip")
        )
        self.assertIn("INSERT INTO tb_pagamento", banco.comandos[-1][0])



class ServicosDoBarbeiro(unittest.TestCase):
    def test_precisa_de_ao_menos_um(self):
        with self.assertRaises(Erro):
            contas.servicos_escolhidos(BancoFalso(), [])

    def test_servico_que_nao_existe(self):
        with self.assertRaises(Erro):
            contas.servicos_escolhidos(BancoFalso([{"id": 1}]), [1, 99])

    def test_aceita_os_do_catalogo_sem_repetir(self):
        banco = BancoFalso([{"id": 1}, {"id": 2}])
        self.assertEqual(contas.servicos_escolhidos(banco, [2, 1, 1]), [1, 2])


class ReservaComBarbeiro(unittest.TestCase):
    def test_barbeiro_precisa_fazer_todos_os_servicos(self):
        servicos = [{"id": i, "vl_preco": 10, "nr_duracao_minutos": 30} for i in (1, 2)]
        banco = BancoFalso(servicos, {"id": 1}, {"id": 3}, {"n": 1})
        with self.assertRaises(Erro) as e:
            agendamentos.validar_reserva(banco, {"servicos": [1, 2], "forma": "Pix", "barbeiro_id": 3})
        self.assertIn("não faz todos", e.exception.msg)


class PortaDeEntrada(unittest.TestCase):
    def entrar(self, papel_da_conta, porta):
        conta = {"id": 1, "dono": 2, "nome": "Ana", "ds_email": "ana@example.com", "forma": None, "papel": papel_da_conta}
        conta["ds_salt"] = "00" * 16
        conta["ds_senha_hash"] = seguranca.hash_senha("segredo1", conta["ds_salt"])
        banco = BancoFalso(conta)
        try:
            return contas.entrar(banco, {"email": "ana@example.com", "senha": "segredo1", "papel": porta}, "porta")[0]
        finally:
            self.gravou = any("INSERT" in sql for sql, _ in banco.comandos)

    def test_cada_conta_so_entra_pela_sua_porta(self):
        for conta, porta in (("cliente", "barbeiro"), ("barbeiro", "cliente"), ("cliente", None)):
            with self.assertRaises(Erro) as e:
                self.entrar(conta, porta)
            self.assertEqual(e.exception.status, 403)
            self.assertFalse(self.gravou)  # não abre sessão
        for papel in ("cliente", "barbeiro"):
            self.assertEqual(self.entrar(papel, papel), 200)


if __name__ == "__main__":
    unittest.main()
