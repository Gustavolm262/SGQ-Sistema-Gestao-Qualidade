"""Auditorias › Relatórios: dados dos 4 pipelines (programa, constatações, eficácia, lacunas) para o desenhador de relatórios e os 3 modelos iniciais
(criados uma vez, para o módulo nunca ficar sem eles). Mesmo mecanismo da Gestão Estratégica, da Soldadura e do RMM."""

from sgq.auditorias import dados as D
from sgq.comum.ajudas_modulo import meta_get
from sgq.estrategica.relatorio import _colunas, _cabecalho
from sgq.nucleo.bd_acesso import _meta
from sgq.rmm.relatorio import _base

PIPES = {
    "aut_prog": ("Programa de auditorias", "aut", [
        ("cod", "Código", "t"), ("ano", "Ano", "n"), ("classe", "Classe", "t"), ("tipo", "Tipo", "t"), ("ref", "Referencial", "t"), ("ambito", "Âmbito / processos", "t"), ("entidade", "Auditor / entidade", "t"),
        ("resp", "Responsável", "t"), ("planeada", "Planeada", "d"), ("realizada", "Realizada", "d"), ("estado", "Estado (calculado pelas datas)", "t"), ("nc_pac", "NC / PAC", "n"), ("om_obs", "OM / OBS", "n"),
        ("n_cons", "Constatações ligadas", "n"), ("pasta", "Pasta do arquivo", "t"), ("notas", "Notas", "t")]),
    "aut_cons": ("Constatações (NC, OM, PAC, OBS)", "aut", [
        ("cod", "Referência", "t"), ("classe", "Classe", "t"), ("auditoria", "Auditoria do programa", "t"), ("origem", "Origem", "t"), ("data", "Data", "d"), ("tipo", "Tipo", "t"), ("norma", "Norma", "t"),
        ("clausula", "Cláusula", "t"), ("descr", "Descrição", "t"), ("ocorr", "Ocorrência (Imp. 851.01)", "t"), ("tema", "Tema", "t"), ("recorrencia", "Recorrência", "t"), ("resp", "Responsável", "t"),
        ("estado", "Estado", "t"), ("aberta", "Por fechar (Sim/Não)", "t"), ("decisao", "Decisão de eficácia", "t"), ("fechada_em", "Fechada em", "d"), ("n_anexos", "Anexos", "n")]),
    "aut_efic": ("Eficácia e ações pendentes", "aut", [
        ("ocorr", "Ocorrência", "t"), ("constatacao", "Constatação", "t"), ("origem", "Origem", "t"), ("tipo", "Tipo", "t"), ("descr", "Descrição", "t"), ("resp", "Responsável", "t"), ("prazo", "Prazo", "d"),
        ("executada", "Executada / verificada em", "d"), ("eficaz", "Decisão de eficácia", "t"), ("estado", "Estado (calculado)", "t"), ("pendente", "Pendente (Sim/Não)", "t"), ("obs", "Observação", "t")]),
    "aut_lac": ("Lacunas", "aut", [
        ("num", "Nº", "n"), ("lacuna", "Lacuna / inconsistência", "t"), ("evidencia", "Evidência no dossiê", "t"), ("risco", "Risco", "t"), ("acao", "Ação sugerida", "t"), ("resp", "Responsável", "t"),
        ("prazo", "Prazo", "d"), ("estado", "Estado", "t"), ("vencida", "Prazo ultrapassado (Sim/Não)", "t")]),
}
MODULO_PIPES = tuple(PIPES)


def dados(c, u, pipe):
    d = D.carregar(c)
    hoje = __import__("datetime").date.today().isoformat()
    out = []
    if pipe == "aut_prog":
        for x in d["prog"]:
            out.append({"id": x["id"], "cod": x["cod"], "ano": x["ano"], "classe": x["classe"], "tipo": x["tipo"], "ref": x["ref"], "ambito": x["ambito"], "entidade": x["entidade"], "resp": x["respNome"],
                        "planeada": x["planeada"], "realizada": x["realizada"], "estado": x["estadoCalc"], "nc_pac": x["nc_pac"] if x["nc_pac"] is not None else "", "om_obs": x["om_obs"] if x["om_obs"] is not None else "",
                        "n_cons": x["nLigadas"], "pasta": x["pasta"], "notas": x["notas"]})
    elif pipe == "aut_cons":
        for x in d["cons"]:
            out.append({"id": x["id"], "cod": x["cod"], "classe": x["classe"], "auditoria": x["prog"], "origem": x["origem"], "data": x["data"], "tipo": x["tipo"], "norma": x["norma"], "clausula": x["clausula"],
                        "descr": x["descr"], "ocorr": x["ocorr"], "tema": x["tema"], "recorrencia": x["recorrencia"], "resp": x["respNome"], "estado": x["estado"], "aberta": "Sim" if x["aberta"] else "Não",
                        "decisao": x["decisao"], "fechada_em": x["fechada_em"], "n_anexos": x["anexos"]})
    elif pipe == "aut_efic":
        for x in d["efic"]:
            out.append({"id": x["id"], "ocorr": x["ocorr"], "constatacao": x["cons"], "origem": x["origem"], "tipo": x["tipo"], "descr": x["descr"], "resp": x["respNome"], "prazo": x["prazo"],
                        "executada": x["executada"], "eficaz": x["eficaz"], "estado": x["estadoCalc"], "pendente": "Não" if x["estadoCalc"] == "Concluída" else "Sim", "obs": x["obs"]})
    else:
        for x in d["lac"]:
            out.append({"id": x["id"], "num": x["num"] if x["num"] is not None else "", "lacuna": x["lacuna"], "evidencia": x["evidencia"], "risco": x["risco"], "acao": x["acao"], "resp": x["respNome"],
                        "prazo": x["prazo"], "estado": x["estado"], "vencida": "Sim" if (x["estado"] != "Fechada" and D.eh_data(x["prazo"]) and x["prazo"] < hoje) else "Não"})
    return out


