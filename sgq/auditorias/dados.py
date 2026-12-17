"""Auditorias › leitura: listas de cada entidade, estados calculados (nunca guardados), indicadores e semente inicial."""

import datetime
import json
import os
import re

from sgq.auditorias.entidades import ENT
from sgq.auditorias.permissoes import pode_apagar, pode_criar

CHAVE_SEMENTE = "aut_semente"
ORIG = {"prog": ["cod", "ano", "tipo", "ref", "ambito", "entidade", "planeada", "realizada", "nc_pac", "om_obs", "pasta", "notas"],
        "cons": ["cod", "origem", "data", "tipo", "norma", "clausula", "descr", "ocorr", "tema", "relacionada", "recorrencia", "relevante", "estado", "pasta"],
        "efic": ["ocorr", "origem", "tipo", "descr", "resp", "prazo", "executada", "eficaz", "obs"],
        "lac": ["num", "lacuna", "evidencia", "risco", "acao", "resp", "prazo", "estado"]}


def eh_externa(tipo):
    return (tipo or "").startswith("Externa")


def eh_data(v):
    try:
        datetime.date.fromisoformat(v or "")
        return True
    except ValueError:
        return False


def estado_programa(r, hoje):
    """Realizada · A definir · Sem evidência / em atraso · Planeada (pelas datas)."""
    if r["realizada"]:
        return "Realizada"
    if not r["planeada"]:
        return "A definir"
    return "Sem evidência / em atraso" if r["planeada"] < hoje else "Planeada"


def estado_eficacia(r, hoje):
    """Concluída · Sem prazo definido · Em atraso · No prazo."""
    if r["executada"] or r["eficaz"]:
        return "Concluída"
    if not r["prazo"]:
        return "Sem prazo definido"
    return "Em atraso" if r["prazo"] < hoje else "No prazo"


def _base(c, ent, hoje):
    cols = [x["k"] for x in ENT[ent]["campos"]]
    ordem = {"prog": "ano, planeada, cod", "cons": "cod", "efic": "ocorr, id", "docs": "cod", "lac": "num, id", "rot": "id", "req": "id", "fon": "id"}[ent]
    out = []
    for r in c.execute("SELECT id, %s, alterado_por, alterado_em, criado_em FROM %s ORDER BY %s" % (", ".join(cols), ENT[ent]["tab"], ordem)):
        x = {k: r[k] for k in ["id"] + cols}
        x["alteradoPor"] = r["alterado_por"] or ""
        x["alteradoEm"] = r["alterado_em"] or r["criado_em"] or ""
        for k in cols:
            if x[k] is None:
                x[k] = "" if k not in ("ano", "nc_pac", "om_obs", "pg_ini", "pg_fim", "pags", "num", "pessoa_id", "prog_id", "cons_id") else None
        if ent == "prog":
            x["estadoCalc"] = estado_programa(x, hoje)
            x["externa"] = x["classe"] == "Externa"
        elif ent == "efic":
            x["estadoCalc"] = estado_eficacia(x, hoje)
        out.append(x)
    return out


def versao(alterado_em, n_hist):
    """Identifica o estado de um registo: a data da última alteração e quantas entradas tem o histórico (a data só tem segundos)."""
    return "%s#%d" % (alterado_em or "", n_hist)


def aberta(x):
    """Constatação ainda por fechar (o estado é texto livre: «Fechada…» e «Validada…» contam como fechadas)."""
    e = x.get("estado") or ""
    return not (x.get("decisao") or e.startswith("Fechada") or e.startswith("Validada"))


def _contagem(c, col):
    return {r[0]: r[1] for r in c.execute("SELECT %s, COUNT(*) FROM aut_anexos WHERE %s IS NOT NULL GROUP BY %s" % (col, col, col))}


