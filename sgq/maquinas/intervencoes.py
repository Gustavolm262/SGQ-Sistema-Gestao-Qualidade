"""Intervenções de manutenção: iniciar, concluir, apagar, baixa de stock, fotos."""

import datetime
import json


# --- intervenções
def _eq_quem(u, d):
    return " ".join(_txt(d.get("quem")).split())[:80] or u.get("nome") or u["username"]


def _num_pos(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _eq_materiais(c, d):
    """Materiais usados (obrigatório registar, ou marcar «não foi utilizado material»). Devolve (lista, sem_materiais).
    Cada linha é um material do cadastro («mid» + «uid» = unidade escolhida: a do material ou uma de conversão, ex.: caixa) ou texto livre.
    Nas do cadastro guarda-se também «qb», a quantidade em unidades-base, que dá baixa no stock ao concluir."""
    msg = "Registe os materiais utilizados (nome e quantidade) ou marque «Não foi utilizado material»."
    if d.get("semMateriais") is True:
        return [], 1
    mats = d.get("materiais") if isinstance(d.get("materiais"), list) else []
    out = []
    for m in mats[:100]:
        if not isinstance(m, dict):
            raise ValueError(msg)
        q = _num_pos(m.get("q"))
        if m.get("mid") not in (None, ""):
            try:
                mid, uid = int(m.get("mid")), int(m.get("uid"))
            except (TypeError, ValueError):
                raise ValueError(msg)
            mt = c.execute("SELECT m.*, u.sigla AS bsigla, u.nome AS bnome FROM eq_materiais m JOIN eq_unidades u ON u.id=m.unidade_id WHERE m.id=?", (mid,)).fetchone()
            if not mt or not mt["ativo"]:
                raise ValueError("Um dos materiais escolhidos já não existe ou está inativo.")
            if not 0 < q < 1e9:
                raise ValueError(msg)
            if uid == mt["unidade_id"]:
                fator, un = 1.0, mt["bsigla"] or mt["bnome"]
            else:
                cv = c.execute("SELECT c.fator, u.sigla, u.nome FROM eq_mat_conv c JOIN eq_unidades u ON u.id=c.unidade_id WHERE c.material_id=? AND c.unidade_id=?", (mid, uid)).fetchone()
                if not cv:
                    raise ValueError("A unidade escolhida não existe para o material «%s»." % mt["nome"])
                fator, un = cv["fator"], cv["sigla"] or cv["nome"]
            out.append({"n": mt["nome"], "q": round(q, 3), "u": un, "mid": mid, "qb": round(q * fator, 3), "ub": mt["bsigla"] or mt["bnome"]})
            continue
        nome = " ".join(_txt(m.get("n")).split())[:100]
        if not nome and not q:
            continue
        if not nome or not 0 < q < 1e9:
            raise ValueError(msg)
        un = _txt(m.get("u"))
        out.append({"n": nome, "q": round(q, 3), "u": un if un in EQ_UNIDADES_MAT else "un"})
    if not out:
        raise ValueError(msg)
    return out, 0


def _baixa_stock(c, mats, sinal, quem=None, interv=None, eq=None, motivo=None):
    """Dá baixa (sinal=-1) ou devolve (sinal=+1) ao stock os materiais do cadastro de uma intervenção, registando os movimentos."""
    for m in mats:
        if isinstance(m, dict) and m.get("mid") and m.get("qb"):
            _mov(c, int(m["mid"]), "saida" if sinal < 0 else "estorno", sinal * float(m["qb"]),
                 motivo or ("Intervenção em %s" % eq[1] if eq else "Intervenção"), quem, interv, eq)  # (o material pode ter sido apagado entretanto: _mov ignora)


def _verificar_stock(c, mats, forcar=False):
    """Stock insuficiente para os materiais indicados: segundo a definição (Máquinas › Administração › Alertas), permite, avisa (409 «[stock]») ou bloqueia."""
    modo = ler_equip_cfg(c)["stockNeg"]
    if modo == "permitir":
        return
    precisa = {}
    for m in mats:
        if isinstance(m, dict) and m.get("mid") and m.get("qb"):
            precisa[int(m["mid"])] = precisa.get(int(m["mid"]), 0.0) + float(m["qb"])
    falta = []
    for mid, q in precisa.items():
        r = c.execute("SELECT m.nome, m.quantidade, u.sigla, u.nome AS un FROM eq_materiais m JOIN eq_unidades u ON u.id=m.unidade_id WHERE m.id=?", (mid,)).fetchone()
        if r and float(r["quantidade"] or 0) - q < -1e-9:
            falta.append("%s: há %g %s e a intervenção usa %g" % (r["nome"], r["quantidade"], r["sigla"] or r["un"], round(q, 3)))
    if not falta:
        return
    if modo == "bloquear":
        raise ErroHTTP(409, "Stock insuficiente — " + "; ".join(falta) + ". Registe primeiro a entrada de stock (aba Materiais) ou corrija as quantidades.")
    if not forcar:
        raise ErroHTTP(409, "[stock]Stock insuficiente — " + "; ".join(falta) + ".")


def _eq_minutos(v):
    """Duração em minutos (número ≥ 0) ou None se vazio."""
    if v is None or str(v).strip() == "":
        return None
    try:
        m = float(v)
    except (TypeError, ValueError):
        raise ValueError("A duração tem de ser um número de minutos.")
    if not 0 <= m <= 60 * 24 * 30:
        raise ValueError("Duração inválida.")
    return int(round(m * 60))


def _notificar_equip(c, u, eid, eq, tipo, msg):
    _notificar(c, "eq:%d" % eid, _eq_ref(eq), eq["responsavel_id"], _eq_nome_resp(c, eq), None, msg, u["username"] if u else "(automático)", tipo)


def _eq_nome_resp(c, eq):
    r = c.execute("SELECT nome FROM pessoas WHERE id=?", (eq["responsavel_id"],)).fetchone() if eq["responsavel_id"] else None
    return r[0] if r else None


def _eq_duracao(d):
    """Duração dada em horas e minutos (duracaoH + duracaoM; as horas podem passar de 24: há intervenções que demoram dias).
    Aceita também o antigo «duracaoMin» (só minutos). Devolve segundos, ou None se nada foi preenchido."""
    h, m = d.get("duracaoH"), d.get("duracaoM")
    if (h is None or str(h).strip() == "") and (m is None or str(m).strip() == ""):
        return _eq_minutos(d.get("duracaoMin"))
    try:
        hh = int(float(h)) if str(h or "").strip() != "" else 0
        mm = int(float(m)) if str(m or "").strip() != "" else 0
    except (TypeError, ValueError):
        raise ValueError("A duração tem de ser indicada em horas e minutos (números).")
    if hh < 0 or mm < 0 or mm > 59:
        raise ValueError("Duração inválida: as horas não podem ser negativas e os minutos vão de 0 a 59.")
    if hh * 60 + mm > 60 * 24 * 365:
        raise ValueError("Duração inválida (máximo de um ano).")
    return (hh * 60 + mm) * 60


def _exigir_tempo(u, d):
    """Lê a duração indicada à mão (None se não veio) e exige a permissão «editar o tempo» quando veio."""
    segs = _eq_duracao(d)
    if segs is not None and not pode_editar_tempo(u):
        raise ErroHTTP(403, "Não tem permissão para indicar ou corrigir o tempo à mão: o tempo conta-se sozinho. Peça a permissão «editar o tempo das intervenções» a quem gere os utilizadores.")
    if segs is not None and segs < 60:
        raise ValueError("A duração tem de ser de pelo menos 1 minuto.")
    return segs


def _min_txt(s):
    s = int(s or 0)
    return "%dh%02d" % (s // 3600, s % 3600 // 60) if s >= 3600 else "%d min" % (s // 60)


def iniciar_intervencao(c, u, d):
    try:
        eid = int(d.get("equipamentoId"))
    except (TypeError, ValueError):
        raise ValueError("Escolha o equipamento.")
    quem = _eq_quem(u, d)
    extra = d.get("extra") is True
    hoje = datetime.date.today().isoformat()
    ed = _eq_data(d.get("dataExec"), "Data da execução") or hoje
    if ed > hoje:
        raise ValueError("A data da execução não pode ser no futuro.")
    with c:
        eq = c.execute("SELECT * FROM equipamentos WHERE id=?", (eid,)).fetchone()
        if not eq:
            raise ErroHTTP(404, "Equipamento não encontrado.")
        if not eq["ativo"]:
            raise ErroHTTP(409, "O equipamento «%s» está inativo." % eq["cod"])
        if quem.lower() not in {n.lower() for n in _executantes(c)}:
            raise ValueError("«Quem executa» tem de ser uma pessoa cadastrada e ativa, de um setor visível em Máquinas (Configurações › Setores).")
        inicio, fim, segs, mats, sem, concl = agora(), None, None, [], 0, None
        tp, desc, itens = None, None, []
        if extra:
            tp = _txt(d.get("tipoExtra"))
            if tp not in EQ_EXTRA_TIPOS:
                raise ValueError("Tipo de intervenção inválido.")
            desc = _txt(d.get("descricao")).strip()
            if not desc:
                raise ValueError("Descreva a intervenção.")
            if len(desc) > 2000:
                raise ValueError("A descrição pode ter no máximo 2000 caracteres.")
            segs = _exigir_tempo(u, d)
            if segs is not None:  # já feita: fica concluída e os materiais são obrigatórios agora
                mats, sem = _eq_materiais(c, d)
                fim, concl = inicio, u["username"]
        else:
            ids = d.get("tipos")
            if not isinstance(ids, list) or not ids or len(ids) > 300:
                raise ValueError("Escolha pelo menos uma intervenção preventiva.")
            plano = {r["tipo_id"]: r["texto"] for r in c.execute("SELECT p.tipo_id, t.texto FROM eq_plano p JOIN eq_tipos t ON t.id=p.tipo_id WHERE p.equipamento_id=?", (eid,))}
            vistos = set()
            for i in ids:
                try:
                    i = int(i)
                except (TypeError, ValueError):
                    raise ValueError("Intervenção preventiva inválida.")
                if i not in plano:
                    raise ValueError("Uma das intervenções preventivas não está no plano deste equipamento.")
                if i not in vistos:
                    vistos.add(i)
                    itens.append({"t": i, "x": plano[i], "f": False, "n": ""})
        if fim:
            _verificar_stock(c, mats, d.get("forcarStock") is True)
        iid = c.execute("INSERT INTO eq_intervencoes(equipamento_id,extra,tipo_extra,descricao,quem,utilizador,inicio,fim,dia,data_exec,segundos,obs,sem_materiais,materiais,itens,concluido_por) "
                        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (eid, 1 if extra else 0, tp, desc, quem, u["username"], inicio, fim, hoje, ed, segs, "", sem,
                         json.dumps(mats, ensure_ascii=False), json.dumps(itens, ensure_ascii=False), concl)).lastrowid
        if fim:
            _baixa_stock(c, mats, -1, u["username"], iid, (eid, _eq_ref(eq)))
        auditar(c, u["username"], "criar", "eq_intervencao", iid, _eq_ref(eq),
                _campos_txt(("Equipamento", _eq_ref(eq)), ("Tipo", tp or "Intervenção preventiva (plano)"), ("Descrição", desc or ""),
                            ("Intervenções preventivas", "; ".join(i["x"] for i in itens)), ("Quem", quem), ("Data da execução", _fmt_data(ed)),
                            ("Estado", "Concluída" if fim else "Em curso"), ("Duração", _min_txt(segs) if segs is not None else "")))
        if extra and tp == "Avaria":
            _notificar_equip(c, u, eid, eq, "equip_avaria", "Avaria registada por %s: %s" % (quem, desc if len(desc) <= 120 else desc[:119] + "…"))
        _bump_equip(c)
    return iid


def _ve_interv_aberta(u, r):
    return u.get("papel") == "admin" or (r["utilizador"] or "") == u["username"]


_FMT = "%Y-%m-%d %H:%M:%S"


def _pausa_total(r, ate):
    """Segundos em pausa até ao instante «ate» (as pausas já fechadas mais a que esteja aberta)."""
    total = r["pausa_seg"] or 0
    if r["pausado_desde"]:
        total += max(0, int((datetime.datetime.strptime(ate, _FMT) - datetime.datetime.strptime(r["pausado_desde"], _FMT)).total_seconds()))
    return total


def _segundos_trabalhados(r, ate):
    """Tempo da execução sem as pausas."""
    bruto = int((datetime.datetime.strptime(ate, _FMT) - datetime.datetime.strptime(r["inicio"], _FMT)).total_seconds())
    return max(0, bruto - _pausa_total(r, ate))


def _pausa_retoma(c, u, iid, pausar):
    with c:
        r = c.execute("SELECT i.*, e.cod, e.descricao FROM eq_intervencoes i JOIN equipamentos e ON e.id=i.equipamento_id WHERE i.id=?", (iid,)).fetchone()
        if not r:
            raise ErroHTTP(404, "Intervenção não encontrada.")
        if r["fim"]:
            raise ErroHTTP(409, "Esta intervenção já foi concluída.")
        if not _ve_interv_aberta(u, r):
            raise ErroHTTP(403, "Esta intervenção em aberto foi iniciada por outra pessoa: só ela e os administradores a podem pausar ou retomar.")
        agora_ = agora()
        if pausar:
            if r["pausado_desde"]:
                raise ErroHTTP(409, "A intervenção já está em pausa.")
            c.execute("UPDATE eq_intervencoes SET pausado_desde=? WHERE id=? AND fim IS NULL AND pausado_desde IS NULL", (agora_, iid))
        else:
            if not r["pausado_desde"]:
                raise ErroHTTP(409, "A intervenção não está em pausa.")
            c.execute("UPDATE eq_intervencoes SET pausa_seg=?, pausado_desde=NULL WHERE id=? AND fim IS NULL", (_pausa_total(r, agora_), iid))
        auditar(c, u["username"], "alterar", "eq_intervencao", iid, _eq_ref(r),
                json.dumps({"Estado": ["Em curso", "Em pausa"] if pausar else ["Em pausa", "Em curso"]}, ensure_ascii=False))
        _bump_equip(c)


def pausar_intervencao(c, u, iid):
    _pausa_retoma(c, u, iid, True)


def retomar_intervencao(c, u, iid):
    _pausa_retoma(c, u, iid, False)


def concluir_intervencao(c, u, iid, d):
    with c:
        r = c.execute("SELECT i.*, e.cod, e.descricao, e.responsavel_id, e.id AS eid FROM eq_intervencoes i JOIN equipamentos e ON e.id=i.equipamento_id WHERE i.id=?", (iid,)).fetchone()
        if not r:
            raise ErroHTTP(404, "Intervenção não encontrada.")
        if r["fim"]:
            raise ErroHTTP(409, "Esta intervenção já foi concluída (por %s)." % (r["concluido_por"] or "outra pessoa"))
        if not _ve_interv_aberta(u, r):
            raise ErroHTTP(403, "Esta intervenção em aberto foi iniciada por outra pessoa: só ela e os administradores a podem continuar.")
        mats, sem = _eq_materiais(c, d)
        _verificar_stock(c, mats, d.get("forcarStock") is True)
        obs = _txt(d.get("obs")).strip()
        if len(obs) > 2000:
            raise ValueError("As observações podem ter no máximo 2000 caracteres.")
        fim = agora()
        segs = _exigir_tempo(u, d)  # tempo indicado à mão (só com a permissão «editar o tempo»)
        if segs is None:
            segs = max(60, _segundos_trabalhados(r, fim))  # senão o tempo conta-se sozinho (sem as pausas)
        itens = _json_lista(r["itens"])
        feitos = set()
        if isinstance(d.get("feitos"), list):
            for i in d["feitos"]:
                try:
                    feitos.add(int(i))
                except (TypeError, ValueError):
                    pass
        notas = d.get("notas") if isinstance(d.get("notas"), dict) else {}
        for it in itens:
            it["f"] = it["t"] in feitos
            it["n"] = " ".join(_txt(notas.get(str(it["t"]))).split())[:300]
        n = c.execute("UPDATE eq_intervencoes SET fim=?, segundos=?, obs=?, sem_materiais=?, materiais=?, itens=?, concluido_por=?, pausado_desde=NULL, pausa_seg=? WHERE id=? AND fim IS NULL",
                      (fim, segs, obs, sem, json.dumps(mats, ensure_ascii=False), json.dumps(itens, ensure_ascii=False), u["username"], _pausa_total(r, fim), iid)).rowcount
        if n != 1:
            raise ErroHTTP(409, "Esta intervenção acabou de ser concluída por outra pessoa.")
        _baixa_stock(c, mats, -1, u["username"], iid, (r["eid"], _eq_ref(r)))
        ed = r["data_exec"] or r["dia"]
        feitas_txt = []
        if not r["extra"]:
            for it in itens:
                if it["f"]:
                    feitas_txt.append(it["x"])
                    p0 = c.execute("SELECT ultima FROM eq_plano WHERE equipamento_id=? AND tipo_id=?", (r["eid"], it["t"])).fetchone()
                    if p0 and (p0["ultima"] is None or p0["ultima"] <= ed):
                        _hist_verif(c, r["eid"], it["t"], it["x"], p0["ultima"], ed, "intervenção", u["username"])
                    c.execute("UPDATE eq_plano SET ultima=? WHERE equipamento_id=? AND tipo_id=? AND (ultima IS NULL OR ultima<=?)", (ed, r["eid"], it["t"], ed))
        auditar(c, u["username"], "concluir", "eq_intervencao", iid, _eq_ref(r),
                _campos_txt(("Equipamento", _eq_ref(r)), ("Tipo", r["tipo_extra"] or "Intervenção preventiva (plano)"),
                            ("Intervenções preventivas feitas", ("%d de %d: %s" % (len(feitas_txt), len(itens), "; ".join(feitas_txt))) if itens else ""),
                            ("Não feitas", "; ".join(i["x"] for i in itens if not i["f"])), ("Duração", _min_txt(segs)),
                            ("Materiais", "; ".join("%s %s %s" % (m["n"], m["q"], m["u"]) for m in mats) or "nenhum"), ("Observações", obs)))
        if r["extra"] and r["tipo_extra"] in ("Avaria", "Reparação"):
            _notificar_equip(c, u, r["eid"], r, "equip_concluida", "%s concluída em %s (%s)" % (r["tipo_extra"], _eq_ref(r), _min_txt(segs)))
        _bump_equip(c)


def _agrupar_mats(mats):
    """{chave: {n, q, u, qb, mid}} – junta linhas repetidas do mesmo material (cadastrado ou texto livre)."""
    r = {}
    for m in mats:
        k = ("m%s" % m["mid"]) if m.get("mid") else "n:" + str(m.get("n", "")).strip().lower()
        if k in r:
            r[k]["q"] = round(r[k]["q"] + m["q"], 3)
            r[k]["qb"] = round(r[k].get("qb", 0) + m.get("qb", 0), 3)
        else:
            r[k] = dict(m)
    return r


def _dif_materiais(antes, depois):
    """Frases legíveis: material acrescentado, retirado ou com quantidade/unidade alterada."""
    a, b = _agrupar_mats(antes), _agrupar_mats(depois)
    out = []
    for k, m in b.items():
        if k not in a:
            out.append("Material acrescentado: %s %g %s" % (m["n"], m["q"], m["u"]))
        elif (a[k]["q"], a[k]["u"]) != (m["q"], m["u"]):
            out.append("Material alterado: %s %g %s → %g %s" % (m["n"], a[k]["q"], a[k]["u"], m["q"], m["u"]))
    for k, m in a.items():
        if k not in b:
            out.append("Material retirado: %s %g %s" % (m["n"], m["q"], m["u"]))
    return out


def _dif_texto(rotulo, antes, depois):
    antes, depois = (antes or "").strip(), (depois or "").strip()
    if antes == depois:
        return None
    cut = lambda s: (s[:80] + "…") if len(s) > 80 else s
    if not antes:
        return "%s acrescentado: «%s»" % (rotulo, cut(depois))
    if not depois:
        return "%s retirado (era «%s»)" % (rotulo, cut(antes))
    return "%s: «%s» → «%s»" % (rotulo, cut(antes), cut(depois))


def editar_intervencao(c, u, iid, d):
    """Edita uma intervenção concluída (quem, duração, observações, notas das intervenções preventivas e materiais).
    Ajusta o stock pela diferença e guarda quem editou, quando e o que mudou (visível no detalhe e na Auditoria)."""
    with c:
        r = c.execute("SELECT i.*, e.cod, e.descricao FROM eq_intervencoes i JOIN equipamentos e ON e.id=i.equipamento_id WHERE i.id=?", (iid,)).fetchone()
        if not r:
            raise ErroHTTP(404, "Intervenção não encontrada.")
        if not r["fim"]:
            raise ErroHTTP(409, "Só se podem editar intervenções já concluídas.")
        if not (pode_eq(u, "int") or (r["concluido_por"] or "").lower() == u["username"].lower()):
            raise ErroHTTP(403, "Só quem concluiu a intervenção (ou quem gere os equipamentos) a pode editar.")
        mats, sem = _eq_materiais(c, d)
        obs = _txt(d.get("obs")).strip()
        if len(obs) > 2000:
            raise ValueError("As observações podem ter no máximo 2000 caracteres.")
        quem = " ".join(_txt(d.get("quem")).split())[:80] or r["quem"]
        segs = _exigir_tempo(u, d)  # corrigir a duração exige a permissão «editar o tempo»; sem ela fica a medida pelo cronómetro
        if segs is None:
            segs = r["segundos"] or 0
        itens = _json_lista(r["itens"])
        notas = d.get("notas") if isinstance(d.get("notas"), dict) else None
        mud = []
        if quem != r["quem"]:
            mud.append("Quem executou: %s → %s" % (r["quem"] or "—", quem))
        if segs != (r["segundos"] or 0):
            mud.append("Duração: %s → %s" % (_min_txt(r["segundos"] or 0), _min_txt(segs)))
        x = _dif_texto("Observações", r["obs"], obs)
        if x:
            mud.append(x)
        if notas is not None:
            for it in itens:
                nova = " ".join(_txt(notas.get(str(it["t"]))).split())[:300]
                x = _dif_texto("Nota de «%s»" % it["x"], it.get("n", ""), nova)
                if x:
                    mud.append(x)
                it["n"] = nova
        antigos = _json_lista(r["materiais"])
        mud += _dif_materiais(antigos, mats)
        if not mud:
            raise ValueError("Não houve nenhuma alteração para guardar.")
        # stock: só pela diferença em cada material do cadastro
        a, b = _agrupar_mats(antigos), _agrupar_mats(mats)
        mais, menos = [], []
        for k in set(a) | set(b):
            if not k.startswith("m"):
                continue
            dq = round(b.get(k, {}).get("qb", 0) - a.get(k, {}).get("qb", 0), 3)
            mid = int(k[1:])
            if dq > 0:
                mais.append({"mid": mid, "qb": dq})
            elif dq < 0:
                menos.append({"mid": mid, "qb": -dq})
        _verificar_stock(c, mais, d.get("forcarStock") is True)
        c.execute("UPDATE eq_intervencoes SET quem=?, segundos=?, obs=?, sem_materiais=?, materiais=?, itens=? WHERE id=?",
                  (quem, segs, obs, sem, json.dumps(mats, ensure_ascii=False), json.dumps(itens, ensure_ascii=False), iid))
        ref = (r["equipamento_id"], _eq_ref(r))
        motivo = "Intervenção editada em %s" % _eq_ref(r)
        _baixa_stock(c, mais, -1, u["username"], iid, ref, motivo)
        _baixa_stock(c, menos, +1, u["username"], iid, ref, motivo)
        c.execute("INSERT INTO eq_interv_edicoes(interv_id,por,em,mudancas) VALUES(?,?,?,?)",
                  (iid, u.get("nome") or u["username"], agora(), json.dumps(mud, ensure_ascii=False)))
        auditar(c, u["username"], "editar", "eq_intervencao", iid, _eq_ref(r), "; ".join(mud))
        _bump_equip(c)


def apagar_intervencao(c, u, iid):
    with c:
        r = c.execute("SELECT i.*, e.cod, e.descricao FROM eq_intervencoes i JOIN equipamentos e ON e.id=i.equipamento_id WHERE i.id=?", (iid,)).fetchone()
        if not r:
            raise ErroHTTP(404, "Intervenção não encontrada.")
        if not r["fim"] and not _ve_interv_aberta(u, r):
            raise ErroHTTP(403, "Esta intervenção em aberto foi iniciada por outra pessoa: só ela e os administradores a podem apagar.")
        if r["fim"]:
            if not pode_eq(u, "int"):
                raise ErroHTTP(403, "Não tem permissão para apagar intervenções já concluídas.")
        elif not pode_eq(u, "int") and (r["utilizador"] or "").lower() != u["username"].lower():
            raise ErroHTTP(403, "Só quem iniciou a intervenção (ou quem gere os equipamentos) a pode cancelar.")
        itens = _json_lista(r["itens"])
        if r["fim"]:
            _baixa_stock(c, _json_lista(r["materiais"]), +1, u["username"], iid, (r["equipamento_id"], _eq_ref(r)), "Intervenção apagada em %s" % _eq_ref(r))  # apagar uma intervenção concluída devolve os materiais ao stock
            _lixo_eq_intervencao(c, r, u["username"])  # as concluídas ficam na Reciclagem (as «em curso» canceladas não têm nada para guardar)
        c.execute("DELETE FROM eq_intervencoes WHERE id=?", (iid,))
        auditar(c, u["username"], "eliminar", "eq_intervencao", iid, _eq_ref(r),
                _campos_txt(("Equipamento", _eq_ref(r)), ("Tipo", r["tipo_extra"] or "Intervenção preventiva (plano)"), ("Descrição", r["descricao"] or ""),
                            ("Intervenções preventivas", "; ".join(i["x"] for i in itens)), ("Quem", r["quem"]), ("Data da execução", _fmt_data(r["data_exec"] or r["dia"])),
                            ("Estado", "Concluída" if r["fim"] else "Em curso (cancelada)"), ("Duração", _min_txt(r["segundos"]) if r["fim"] else "")))
        _bump_equip(c)


# --- fotos das intervenções
MAX_FOTOS_INTERV = 12


def _interv_para_fotos(c, u, iid):
    r = c.execute("SELECT i.*, e.cod, e.descricao FROM eq_intervencoes i JOIN equipamentos e ON e.id=i.equipamento_id WHERE i.id=?", (iid,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Intervenção não encontrada.")
    if not (pode_eq(u, "int") or (r["concluido_por"] or "").lower() == u["username"].lower() or (r["utilizador"] or "").lower() == u["username"].lower()):
        raise ErroHTTP(403, "Só quem executou a intervenção (ou quem gere os equipamentos) lhe pode acrescentar ou retirar fotos.")
    return r


def _registar_edicao_foto(c, u, r, texto):
    if r["fim"]:  # nas concluídas fica no histórico de edições, como as outras alterações
        c.execute("INSERT INTO eq_interv_edicoes(interv_id,por,em,mudancas) VALUES(?,?,?,?)",
                  (r["id"], u.get("nome") or u["username"], agora(), json.dumps([texto], ensure_ascii=False)))
    auditar(c, u["username"], "alterar", "eq_intervencao", r["id"], _eq_ref(r), json.dumps({"Fotos": ["", texto]}, ensure_ascii=False))


def anexar_foto_interv(c, u, iid, dados, nome):
    mime = _tipo_imagem(dados)
    if not mime:
        raise ErroHTTP(400, "A foto tem de ser uma imagem PNG, JPG, GIF ou WEBP (até 8 MB).")
    if len(dados) > 8 * 1024 * 1024:
        raise ErroHTTP(400, "A foto é demasiado grande (máximo 8 MB).")
    nome = " ".join(_txt(nome).split())[:120] or "foto"
    with c:
        r = _interv_para_fotos(c, u, iid)
        if c.execute("SELECT COUNT(*) FROM eq_interv_fotos WHERE interv_id=?", (iid,)).fetchone()[0] >= MAX_FOTOS_INTERV:
            raise ValueError("Cada intervenção pode ter no máximo %d fotos." % MAX_FOTOS_INTERV)
        fid = c.execute("INSERT INTO eq_interv_fotos(interv_id,nome,mime,conteudo,por,em) VALUES(?,?,?,?,?,?)",
                        (iid, nome, mime, dados, u.get("nome") or u["username"], agora())).lastrowid
        _registar_edicao_foto(c, u, r, "Foto acrescentada: %s" % nome)
        _bump_equip(c)
    return fid


def apagar_foto_interv(c, u, iid, fid):
    with c:
        r = _interv_para_fotos(c, u, iid)
        f = c.execute("SELECT * FROM eq_interv_fotos WHERE id=? AND interv_id=?", (fid, iid)).fetchone()
        if not f:
            raise ErroHTTP(404, "Foto não encontrada.")
        _lixo_registo(c, "eq_interv_foto", f, "%s · %s" % (_eq_ref(r), f["nome"] or "foto"), u["username"], {"pai": "intervenção de %s" % _eq_ref(r)})
        c.execute("DELETE FROM eq_interv_fotos WHERE id=?", (fid,))
        _registar_edicao_foto(c, u, r, "Foto retirada: %s" % f["nome"])
        _bump_equip(c)


# --- foto e ficheiros
def gravar_foto_equip(c, u, eid, dados):
    mime = _tipo_imagem(dados)
    if not mime:
        raise ErroHTTP(400, "A foto tem de ser uma imagem PNG, JPG, GIF ou WEBP (até 5 MB).")
    with c:
        eq = c.execute("SELECT * FROM equipamentos WHERE id=?", (eid,)).fetchone()
        if not eq:
            raise ErroHTTP(404, "Equipamento não encontrado.")
        c.execute("DELETE FROM eq_fotos WHERE equipamento_id=?", (eid,))
        c.execute("INSERT INTO eq_fotos(equipamento_id,mime,conteudo,atualizado_em) VALUES(?,?,?,?)", (eid, mime, dados, agora()))
        auditar(c, u["username"], "alterar", "equipamento", eid, _eq_ref(eq), json.dumps({"Foto": ["", "atualizada"]}, ensure_ascii=False))
        _bump_equip(c)


def apagar_foto_equip(c, u, eid):
    with c:
        eq = c.execute("SELECT * FROM equipamentos WHERE id=?", (eid,)).fetchone()
        if not eq:
            raise ErroHTTP(404, "Equipamento não encontrado.")
        foto = c.execute("SELECT * FROM eq_fotos WHERE equipamento_id=?", (eid,)).fetchone()
        if foto:
            _lixo_registo(c, "eq_foto", foto, "%s · foto" % _eq_ref(eq), u["username"], {"pai": _eq_ref(eq)})
        c.execute("DELETE FROM eq_fotos WHERE equipamento_id=?", (eid,))
        auditar(c, u["username"], "alterar", "equipamento", eid, _eq_ref(eq), json.dumps({"Foto": ["", "removida"]}, ensure_ascii=False))
        _bump_equip(c)


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.personalizacao.aparencia import _tipo_imagem
from sgq.comum.registos.lixeira import _lixo_eq_intervencao, _lixo_registo
from sgq.comum.avisos.notificacoes import _notificar
from sgq.documental.estado import _campos_txt
from sgq.maquinas.configuracao import _executantes, ler_equip_cfg
from sgq.maquinas.constantes import EQ_EXTRA_TIPOS, EQ_UNIDADES_MAT
from sgq.maquinas.equipamentos import _eq_ref, _hist_verif, _json_lista
from sgq.maquinas.materiais import _mov
from sgq.maquinas.permissoes import pode_editar_tempo, pode_eq
from sgq.maquinas.util import _bump_equip, _eq_data, _fmt_data
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import _txt, agora