# ---------------------------------------------------------------- modelos iniciais
def _modelo_programa():
    d = _base(grp="ano", ord="planeada")
    cols = [("cod", "Código", 0.08, "", "left"), ("classe", "Classe", 0.08, "", "left"), ("tipo", "Tipo", 0.17, "", "left"), ("ambito", "Âmbito", 0.26, "", "left"), ("planeada", "Planeada", 0.09, "d", "left"),
            ("realizada", "Realizada", 0.09, "d", "left"), ("estado", "Estado", 0.15, "", "left"), ("nc_pac", "NC/PAC", 0.04, "n0", "right"), ("om_obs", "OM/OBS", 0.04, "n0", "right")]
    _cabecalho(d, "Programa de auditorias", "Auditorias · internas, externas, de clientes e de fornecedores, por ano", 1047)
    _colunas(d, cols, 1047, "ano", "Total de auditorias:")
    return "Programa de auditorias", "aut_prog", "a4", 297, 210, d


def _modelo_constatacoes_abertas():
    d = _base(grp="classe", ord="cod", ff="aberta", fv="Sim")
    cols = [("cod", "Referência", 0.09, "", "left"), ("tipo", "Tipo", 0.08, "", "left"), ("auditoria", "Auditoria", 0.09, "", "left"), ("descr", "Descrição", 0.36, "", "left"), ("resp", "Responsável", 0.14, "", "left"),
            ("recorrencia", "Recorr.", 0.08, "", "left"), ("estado", "Estado", 0.16, "", "left")]
    _cabecalho(d, "Constatações por fechar", "Auditorias · NC, OM, PAC e OBS ainda sem fecho, por classe", 1047)
    _colunas(d, cols, 1047, "classe", "Total por fechar:")
    return "Constatações por fechar", "aut_cons", "a4", 297, 210, d


def _modelo_eficacia():
    d = _base(grp="resp", ord="prazo", ff="pendente", fv="Sim")
    cols = [("ocorr", "Ocorrência", 0.1, "", "left"), ("constatacao", "Constatação", 0.1, "", "left"), ("tipo", "Tipo", 0.14, "", "left"), ("descr", "Descrição", 0.36, "", "left"), ("prazo", "Prazo", 0.1, "d", "left"),
            ("estado", "Estado", 0.2, "", "left")]
    _cabecalho(d, "Eficácia e ações pendentes", "Auditorias · verificações de eficácia e ações por concluir, por responsável", 1047)
    _colunas(d, cols, 1047, "resp", "Total pendente:")
    return "Eficácia e ações pendentes", "aut_efic", "a4", 297, 210, d


SEMENTES = (("aut_rel_sementes", (_modelo_programa, _modelo_constatacoes_abertas, _modelo_eficacia)),)


def sementes(c):
    """Cria uma vez (por base de dados) os 3 modelos iniciais. Quem os apagar ou alterar não os volta a ver recriados."""
    from sgq.comum.saidas.relatorios import rel_gravar
    for marca, modelos in SEMENTES:
        if meta_get(c, marca):
            continue
        for fn in modelos:
            nome, pipe, tipo, larg, alt, df = fn()
            if c.execute("SELECT 1 FROM eq_relatorios WHERE lower(nome)=lower(?)", (nome,)).fetchone():
                nome += " (Auditorias)"  # o nome dos relatórios é único em todo o sistema
            if not c.execute("SELECT 1 FROM eq_relatorios WHERE lower(nome)=lower(?)", (nome,)).fetchone():
                rel_gravar(c, {"username": "sistema"}, None, {"nome": nome, "pipe": pipe, "tipo": tipo, "larg": larg, "alt": alt, "def": df}, "aut")
        with c:
            _meta(c, marca, "1")