def carregar(c, hoje=None):
    """As oito listas já com o que se calcula: estados pelas datas, responsável (nome), ligações (código), n.º de anexos, contagens de NC/OM das auditorias, constatações por fechar."""
    hoje = hoje or datetime.date.today().isoformat()
    d = {k: _base(c, k, hoje) for k in ENT}
    nh = {(r[0], r[1]): r[2] for r in c.execute("SELECT ent, reg_id, COUNT(*) FROM aut_historico GROUP BY ent, reg_id")}
    for k in d:
        for x in d[k]:
            x["versao"] = versao(x["alteradoEm"], nh.get((k, x["id"]), 0))  # a janela devolve-a ao guardar: se entretanto outra pessoa gravou, o servidor recusa (409)
    pes = {r["id"]: r["nome"] for r in c.execute("SELECT id, nome FROM pessoas")}
    anx = {"prog": _contagem(c, "prog_id"), "cons": _contagem(c, "cons_id"), "efic": _contagem(c, "efic_id")}
    cod_prog = {x["id"]: x["cod"] for x in d["prog"]}
    cod_cons = {x["id"]: x["cod"] for x in d["cons"]}
    ef_pend = {}
    for x in d["efic"]:
        if x["cons_id"] and x["estadoCalc"] != "Concluída":
            ef_pend[x["cons_id"]] = ef_pend.get(x["cons_id"], 0) + 1
    lig = {}
    for x in d["cons"]:
        if x["prog_id"]:
            lig.setdefault(x["prog_id"], []).append(x)
    for k in ("prog", "cons", "efic", "lac"):
        for x in d[k]:
            x["pessoa"] = pes.get(x["pessoa_id"], "")
            x["respNome"] = x["pessoa"] or x.get("resp") or ""
    for k in ("prog", "cons", "efic"):
        for x in d[k]:
            x["anexos"] = anx[k].get(x["id"], 0)
    for x in d["prog"]:
        L = lig.get(x["id"], [])
        x["nLigadas"] = len(L)
        if L:  # com constatações ligadas, os números calculam-se; sem elas, vale o que foi escrito à mão
            x["nc_pac"] = sum(1 for y in L if "NC" in y["tipo"] or "PAC" in y["tipo"])
            x["om_obs"] = sum(1 for y in L if y["tipo"] in ("OM", "OBS"))
    for x in d["cons"]:
        x["prog"] = cod_prog.get(x["prog_id"], "")
        x["aberta"] = aberta(x)
        x["efPend"] = ef_pend.get(x["id"], 0)
        x["externa"] = x["classe"] == "Externa"
    for x in d["efic"]:
        x["cons"] = cod_cons.get(x["cons_id"], "")
    return d


def lista(c, ent, hoje=None):
    return carregar(c, hoje)[ent]


def indicadores(d):
    """Números do Resumo e do ecrã inicial (calculados sobre as listas já lidas)."""
    P, K, E = d["prog"], d["cons"], d["efic"]
    por = lambda L, cl: [x for x in L if x["classe"] == cl]
    I, X, CF = por(P, "Interna"), por(P, "Externa"), [x for x in P if x["classe"] in ("Cliente", "Fornecedor")]
    real = lambda L: sum(1 for x in L if x["estadoCalc"] == "Realizada")
    atr = lambda L: sum(1 for x in L if x["estadoCalc"].startswith("Sem evid"))
    ci, cx = por(K, "Interna"), por(K, "Externa")
    tema = {}
    for x in K:
        if x["tema"] and x["classe"] in ("Interna", "Externa"):
            tema.setdefault(x["tema"], {"i": [], "e": []})["e" if x["classe"] == "Externa" else "i"].append(x["cod"])
    return {
        "internas": {"realizadas": real(I), "atraso": atr(I), "nc": sum(1 for x in ci if "NC" in x["tipo"]), "om": sum(1 for x in ci if x["tipo"] == "OM")},
        "externas": {"realizadas": real(X), "atraso": atr(X), "pac": sum(1 for x in cx if "PAC" in x["tipo"]), "obs": sum(1 for x in cx if x["tipo"] == "OBS")},
        "cliforn": {"auditorias": len(CF), "realizadas": real(CF), "atraso": atr(CF), "constatacoes": sum(1 for x in K if x["classe"] in ("Cliente", "Fornecedor"))},
        "eficaciaAtraso": sum(1 for x in E if x["estadoCalc"] == "Em atraso"),
        "eficaciaSemPrazo": sum(1 for x in E if x["estadoCalc"] == "Sem prazo definido"),
        "eficaciaPendentes": sum(1 for x in E if x["estadoCalc"] != "Concluída"),
        "lacunas": sum(1 for x in d["lac"] if x["estado"] != "Fechada"),
        "lacunasTotal": len(d["lac"]), "ficheiros": len(d["docs"]),
        "roteiro": {"feitas": sum(1 for x in d["rot"] if x["estado"] == "Concluída"), "total": len(d["rot"])},
        "mesmoTema": [{"tema": k, "internas": v["i"], "externas": v["e"]} for k, v in sorted(tema.items()) if v["i"] and v["e"]],
    }


