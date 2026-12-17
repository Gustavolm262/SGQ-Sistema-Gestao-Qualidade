"""Relatório da Soldadura por período (e, se quiser, por soldador).

Regras (as mesmas no ecrã, no CSV e no ZIP):
- Certificado: entra se a data de execução do ensaio OU o vencimento cair no período. Contam todas as versões (a em vigor e as substituídas).
- Validação (interna ou externa, incluindo as previstas): entra se a sua data cair no período. As anuladas ficam de fora.
- Sem data «de» ou «até», o período fica aberto desse lado. Sem soldador, vêm todos.
- «Outros anexos» (documentos de terceiros para consulta, coluna sol_ficheiros.outro=1) nunca entram: nem contagens, nem ZIP, nem PDF único.
- ZIP: os ficheiros (PDF/imagens) dos certificados e das validações que entraram, numa pasta por soldador e certificado, mais um índice.csv.
"""

import csv
import io
import re
import zipfile

_PROIBIDOS = re.compile(r'[\\/:*?"<>|\x00-\x1f]+')


def _nome(s, tam=80):
    s = _PROIBIDOS.sub("_", str(s or "").strip()).strip(" .")
    return (s or "sem-nome")[:tam]


def _no_periodo(d, de, ate):
    d = (d or "")[:10]
    return bool(d) and (not de or d >= de) and (not ate or d <= ate)


def _estado(x, r):
    """Estado do certificado hoje: Vencido, A vencer, Em dia, Em arquivo ou Substituído (versão anterior ou já renovado por outro)."""
    if not r["atual"] or not x:
        return "Substituído"
    if x["s"] == 3 or x.get("substituto"):
        return "Substituído"
    if x["se"] == 0:
        return "Vencido" + (" (em arquivo)" if x["arq"] else "")
    if x["arq"]:
        return "Em arquivo"
    return "A vencer" if x["se"] == 1 else "Em dia"


def dados(c, de="", ate="", soldador=""):
    """Devolve {certs, vals, soldadores, de, ate, soldador}. Datas em AAAA-MM-DD."""
    de, ate, soldador = (de or "")[:10], (ate or "")[:10], (soldador or "").strip()
    nf_c = {r["cert_id"]: r["n"] for r in c.execute("SELECT cert_id, COUNT(*) AS n FROM sol_ficheiros WHERE cert_id IS NOT NULL AND val_id IS NULL AND outro=0 GROUP BY cert_id")}
    nf_v = {r["val_id"]: r["n"] for r in c.execute("SELECT val_id, COUNT(*) AS n FROM sol_ficheiros WHERE val_id IS NOT NULL GROUP BY val_id")}
    todos = c.execute("SELECT * FROM sol_certificados ORDER BY soldador_nome, soldador_num, codigo, versao").fetchall()
    soldadores = sorted({(r["soldador_num"], r["soldador_nome"]) for r in todos}, key=lambda t: (t[1] or "").lower())
    atual = {r["grupo"]: r for r in todos if r["atual"]}
    from sgq.soldadura import dados as D
    calc = {x["id"]: x for x in D.tudo(c)["certs"]}  # estado calculado hoje (vencido, a vencer, em dia…), não só «versão em vigor»
    certs = []
    for r in todos:
        if soldador and r["soldador_num"] != soldador:
            continue
        if not (_no_periodo(r["execucao"], de, ate) or _no_periodo(r["vencimento"], de, ate)):
            continue
        certs.append({"id": r["id"], "grupo": r["grupo"], "num": r["soldador_num"], "nome": r["soldador_nome"], "codigo": r["codigo"], "versao": r["versao"],
                      "atual": bool(r["atual"]), "estado": _estado(calc.get(r["id"]), r), "processo": r["processo"] or "", "execucao": r["execucao"] or "", "vencimento": r["vencimento"] or "",
                      "ficheiros": nf_c.get(r["id"], 0)})
    vals = []
    for v in c.execute("SELECT * FROM sol_validacoes WHERE anulada=0 ORDER BY data, id"):
        k = atual.get(v["grupo"])
        if not k or (soldador and k["soldador_num"] != soldador) or not _no_periodo(v["data"], de, ate):
            continue
        vals.append({"id": v["id"], "grupo": v["grupo"], "certId": k["id"], "num": k["soldador_num"], "nome": k["soldador_nome"], "codigo": k["codigo"],
                     "tipo": v["tipo"], "data": v["data"], "ate": v["ate"] or "", "por": (v["entidade"] if v["tipo"] == "ext" else v["por"]) or "",
                     "prevista": bool(v["prevista"]), "obs": v["obs"] or "", "ficheiros": nf_v.get(v["id"], 0)})
    vals.sort(key=lambda v: ((v["nome"] or "").lower(), v["codigo"], v["data"]))
    return {"certs": certs, "vals": vals, "soldadores": [{"num": n, "nome": m} for n, m in soldadores], "de": de, "ate": ate, "soldador": soldador}


