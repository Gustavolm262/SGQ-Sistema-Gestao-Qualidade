"""Apagar um registo de Não Conformidades com segurança, e a sua Reciclagem (Administração › Reciclagem).

Apagar é raro e perigoso: o registo leva consigo as causas, as ações e o histórico. Por isso:
  1. antes de apagar, o programa mede o IMPACTO («impacto»): o que já foi preenchido, se tem histórico, se está fechado;
  2. o registo é sempre guardado na Reciclagem (com causas, ações, departamentos e histórico) e pode ser restaurado;
  3. registos «simples» (acabados de criar, sem nada além da identificação) pedem uma confirmação normal;
     registos com trabalho feito pedem para escrever a referência (o servidor confirma-o, não só o ecrã);
     registos fechados ou com a eficácia decidida só os apaga quem tem «Eficácia e fecho» em editar."""

from sgq.comum.registos.lixeira import _existe, _guardar_lixo, _id_livre, _inserir, _linha_dict
from sgq.nc import configuracao, registos
from sgq.nc.constantes import SECCOES
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import agora

ENTIDADES = ("nc_registo",)
_VAZIO = (None, "", [])


def impacto(c, ref):
    """O que se perde (e o que fica guardado) ao apagar o registo. «nivel»: simples, atencao (tem trabalho feito) ou critico (fechado/eficácia decidida)."""
    n = registos.obter(c, ref)
    rid = n["id"]
    alteracoes = sum(1 for h in c.execute("SELECT texto FROM nc_historico WHERE registo_id=?", (rid,)) if h["texto"] != "Registo criado")
    fases = {}
    for x in configuracao.campos(c):
        if not x["g"] and x["s"] != SECCOES[0] and x["k"] not in ("ref", "tipo") and n.get(x["k"]) not in _VAZIO:
            fases[x["s"]] = fases.get(x["s"], 0) + 1
    causas, acoes = len(n["causas"]), len(n["acoes"])
    concluidas = sum(1 for a in n["acoes"] if a.get("conc"))
    fechado = bool(n.get("dataFecho"))
    decidido = bool(n.get("eficDecisao"))
    motivos = []
    if fechado:
        motivos.append("O registo está fechado (fecho em %s)." % n["dataFecho"])
    if decidido:
        motivos.append("A eficácia já foi decidida («%s»)." % n["eficDecisao"])
    if alteracoes:
        motivos.append("Tem histórico: %d alteraç%s depois de criado." % (alteracoes, "ão" if alteracoes == 1 else "ões"))
    if causas:
        motivos.append("Tem %d causa%s registada%s." % (causas, "" if causas == 1 else "s", "" if causas == 1 else "s"))
    if acoes:
        motivos.append("Tem %d ação%s (%d concluída%s)." % (acoes, "" if acoes == 1 else "ões", concluidas, "" if concluidas == 1 else "s"))
    if fases:
        motivos.append("Já foram preenchidos campos de outras fases: %s." % ", ".join("%s (%d)" % (k, v) for k, v in fases.items()))
    nivel = "critico" if (fechado or decidido) else ("atencao" if motivos else "simples")
    return {"ref": ref, "tipo": n["tipo"], "nivel": nivel, "motivos": motivos, "alteracoes": alteracoes, "causas": causas, "acoes": acoes,
            "acoesConcluidas": concluidas, "fechado": fechado, "arquivada": n["arquivada"], "exigeFecho": nivel == "critico",
            "pedeReferencia": nivel != "simples"}


