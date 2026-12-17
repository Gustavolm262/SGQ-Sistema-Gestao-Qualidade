"""Soldadura › Relatórios: dados dos dois pipelines (certificados e habilitações por EPS) para o desenhador de relatórios, e os 3 modelos iniciais
(prazos dos certificados, certificados por soldador e habilitados por EPS), criados uma vez para o módulo nunca ficar sem eles."""

from sgq.rmm.relatorio import _base, _it
from sgq.soldadura import dados as D
from sgq.soldadura import calculo

PIPES = {
    "sol_cert": ("Certificados de soldadores", "sol", [
        ("num", "Nº do soldador", "t"), ("soldador", "Soldador", "t"), ("codigo", "Certificado", "t"), ("processo", "Processo", "t"), ("junta", "Junta", "t"),
        ("posicoes", "Posições", "t"), ("execucao", "Data de execução", "d"), ("vencimento", "Vencimento (externo)", "d"), ("mes_venc", "Mês do vencimento (AAAA-MM)", "t"),
        ("dias_ext", "Dias até ao vencimento", "n"), ("est_ext", "Estado externo", "t"), ("ultima", "Última validação", "d"), ("reval", "Revalidação interna", "d"),
        ("dias_int", "Dias até à revalidação", "n"), ("est_int", "Estado da revalidação", "t"), ("situacao", "Situação", "t"), ("dias", "Dias até ao prazo mais próximo", "n"),
        ("acao", "Ação necessária", "t"), ("em_vigor", "Em vigor (Sim/Não)", "t"), ("versao", "Versão", "n"), ("n_ficheiros", "Nº de PDF anexados", "n"),
        ("tem_pdf", "Tem PDF (Sim/Não)", "t"), ("origem", "Origem do registo", "t"), ("obs", "Observações", "t")]),
    "sol_eps": ("Habilitados por EPS", "sol", [
        ("eps", "EPS", "t"), ("eps_n", "Nº da EPS", "n"), ("eps_titulo", "Descrição da EPS", "t"), ("eps_processo", "Processo da EPS", "t"), ("eps_junta", "Junta", "t"),
        ("eps_posicao", "Posição", "t"), ("eps_espessuras", "Espessuras (mm)", "t"), ("soldador", "Soldador", "t"), ("num", "Nº do soldador", "t"), ("codigo", "Certificado", "t"),
        ("habilitacao", "Habilitação", "t"), ("validade", "Vencimento (externo)", "d"), ("reval", "Revalidação interna", "d"), ("espessura", "Espessura (nota)", "t")]),
}
MODULO_PIPES = ("sol_cert", "sol_eps")
EXT = {0: "Vencido", 1: "A vencer", 2: "Em dia", 3: "Substituído"}
INT = {0: "Em atraso", 1: "A vencer", 2: "Em dia", 3: "Substituído"}
SIT = {0: "Em atraso / vencido", 1: "A expirar", 2: "Em dia", 3: "Substituído"}


def _tudo(c):
    return D.tudo(c)


def dados(c, u, pipe):
    t = _tudo(c)
    por_id = {x["id"]: x for x in t["certs"]}
    if pipe == "sol_cert":
        out = []
        for x in t["certs"]:
            subst = x["s"] == 3
            dd = [d for d in (x["de"], x["di"] if not x["arq"] else None) if d is not None]
            out.append({"id": x["id"], "num": x["num"], "soldador": x["nome"], "codigo": x["codigo"], "processo": x["processo"], "junta": x["junta"], "posicoes": x["posicoes"],
                        "execucao": x["execucao"], "vencimento": x["vencimento"], "mes_venc": x["vencimento"][:7] if x["vencimento"] else "Sem data",
                        "dias_ext": x["de"] if x["de"] is not None else "", "est_ext": EXT[x["se"]], "ultima": x["ult"], "reval": "" if (x["arq"] or subst) else x["due"],
                        "dias_int": "" if (x["arq"] or subst or x["di"] is None) else x["di"], "est_int": "—" if x["arq"] else INT[x["si"]], "situacao": SIT[x["s"]],
                        "dias": min(dd) if dd and not subst else "", "acao": "; ".join(x["acao"]), "em_vigor": "Não" if (subst or x["arq"]) else "Sim", "versao": x["versao"],
                        "n_ficheiros": x["nfich"], "tem_pdf": "Sim" if x["nfich"] else "Não", "origem": D.ORIGENS.get(x["origem"], x["origem"]), "obs": x["obs"]})
        return out
    out = []
    for e in t["eps"]:
        for cid, q in e["hab"]:
            x = por_id[cid]
            nota = calculo.espessura_parcial({"tm": e["tm"], "tx": e["tx"]}, x["qual"] or {}) if x.get("qual") else ""
            out.append({"id": "%s-%s" % (e["n"], cid), "eps": "EPS %s" % e["n"], "eps_n": e["n"], "eps_titulo": e["t"], "eps_processo": " + ".join(e["pr"]),
                        "eps_junta": "Conectores (stud)" if e["j"] == "STUD" else e["j"], "eps_posicao": "Todas, exceto PG e J-L045" if e["p"] == "all" else e["p"], "eps_espessuras": e["th"],
                        "soldador": x["nome"], "num": x["num"], "codigo": x["codigo"], "habilitacao": ("Habilitado" if x["s_hab"] > 0 else "Não habilitado") if q == 2 else "Sem posição no registo",
                        "validade": x["vencimento"], "reval": x["due"], "espessura": nota})
    return out


