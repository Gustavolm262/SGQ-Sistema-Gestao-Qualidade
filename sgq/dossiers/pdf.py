"""Dossiers › o PDF único do dossier: capa com fundo, índice paginado, separadores de capítulo e de item e os documentos carregados, com marcadores.

As páginas desenhadas (capa, índice, separadores, páginas de imagens) são escritas aqui «à mão» (letra Helvetica, que qualquer leitor traz); os PDFs carregados
são juntados tal como estão com o pacote pypdf (e o Pillow para a capa e as imagens), como no «PDF único» da Soldadura. Sem eles o programa explica o que instalar."""

import io
import os
import zlib

from sgq.dossiers import dados as D
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.pdf import A4, _esc, largura, quebrar

W, H = A4
ASSETS = os.path.join(os.path.dirname(__file__), "assets")
RPP = 19  # linhas do índice por página


def _cor(h):
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (1, 3, 5))


COP, COPL, TX, GR, LN, WH = _cor("#b1835f"), _cor("#f3ece6"), _cor("#2e2e2e"), _cor("#8e8e8e"), _cor("#e4e4e4"), (1, 1, 1)
F_R, F_B, F_I = "F1", "F2", "F3"  # Helvetica, Helvetica-Bold, Helvetica-Oblique


class Desenho:
    """Um PDF de páginas A4 desenhadas (texto, linhas, retângulos, triângulos e imagens)."""

    def __init__(self):
        self.pags = []  # [(operações, {nome: imagem})]
        self.imgs = []  # [(w, h, dados JPEG)]

    def nova(self):
        self.pags.append(([], {}))
        return len(self.pags) - 1

    def _o(self, s):
        self.pags[-1][0].append(s.encode("latin-1") if isinstance(s, str) else s)

    def imagem_jpeg(self, jpg, w, h):
        self.imgs.append((w, h, jpg))
        return len(self.imgs) - 1

    def img(self, i, x, y, w, h):
        self.pags[-1][1]["Im%d" % i] = i
        self._o("q %.2f 0 0 %.2f %.2f %.2f cm /Im%d Do Q" % (w, h, x, y, i))

    def rect(self, x, y, w, h, cor):
        self._o("%.3f %.3f %.3f rg %.2f %.2f %.2f %.2f re f" % (cor + (x, y, w, h)))

    def linha(self, x1, y1, x2, y2, cor=LN, esp=0.6):
        self._o("%.3f %.3f %.3f RG %g w %.2f %.2f m %.2f %.2f l S" % (cor + (esp, x1, y1, x2, y2)))

    def tri(self, pts, cor):
        (a, b), (c, d), (e, f) = pts
        self._o("%.3f %.3f %.3f rg %.2f %.2f m %.2f %.2f l %.2f %.2f l f" % (cor + (a, b, c, d, e, f)))

    def texto(self, x, y, t, corpo, fonte=F_R, cor=TX, esp=0.0, dir=False):
        t = str(t or "")
        if dir:
            x -= largura(t, corpo, fonte == F_B) + esp * max(len(t) - 1, 0)
        self._o(b"BT /%s %g Tf %.3f %.3f %.3f rg %g Tc %.2f %.2f Td (" % ((fonte.encode(), corpo) + cor + (esp, x, y)) + _esc(t) + b") Tj ET")

    def par(self, x, y, t, corpo, larg, ent, fonte=F_R, cor=TX):
        """Texto que quebra em linhas; devolve o y seguinte."""
        for ln in quebrar(t, larg, corpo, fonte == F_B) if t else []:
            self.texto(x, y, ln, corpo, fonte, cor)
            y -= ent
        return y

    def bytes(self):
        objs = [b"<< /Type /Catalog /Pages 2 0 R >>", None,
                b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
                b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
                b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Oblique /Encoding /WinAnsiEncoding >>"]
        base_img = len(objs) + 1
        for w, h, jpg in self.imgs:
            objs.append(b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length %d >>\nstream\n" % (w, h, len(jpg)) + jpg + b"\nendstream")
        pg0 = len(objs) + 1
        kids = " ".join("%d 0 R" % (pg0 + 2 * i) for i in range(len(self.pags)))
        objs[1] = ("<< /Type /Pages /Kids [%s] /Count %d >>" % (kids, len(self.pags))).encode()
        for i, (ops, ims) in enumerate(self.pags):
            xo = " ".join("/%s %d 0 R" % (k, base_img + v) for k, v in ims.items())
            fl = zlib.compress(b"\n".join(ops))
            objs.append(("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.2f %.2f] /Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >> /XObject << %s >> >> /Contents %d 0 R >>" % (W, H, xo, pg0 + 2 * i + 1)).encode())
            objs.append(b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(fl) + fl + b"\nendstream")
        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        pos = []
        for i, o in enumerate(objs):
            pos.append(len(out))
            out += b"%d 0 obj\n" % (i + 1) + o + b"\nendobj\n"
        xr = len(out)
        out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
        for p in pos:
            out += b"%010d 00000 n \n" % p
        out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xr)
        return bytes(out)


def _jpeg(origem, max_lado=2000, branco=True):
    """Imagem (caminho ou bytes) → JPEG RGB (bytes, largura, altura), reduzida se for muito grande. A transparência fica sobre branco."""
    from PIL import Image
    im = Image.open(origem if isinstance(origem, str) else io.BytesIO(origem))
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        fundo = Image.new("RGB", im.size, (255, 255, 255))
        fundo.paste(im, mask=im.split()[-1])
        im = fundo
    else:
        im = im.convert("RGB")
    if max(im.size) > max_lado:
        k = max_lado / float(max(im.size))
        im = im.resize((max(1, int(im.size[0] * k)), max(1, int(im.size[1] * k))))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=88)
    return b.getvalue(), im.size[0], im.size[1]