def _lista_cod(L, n=6):
    cods = [str(x) for x in L]
    return ", ".join(cods[:n]) + (" … e mais %d" % (len(cods) - n) if len(cods) > n else "")


def alertas(d, hoje=None):
    """O que pede atenção, calculado das listas (nada escrito à mão): [{nivel: r|a|b, texto, aba}] por ordem de gravidade."""
    hoje = hoje or datetime.date.today().isoformat()
    out = []
    K = d["cons"]
    nc_abertas = [x for x in K if x["aberta"] and ("NC" in x["tipo"] or "PAC" in x["tipo"])]
    atraso = [x for x in d["prog"] if x["estadoCalc"].startswith("Sem evid")]
    if atraso:
        out.append({"nivel": "r", "aba": "aut_in", "texto": "%d auditoria(s) planeada(s) para uma data passada e sem data de realização: %s." % (len(atraso), _lista_cod([x["cod"] for x in atraso]))})
    ef_atr = [x for x in d["efic"] if x["estadoCalc"] == "Em atraso"]
    if ef_atr:
        out.append({"nivel": "r", "aba": "aut_ef", "texto": "%d verificação(ões) de eficácia/ação com o prazo ultrapassado: %s." % (len(ef_atr), _lista_cod([x["ocorr"] for x in ef_atr]))})
    rec = [x for x in nc_abertas if x["recorrencia"] in ("Sim", "Parcial") or (x["recorrencia"] or "").startswith("Sim")]
    if rec:
        out.append({"nivel": "r", "aba": "aut_in", "texto": "%d NC/PAC por fechar com recorrência (já apareceram antes): %s." % (len(rec), _lista_cod([x["cod"] for x in rec]))})
    sem_oc = [x for x in nc_abertas if not (x["ocorr"] or "").strip()]
    if sem_oc:
        out.append({"nivel": "a", "aba": "aut_in", "texto": "%d NC/PAC por fechar sem registo de ocorrência (Imp. 851.01): %s." % (len(sem_oc), _lista_cod([x["cod"] for x in sem_oc]))})
    sem_resp = [x for x in nc_abertas if not x["pessoa_id"]]
    if sem_resp:
        out.append({"nivel": "a", "aba": "aut_in", "texto": "%d NC/PAC por fechar sem responsável: %s." % (len(sem_resp), _lista_cod([x["cod"] for x in sem_resp]))})
    sem_prazo = [x for x in d["efic"] if x["estadoCalc"] == "Sem prazo definido"]
    if sem_prazo:
        out.append({"nivel": "a", "aba": "aut_ef", "texto": "%d verificação(ões) de eficácia/ação sem prazo definido: %s." % (len(sem_prazo), _lista_cod([x["ocorr"] for x in sem_prazo]))})
    lv = [x for x in d["lac"] if x["estado"] != "Fechada" and eh_data(x["prazo"]) and x["prazo"] < hoje]
    if lv:
        out.append({"nivel": "a", "aba": "aut_lc", "texto": "%d lacuna(s) por fechar com o prazo ultrapassado: %s." % (len(lv), _lista_cod([x["num"] or x["lacuna"][:30] for x in lv]))})
    prox = sorted((x for x in d["prog"] if x["estadoCalc"] == "Planeada" and eh_data(x["planeada"])), key=lambda x: x["planeada"])
    if prox:
        x = prox[0]
        dias = (datetime.date.fromisoformat(x["planeada"]) - datetime.date.fromisoformat(hoje)).days
        out.append({"nivel": "b", "aba": "aut_in" if x["classe"] != "Externa" else "aut_ex", "texto": "Próxima auditoria planeada: %s (%s, %s), %s." % (x["cod"], x["tipo"], x["planeada"][8:] + "/" + x["planeada"][5:7] + "/" + x["planeada"][:4], "hoje" if dias == 0 else "dentro de %d dia(s)" % dias)})
    return out


