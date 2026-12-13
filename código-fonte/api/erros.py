"""Erro que vira resposta HTTP com mensagem para a tela."""


class Erro(Exception):
    def __init__(self, status, msg):
        self.status, self.msg = status, msg