def csv_texto(r):
    """CSV (separador «;», UTF-8 com BOM para o Excel) com certificados e validações do período."""
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["Tipo de registo", "Soldador Nº", "Soldador", "Certificado", "Versão", "Data", "Válido até / vencimento", "Quem confirmou / entidade", "Estado", "Ficheiros"])
    for x in r["certs"]:
        w.writerow(["Certificado", x["num"], x["nome"], x["codigo"], x["versao"], x["execucao"], x["vencimento"], "", x["estado"], x["ficheiros"]])
    for v in r["vals"]:
        w.writerow(["Validação " + ("interna" if v["tipo"] == "int" else "externa"), v["num"], v["nome"], v["codigo"], "", v["data"], v["ate"], v["por"],
                    "Prevista" if v["prevista"] else "Registada", v["ficheiros"]])
    return "\ufeff" + buf.getvalue()


def zip_bytes(c, de="", ate="", soldador=""):
    """ZIP com os ficheiros anexados aos certificados e às validações do período. Devolve (bytes, nº de ficheiros)."""
    r = dados(c, de, ate, soldador)
    saida, usados, n = io.BytesIO(), set(), 0
    idx = io.StringIO()
    iw = csv.writer(idx, delimiter=";")
    iw.writerow(["Pasta/ficheiro no ZIP", "Soldador Nº", "Soldador", "Certificado", "Origem", "Data"])

    def juntar(z, pasta, f, origem, x, data):
        nonlocal n
        base = _nome(f["nome"], 120)
        caminho = "%s/%s" % (pasta, base)
        i = 1
        while caminho.lower() in usados:
            i += 1
            nome, ponto, ext = base.rpartition(".")
            caminho = "%s/%s" % (pasta, "%s (%d).%s" % (nome, i, ext) if ponto else "%s (%d)" % (base, i))
        usados.add(caminho.lower())
        z.writestr(caminho, bytes(f["conteudo"]))
        iw.writerow([caminho, x["num"], x["nome"], x["codigo"], origem, data])
        n += 1

    with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED) as z:
        for x in r["certs"]:
            pasta = "%s - %s/%s v%s" % (_nome(x["num"], 20), _nome(x["nome"], 50), _nome(x["codigo"], 50), x["versao"])
            for f in c.execute("SELECT nome, conteudo FROM sol_ficheiros WHERE cert_id=? AND val_id IS NULL AND outro=0 ORDER BY id", (x["id"],)).fetchall():
                juntar(z, pasta + "/Certificado", f, "Certificado", x, x["execucao"])
        certs = {x["id"]: x for x in c.execute("SELECT id, soldador_num, soldador_nome, codigo FROM sol_certificados").fetchall()}
        for v in r["vals"]:
            k = certs.get(v["certId"])
            if not k:
                continue
            fs = c.execute("SELECT nome, conteudo FROM sol_ficheiros WHERE val_id=? ORDER BY id", (v["id"],)).fetchall()
            if not fs:
                continue
            ver = c.execute("SELECT versao FROM sol_certificados WHERE id=?", (v["certId"],)).fetchone()["versao"]
            pasta = "%s - %s/%s v%s/Validações" % (_nome(v["num"], 20), _nome(v["nome"], 50), _nome(v["codigo"], 50), ver)
            pre = "%s %s" % ("Interna" if v["tipo"] == "int" else "Externa", v["data"])
            for f in fs:
                juntar(z, pasta, dict(nome="%s - %s" % (pre, f["nome"]), conteudo=f["conteudo"]), "Validação " + ("interna" if v["tipo"] == "int" else "externa"), v, v["data"])
        z.writestr("indice.csv", "\ufeff" + idx.getvalue())
    return saida.getvalue(), n


# ---------------------------------------------------------------- PDF único (relatório + anexos, por soldador)
def _paginas_de(nome, conteudo):
    """Páginas (objeto pypdf) de um anexo: PDF tal como está; imagem convertida em página (precisa do Pillow). Levanta ValueError com o motivo."""
    from pypdf import PdfReader
    dados = bytes(conteudo)
    if dados[:5] != b"%PDF-":
        try:
            from PIL import Image
        except ImportError:
            raise ValueError("imagem: falta o pacote Pillow no servidor")
        try:
            im = Image.open(io.BytesIO(dados))
            im = im.convert("RGB")
            buf = io.BytesIO()
            im.save(buf, "PDF", resolution=150.0)
            dados = buf.getvalue()
        except Exception:
            raise ValueError("ficheiro que não é PDF nem imagem")
    try:
        rd = PdfReader(io.BytesIO(dados), strict=False)
        if rd.is_encrypted and not rd.decrypt(""):
            raise ValueError("PDF protegido por palavra-passe")
        return list(rd.pages)
    except ValueError:
        raise
    except Exception:
        raise ValueError("PDF danificado")


