"""Alertas de prazos: configuração e geração dos avisos de documentos/tarefas."""

import datetime
import json


ALERTAS_PADRAO = {"lembretes": [7, 2], "atraso": {"ativo": False, "repetirDias": 0, "maxDias": 60},
                  "avisarCriacao": True, "avisarConclusao": True, "avisarExclusao": True,
                  "criacaoAutoDias": 60, "manterDias": 0}


def validar_alertas(d):
    """Valida a configuração de alertas e completa o que faltar com os valores de origem."""
    d = d if isinstance(d, dict) else {}
    out = json.loads(json.dumps(ALERTAS_PADRAO))
    if "lembretes" in d:
        l = d["lembretes"]
        if not isinstance(l, list) or len(l) > 6:
            raise ValueError("Indique no máximo 6 lembretes antes do prazo.")
        out["lembretes"] = sorted({_int_entre(x, 0, 60, "Dias antes do prazo") for x in l}, reverse=True)
    if "atraso" in d:
        a = d["atraso"] if isinstance(d["atraso"], dict) else {}
        out["atraso"] = {"ativo": bool(a.get("ativo")),
                         "repetirDias": _int_entre(a.get("repetirDias", 0), 0, 30, "Repetir o aviso de atraso a cada (dias)"),
                         "maxDias": _int_entre(a.get("maxDias", 60), 1, 365, "Parar de avisar após (dias de atraso)")}
    for k in ("avisarCriacao", "avisarConclusao", "avisarExclusao"):
        if k in d:
            out[k] = bool(d[k])
    if "criacaoAutoDias" in d:
        out["criacaoAutoDias"] = _int_entre(d["criacaoAutoDias"], 0, 365, "Avisar tarefas periódicas criadas até (dias)")
    if "manterDias" in d:
        out["manterDias"] = _int_entre(d["manterDias"], 0, 3650, "Apagar notificações com mais de (dias)")
    return out


def ler_alertas(c):
    try:
        r = c.execute("SELECT valor FROM meta WHERE chave='alertas'").fetchone()
        return validar_alertas(json.loads(r[0])) if r else validar_alertas({})
    except (ValueError, TypeError):
        return validar_alertas({})


def _rotulos_alertas(a):
    sn = lambda v: "sim" if v else "não"
    return {"Lembretes (dias antes do prazo)": ", ".join(str(x) for x in a["lembretes"]) or "(nenhum)",
            "Aviso de tarefa em atraso": sn(a["atraso"]["ativo"]),
            "Repetir aviso de atraso (dias, 0 = uma só vez)": str(a["atraso"]["repetirDias"]),
            "Parar o aviso de atraso após (dias)": str(a["atraso"]["maxDias"]),
            "Avisar ao criar tarefa": sn(a["avisarCriacao"]), "Avisar ao concluir tarefa": sn(a["avisarConclusao"]),
            "Avisar ao apagar tarefa": sn(a["avisarExclusao"]),
            "Avisar tarefas periódicas criadas até (dias)": str(a["criacaoAutoDias"]),
            "Apagar notificações com mais de (dias, 0 = nunca)": str(a["manterDias"])}


def gravar_alertas(c, u, d):
    novo = validar_alertas(d)
    with c:
        antes = ler_alertas(c)
        _meta(c, "alertas", json.dumps(novo))
        a, b = _rotulos_alertas(antes), _rotulos_alertas(novo)
        difs = {k: [a[k], b[k]] for k in a if a[k] != b[k]}
        if difs:
            auditar(c, u["username"], "alterar", "alertas", None, "Alertas e notificações", json.dumps(difs, ensure_ascii=False))
    return novo


def _msg_prazo(falta):
    return ("O prazo é hoje" if falta == 0 else "O prazo é amanhã" if falta == 1 else "Falta 1 semana para o prazo" if falta == 7
            else "Faltam %d dias para o prazo" % falta)


def _gerar_avisos(c, hoje, cfg=None):
    """Avisos ao responsável conforme Administração › Alertas: lembretes N dias antes do prazo (cada lembrete vale até chegar ao
    seguinte, para recuperar avisos se o servidor esteve desligado), aviso de atraso (opcional) e limpeza de notificações antigas."""
    cfg = cfg or ler_alertas(c)
    if cfg["manterDias"]:
        corte = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=cfg["manterDias"])).strftime("%Y-%m-%d %H:%M:%S")
        c.execute("DELETE FROM notificacoes_lidas WHERE notificacao_id IN (SELECT id FROM notificacoes WHERE criado_em < ?)", (corte,))
        c.execute("DELETE FROM notificacoes WHERE criado_em < ?", (corte,))
    dias, atraso = cfg["lembretes"], cfg["atraso"]
    for t in c.execute("SELECT * FROM tarefas WHERE estado<>'Concluída' AND prazo<>''").fetchall():
        try:
            falta = (datetime.date.fromisoformat(t["prazo"]) - hoje).days
        except ValueError:
            continue
        if falta >= 0:
            cand = [x for x in dias if x >= falta]
            if not cand:
                continue
            tipo, msg = "aviso%d" % min(cand), _msg_prazo(falta)
            if c.execute("SELECT 1 FROM notificacoes WHERE tarefa_id=? AND tipo=? AND prazo=?", (t["id"], tipo, t["prazo"])).fetchone():
                continue  # já avisado para este prazo (se o prazo mudar, avisa de novo)
        else:
            if not atraso["ativo"] or -falta > atraso["maxDias"]:
                continue
            tipo, msg = "atraso", "Tarefa em atraso há %d dia%s" % (-falta, "" if falta == -1 else "s")
            if atraso["repetirDias"]:
                corte = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=atraso["repetirDias"])).strftime("%Y-%m-%d %H:%M:%S")
                ja = c.execute("SELECT 1 FROM notificacoes WHERE tarefa_id=? AND tipo='atraso' AND criado_em>=?", (t["id"], corte)).fetchone()
            else:
                ja = c.execute("SELECT 1 FROM notificacoes WHERE tarefa_id=? AND tipo='atraso' AND prazo=?", (t["id"], t["prazo"])).fetchone()
            if ja:
                continue
        _notificar(c, t["id"], t["titulo"], t["responsavel_id"], t["responsavel"], t["prazo"], msg, "(automático)", tipo)


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.avisos.notificacoes import _notificar
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import _meta
from sgq.nucleo.copias import _int_entre