# ---------------------------------------------------------------- páginas desenhadas
class Paginas:
    def __init__(self):
        self.d = Desenho()
        j, w, h = _jpeg(os.path.join(ASSETS, "logo.png"), 800)
        self.logo = (self.d.imagem_jpeg(j, w, h), w, h)
        j, w, h = _jpeg(os.path.join(ASSETS, "fundo.jpg"), 1800)
        self.fundo = (self.d.imagem_jpeg(j, w, h), w, h)

    def _logo(self):
        i, w, h = self.logo
        alt = 25.0
        self.d.img(i, 42, H - 67, alt * w / h, alt)

    def corner(self, s, cor):
        self.d.tri([(W - s, H), (W, H), (W, H - s)], cor)

    def cabeca(self):
        d = self.d
        self._logo()
        d.texto(W - 48, H - 48, "DOSSIER DE CONTROLO DE QUALIDADE", 7, F_B, TX, 1.3, True)
        d.texto(W - 48, H - 60, "Quality Control Dossier", 8, F_I, GR, 0, True)
        d.texto(W - 48, H - 70, "Dossier de Contrôle de la Qualité", 8, F_I, GR, 0, True)
        d.linha(42, H - 88, W - 48, H - 88)

    def pe(self, grande):
        d = self.d
        if grande:
            self.corner(300, COPL)
        self.corner(120, COP)
        d.linha(42, 46, W - 170, 46)
        d.texto(42, 28, "EMPRESA EXEMPLO  ·  ESTRUTURAS METÁLICAS", 6.8, F_B, _cor("#9a9a9a"), 1.0)
        d.texto(42, 16, "EN 1090-1  ·  ISO 9001:2015  ·  www.empresa-exemplo.pt", 7.3, F_R, _cor("#a8a8a8"))

    def abas(self, ativa, n):
        d = self.d
        for i in range(1, n + 1):
            h = min(58, 330.0 / n - 10)
            y = H - 205 - (i - 1) * (h + 10)
            on = i == ativa
            w = 24 if on else 14
            d.rect(W - w, y, w, h, COP if on else COPL)
            s = str(i)
            d.texto(W - w / 2.0 - largura(s, 9.5, on) / 2.0, y + h / 2.0 - 3.3, s, 9.5, F_B if on else F_R, WH if on else _cor("#c3b2a3"))

    def titulos(self, x, y, o, a, b, w):
        d = self.d
        y = d.par(x, y, o["pt"], a, w, a * 1.15, F_B, TX)
        y = d.par(x, y - 2, o.get("en", ""), b, w, b * 1.25, F_I, GR)
        y = d.par(x, y + 1, o.get("fr", ""), b, w, b * 1.25, F_I, GR)
        d.rect(x, y - 6, 44, 2.2, COP)
        return y

    def conteudo(self, x, y, lista, w):
        d = self.d
        d.texto(x, y, "CONTEÚDO  ·  CONTENTS  ·  CONTENU", 7, F_B, COP, 1.3)
        y -= 16
        for n, o in lista:
            if y < 120:
                break
            d.linha(x, y + 9, x + w, y + 9, LN, 0.5)
            y -= 6
            d.texto(x, y - 4, n, 10, F_B, COP)
            y2 = d.par(x + 48, y - 4, o["pt"], 10.5, w - 48, 13, F_R, TX)
            if o.get("en"):
                y2 = d.par(x + 48, y2 + 1, o["en"], 8.5, w - 48, 10.5, F_I, GR)
            if o.get("fr"):
                y2 = d.par(x + 48, y2 + 0.5, o["fr"], 8.5, w - 48, 10.5, F_I, GR)
            y = y2 - 8
        d.linha(x, y + 9, x + w, y + 9, LN, 0.5)

    def sep_capitulo(self, n, ci, o, lista, nch):
        d = self.d
        d.nova()
        self.pe(True)
        self.cabeca()
        self.abas(ci, nch)
        d.texto(42, H - 170, "CAPÍTULO  ·  CHAPTER  ·  CHAPITRE", 7.5, F_B, COP, 1.5)
        d.texto(32, H - 340, n.zfill(2), 190, F_R, COP)
        y = self.titulos(42, H - 395, o, 34, 15, 440)
        if lista:
            self.conteudo(42, y - 44, lista, 430)

    def sep_item(self, n, ci, cap, o, lista, nch):
        d = self.d
        d.nova()
        self.pe(False)
        self.cabeca()
        self.abas(ci, nch)
        t = ("%02d  ·  %s%s%s" % (ci, cap["pt"].upper(), "  /  " + cap["en"].upper() if cap.get("en") else "", "  /  " + cap["fr"].upper() if cap.get("fr") else ""))[:95]
        d.texto(42, H - 170, t, 7.2, F_B, COP, 1.2)
        d.texto(37, H - 292, n, 112, F_R, COP)
        y = self.titulos(42, H - 345, o, 26, 13, 460) - 26
        if lista:
            self.conteudo(42, y - 22, lista, 460)

    def capa(self, ob):
        d = self.d
        d.nova()
        i, w, h = self.fundo
        d.img(i, 0, 0, W, H)
        x = 108
        d.texto(x, H - 445, "DOSSIER DE CONTROLO DE QUALIDADE", 19, F_B, COP)
        d.texto(x, H - 462, "Quality Control Dossier  ·  Dossier de Contrôle de la Qualité", 10, F_I, GR)
        y = H - 500
        for k, rot in CAMPOS:
            a, _, r = rot.partition(" · ")
            d.texto(x, y, a.upper(), 7, F_B, COP, 1.0)
            d.texto(x, y - 10, r, 7, F_I, GR)
            d.texto(x + 165, y - 6, ob.get(k) or "", 12, F_B, TX)
            d.linha(x, y - 18, W - 50, y - 18, LN, 0.5)
            y -= 31

    def indice(self, linhas, ob, n_pag):
        d = self.d
        for pg in range(n_pag):
            d.nova()
            self.pe(False)
            self._logo()
            y = H - 120
            if pg == 0:
                d.texto(42, y, "ÍNDICE", 22, F_B, COP)
                d.texto(42, y - 16, "Contents  ·  Sommaire", 10, F_I, GR)
                d.texto(W - 48, y, "Obra Nº %s  ·  %s" % (ob.get("num") or "—", ob.get("cli") or ""), 9, F_R, TX, 0, True)
            y -= 46
            d.rect(42, y - 6, W - 90, 20, COP)
            d.texto(50, y, "Nº", 8, F_B, WH)
            d.texto(100, y, "DESIGNAÇÃO  ·  DESIGNATION  ·  DÉSIGNATION", 8, F_B, WH)
            d.texto(W - 80, y, "PÁG.", 8, F_B, WH)
            y -= 30
            for r in linhas[pg * RPP:(pg + 1) * RPP]:
                ch = r["cap"]
                if ch:
                    d.rect(42, y - 14, W - 90, 30, COPL)
                d.texto(50, y + 2, r["n"], 10 if ch else 9, F_B if ch else F_R, COP)
                ix = 112 if r["l2"] else 100
                d.texto(ix, y + 2, _caber(r["o"]["pt"], 10 if ch else 9.5, W - 190 - ix + 100, ch), 10 if ch else 9.5, F_B if ch else F_R, TX)
                sub = "  ·  ".join(x for x in (r["o"].get("en"), r["o"].get("fr")) if x)
                d.texto(ix, y - 8, _caber(sub, 7.5, W - 190 - ix + 100, False), 7.5, F_I, GR)
                pt = str(r["pag"])
                d.texto(W - 62, y - 2, pt, 9.5, F_R, TX, 0, True)
                d.linha(42, y - 14, W - 48, y - 14, LN, 0.5)
                y -= 30

    def pagina_imagem(self, jpg, w, h):
        """Uma página com a imagem centrada (horizontal ou vertical conforme a imagem), com margem de 20 pt."""
        d = self.d
        i = d.imagem_jpeg(jpg, w, h)
        land = w > h
        pw, ph = (H, W) if land else (W, H)
        d.nova()
        k = min((pw - 40) / float(w), (ph - 40) / float(h))
        # a página é sempre A4 vertical no escritor: para imagens horizontais roda-se o desenho 90°
        if land:
            d._o("q 0 1 -1 0 %.2f 0 cm" % W)
            d.pags[-1][1]["Im%d" % i] = i
            d._o("q %.2f 0 0 %.2f %.2f %.2f cm /Im%d Do Q Q" % (w * k, h * k, (pw - w * k) / 2.0, (ph - h * k) / 2.0, i))
        else:
            d.img(i, (pw - w * k) / 2.0, (ph - h * k) / 2.0, w * k, h * k)


