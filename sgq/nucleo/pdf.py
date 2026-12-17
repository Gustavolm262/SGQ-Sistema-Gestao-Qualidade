"""Escritor de PDF do programa (fichas em PDF de Soldadura, Máquinas e RMM).

Não há nenhuma biblioteca de PDF no programa (só a biblioteca padrão), por isso este ficheiro escreve o PDF «à mão»: um PDF simples é só texto
organizado em objetos numerados. Usamos as fontes Helvetica e Helvetica-Bold, que qualquer leitor de PDF já traz (não é preciso embutir fontes),
e a codificação WinAnsi (cp1252), que tem todas as letras acentuadas do português.
"""

import datetime
import unicodedata
import zlib

A4 = (595.28, 841.89)  # pontos (1 pt = 1/72 polegada)
MARGEM = 42

# Larguras da Helvetica (milésimos do corpo) para os carateres ASCII 32..126; servem para quebrar linhas sem as deixar sair da página.
_LARG = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 278, 278, 584, 584, 584, 556,
         1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556,
         333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584]


def largura(txt, corpo, negrito=False):
    t = 0
    for ch in txt:
        base = unicodedata.normalize("NFD", ch)[0]
        o = ord(base)
        t += _LARG[o - 32] if 32 <= o <= 126 else 556
    return t * corpo / 1000.0 * (1.06 if negrito else 1.0)


def quebrar(txt, maximo, corpo, negrito=False):
    """Parte um texto em linhas que cabem em «maximo» pontos."""
    linhas, atual = [], ""
    for palavra in str(txt).split():
        tent = (atual + " " + palavra).strip()
        if atual and largura(tent, corpo, negrito) > maximo:
            linhas.append(atual)
            atual = palavra
        else:
            atual = tent
    if atual:
        linhas.append(atual)
    return linhas or [""]


_TROCAS = {"≠": "diferente de", "≥": ">=", "≤": "<=", "→": "->", "ø": "Ø"}


def _esc(txt):
    txt = str(txt)
    for a, b_ in _TROCAS.items():
        txt = txt.replace(a, b_)
    b = txt.encode("cp1252", "replace")
    return b.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


