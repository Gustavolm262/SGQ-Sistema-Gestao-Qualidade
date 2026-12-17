"""Ficha do RMM em PDF: dados, estado da verificação, verificações/calibrações realizadas e movimentos (o escritor de PDF está em sgq/nucleo/pdf.py)."""

from sgq.nucleo.pdf import Pdf, data, dias, hoje
from sgq.rmm.dados import detalhe_equipamento


def gerar(c, eid):
    """Devolve (código, bytes do PDF). Se o RMM não existir, detalhe_equipamento levanta o 404."""
    e = detalhe_equipamento(c, eid)
    pdf = Pdf("SGQ · Ficha do RMM %s · emitida a %s" % (e["codigo"], hoje()))
    pdf.cabecalho("Ficha do RMM", "%s  ·  %s" % (e["codigo"], e["designacao"]))
    for rot, v in (("Tipo:", e["tipo"]), ("Marca / modelo:", " ".join(x for x in (e["marca"], e["modelo"]) if x)), ("Nº de série:", e["n_serie"]),
                   ("Detentor:", " · ".join(x for x in (e["detentor"], e["detentor_setor"]) if x)), ("Localização:", e["localizacao"]), ("Estado do RMM:", e["estado"]),
                   ("Observações:", e["obs"])):
        pdf.par(rot, v)

    pdf.titulo_secao("Verificação")
    if not e["sujeito"]:
        pdf.par("Sujeito a verificação:", "Não")
    else:
        pdf.par("Situação:", e["estado_cal"])
        pdf.par("Modo:", e["modo"])
        pdf.par("Periodicidade:", ("%s meses" % e["periodicidade"]) if e["periodicidade"] else "")
        pdf.par("Última verificação:", data(e["ultima"]) + ((" · " + e["ultima_resultado"]) if e["ultima_resultado"] else ""))
        pdf.par("Próxima verificação:", data(e["proxima"]) + dias(e["dias"]))
        if e["modo"] == "Interna":
            pdf.par("Critério:", e["criterio_nome"])
            pdf.par("Padrão:", e["padrao_cod"])
        if e["problemas"]:
            pdf.par("Avisos:", "; ".join(e["problemas"]))

    pdf.titulo_secao("Verificações e calibrações realizadas")
    pdf.tabela([("Data", 1.6), ("Tipo", 1.8), ("Estado", 1.6), ("Resultado", 1.8), ("Executante / entidade", 3), ("Certificado", 2.2), ("Próxima", 1.6)],
               [(data(k["data"]), k["tipo"], k["estado"], k["resultado"], k["executante"] or k["entidade"], k["certificado"], data(k["proxima"])) for k in e["calibracoes"]],
               vazio="Ainda não há verificações registadas.")

    pdf.titulo_secao("Certificados e ficheiros")
    ficheiros = [(f["nome"], f.get("tipo") or "", data(f.get("data"))) for f in e["ficheiros_cal"]] + [(f["nome"], "Anexo do RMM", data((f["criado_em"] or "")[:10])) for f in e["ficheiros"]]
    pdf.tabela([("Ficheiro", 5), ("Origem", 2.5), ("Data", 1.6)], ficheiros, vazio="Sem ficheiros anexados.")

    pdf.titulo_secao("Movimentos")
    pdf.tabela([("Data", 1.6), ("Movimento", 5), ("Detalhe", 4)],
               [(data(m["data"]), m["tipo"], " · ".join(x for x in (("de %s" % m["de"]) if m["de"] else "", ("para %s" % m["para"]) if m["para"] else "", m["notas"] or "") if x)) for m in e["movimentos"]],
               vazio="Sem movimentos registados.")
    return e["codigo"], pdf.bytes()