CAMPOS = [("num", "Nº Obra · Job No. · Nº Ouvrage"), ("cli", "Cliente · Client · Client"), ("obra", "Obra · Project · Projet"), ("loc", "Localização · Location · Emplacement"),
          ("exc", "Classe de Execução · Execution Class · Classe d’Exécution"), ("data", "Data · Date · Date"), ("rev", "Revisão · Revision · Révision")]


def _caber(t, corpo, larg, negrito):
    t = t or ""
    while t and largura(t, corpo, negrito) > larg:
        t = t[:-2]
    return t


# ---------------------------------------------------------------- páginas de um ficheiro carregado
def _paginas_ficheiro(f, pag):
    """Devolve ('pdf', [páginas pypdf]) ou ('img', índice da página desenhada). Levanta ValueError com o motivo."""
    from pypdf import PdfReader
    dados = bytes(f["conteudo"])
    if dados[:5] == b"%PDF-":
        try:
            rd = PdfReader(io.BytesIO(dados), strict=False)
            if rd.is_encrypted and not rd.decrypt(""):
                raise ValueError("PDF protegido por palavra-passe")
            ps = list(rd.pages)
        except ValueError:
            raise
        except Exception:
            raise ValueError("PDF danificado")
        if not ps:
            raise ValueError("PDF sem páginas")
        return "pdf", ps
    try:
        j, w, h = _jpeg(dados)
    except Exception:
        raise ValueError("imagem danificada")
    pag.pagina_imagem(j, w, h)
    return "img", len(pag.d.pags) - 1


