"""Relatório da Revisão pela gestão (resumo por período)."""

import datetime
import json


# ---------------------------------------------------------------- relatório da revisão pela gestão
def _data_valida(s, padrao):
    try:
        return datetime.date.fromisoformat(_txt(s).strip()).isoformat()
    except ValueError:
        return padrao


def relatorio_revisao(c, u, de, ate):
    """Números para a revisão pela gestão (ISO 9001, 9.3) no período de..ate: tarefas, documentos, cobertura das normas e atividade."""
    hoje = datetime.date.today()
    hj = hoje.isoformat()
    de = _data_valida(de, datetime.date(hoje.year, 1, 1).isoformat())
    ate = _data_valida(ate, hj)
    if de > ate:
        raise ValueError("A data inicial não pode ser depois da final.")
    fim_ts = ate + " 23:59:59"
    em30, em90 = (hoje + datetime.timedelta(days=30)).isoformat(), (hoje + datetime.timedelta(days=90)).isoformat()
    ap = ler_aparencia(c)
    rows = c.execute("SELECT t.id, t.titulo, t.tipo, t.estado, t.prazo, t.area, t.criado_em, COALESCE(p.nome, t.responsavel, '') AS resp "
                     "FROM tarefas t LEFT JOIN pessoas p ON p.id=t.responsavel_id").fetchall()
    tarefas = [dict(id=r["id"], tit=r["titulo"], tipo=r["tipo"] or "", est=r["estado"] or "", prazo=r["prazo"] or "", area=r["area"] or "",
                    criado=(r["criado_em"] or "")[:10], resp=r["resp"] or "") for r in rows]
    atraso = lambda t: t["est"] != "Concluída" and t["prazo"] and t["prazo"] < hj
    dias = lambda d: (hoje - datetime.date.fromisoformat(d)).days
    por_estado = {}
    for t in tarefas:
        por_estado[t["est"] or "(sem estado)"] = por_estado.get(t["est"] or "(sem estado)", 0) + 1
    no_periodo = [t for t in tarefas if de <= t["prazo"] <= ate]  # tarefas cujo prazo cai no período
    por_area = {}
    for t in no_periodo:
        a = por_area.setdefault(t["area"] or "(sem setor)", {"area": t["area"] or "(sem setor)", "total": 0, "concluidas": 0, "atraso": 0})
        a["total"] += 1
        a["concluidas"] += t["est"] == "Concluída"
        a["atraso"] += bool(atraso(t))
    # tarefas dadas como concluídas no período (vem da auditoria: mudança de estado para «Concluída»)
    concl = {}
    for r in c.execute("SELECT quando, entidade_id, referencia, detalhe FROM auditoria WHERE entidade='tarefa' AND acao='alterar' AND quando>=? AND quando<=? ORDER BY id",
                       (de, fim_ts)):
        try:
            d = json.loads(r["detalhe"] or "{}")
        except ValueError:
            continue
        if isinstance(d, dict) and isinstance(d.get("estado"), list) and len(d["estado"]) == 2 and d["estado"][1] == "Concluída":
            concl[r["entidade_id"]] = {"tit": r["referencia"] or "", "quando": r["quando"][:10]}
    pessoas_atraso = {}
    for t in tarefas:
        if atraso(t):
            pessoas_atraso[t["resp"] or "(sem responsável)"] = pessoas_atraso.get(t["resp"] or "(sem responsável)", 0) + 1
    lista_atraso = sorted((t for t in tarefas if atraso(t)), key=lambda t: t["prazo"])
    out_t = {
        "total": len(tarefas), "porEstado": por_estado,
        "noPeriodo": {"total": len(no_periodo), "concluidas": sum(t["est"] == "Concluída" for t in no_periodo),
                      "emAtraso": sum(bool(atraso(t)) for t in no_periodo)},
        "criadasNoPeriodo": sum(1 for t in tarefas if de <= t["criado"] <= ate),
        "concluidasNoPeriodo": len(concl), "concluidasLista": sorted(concl.values(), key=lambda x: x["quando"])[:60],
        "porArea": sorted(por_area.values(), key=lambda a: -a["total"]),
        "emAtraso": len(lista_atraso),
        "atrasoLista": [{"tit": t["tit"], "area": t["area"], "resp": t["resp"], "prazo": t["prazo"], "dias": dias(t["prazo"])} for t in lista_atraso[:80]],
        "atrasoPorPessoa": sorted(({"nome": k, "n": v} for k, v in pessoas_atraso.items()), key=lambda x: -x["n"])[:15],
        "proximas": [{"tit": t["tit"], "area": t["area"], "resp": t["resp"], "prazo": t["prazo"]}
                     for t in sorted((t for t in tarefas if t["est"] != "Concluída" and hj <= t["prazo"] <= em30), key=lambda t: t["prazo"])[:80]],
    }
    docs = c.execute("SELECT d.id, d.cod, d.titulo, d.tipo, d.estado, d.revisao, d.criado_em, COALESCE(p.nome, d.responsavel, '') AS resp "
                     "FROM documentos d LEFT JOIN pessoas p ON p.id=d.responsavel_id").fetchall()
    por_est_d, por_tipo_d = {}, {}
    for d in docs:
        por_est_d[d["estado"] or "(sem estado)"] = por_est_d.get(d["estado"] or "(sem estado)", 0) + 1
        por_tipo_d[d["tipo"] or "(sem tipo)"] = por_tipo_d.get(d["tipo"] or "(sem tipo)", 0) + 1
    vivos = [d for d in docs if (d["estado"] or "") != "Obsoleto"]
    rev_atraso = sorted((d for d in vivos if d["revisao"] and d["revisao"] < hj), key=lambda d: d["revisao"])
    rev_prox = sorted((d for d in vivos if d["revisao"] and hj <= d["revisao"] <= em90), key=lambda d: d["revisao"])
    mexidos = set(r["entidade_id"] for r in c.execute("SELECT entidade_id FROM auditoria WHERE entidade='documento' AND acao IN ('criar','alterar') AND quando>=? AND quando<=?", (de, fim_ts)))
    fmt_d = lambda d: {"cod": d["cod"], "tit": d["titulo"], "resp": d["resp"] or "", "revisao": d["revisao"] or "", "estado": d["estado"] or ""}
    out_d = {"total": len(docs), "porEstado": por_est_d, "porTipo": sorted(({"tipo": k, "n": v} for k, v in por_tipo_d.items()), key=lambda x: -x["n"]),
             "semResponsavel": sum(1 for d in vivos if not d["resp"]), "semRevisao": sum(1 for d in vivos if not d["revisao"]),
             "criadosNoPeriodo": sum(1 for d in docs if de <= (d["criado_em"] or "")[:10] <= ate), "alteradosNoPeriodo": len(mexidos),
             "revisaoEmAtraso": [fmt_d(d) for d in rev_atraso[:60]], "revisaoEmAtrasoTotal": len(rev_atraso),
             "revisaoProxima": [fmt_d(d) for d in rev_prox[:60]], "revisaoProximaTotal": len(rev_prox)}
    # cobertura das normas: requisitos com pelo menos um documento que não seja obsoleto
    cob = {r["req_id"] for r in c.execute("SELECT dr.req_id FROM documento_requisito dr JOIN documentos d ON d.id=dr.doc_id WHERE COALESCE(d.estado,'')<>'Obsoleto'")}
    normas = []
    for n in c.execute("SELECT id, nome, edicao FROM normas ORDER BY ordem, nome").fetchall():
        reqs = c.execute("SELECT id, codigo, titulo FROM requisitos WHERE norma_id=? ORDER BY codigo", (n["id"],)).fetchall()
        sem = [r for r in reqs if r["id"] not in cob]
        normas.append({"nome": n["nome"], "edicao": n["edicao"] or "", "requisitos": len(reqs), "cobertos": len(reqs) - len(sem),
                       "semDocumento": [{"codigo": r["codigo"], "titulo": r["titulo"]} for r in sem[:25]], "semDocumentoTotal": len(sem)})
    # atividade registada no período
    ativ = {}
    for r in c.execute("SELECT entidade, acao, COUNT(*) AS n FROM auditoria WHERE quando>=? AND quando<=? GROUP BY entidade, acao", (de, fim_ts)):
        ativ[r["entidade"]] = ativ.get(r["entidade"], {})
        ativ[r["entidade"]][r["acao"]] = r["n"]
    return {"organizacao": ap.get("titulo") or "", "subtitulo": ap.get("subtitulo") or "", "de": de, "ate": ate, "hoje": hj,
            "geradoPor": u["nome"], "tarefas": out_t, "documentos": out_d, "normas": normas, "atividade": ativ}


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.personalizacao.aparencia import ler_aparencia
from sgq.nucleo.util import _txt