# ---------------------------------------------------------------- modelos iniciais
def _tabela(d, titulo, colunas, largura, grupo=None):
    d["bp"]["cab"]["fundo"] = "#e3ebef"
    it, n, x = [], 1, 0
    it.append(_it(n, "tit", "text", 0, 8, int(largura * 0.65), 30, text=titulo, fs=18, bd=True)); n += 1
    it.append(_it(n, "tit", "sys", int(largura * 0.7), 14, int(largura * 0.3), 20, s="data", al="right")); n += 1
    if grupo:
        it.append(_it(n, "gh", "field", 0, 5, int(largura * 0.8), 22, k=grupo, fs=13, bd=True)); n += 1
        it.append(_it(n, "gf", "text", 0, 5, 160, 20, text="Total neste grupo:", fs=10)); n += 1
        it.append(_it(n, "gf", "field", 160, 5, 80, 20, k=grupo, fn="cnt", bd=True, fs=10)); n += 1
    for k, lab, f, fm in colunas:
        w = round(largura * f)
        it.append(_it(n, "cab", "text", x, 3, w, 20, text=lab, bd=True)); n += 1
        it.append(_it(n, "det", "field", x, 2, w, 20, k=k, fmt=fm)); n += 1
        x += w
    d["it"] = it
    return d


def _modelo_prazos():
    d = _base(grp="situacao", ord="dias", ff="em_vigor", fv="Sim")
    d["bp"]["gh"]["fundo"] = "#f1f5f7"
    d["bp"]["gf"]["linha"] = False
    cols = [("soldador", "Soldador", 0.17, ""), ("codigo", "Certificado", 0.17, ""), ("vencimento", "Vence (externo)", 0.11, "d"), ("est_ext", "Estado", 0.09, ""),
            ("reval", "Revalidação", 0.11, "d"), ("est_int", "Estado", 0.09, ""), ("acao", "Ação necessária", 0.26, "")]
    return "Prazos dos certificados de soldadores", "sol_cert", "a4", 297, 210, _tabela(d, "Prazos dos certificados de soldadores", cols, 1047, "situacao")


def _modelo_por_soldador():
    d = _base(grp="soldador", ord="vencimento", ff="em_vigor", fv="Sim")
    d["bp"]["gh"]["fundo"] = "#f1f5f7"
    d["bp"]["gf"]["linha"] = False
    cols = [("codigo", "Certificado", 0.22, ""), ("processo", "Processo", 0.14, ""), ("junta", "Junta", 0.10, ""), ("posicoes", "Posições", 0.18, ""),
            ("vencimento", "Vence", 0.14, "d"), ("est_ext", "Estado", 0.11, ""), ("reval", "Revalida", 0.11, "d")]
    return "Certificados por soldador", "sol_cert", "a4", 210, 297, _tabela(d, "Certificados por soldador", cols, 718, "soldador")


def _modelo_por_eps():
    d = _base(grp="eps", ord="soldador")
    d["bp"]["gh"]["fundo"] = "#f1f5f7"
    d["bp"]["gf"]["linha"] = False
    cols = [("soldador", "Soldador", 0.28, ""), ("codigo", "Certificado", 0.24, ""), ("habilitacao", "Habilitação", 0.18, ""), ("validade", "Vence", 0.15, "d"), ("reval", "Revalida", 0.15, "d")]
    return "Soldadores habilitados por EPS", "sol_eps", "a4", 210, 297, _tabela(d, "Soldadores habilitados por EPS", cols, 718, "eps")


def sementes(c):
    """Cria uma vez (por base de dados) os 3 modelos iniciais da Soldadura. Quem os apagar ou alterar não os volta a ver recriados."""
    from sgq.comum.saidas.relatorios import rel_gravar
    if D.meta_get(c, "sol_rel_sementes"):
        return
    for fn in (_modelo_prazos, _modelo_por_soldador, _modelo_por_eps):
        nome, pipe, tipo, larg, alt, df = fn()
        if c.execute("SELECT 1 FROM eq_relatorios WHERE lower(nome)=lower(?)", (nome,)).fetchone():
            nome += " (Soldadura)"  # o nome dos relatórios é único em todo o sistema
        if not c.execute("SELECT 1 FROM eq_relatorios WHERE lower(nome)=lower(?)", (nome,)).fetchone():
            rel_gravar(c, {"username": "sistema"}, None, {"nome": nome, "pipe": pipe, "tipo": tipo, "larg": larg, "alt": alt, "def": df}, "sol")
    with c:
        _meta(c, "sol_rel_sementes", "1")


from sgq.nucleo.bd_acesso import _meta  # noqa: E402
