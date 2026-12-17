"""Tarefas: gravação, registos em massa, conflitos, séries periódicas e geração das tarefas recorrentes."""

import datetime
import json
import secrets
import time
import traceback


CAMPOS_TAREFA = [("tit", "titulo"), ("tipo", "tipo"), ("area", "area"), ("doc", "doc_cod"), ("prazo", "prazo"), ("est", "estado")]


ROTULO_TAREFA = {"titulo": "Título", "tipo": "Tipo", "area": "Setor", "doc_cod": "Documento", "prazo": "Prazo", "estado": "Estado",
                 "responsavel": "Responsável", "notificar": "Notificações", "periodicidade": "Periodicidade", "data_auto": "Data da criação automática"}


def _resumo_difs(difs, limite=300):
    """«Estado: Por iniciar → Concluída; Prazo: … → …» para as notificações."""
    txt = "; ".join("%s: %s → %s" % (ROTULO_TAREFA.get(k, k), v[0] or "∅", v[1] or "∅") for k, v in difs.items())
    return txt if len(txt) <= limite else txt[:limite - 1] + "…"


def _sn(v):
    return "sim" if v else "não"


def _retirar_futuras(c, serie, hoje, quem):
    """Mudou a periodicidade ou a data de uma tarefa periódica: as cópias futuras ainda por iniciar e sem alterações saem,
    para serem recriadas pelo novo calendário em vez de ficarem repetidas. Cópias já alteradas, em curso ou concluídas ficam."""
    for r in c.execute("SELECT id, titulo FROM tarefas WHERE serie_id=? AND estado='Por iniciar' AND alterado_por IS NULL AND prazo>=?",
                       (serie, hoje.isoformat())).fetchall():
        c.execute("DELETE FROM notificacoes WHERE tarefa_id=?", (r["id"],))
        c.execute("DELETE FROM tarefas WHERE id=?", (r["id"],))
        auditar(c, quem, "eliminar", "tarefa", r["id"], r["titulo"], "cópia futura substituída ao alterar o calendário da tarefa periódica")


def _serie_de(t):
    """Identificador da série periódica a que a tarefa pertence (a original usa o próprio id; as cópias, o id da original)."""
    if t["serie_id"]:
        return t["serie_id"]
    return t["id"] if t["periodicidade"] else ""


def _seguintes_da_serie(c, t):
    """Ids das tarefas da mesma série com prazo igual ou posterior ao da tarefa apagada (a própria não conta)."""
    serie = _serie_de(t)
    if not serie or not t["prazo"]:
        return []
    return [r["id"] for r in c.execute(
        "SELECT id FROM tarefas WHERE (serie_id=? OR id=?) AND id<>? AND prazo>=?", (serie, serie, t["id"], t["prazo"])).fetchall()]


def _parar_series(c, apagadas, atuais, quem):
    """Apagou-se parte de uma série: a tarefa original deixa de criar novas cópias (as que já existem e são anteriores ficam)."""
    for serie in {_serie_de(atuais[i]) for i in apagadas if i in atuais} - {""}:
        orig = c.execute("SELECT id, titulo FROM tarefas WHERE id=? AND periodicidade<>''", (serie,)).fetchone()
        if orig:
            c.execute("UPDATE tarefas SET periodicidade='', proxima_auto=NULL, dia_auto=NULL, data_auto=NULL, rev=COALESCE(rev,1)+1 WHERE id=?", (serie,))
            auditar(c, quem, "alterar", "tarefa", serie, orig["titulo"], "criação automática terminada ao apagar tarefas da série")


