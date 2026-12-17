"""ErroHTTP (erro com código HTTP, apanhado pelo servidor) e NAO_TRATADO (marca devolvida por uma área quando a rota pedida não é dela)."""


class ErroHTTP(Exception):
    def __init__(self, codigo, msg):
        Exception.__init__(self, msg)
        self.codigo, self.msg = codigo, msg


NAO_TRATADO = object()  # devolvido por uma área quando a rota pedida não é dela (o Pedido tenta a seguinte)