def gerar(c, id_, incluir_vazios=None):
    """O PDF do dossier. Devolve (bytes, nº de páginas, avisos). Precisa do pypdf e do Pillow (o programa diz o que instalar se faltarem)."""
    try:
        from pypdf import PdfReader, PdfWriter
        import PIL  # noqa: F401
    except ImportError:
        raise ErroHTTP(501, "Para gerar o PDF do dossier o servidor precisa dos pacotes «pypdf» e «Pillow». No computador do servidor, execute: pip install pypdf pillow")
    dos = D.ficha(c, id_)
    if not dos:
        raise ErroHTTP(404, "Dossier não encontrado.")
    est = dos["estrutura"]
    N = dos["numeros"]
    vazios = dos["vazios"] if incluir_vazios is None else incluir_vazios
    pag = Paginas()
    caps = [ch for ch in est if ch["on"]]
    if not caps:
        raise ErroHTTP(400, "O índice não tem nenhum capítulo ativo.")
    avisos, plano, linhas = [], [], []
    # 1.º passo: ler os documentos (para saber quantas páginas cada item ocupa) — as páginas de imagem entram já no desenho
    gen_base = 1  # página 0 do desenho = capa (escrita depois, mas reservada)
    for ci, ch in enumerate(caps, 1):
        its = [i for i in ch["items"] if i["on"]]
        e = {"t": "c", "n": N[ch["id"]], "ci": ci, "o": ch, "lista": [(N[i["id"]], i) for i in its if i["lvl"] == 1], "docs": []}
        plano.append(e)
        linhas.append({"n": N[ch["id"]], "o": ch, "cap": True, "l2": False, "ref": e})
        for k, it in enumerate(its):
            fl = c.execute("SELECT id, nome, conteudo FROM dos_ficheiros WHERE dos_id=? AND item=? ORDER BY ordem, id", (id_, it["id"])).fetchall()
            if not fl and not vazios:
                continue
            filhos = []
            j = k + 1
            while j < len(its) and its[j]["lvl"] == 2:
                filhos.append((N[its[j]["id"]], its[j]))
                j += 1
            e2 = {"t": "i", "n": N[it["id"]], "ci": ci, "cap": ch, "o": it, "lista": filhos if it["lvl"] == 1 else [], "docs": []}
            for f in fl:
                try:
                    e2["docs"].append((f["nome"],) + _paginas_ficheiro(f, pag))
                except ValueError as ex:
                    avisos.append("%s (%s): %s" % (f["nome"], N[it["id"]], ex))
            plano.append(e2)
            linhas.append({"n": N[it["id"]], "o": it, "cap": False, "l2": it["lvl"] == 2, "ref": e2})
    # 2.º passo: contas das páginas
    n_ind = max(1, -(-len(linhas) // RPP))
    pg = 2 + n_ind
    for e in plano:
        e["inicio"] = pg
        e["n_pag"] = 1 + sum((len(x[2]) if x[1] == "pdf" else 1) for x in e["docs"])
        pg += e["n_pag"]
    for r in linhas:
        r["pag"] = r["ref"]["inicio"]
    # 3.º passo: desenhar capa, índice e separadores (a capa e o índice vão para o fim do desenho: fica tudo no mesmo ficheiro e escolhem-se as páginas pela ordem)
    ordem = []  # ("g", índice da página desenhada) ou ("p", página pypdf)
    desenhadas_img = len(pag.d.pags)
    pag.capa({"num": dos["num"], "cli": dos["cli"], "obra": dos["obra"], "loc": dos["loc"], "exc": dos["exc"], "data": _data(dos["data"]), "rev": dos["rev"]})
    ordem.append(("g", len(pag.d.pags) - 1))
    base_ind = len(pag.d.pags)
    pag.indice(linhas, {"num": dos["num"], "cli": dos["cli"]}, n_ind)
    for k in range(n_ind):
        ordem.append(("g", base_ind + k))
    marcas = []  # (nível, título, índice de ordem)
    for e in plano:
        marcas.append((0 if e["t"] == "c" else 1, "%s  %s" % (e["n"], e["o"]["pt"]), len(ordem)))
        if e["t"] == "c":
            pag.sep_capitulo(e["n"], e["ci"], e["o"], e["lista"], len(caps))
        else:
            pag.sep_item(e["n"], e["ci"], e["cap"], e["o"], e["lista"], len(caps))
        ordem.append(("g", len(pag.d.pags) - 1))
        for nome, tipo, ref in e["docs"]:
            if tipo == "pdf":
                ordem.extend(("p", p) for p in ref)
            else:
                ordem.append(("g", ref))
    gerado = PdfReader(io.BytesIO(pag.d.bytes()))
    saida = PdfWriter()
    for tipo, ref in ordem:
        saida.add_page(gerado.pages[ref] if tipo == "g" else ref)
    pai = None
    for nivel, titulo, pos in marcas:
        if nivel == 0:
            pai = saida.add_outline_item(titulo, pos)
        else:
            saida.add_outline_item(titulo, pos, parent=pai)
    saida.add_metadata({"/Title": "Dossier de Qualidade · Obra %s" % dos["num"], "/Author": "EMPRESA EXEMPLO"})
    buf = io.BytesIO()
    saida.write(buf)
    return buf.getvalue(), len(ordem), avisos


def _data(v):
    try:
        import datetime
        return datetime.date.fromisoformat(v).strftime("%d/%m/%Y")
    except Exception:
        return v or ""