# ---------------------------------------------------------------- textos editáveis (os de origem; Administração › Textos guarda só os alterados)
TEXTOS = {
    "estrutura_pastas": ("Estrutura de pastas do arquivo (Resumo)", "Estrutura de pastas do arquivo: 01_Auditorias_Externas_SGS · 02_Auditorias_Internas · 03_Ocorrencias_e_Acoes · 04_Revisao_pela_Gestao · 05_Sistema_Documental · 06_Registos_de_Producao · 07_Fornecedores_e_Equipamentos · 08_Certificacao_ISO14001/45001/19443 · 09_Programa_e_Registos · 99_Original_Completo. Retenção mínima de registos: 10 anos (PGQ 42.1)."),
    "internas": ("Auditorias internas (descrição da aba)", "Auditorias internas – PGQ 82.1. Programa anual aprovado pela Administração · plano · lista de comprovação · relatório · NC/OM com ação e eficácia · entrada para a revisão pela gestão. Inclui revisões pela gestão, diagnósticos (gap) e follow-ups internos."),
    "internas_nota": ("Nota da tabela de documentos das internas", "2024: sem auditoria interna no dossiê (fora do período pedido). 2025 e 2026: auditores S. Gonçalves e P. Fernandes. Os documentos arquivados vêm da lista de Documentos (tipo e ano)."),
    "externas": ("Auditorias externas (descrição da aba)", "Auditorias externas – certificação SGS. Ciclo de certificação (renovação, acompanhamento; Fase 1 e Fase 2 para as novas normas) · plano e relatório do organismo · PAC e OBS · resposta formal em 30 dias e aceitação · decisão e certificado. Certificada ISO 9001 pela SGS desde 2015; visitas: 17/07/2024 (RAU 2.1), 24/09/2025 (SUR 1.2), 18/09/2026 (SUR 1.3). 2027: provável renovação (confirmar com a SGS). 14001/45001: Fase 1 e Fase 2 propostas para nov/2027 e jan/2028. Resultado SGS 2024-2026: 0 PAC maiores; 2 menores (2024), 3 menores (2025), 0 (2026)."),
    "notas_resumo": ("Notas do Resumo (abaixo dos alertas)", "NC recorrente (END, EN 1090-2 12.4.2): NC1/2025 reaparece como NC 03/2026 (interna).\nNC 01/2026 (interna): ações dadas como eficazes sem evidência; verificações de eficácia de 25_52/53/54 em branco. EMM e furação voltaram como OBS 3 e 4 da SGS 2026.\nFaltam: revisões pela gestão 2025/2026, programas anuais, listas de comprovação, qualificação dos auditores, objetivos 2026, certificados SGS.\n2027 é provável renovação SGS (certificada desde 2015, ciclos trienais): confirmar com a SGS.\nNC 02/2026 (clima, A1:2024): resolver já; serve também ISO 14001/45001/19443."),
    "cliforn": ("Clientes e fornecedores (descrição da aba)", "Auditorias de clientes à EMPRESA EXEMPLO e auditorias da EMPRESA EXEMPLO a fornecedores e subcontratados (2.ª parte). Registe-as no Programa com a classe «Cliente» ou «Fornecedor»; as constatações e a eficácia seguem o mesmo caminho das outras. Passam a ser relevantes para a ISO 19443 (cliente nuclear, cadeia de fornecimento), ISO 45001 (subcontratados de montagem) e ISO 14001 (galvanização, resíduos).\n\nPrimeiro passo: confirmar com o cliente nuclear se há fornecimento ITNS (condiciona a ISO 19443) e listar os fornecedores críticos (galvanização, montagem, laboratórios, calibração)."),
    "roteiro": ("Nota do roteiro de certificações", "Datas propostas. ISO 14001 e 45001 têm alteração A1:2024 (clima). ISO 19443:2018 + Amd 1:2024 aplica-se só a fornecedores de produtos/serviços ITNS, é complementar da ISO 9001, está em revisão (ISO/DIS 19443) e a certificação segue o esquema ISO/TS 23406:2024."),
}