def pdf_unico(c, de="", ate="", soldador=""):
    """Um só PDF: por soldador, uma folha-resumo (certificados e validações do período) seguida dos anexos desses certificados e validações,
    com marcadores (índice do leitor de PDF). Precisa do pacote pypdf (e do Pillow para anexos que sejam imagens). Devolve (bytes, nº de anexos)."""
    try:
        from pypdf import PdfWriter
    except ImportError:
        from sgq.nucleo.erros import ErroHTTP
        raise ErroHTTP(501, "Para juntar tudo num só PDF o servidor precisa do pacote «pypdf». No computador do servidor, execute: pip install pypdf")
    from sgq.nucleo.pdf import A4, Pdf, data as _d
    r = dados(c, de, ate, soldador)
    por = {}
    for x in r["certs"]:
        por.setdefault((x["num"], x["nome"]), {"certs": [], "vals": []})["certs"].append(x)
    for v in r["vals"]:
        por.setdefault((v["num"], v["nome"]), {"certs": [], "vals": []})["vals"].append(v)
    if not por:
        from sgq.nucleo.erros import ErroHTTP
        raise ErroHTTP(404, "Não há certificados nem validações neste período.")
    saida = PdfWriter()
    periodo = "%s a %s" % (_d(r["de"]) if r["de"] else "início", _d(r["ate"]) if r["ate"] else "hoje")
    total = 0
    for (num, nome), g in sorted(por.items(), key=lambda t: ((t[0][1] or "").lower(), t[0][0] or "")):
        anexos, falhas = [], []  # (rótulo, páginas)
        for x in g["certs"]:
            for f in c.execute("SELECT nome, conteudo FROM sol_ficheiros WHERE cert_id=? AND val_id IS NULL AND outro=0 ORDER BY id", (x["id"],)).fetchall():
                try:
                    anexos.append(("Certificado %s v%s · %s" % (x["codigo"], x["versao"], f["nome"]), _paginas_de(f["nome"], f["conteudo"])))
                except ValueError as ex:
                    falhas.append("%s (%s): %s" % (f["nome"], x["codigo"], ex))
        for v in g["vals"]:
            for f in c.execute("SELECT nome, conteudo FROM sol_ficheiros WHERE val_id=? ORDER BY id", (v["id"],)).fetchall():
                try:
                    anexos.append(("Validação %s %s · %s · %s" % ("interna" if v["tipo"] == "int" else "externa", _d(v["data"]), v["codigo"], f["nome"]), _paginas_de(f["nome"], f["conteudo"])))
                except ValueError as ex:
                    falhas.append("%s (%s): %s" % (f["nome"], v["codigo"], ex))
        pdf = Pdf("SGQ · Soldadura · relatório %s" % periodo)
        pdf.cabecalho("Soldadura · relatório por período", "%s  ·  Nº %s  ·  %s" % (nome, num, periodo))
        pdf.titulo_secao("Certificados (%d)" % len(g["certs"]))
        pdf.tabela([("Certificado", 2.6), ("Versão", 0.9), ("Execução do ensaio", 1.6), ("Vencimento", 1.4), ("Estado", 1.4), ("Ficheiros", 0.9)],
                   [[x["codigo"], "v%s" % x["versao"], _d(x["execucao"]), _d(x["vencimento"]), x["estado"], x["ficheiros"]] for x in g["certs"]],
                   8.5, "Nenhum certificado no período.")
        pdf.titulo_secao("Validações (%d)" % len(g["vals"]))
        pdf.tabela([("Certificado", 2.4), ("Tipo", 1.0), ("Data", 1.3), ("Válida até", 1.3), ("Estado", 1.1), ("Confirmado por / entidade", 2.3), ("Ficheiros", 0.9)],
                   [[v["codigo"], "Interna" if v["tipo"] == "int" else "Externa", _d(v["data"]), _d(v["ate"]), "Prevista" if v["prevista"] else "Registada", v["por"], v["ficheiros"]] for v in g["vals"]],
                   8.5, "Nenhuma validação no período.")
        pdf.titulo_secao("Anexos juntados a seguir (%d)" % len(anexos))
        for rot, pgs in anexos:
            pdf.paragrafo("• %s  (%d pág.)" % (rot, len(pgs)), 9)
        if not anexos:
            pdf.paragrafo("Sem anexos neste período.", 9.5, cinza=0.35)
        if falhas:
            pdf.titulo_secao("Anexos que não foi possível juntar")
            for t in falhas:
                pdf.paragrafo("• " + t, 9)
        from pypdf import PdfReader
        resumo = PdfReader(io.BytesIO(pdf.bytes()))
        ini = len(saida.pages)
        for p in resumo.pages:
            saida.add_page(p)
        pai = saida.add_outline_item("%s · Nº %s" % (nome, num), ini)
        saida.add_outline_item("Resumo", ini, parent=pai)
        for rot, pgs in anexos:
            pos = len(saida.pages)
            for p in pgs:
                saida.add_page(p)
            saida.add_outline_item(rot, pos, parent=pai)
            total += 1
    buf = io.BytesIO()
    saida.write(buf)
    return buf.getvalue(), total
