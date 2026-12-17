"""Consulta do registo de auditoria por secção, com filtros e paginação."""

import re


# ---------------------------------------------------------------- auditoria com filtros e páginas
# Cada registo de auditoria pertence a uma secção do programa. Deduz-se do tipo de registo (não há coluna nova, por isso vale também
# para os registos antigos). «geral» = o que é do sistema todo (contas, perfis, pessoas, áreas, aparência, cópias, sessões…).
AUD_ENT_DOC = ("documento", "tarefa", "ficheiro", "comentario", "norma", "requisito", "relatorio", "importacao", "lixeira", "listas", "alertas")

AUD_ENT_MAQ = ("equipamento", "eq_tipo", "eq_intervencao", "eq_unidade", "eq_fornecedor", "eq_material")

AUD_SECOES = ("doc", "nc", "maq", "rmm", "sol", "ge", "orc", "aut", "dos", "geral")

_AUD_ALERTAS_EQ = "Alertas dos equipamentos%"


def secao_auditoria(entidade, ref=""):
    """Secção («doc», «maq», «rmm» ou «geral») a que pertence um registo de auditoria."""
    if entidade == "alertas" and (ref or "").startswith("Alertas dos equipamentos"):
        return "maq"
    if entidade in AUD_ENT_MAQ:
        return "maq"
    if entidade.startswith("rmm"):
        return "rmm"
    if entidade.startswith("nc_"):
        return "nc"
    if entidade.startswith("sol_"):
        return "sol"
    if entidade.startswith("ge_"):
        return "ge"
    if entidade.startswith("orc_"):
        return "orc"
    if entidade.startswith("aut_"):
        return "aut"
    if entidade.startswith("dos_"):
        return "dos"
    return "doc" if entidade in AUD_ENT_DOC else "geral"


def _cond_secao(secao):
    """Condição SQL (e parâmetros) que restringe a auditoria a uma secção; «» = tudo. Os «%» vão como parâmetro (o PostgreSQL não os aceita soltos)."""
    if not secao:
        return "", []
    if secao not in AUD_SECOES:
        raise ValueError("Secção inválida.")
    marcas = lambda t: ",".join("?" * len(t))
    eq_alertas = "(entidade='alertas' AND COALESCE(referencia,'') LIKE ?)"
    maq = "(entidade IN (%s) OR %s)" % (marcas(AUD_ENT_MAQ), eq_alertas)
    maq_p = list(AUD_ENT_MAQ) + [_AUD_ALERTAS_EQ]
    rmm, rmm_p = "entidade LIKE ?", ["rmm%"]
    nc, nc_p = "entidade LIKE ?", ["nc_%"]
    sol, sol_p = "entidade LIKE ?", ["sol_%"]
    ge, ge_p = "entidade LIKE ?", ["ge_%"]
    orc, orc_p = "entidade LIKE ?", ["orc_%"]
    aut, aut_p = "entidade LIKE ?", ["aut_%"]
    dos, dos_p = "entidade LIKE ?", ["dos_%"]
    doc = "(entidade IN (%s) AND NOT %s)" % (marcas(AUD_ENT_DOC), eq_alertas)
    doc_p = list(AUD_ENT_DOC) + [_AUD_ALERTAS_EQ]
    if secao == "maq":
        return maq, maq_p
    if secao == "rmm":
        return rmm, rmm_p
    if secao == "nc":
        return nc, nc_p
    if secao == "sol":
        return sol, sol_p
    if secao == "ge":
        return ge, ge_p
    if secao == "orc":
        return orc, orc_p
    if secao == "aut":
        return aut, aut_p
    if secao == "dos":
        return dos, dos_p
    if secao == "doc":
        return doc, doc_p
    return "NOT (%s OR %s OR %s OR %s OR %s OR %s OR %s OR %s OR %s)" % (maq, rmm, doc, nc, sol, ge, orc, aut, dos), maq_p + rmm_p + doc_p + nc_p + sol_p + ge_p + orc_p + aut_p + dos_p


def listar_auditoria(c, q):
    def g(k):
        return (q.get(k, [""])[0] or "").strip()
    where, par = ["acao NOT IN ('login','logout')"], []   # entradas e saídas de sessão não interessam (registos antigos ficam escondidos)
    for palavra in g("q").lower().split()[:6]:
        where.append("lower(utilizador||' '||acao||' '||entidade||' '||COALESCE(entidade_id,'')||' '||COALESCE(referencia,'')||' '||COALESCE(detalhe,'')) LIKE ?")
        par.append("%" + palavra.replace("%", "").replace("_", "") + "%")
    for campo in ("utilizador", "entidade", "acao"):
        if g(campo):
            where.append(campo + "=?")
            par.append(g(campo))
    for chave, op, fim in (("de", ">=", " 00:00:00"), ("ate", "<=", " 23:59:59")):
        if g(chave):
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", g(chave)):
                raise ValueError("Data inválida (use AAAA-MM-DD).")
            where.append("quando " + op + " ?")
            par.append(g(chave) + fim)
    sec_sql, sec_par = _cond_secao(g("secao"))
    if sec_sql:
        where.append(sec_sql)
        par += sec_par
    cond = (" WHERE " + " AND ".join(where)) if where else ""
    total = c.execute("SELECT COUNT(*) FROM auditoria" + cond, tuple(par)).fetchone()[0]
    tam = max(10, min(200, int(g("tam") or 50)))
    paginas = max(1, -(-total // tam))
    pag = max(0, min(int(g("pagina") or 0), paginas - 1))
    itens = [{"id": r["id"], "quando": r["quando"], "utilizador": r["utilizador"], "acao": r["acao"], "entidade": r["entidade"],
              "eid": r["entidade_id"] or "", "ref": r["referencia"] or "", "detalhe": r["detalhe"] or "",
              "secao": secao_auditoria(r["entidade"], r["referencia"])}
             for r in c.execute("SELECT * FROM auditoria" + cond + " ORDER BY id DESC LIMIT ? OFFSET ?", tuple(par) + (tam, pag * tam))]
    dist = lambda col: [r[0] for r in c.execute("SELECT DISTINCT %s FROM auditoria WHERE acao NOT IN ('login','logout')%s ORDER BY %s" % (col, (" AND " + sec_sql) if sec_sql else "", col), tuple(sec_par)) if r[0]]
    return {"total": total, "pagina": pag, "paginas": paginas, "tam": tam, "itens": itens,
            "utilizadores": dist("utilizador"), "entidades": dist("entidade"), "acoes": dist("acao")}