def textos(c):
    """{chave: texto em vigor}: o alterado em Administração › Textos ou, sem alteração, o de origem."""
    mud = {r["chave"]: r["texto"] for r in c.execute("SELECT chave, texto FROM aut_textos")}
    return {k: mud.get(k) or v[1] for k, v in TEXTOS.items()}


def textos_admin(c):
    mud = {r["chave"]: r for r in c.execute("SELECT chave, texto, alterado_por, alterado_em FROM aut_textos")}
    return [{"chave": k, "rot": v[0], "texto": (mud[k]["texto"] if k in mud else v[1]), "padrao": v[1], "alterado": k in mud, "por": mud[k]["alterado_por"] if k in mud else "", "em": mud[k]["alterado_em"] if k in mud else ""} for k, v in TEXTOS.items()]


# ---------------------------------------------------------------- configuração dos avisos
CHAVE_AVISOS = "aut_avisos"
DIAS_AVISO_PADRAO = 15


def config(c):
    from sgq.comum.ajudas_modulo import json_ou, meta_get, pessoas_ativas
    g = json_ou(meta_get(c, CHAVE_AVISOS, ""), {}) or {}
    try:
        dias = max(0, min(365, int(g.get("diasAntes", DIAS_AVISO_PADRAO))))
    except (TypeError, ValueError):
        dias = DIAS_AVISO_PADRAO
    dest = [int(x) for x in (g.get("destinatariosIds") or []) if str(x).isdigit()]
    flag = lambda k: g.get(k, True) is not False
    return {"alertasAtivos": flag("alertasAtivos"), "avisarAuditorias": flag("avisarAuditorias"), "avisarEficacia": flag("avisarEficacia"), "avisarLacunas": flag("avisarLacunas"),
            "avisarConstatacoes": flag("avisarConstatacoes"), "avisarResponsaveis": flag("avisarResponsaveis"), "diasAntes": dias, "destinatariosIds": dest,
            "ultimoAlerta": meta_get(c, "aut_alerta_dia", ""), "pessoas": pessoas_ativas(c)}


def tudo(c, u):
    d = carregar(c)
    d["ind"] = indicadores(d)
    d["alertas"] = alertas(d)
    d["textos"] = textos(c)
    d["pode"] = {"criar": pode_criar(u), "apagar": pode_apagar(u)}
    d["campos"] = {k: v["campos"] for k, v in ENT.items()}
    d["pessoas"] = [{"id": r["id"], "nome": r["nome"]} for r in c.execute("SELECT id, nome FROM pessoas WHERE ativo=1 ORDER BY lower(nome)")]
    return d


def kpis_inicio(c, u):
    d = carregar(c)
    i = indicadores(d)
    return {"atraso": i["internas"]["atraso"] + i["externas"]["atraso"] + i["cliforn"]["atraso"], "eficaciaAtraso": i["eficaciaAtraso"], "lacunas": i["lacunas"]}


# ---------------------------------------------------------------- semente (uma só vez)
def semear(c):
    """Traz, na primeira vez, o programa 2025-2027 do documento original (semente.json). Só corre se nunca correu e as tabelas estiverem vazias."""
    from sgq.comum.ajudas_modulo import meta_get
    from sgq.nucleo.bd_acesso import _meta
    from sgq.nucleo.util import agora
    if meta_get(c, CHAVE_SEMENTE, ""):
        return False
    if any(c.execute("SELECT 1 FROM %s LIMIT 1" % ENT[k]["tab"]).fetchone() for k in ENT):
        _meta(c, CHAVE_SEMENTE, "ignorada")
        return False
    with open(os.path.join(os.path.dirname(__file__), "semente.json"), encoding="utf-8") as f:
        D = json.load(f)
    t = agora()
    def ins(ent, linhas):
        cols = ORIG.get(ent) or [x["k"] for x in ENT[ent]["campos"]]  # a ordem do ficheiro semente.json (as colunas novas ficam vazias e a migração preenche-as)
        for r in linhas:
            c.execute("INSERT INTO %s(%s, criado_por, criado_em) VALUES(%s)" % (ENT[ent]["tab"], ", ".join(cols), ", ".join("?" * (len(cols) + 2))), tuple(r) + ("sistema", t))
    n = lambda v: None if v in (None, "") else v
    ins("prog", [(r[0], r[1], r[2], r[3], r[4], r[5], n(r[6]), n(r[7]), r[9], r[10], r[11], r[12]) for r in D["prog"]])
    ins("cons", [(r[0], r[1], n(r[2]), r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10], r[11], r[12], r[13]) for r in D["cons"]])
    ins("efic", [(r[0], r[1], r[2], r[3], r[4], n(r[5]), n(r[6]), n(r[7]), r[8]) for r in D["efic"]])
    ins("docs", [tuple(r) for r in D["docs"]])
    ins("lac", [tuple(r) for r in D["lac"]])
    ins("rot", [tuple(r) for r in D["rot"]])
    ins("req", [(r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7]) for r in D["req"]])
    ins("fon", [tuple(r) for r in D["src"]])
    _meta(c, CHAVE_SEMENTE, t)
    return True