class Pdf:
    """Escritor mínimo: páginas A4 com texto, linhas e retângulos."""

    def __init__(self, rodape):
        self.paginas = []
        self.rodape = rodape
        self.y = 0
        self.nova_pagina()

    def nova_pagina(self):
        self.paginas.append([])
        self.y = A4[1] - MARGEM

    def _op(self, s):
        self.paginas[-1].append(s if isinstance(s, bytes) else s.encode("latin-1"))

    def texto(self, x, y, txt, corpo=10, negrito=False, cinza=0.0):
        self._op(b"BT /%s %g Tf %g g %.2f %.2f Td (" % (b"F2" if negrito else b"F1", corpo, cinza, x, y) + _esc(txt) + b") Tj ET")

    def linha(self, x1, y1, x2, y2, cinza=0.75):
        self._op("%g G 0.6 w %.2f %.2f m %.2f %.2f l S" % (cinza, x1, y1, x2, y2))

    def retangulo(self, x, y, w, h, cinza):
        self._op("%g g %.2f %.2f %.2f %.2f re f 0 g" % (cinza, x, y, w, h))

    def espaco(self, h):
        self.y -= h

    def garantir(self, h):
        if self.y - h < MARGEM + 20:
            self.nova_pagina()

    def paragrafo(self, txt, corpo=10, negrito=False, recuo=0, entre=3, cinza=0.0):
        for ln in quebrar(txt, A4[0] - 2 * MARGEM - recuo, corpo, negrito):
            self.garantir(corpo + entre)
            self.texto(MARGEM + recuo, self.y - corpo, ln, corpo, negrito, cinza)
            self.y -= corpo + entre

    def par(self, rotulo, valor, recuo=0):
        """«Rótulo: valor» com o rótulo a negrito."""
        valor = str(valor if valor not in (None, "") else "—")
        lw = largura(rotulo, 9.5, True) + 5
        linhas = quebrar(valor, A4[0] - 2 * MARGEM - recuo - lw, 9.5)
        for i, ln in enumerate(linhas):
            self.garantir(14)
            if i == 0:
                self.texto(MARGEM + recuo, self.y - 9.5, rotulo, 9.5, True)
            self.texto(MARGEM + recuo + lw, self.y - 9.5, ln, 9.5)
            self.y -= 13

    def titulo_secao(self, txt):
        self.garantir(40)
        self.espaco(8)
        self.texto(MARGEM, self.y - 12, txt, 12, True)
        self.y -= 16
        self.linha(MARGEM, self.y, A4[0] - MARGEM, self.y)
        self.espaco(6)

    def cabecalho(self, titulo, subtitulo):
        """Faixa cinzenta no topo da primeira página com o título e uma linha de apoio."""
        self.retangulo(0, A4[1] - 74, A4[0], 74, 0.93)
        self.texto(MARGEM, A4[1] - 34, titulo, 20, True)
        self.texto(MARGEM, A4[1] - 56, subtitulo, 12)
        self.y = A4[1] - 92

    def tabela(self, colunas, linhas, corpo=8.5, vazio="Sem registos."):
        """Tabela simples. `colunas` = [(título, peso)]: os pesos repartem a largura útil. As linhas quebram dentro da célula e a tabela
        passa à página seguinte repetindo o cabeçalho."""
        total = float(sum(p for _, p in colunas))
        util = A4[0] - 2 * MARGEM
        larg = [util * p / total for _, p in colunas]
        pad = 3

        def cabeca():
            self.garantir(30)
            self.retangulo(MARGEM, self.y - corpo - 6, util, corpo + 7, 0.9)
            x = MARGEM
            for (t, _), w in zip(colunas, larg):
                self.texto(x + pad, self.y - corpo - 2, t, corpo, True)
                x += w
            self.y -= corpo + 9
        if not linhas:
            self.paragrafo(vazio, 9.5, cinza=0.35)
            return
        cabeca()
        for ln in linhas:
            cel = [quebrar(v if v not in (None, "") else "—", w - 2 * pad, corpo) for v, w in zip(ln, larg)]
            h = max(len(x) for x in cel) * (corpo + 2) + 3
            if self.y - h < MARGEM + 20:
                self.nova_pagina()
                cabeca()
            x = MARGEM
            for linhas_c, w in zip(cel, larg):
                for i, t in enumerate(linhas_c):
                    self.texto(x + pad, self.y - corpo - i * (corpo + 2), t, corpo)
                x += w
            self.y -= h
            self.linha(MARGEM, self.y, A4[0] - MARGEM, self.y, 0.88)
        self.espaco(4)

    def bytes(self):
        objs = []  # corpo de cada objeto (o número é a posição + 1)
        n = len(self.paginas)
        # 1 catálogo, 2 páginas, 3 e 4 fontes; depois, por página, um objeto da página e outro com o conteúdo
        objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
        kids = " ".join("%d 0 R" % (5 + 2 * i) for i in range(n))
        objs.append(("<< /Type /Pages /Kids [%s] /Count %d >>" % (kids, n)).encode())
        objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
        for i, ops in enumerate(self.paginas):
            rod = b"BT /F1 8 Tf 0.45 g %.2f 24 Td (" % MARGEM + _esc("%s  ·  página %d de %d" % (self.rodape, i + 1, n)) + b") Tj ET"
            fluxo = zlib.compress(b"\n".join(ops + [rod]))
            objs.append(("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.2f %.2f] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents %d 0 R >>"
                         % (A4[0], A4[1], 6 + 2 * i)).encode())
            objs.append(b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(fluxo) + fluxo + b"\nendstream")
        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        pos = []
        for i, o in enumerate(objs):
            pos.append(len(out))
            out += b"%d 0 obj\n" % (i + 1) + o + b"\nendobj\n"
        xref = len(out)
        out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
        for p in pos:
            out += b"%010d 00000 n \n" % p
        out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
        return bytes(out)


def data(v):
    """«2026-03-05» → «05/03/2026» (devolve o texto como veio se não for uma data)."""
    if not v:
        return ""
    try:
        return datetime.date.fromisoformat(str(v)[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return str(v)


def dias(v):
    return "" if v is None else " (%s dias)" % v if v >= 0 else " (há %d dias)" % -v


def hoje():
    return datetime.date.today().strftime("%d/%m/%Y")
