"""Ficha do soldador em PDF: certificados em vigor, prazos e EPS em que está habilitado (o escritor de PDF está em sgq/nucleo/pdf.py)."""

import datetime

from sgq.nucleo.pdf import A4, MARGEM, Pdf as _Pdf
from sgq.soldadura import dados as D

_SITUACAO = {0: "Em atraso / vencido", 1: "A expirar", 2: "Em dia", 3: "Substituído"}


from sgq.nucleo.pdf import data as _data, dias as _dias


def gerar(c, num, ref=None):
    """Devolve (nome do soldador, bytes do PDF), ou None se não houver certificados em vigor com esse número."""
    t = D.tudo(c, ref)
    certs = [x for x in t["certs"] if str(x["num"]) == str(num)]
    if not certs:
        return None
    nome = certs[0]["nome"]
    eps = {e["n"]: e for e in t["eps"]}
    pdf = _Pdf("SGQ · Ficha do soldador %s · emitida a %s" % (num, datetime.date.today().strftime("%d/%m/%Y")))
    pdf.retangulo(0, A4[1] - 74, A4[0], 74, 0.93)
    pdf.texto(MARGEM, A4[1] - 34, "Ficha do soldador", 20, True)
    pdf.texto(MARGEM, A4[1] - 56, "%s  ·  Nº %s" % (nome, num), 12)
    pdf.y = A4[1] - 92
    pessoa = next((x["pessoaId"] for x in certs if x.get("pessoaId")), None)
    if pessoa:
        r = c.execute("SELECT p.nome, p.cargo, s.nome AS setor FROM pessoas p LEFT JOIN setores s ON s.id=p.setor_id WHERE p.id=?", (pessoa,)).fetchone()
        if r:
            pdf.par("Cadastro:", " · ".join(x for x in (r["nome"], r["cargo"], r["setor"]) if x))
    pdf.par("Situação a:", _data(t["ref"]))
    pdf.par("Certificados em vigor:", str(len(certs)))
    pior = min((x["s"] for x in certs if x["prazos"]), default=2)
    pdf.par("Situação geral:", _SITUACAO[pior])

    pdf.titulo_secao("Certificados em vigor")
    for x in certs:
        pdf.garantir(150)
        pdf.paragrafo("%s  ·  v%s" % (x["codigo"], x["versao"]), 10.5, True, entre=4)
        pdf.par("Processo:", x["processo"], 10)
        pdf.par("Junta:", x["junta"], 10)
        pdf.par("Posições:", x["posicoes"], 10)
        q = x.get("qual") or {}
        if q.get("pv"):
            pdf.par("Designação:", q["pv"], 10)
        if q.get("tm") or q.get("tx"):
            pdf.par("Espessura:", "de %s a %s mm" % (q.get("tm") or "—", q.get("tx") or "sem limite") if q.get("tx") else "a partir de %s mm" % q.get("tm"), 10)
        pdf.par("Execução:", _data(x["execucao"]), 10)
        pdf.par("Validade (externa):", _data(x["vencimento"]) + _dias(x["de"]), 10)
        if x["prazos"]:
            pdf.par("Última validação:", _data(x["ult"]), 10)
            pdf.par("Próxima revalidação interna:", _data(x["due"]) + _dias(x["di"]), 10)
        else:
            pdf.par("Revalidação interna:", "não controlada (certificado em arquivo)", 10)
        pdf.par("Situação:", _SITUACAO[x["s"]], 10)
        if x["acao"]:
            pdf.par("Ação necessária:", "; ".join(x["acao"]), 10)
        if x.get("problemas"):
            pdf.par("Avisos:", "; ".join(x["problemas"]), 10)
        if x.get("obs"):
            pdf.par("Observações:", x["obs"], 10)
        pdf.par("Histórico:", "%d versão(ões); %d ficheiro(s) anexado(s)" % (x["nversoes"], x["nfich"]), 10)
        pdf.espaco(6)

    pdf.titulo_secao("EPS em que está habilitado")
    por_id = {x["id"]: x for x in certs}
    linhas = []
    for e in t["eps"]:
        for cid, q in e["hab"]:
            if cid in por_id:
                linhas.append((e["n"], e["t"], q, por_id[cid]))
    if not linhas:
        pdf.paragrafo("Nenhuma EPS cadastrada é coberta pelos certificados em vigor deste soldador.", 9.5, cinza=0.35)
    else:
        pdf.paragrafo("Cruzamento do certificado com cada EPS (processo, junta, posição, passes e espessura).", 9, cinza=0.35, entre=5)
        for n, titulo, q, x in sorted(linhas, key=lambda l: (l[0], l[3]["codigo"])):
            estado = {0: "certificado fora de prazo", 1: "habilitado, com certificado a expirar"}.get(x["s_hab"], "habilitado")
            if q == 1:
                estado += "; cobre só parte da gama de espessuras"
            pdf.paragrafo("EPS %s · %s — %s (%s)" % (n, titulo, estado, x["codigo"]), 9.5, recuo=6, entre=2)
    # histórico de validações (internas e externas) de todos os certificados em vigor do soldador, e as versões anteriores
    grupos = {x["grupo"]: x["codigo"] for x in certs}
    vals = [v for g in grupos for v in D.validacoes(c, g)]
    sit = D.situacao_validacoes(vals, t["ref"])
    pdf.titulo_secao("Histórico de validações")
    pdf.tabela([("Certificado", 2.6), ("Tipo", 1.2), ("Data", 1.4), ("Válida até", 1.4), ("Situação", 1.5), ("Registada por / entidade", 2.4)],
               [(grupos[v["grupo"]], "Interna" if v["tipo"] == "int" else "Externa", _data(v["data"]), _data(v["ate"]), sit[v["id"]],
                 " · ".join(z for z in (v["por"], v["entidade"], "importação inicial" if v["origem"] == "inicial" else "") if z)) for v in sorted(vals, key=lambda v: (grupos[v["grupo"]], v["data"]), reverse=False)][::-1],
               8.5, "Sem validações registadas.")
    ant = [(grupos.get(r["grupo"]) or "", "v%s" % r["versao"], r["codigo"], _data(r["vencimento"]), r["notas_versao"] or "") for r in
           c.execute("SELECT * FROM sol_certificados WHERE atual=0 AND grupo IN (%s) ORDER BY grupo, versao" % ",".join("?" * len(grupos)), tuple(grupos))] if grupos else []
    pdf.titulo_secao("Versões anteriores e certificados substituídos")
    pdf.tabela([("Certificado em vigor", 2.4), ("Versão", 0.9), ("Certificado", 2.4), ("Vencimento", 1.4), ("Motivo", 3.0)], ant, 8.5, "Nenhuma versão anterior.")
    return nome, pdf.bytes()