def _gravar_tarefas(c, tasks, quem, ts, u, parcial=False, apagar_ids=(), info=None):
    """parcial=True: só trata as tarefas enviadas e apaga só as de apagar_ids (gravação registo a registo)."""
    mudou = False
    hoje = datetime.date.today()
    cfg_alertas = ler_alertas(c)
    admin = u["papel"] == "admin"
    pid = u.get("pessoaId")
    atuais = {r["id"]: r for r in c.execute(
        "SELECT t.*, p.nome AS pnome FROM tarefas t LEFT JOIN pessoas p ON p.id=t.responsavel_id")}
    # administradores gerem todas as tarefas; os restantes só as que têm como responsável (as outras nunca são alteradas nem apagadas)
    visiveis = set(atuais) if admin else {i for i, r in atuais.items() if pid and r["responsavel_id"] == pid}
    ids = [str(t["id"]) for t in tasks]
    if len(set(ids)) != len(ids):
        raise ValueError("Há tarefas com o mesmo identificador.")
    apagar = [i for i in apagar_ids if i in visiveis] if parcial else [i for i in visiveis if i not in set(ids)]
    # Tarefa periódica: apagar uma apaga também as SEGUINTES da mesma série (as anteriores ficam) e pára a criação automática.
    em_cascata = {}   # id apagado só por fazer parte da série -> id da tarefa que o originou
    for id_ in list(apagar):
        for seg in _seguintes_da_serie(c, atuais[id_]):
            if seg not in apagar and seg in visiveis:
                apagar.append(seg)
                em_cascata[seg] = id_
    if info is not None:
        info["cascata"] = len(em_cascata)
    lote_apagar = secrets.token_hex(4)  # as tarefas apagadas juntas (série periódica) ficam no mesmo lote da Reciclagem
    n_casc = {}
    for seg, origem in em_cascata.items():
        n_casc[origem] = n_casc.get(origem, 0) + 1
    for id_ in apagar:
        r = atuais.get(id_)
        if r is None:
            continue
        c.execute("DELETE FROM notificacoes WHERE tarefa_id=? AND tipo<>'excluida'", (id_,))
        _lixo_tarefa(c, id_, r, quem, lote_apagar)
        c.execute("DELETE FROM tarefas WHERE id=?", (id_,))
        auditar(c, quem, "eliminar", "tarefa", id_, r["titulo"],
                "; ".join(x for x in (_campos_txt(("Tipo", r["tipo"]), ("Setor", r["area"]), ("Responsável", r["pnome"] or r["responsavel"]), ("Prazo", r["prazo"]), ("Estado", r["estado"])),
                                      "seguinte da série periódica, apagada com a tarefa %s" % em_cascata[id_] if id_ in em_cascata else None, "foi para a Reciclagem") if x))
        if id_ not in em_cascata:   # um só aviso por pedido; vai sempre para os administradores e para o responsável (ver _visiveis)
            msg = "Tarefa apagada por %s" % quem
            if n_casc.get(id_):
                msg += " (e as %d seguintes da série periódica)" % n_casc[id_]
            _notificar(c, id_, r["titulo"], r["responsavel_id"], r["pnome"] or r["responsavel"], r["prazo"], msg, quem, "excluida")
        mudou = True
    _parar_series(c, apagar, atuais, quem)
    for n, t in enumerate(tasks):
        id_ = ids[n]
        old = atuais.get(id_)
        if old is not None and id_ not in visiveis:
            continue
        rid, rtxt = _responsavel(c, t)
        if old is None and not admin and rid is None and pid:
            rid, rtxt = _responsavel(c, {"respId": pid})  # sem responsável indicado: fica com quem a criou
        novo = {col: _txt(t.get(k)) for k, col in CAMPOS_TAREFA}
        if not novo["titulo"].strip():
            raise ValueError("Todas as tarefas precisam de título.")
        if novo["area"] and novo["area"] != _txt(old["area"] if old else ""):
            if not c.execute("SELECT 1 FROM setores WHERE nome=?", (novo["area"],)).fetchone():
                raise ValueError("O setor «%s» não existe. Cadastre-o em Configurações › Setores." % novo["area"])
        try:
            notif, per, data = _recorrencia(t)
            dia = data.day if data else None
            data_txt = data.isoformat() if data else None
        except ValueError as x:
            # série antiga (criada quando a repetição usava uma «data de criação»): sem prazo, mas sem mexer nela continua a funcionar
            if old is not None and old["periodicidade"] and _txt(old["periodicidade"]) == _txt(t.get("per")).strip().lower() and _txt(old["prazo"]) == novo["prazo"]:
                notif, per, data = 1, old["periodicidade"], None
                dia, data_txt = old["dia_auto"], (_data_auto(old) or None)
            else:
                raise ValueError("Tarefa «%s»: %s" % (novo["titulo"][:60], x))
        if old is None:
            ordem = n if (admin and not parcial) else c.execute("SELECT COALESCE(MAX(ordem), -1) + 1 FROM tarefas").fetchone()[0]
            prox = _primeiro_ym(per, data, hoje) if per else None
            c.execute("""INSERT INTO tarefas(id,titulo,tipo,doc_cod,responsavel,responsavel_id,prazo,estado,ordem,criado_por,criado_em,
                         notificar,periodicidade,dia_auto,proxima_auto,data_auto,area) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                      (id_, novo["titulo"], novo["tipo"], novo["doc_cod"], rtxt, rid, novo["prazo"], novo["estado"], ordem, quem, ts,
                       notif, per, dia, prox, data_txt, novo["area"] or None))
            auditar(c, quem, "criar", "tarefa", id_, novo["titulo"],
                    _campos_txt(("Tipo", novo["tipo"]), ("Setor", novo["area"]), ("Responsável", rtxt), ("Prazo", novo["prazo"]), ("Estado", novo["estado"]),
                                ("Repete", ("%s (mantém o dia do prazo; criada no dia 1 do mês)" % per) if per else "")))
            if notif and cfg_alertas["avisarCriacao"]:
                _notificar(c, id_, novo["titulo"], rid, rtxt, novo["prazo"], "Nova tarefa criada", quem)
            mudou = True
        else:
            difs = {col: [_txt(old[col]), novo[col]] for col in novo if _txt(old[col]) != novo[col]}
            if _chave_resp(old["responsavel_id"], _txt(old["responsavel"])) != _chave_resp(rid, rtxt):
                difs["responsavel"] = [_txt(old["pnome"] or old["responsavel"]), rtxt]
            if bool(old["notificar"]) != bool(notif):
                difs["notificar"] = [_sn(old["notificar"]), _sn(notif)]
            if _txt(old["periodicidade"]) != per:
                difs["periodicidade"] = [_txt(old["periodicidade"]), per]
            old_data = (_data_auto(old) if old["periodicidade"] else "") or None
            if old_data != data_txt:
                difs["data_auto"] = [_txt(old_data), _txt(data_txt)]
            if difs:
                if not per:
                    prox = None
                elif data is not None and (per != old["periodicidade"] or data_txt != old_data or not old["proxima_auto"]):
                    prox = _primeiro_ym(per, data, hoje)  # periodicidade ou data alteradas: recomeça a contagem
                    _retirar_futuras(c, id_, hoje, quem)
                else:
                    prox = old["proxima_auto"]
                c.execute("""UPDATE tarefas SET titulo=?,tipo=?,doc_cod=?,responsavel=?,responsavel_id=?,prazo=?,estado=?,
                             ordem=?,notificar=?,periodicidade=?,dia_auto=?,proxima_auto=?,data_auto=?,area=?,alterado_por=?,alterado_em=?,rev=COALESCE(rev,1)+1 WHERE id=?""",
                          (novo["titulo"], novo["tipo"], novo["doc_cod"], rtxt, rid, novo["prazo"], novo["estado"],
                           n if (admin and not parcial) else old["ordem"], notif, per, dia, prox, data_txt, novo["area"] or None, quem, ts, id_))
                auditar(c, quem, "alterar", "tarefa", id_, novo["titulo"], json.dumps(difs, ensure_ascii=False))
                # qualquer alteração avisa sempre os administradores e o responsável (ver _visiveis)
                if novo["estado"] == "Concluída" and old["estado"] != "Concluída":
                    outras = {k: v for k, v in difs.items() if k != "estado"}
                    _notificar(c, id_, novo["titulo"], rid, rtxt, novo["prazo"],
                               "Tarefa concluída por %s" % quem + ((" (também alterado — %s)" % _resumo_difs(outras, 200)) if outras else ""), quem, "concluida")
                else:
                    _notificar(c, id_, novo["titulo"], rid, rtxt, novo["prazo"], "Tarefa alterada por %s — %s" % (quem, _resumo_difs(difs)), quem, "alterada")
                mudou = True
            elif admin and not parcial and old["ordem"] != n:
                c.execute("UPDATE tarefas SET ordem=? WHERE id=?", (n, id_))
    return mudou


def registar_massa(u, m):
    """Uma linha na Auditoria a resumir uma alteração em massa, com a lista do que foi alterado (id e nome, lidos da base de dados).
    Cada tarefa/documento já tem a sua própria linha com o que mudou."""
    if not isinstance(m, dict) or m.get("entidade") not in ("tarefa", "documento"):
        return
    try:
        n = max(0, min(int(m.get("n", 0)), 100000))
    except (TypeError, ValueError):
        return
    if not n:
        return
    ids = [str(i) for i in (m.get("ids") if isinstance(m.get("ids"), list) else [])][:500]
    tarefas = m["entidade"] == "tarefa"
    c = ligar()
    try:
        itens = []
        for i in range(0, len(ids), 200):
            parte = ids[i:i + 200]
            marcas = ",".join("?" * len(parte))
            if tarefas:
                itens += [[r["id"], r["titulo"]] for r in c.execute("SELECT id, titulo FROM tarefas WHERE id IN (%s)" % marcas, tuple(parte))]
            else:
                itens += [[r["id"], "%s – %s" % (r["cod"], r["titulo"])] for r in c.execute("SELECT id, cod, titulo FROM documentos WHERE id IN (%s)" % marcas, tuple(parte))]
        detalhe = json.dumps({"resumo": _txt(m.get("resumo"))[:600], "itens": itens}, ensure_ascii=False)
        with c:
            auditar(c, u["username"], "alterar_massa", m["entidade"], None, "%d %s" % (n, "tarefa(s)" if tarefas else "documento(s)"), detalhe)
    finally:
        c.close()


def gravar_estado(dados, u):
    """Grava documentos e tarefas numa só transação. Recusa se outra pessoa gravou entretanto (versão diferente)."""
    docs, tasks = dados.get("docs", []), dados.get("tasks", [])
    base = int(dados["versao"])
    quem, ts = u["username"], agora()
    c = ligar()
    try:
        c.bloquear()
        with c:
            ver = _versao(c)
            if base != ver:
                raise ErroHTTP(409, "Os dados foram alterados por outro utilizador entretanto. "
                                    "Vão ser carregados os dados mais recentes; repita a sua alteração.")
            mudou = c.execute("SELECT 1 FROM meta WHERE chave='iniciado'").fetchone() is None
            for mod, lista, grava in (("docs", docs, lambda: _gravar_docs(c, docs, quem, ts)),
                                      ("plan", tasks, lambda: _gravar_tarefas(c, tasks, quem, ts, u))):
                nivel = nivel_modulo(u, mod)
                if nivel == "nada":
                    continue  # o utilizador nem recebeu estes dados: nada a gravar (e nada a apagar)
                alterou = grava()
                if alterou and nivel != "editar":  # em «ver» qualquer alteração é recusada (e desfeita: estamos dentro da transação)
                    raise ErroHTTP(403, "Só tem acesso de consulta a «%s»: não pode fazer alterações." % MODULOS[mod])
                mudou |= alterou
            _meta(c, "iniciado", "1")
            if mudou:
                ver += 1
                _meta(c, "versao", str(ver))
        return ver
    finally:
        c.close()


MAX_OPS = 5000

_TIPOS_REG = {"tarefa": ("tarefas", "plan", "a tarefa"), "documento": ("documentos", "docs", "o documento")}


def _conflitos_registos(c, ops, u):
    """Compara a versão (rev) de cada registo que o utilizador vai alterar/apagar com a que está na base de dados.
    Devolve frases a explicar o que outra pessoa fez entretanto (lista vazia = pode gravar)."""
    out = []
    admin = u["papel"] == "admin"
    pid = u.get("pessoaId")
    for tipo, (tabela, mod, art) in _TIPOS_REG.items():
        if nivel_modulo(u, mod) != "editar":
            continue
        for o in ops:
            if o["tipo"] != tipo:
                continue
            id_ = o["id"]
            r = c.execute("SELECT * FROM %s WHERE id=?" % tabela, (id_,)).fetchone()
            nome = (o.get("dados") or {}).get("tit") or id_
            if o["op"] == "criar":
                if r:
                    out.append("Já existe %s «%s» com este identificador (outra pessoa pode tê-lo criado)." % (art, nome))
                continue
            if not r:
                if o["op"] == "alterar":
                    out.append("%s «%s» foi apagad%s por outra pessoa." % (art.capitalize(), nome, "a" if tipo == "tarefa" else "o"))
                continue   # apagar o que já não existe: nada a fazer
            nome = r["titulo"]
            if tipo == "tarefa" and not admin and not (pid and r["responsavel_id"] == pid):
                out.append("Já não tem acesso à tarefa «%s» (foi atribuída a outra pessoa)." % nome)
            elif int(o.get("rv") or 0) != int(r["rev"] or 1):
                out.append("%s «%s» foi alterad%s por %s em %s, enquanto a estava a editar." % (
                    art.capitalize(), nome, "a" if tipo == "tarefa" else "o", r["alterado_por"] or "outra pessoa", r["alterado_em"] or "há pouco"))
    return out




def gravar_registos(dados, u):
    """Grava só os registos que mudaram (criar / alterar / apagar tarefas e documentos), todos na mesma transação.
    Cada registo tem a sua própria versão (rev): só há conflito se OUTRA pessoa mexeu NESSE registo; edições em registos
    diferentes não se atrapalham. Devolve {versao, revs, recarregar, cascata}."""
    ops = dados.get("ops")
    if not isinstance(ops, list) or len(ops) > MAX_OPS:
        raise ValueError("Pedido inválido.")
    limpos = []
    for o in ops:
        if not isinstance(o, dict) or o.get("op") not in ("criar", "alterar", "apagar") or o.get("tipo") not in _TIPOS_REG or not _txt(o.get("id")).strip():
            raise ValueError("Pedido inválido.")
        if o["op"] != "apagar" and not isinstance(o.get("dados"), dict):
            raise ValueError("Pedido inválido.")
        limpos.append({"op": o["op"], "tipo": o["tipo"], "id": _txt(o["id"]), "rv": o.get("rv"),
                       "dados": dict(o["dados"], id=_txt(o["id"])) if o["op"] != "apagar" else None})
    if len({(o["tipo"], o["id"]) for o in limpos}) != len(limpos):
        raise ValueError("O mesmo registo aparece duas vezes no pedido.")
    quem, ts = u["username"], agora()
    try:
        base = int(dados.get("versao"))
    except (TypeError, ValueError):
        base = None
    info = {}
    c = ligar()
    try:
        c.bloquear()
        with c:
            ver = _versao(c)
            if u["papel"] != "admin":  # «apagar» é uma permissão à parte de «editar»
                perms = u.get("permissoes") or {}
                for o in limpos:
                    if o["op"] == "criar" and not perms.get("docCriar" if o["tipo"] == "documento" else "planCriar"):
                        raise ErroHTTP(403, "Não tem permissão para criar %s. Peça ao administrador para ativar «%s» no seu perfil (Configurações › Utilizadores)." % (
                            "documentos" if o["tipo"] == "documento" else "tarefas", "Documentos: criar documentos novos" if o["tipo"] == "documento" else "Planeamento: criar tarefas novas"))
                    if o["op"] == "apagar" and not perms.get("docApagar" if o["tipo"] == "documento" else "planApagar"):
                        raise ErroHTTP(403, "Não tem permissão para apagar %s. Peça ao administrador para ativar «%s» no seu perfil (Configurações › Utilizadores)." % (
                            "documentos" if o["tipo"] == "documento" else "tarefas", "Documentos: apagar documentos" if o["tipo"] == "documento" else "Planeamento: apagar tarefas"))
            conf = _conflitos_registos(c, limpos, u)
            if conf:
                raise ErroHTTP(409, "Não foi possível gravar, porque outra pessoa alterou entretanto:\n• " + "\n• ".join(conf[:8]) +
                                    "\n\nVão ser carregados os dados mais recentes; repita a sua alteração.")
            mudou = c.execute("SELECT 1 FROM meta WHERE chave='iniciado'").fetchone() is None
            for tipo, (tabela, mod, art) in _TIPOS_REG.items():
                nivel = nivel_modulo(u, mod)
                if nivel == "nada":
                    continue
                mine = [o for o in limpos if o["tipo"] == tipo]
                if not mine:
                    continue
                lista = [o["dados"] for o in mine if o["op"] != "apagar"]
                apagar = [o["id"] for o in mine if o["op"] == "apagar"]
                if tipo == "documento":
                    alterou = _gravar_docs(c, lista, quem, ts, parcial=True, apagar_ids=apagar)
                else:
                    alterou = _gravar_tarefas(c, lista, quem, ts, u, parcial=True, apagar_ids=apagar, info=info)
                if alterou and nivel != "editar":
                    raise ErroHTTP(403, "Só tem acesso de consulta a «%s»: não pode fazer alterações." % MODULOS[mod])
                mudou |= alterou
            _meta(c, "iniciado", "1")
            if mudou:
                ver += 1
                _meta(c, "versao", str(ver))
            revs = {}
            for tipo, (tabela, mod, art) in _TIPOS_REG.items():
                ids = [o["id"] for o in limpos if o["tipo"] == tipo and o["op"] != "apagar"]
                for i in range(0, len(ids), 300):
                    parte = ids[i:i + 300]
                    for r in c.execute("SELECT id, rev FROM %s WHERE id IN (%s)" % (tabela, ",".join("?" * len(parte))), tuple(parte)):
                        revs[tipo[0] + ":" + r["id"]] = r["rev"] or 1
        # recarregar: outra pessoa gravou desde que este utilizador carregou, ou apagaram-se tarefas seguintes de uma série
        recarregar = (base is not None and base != _versao_antes(ver, mudou)) or bool(info.get("cascata"))
        return {"versao": ver, "revs": revs, "recarregar": recarregar}
    finally:
        c.close()


def _versao_antes(ver, mudou):
    """Versão que existia antes desta gravação (a nova menos 1 se esta gravação alterou algo)."""
    return ver - 1 if mudou else ver


def gerar_recorrentes():
    """Cria as tarefas periódicas que já deviam existir (copia a tarefa original, só muda o prazo). Devolve quantas criou."""
    hoje = datetime.date.today()
    limite = hoje  # cada tarefa da série é criada no dia 1 do mês do seu prazo (ou logo que o servidor volte a funcionar)
    c = ligar()
    try:
        c.bloquear()
        with c:
            criadas = 0
            cfg_alertas = ler_alertas(c)
            for m in c.execute("SELECT * FROM tarefas WHERE periodicidade<>'' AND proxima_auto IS NOT NULL").fetchall():
                passo = PERIODOS.get(m["periodicidade"])
                if not passo or not m["dia_auto"]:
                    continue
                dia = int(m["prazo"][8:10]) if m["prazo"] and len(m["prazo"]) >= 10 else m["dia_auto"]  # o prazo da cópia mantém o dia do prazo da original
                ym, n = _ym_ler(m["proxima_auto"]), 0
                while n < 60:  # recupera períodos em falta se o servidor esteve desligado
                    if datetime.date(ym[0], ym[1], 1) > limite:
                        break
                    data = _data_nominal(ym, dia)
                    chave = _ym_txt(ym)
                    if c.execute("SELECT 1 FROM tarefas WHERE serie_id=? AND (periodo_ym=? OR (periodo_ym IS NULL AND substr(prazo,1,7)=?))",
                                 (m["id"], chave, chave)).fetchone():
                        ym = _somar_meses(ym, passo)  # este período já tem a sua tarefa: não se repete
                        n += 1
                        continue
                    nid = "A" + secrets.token_hex(6)
                    ordem = c.execute("SELECT COALESCE(MAX(ordem), -1) + 1 FROM tarefas").fetchone()[0]
                    c.execute("""INSERT INTO tarefas(id,titulo,tipo,doc_cod,responsavel,responsavel_id,prazo,estado,ordem,
                                 criado_por,criado_em,notificar,serie_id,periodo_ym,area) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                              (nid, m["titulo"], m["tipo"], m["doc_cod"], m["responsavel"], m["responsavel_id"],
                               data.isoformat(), "Por iniciar", ordem, "(automático)", agora(), m["notificar"], m["id"], chave, m["area"]))
                    auditar(c, "(automático)", "criar", "tarefa", nid, m["titulo"],
                            "criada automaticamente (%s) a partir de %s" % (m["periodicidade"], m["id"]))
                    if m["notificar"] and cfg_alertas["avisarCriacao"]:
                        _notificar(c, nid, m["titulo"], m["responsavel_id"], m["responsavel"], data.isoformat(),
                                   "Tarefa criada automaticamente (%s)" % m["periodicidade"], "(automático)")
                    ym = _somar_meses(ym, passo)
                    n += 1
                    criadas += 1
                if n:
                    c.execute("UPDATE tarefas SET proxima_auto=? WHERE id=?", (_ym_txt(ym), m["id"]))
            _gerar_avisos(c, hoje, cfg_alertas)
            _gerar_avisos_equip(c, hoje)
            purgar_lixeira(c)
            purgar_auditoria(c)
            if criadas:
                _bump(c)
        return criadas
    finally:
        c.close()


def _ciclo_recorrentes():
    while True:
        try:
            gerar_recorrentes()
        except Exception as x:
            print("Aviso (tarefas periódicas):", x)
            LOG.error("Tarefas periódicas: %s\n%s", x, traceback.format_exc())
        time.sleep(600)


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.registos.lixeira import _lixo_tarefa, purgar_lixeira
from sgq.nucleo.auditoria import purgar_auditoria
from sgq.comum.avisos.notificacoes import _notificar
from sgq.comum.acesso.permissoes import MODULOS, nivel_modulo
from sgq.documental.alertas import _gerar_avisos, ler_alertas
from sgq.documental.documentos import _gravar_docs
from sgq.documental.estado import _campos_txt, _chave_resp, _responsavel
from sgq.documental.normas import _bump
from sgq.documental.recorrencia import (PERIODOS,
    _data_auto,
    _data_nominal,
    _primeiro_ym,
    _recorrencia,
    _somar_meses,
    _ym_ler,
    _ym_txt)
from sgq.maquinas.avisos import _gerar_avisos_equip
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import _meta, _versao, ligar
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.log import LOG
from sgq.nucleo.util import _txt, agora