def apagar(c, u, ref, confirmar, tem_fecho):
    """Apaga o registo (depois de o guardar na Reciclagem). «confirmar» é a referência escrita pela pessoa (obrigatória se o registo tiver trabalho feito)."""
    im = impacto(c, ref)
    if im["exigeFecho"] and not tem_fecho:
        raise ErroHTTP(403, "Este registo está fechado ou tem a eficácia decidida: só quem tem acesso a «Eficácia e fecho» o pode apagar.")
    if im["pedeReferencia"] and str(confirmar or "").strip().lower() != ref.lower():
        raise ErroHTTP(400, "Para apagar este registo escreva a sua referência (%s) na confirmação." % ref)
    r = c.execute("SELECT * FROM nc_registos WHERE ref=?", (ref,)).fetchone()
    rid = r["id"]
    tipo = c.execute("SELECT nome FROM nc_tipos WHERE id=?", (r["tipo_id"],)).fetchone()
    dados = {"reg": _linha_dict(c, "nc_registos", r), "tipo_nome": tipo["nome"] if tipo else "",
             "deps": [x["departamento"] for x in c.execute("SELECT departamento FROM nc_registo_dep WHERE registo_id=?", (rid,))],
             "causas": [_linha_dict(c, "nc_causas", x) for x in c.execute("SELECT * FROM nc_causas WHERE registo_id=? ORDER BY ordem, id", (rid,))],
             "acoes": [_linha_dict(c, "nc_acoes", x) for x in c.execute("SELECT * FROM nc_acoes WHERE registo_id=? ORDER BY ordem, id", (rid,))],
             "historico": [_linha_dict(c, "nc_historico", x) for x in c.execute("SELECT * FROM nc_historico WHERE registo_id=? ORDER BY id", (rid,))]}
    info = {"tipo": dados["tipo_nome"], "causas": len(dados["causas"]), "acoes": len(dados["acoes"]), "historico": len(dados["historico"]), "fechado": bool(r["data_fecho"])}
    _guardar_lixo(c, "nc_registo", rid, "%s · %s" % (ref, dados["tipo_nome"]), dados, info, u["username"])
    for t in ("nc_registo_dep", "nc_causas", "nc_acoes", "nc_historico"):
        c.execute("DELETE FROM %s WHERE registo_id=?" % t, (rid,))
    c.execute("DELETE FROM nc_registos WHERE id=?", (rid,))
    auditar(c, u["username"], "apagar", "nc_registo", rid, ref, "enviado para a Reciclagem (%s)" % ("; ".join(im["motivos"]) or "sem trabalho feito"))
    return im


def restaurar(c, d, titulo):
    """Volta a pôr o registo (com causas, ações, departamentos e histórico). Devolve a referência."""
    reg = dict(d["reg"])
    ref = reg["ref"]
    if c.execute("SELECT 1 FROM nc_registos WHERE lower(ref)=lower(?)", (ref,)).fetchone():
        raise ErroHTTP(409, "Já existe um registo com a referência «%s» — não é possível restaurar enquanto existir." % ref)
    t = c.execute("SELECT id FROM nc_tipos WHERE id=? AND nome=?", (reg.get("tipo_id"), d.get("tipo_nome"))).fetchone() \
        or c.execute("SELECT id FROM nc_tipos WHERE lower(nome)=lower(?)", (d.get("tipo_nome") or "",)).fetchone()
    if not t:
        raise ErroHTTP(409, "O tipo de registo «%s» já não existe. Volte a criá-lo em Administração › Tipos de registo e restaure de novo." % d.get("tipo_nome"))
    reg["tipo_id"] = t["id"]
    livre = _id_livre(c, "nc_registos", reg.get("id"))
    rid = _inserir(c, "nc_registos", reg, sem=() if livre else ("id",)).lastrowid or livre
    for dep in d.get("deps", []):
        c.execute("INSERT INTO nc_registo_dep(registo_id, departamento) VALUES(?,?)", (rid, dep))
    for x in d.get("causas", []):
        _inserir(c, "nc_causas", dict(x, registo_id=rid), sem=("id",))
    for x in d.get("acoes", []):
        _inserir(c, "nc_acoes", dict(x, registo_id=rid), sem=("id",))
    for x in d.get("historico", []):
        _inserir(c, "nc_historico", dict(x, registo_id=rid), sem=("id",))
    c.execute("INSERT INTO nc_historico(registo_id, quando, utilizador, texto) VALUES(?,?,?,?)", (rid, agora(), "", "Restaurado da Reciclagem"))
    return ref


def detalhe(d):
    """Campos mostrados em «Ver» na Reciclagem."""
    x = d["reg"]
    return (("Referência", x.get("ref")), ("Tipo", d.get("tipo_nome")), ("Obra", x.get("obra")), ("Data de abertura", x.get("data_abertura")),
            ("Identificado por", x.get("identificado_por")), ("Descrição", x.get("descricao")), ("Departamentos", ", ".join(d.get("deps", []))),
            ("Causas", len(d.get("causas", [])) or ""), ("Ações", len(d.get("acoes", [])) or ""), ("Data de fecho", x.get("data_fecho")),
            ("Alterações no histórico", len(d.get("historico", [])) or ""), ("Criado por", x.get("criado_por")))
