"""Limite do tamanho do pedido."""

import io
import unittest
from unittest import mock

from api import web
from api.erros import Erro


def enviar_corpo(tamanho_declarado):
    """Passa um POST pelo servidor, sem rede nem banco, e devolve o status do erro (ou None)."""
    pedido = web.Pedido.__new__(web.Pedido)
    pedido.path = "/api/login"
    pedido.headers = {"Content-Length": str(tamanho_declarado)}
    pedido.rfile = io.BytesIO(b"{}".ljust(max(tamanho_declarado, 0)))
    pedido.rota = lambda *a: None
    with mock.patch.object(web, "conectar", mock.MagicMock()):
        try:
            pedido.tratar("POST")
        except Erro as e:
            return e.status
    return None


class TamanhoDoPedido(unittest.TestCase):
    def test_aceita_ate_64_kib(self):
        self.assertIsNone(enviar_corpo(64 * 1024))

    def test_recusa_um_byte_acima(self):
        self.assertEqual(enviar_corpo(64 * 1024 + 1), 413)

    def test_recusa_tamanho_negativo(self):
        self.assertEqual(enviar_corpo(-1), 413)


if __name__ == "__main__":
    unittest.main()