# ---------------------------------------------------------------- migração (uma só vez): classe, ligações entre listas
CHAVE_MIGR = "aut_migr_45"


def _norm(t):
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


def migrar(c):
    """Bases anteriores à 2026.45: dá a «classe» às auditorias e constatações (antes deduzida do texto) e liga, onde dá para ter a certeza, cada constatação à sua auditoria
    e cada verificação de eficácia à sua constatação. O que não se consegue ligar fica sem ligação (escolhe-se à mão). Só corre uma vez."""
    from sgq.comum.ajudas_modulo import meta_get
    from sgq.nucleo.bd_acesso import _meta
    if meta_get(c, CHAVE_MIGR, ""):
        return False
    for r in c.execute("SELECT id, tipo FROM aut_programa WHERE classe=''").fetchall():
        t = (r["tipo"] or "").lower()
        cl = "Externa" if t.startswith("externa") else "Cliente" if t.startswith("cliente") else "Fornecedor" if t.startswith("fornecedor") else "Interna"
        c.execute("UPDATE aut_programa SET classe=? WHERE id=?", (cl, r["id"]))
    for r in c.execute("SELECT id, cod, origem FROM aut_constatacoes WHERE classe=''").fetchall():
        ext = (r["origem"] or "").upper().startswith("SGS") or ((r["cod"] or "").upper().startswith("S") and (r["origem"] or "").upper().startswith("SGS"))
        c.execute("UPDATE aut_constatacoes SET classe=? WHERE id=?", ("Externa" if ext else "Interna", r["id"]))
    progs = c.execute("SELECT id, ano, classe, tipo, pasta FROM aut_programa").fetchall()
    for r in c.execute("SELECT id, classe, data, origem FROM aut_constatacoes WHERE prog_id IS NULL").fetchall():
        ano = (r["data"] or "")[:4]
        cand = [p for p in progs if p["classe"] == r["classe"] and str(p["ano"]) == ano and (p["tipo"] or "").lower().startswith(r["classe"].lower())]
        if len(cand) > 1:
            tok = _norm(re.sub(r"^(sgs|ai)\s*", "", r["origem"] or "", flags=re.I))
            cand = [p for p in cand if tok and tok in _norm(p["pasta"])]
        if len(cand) == 1:
            c.execute("UPDATE aut_constatacoes SET prog_id=? WHERE id=?", (cand[0]["id"], r["id"]))
    por_cod = {(x["cod"] or "").lower(): x["id"] for x in c.execute("SELECT id, cod FROM aut_constatacoes")}
    for r in c.execute("SELECT id, ocorr, origem FROM aut_eficacia WHERE cons_id IS NULL").fetchall():
        o, cod = (r["origem"] or "").strip(), None
        m, y = re.match(r"^SGS (PAC|OBS) (\d+)$", o), re.match(r"^(\d\d)_", r["ocorr"] or "")
        if m and y:
            cod = "S%s-%s%s" % (y.group(1), m.group(1), m.group(2))
        m = re.match(r"^AI (\d{4}) (NC|OM) (\d+)$", o)
        if m:
            cod = "I%s-%s%02d" % (m.group(1)[2:], m.group(2), int(m.group(3)))
        if cod and cod.lower() in por_cod:
            c.execute("UPDATE aut_eficacia SET cons_id=? WHERE id=?", (por_cod[cod.lower()], r["id"]))
    _meta(c, CHAVE_MIGR, agora_())
    return True


def agora_():
    from sgq.nucleo.util import agora
    return agora()
