"""Materiais: cadastro, conversões de unidade, movimentos de stock e listagens."""

import json
from sgq.nucleo import bd


def _dados_material(c, d, atual=None, atual_forn=None):
    nome = " ".join(_txt(d.get("nome")).split())
    if not nome:
        raise ValueError("Indique o nome do material.")
    if len(nome) > 100:
        raise ValueError("O nome do material pode ter no máximo 100 caracteres.")
    try:
        unid = int(d.get("unId"))
    except (TypeError, ValueError):
        raise ValueError("Escolha a unidade de medida do material.")
    ur = c.execute("SELECT id, ativo FROM eq_unidades WHERE id=?", (unid,)).fetchone()
    if not ur or (not ur["ativo"] and unid != atual):
        raise ValueError("Unidade de medida inválida ou inativa.")
    qtd = _num_pos(d.get("qtd")) if str(d.get("qtd", "")).strip() != "" else 0.0
    if not 0 <= qtd < 1e9:
        raise ValueError("A quantidade em stock tem de ser um número igual ou maior que zero.")

    def num(k, rot):
        v = d.get(k)
        if v is None or str(v).strip() == "":
            return 0.0
        x = _num_pos(v)
        if not 0 <= x < 1e9:
            raise ValueError("%s tem de ser um número igual ou maior que zero." % rot)
        return x

    custo = num("custo", "O custo unitário")
    txt = lambda k, n, rot: (" ".join(_txt(d.get(k)).split()) if len(" ".join(_txt(d.get(k)).split())) <= n else (_ for _ in ()).throw(ValueError("%s: no máximo %d caracteres." % (rot, n))))
    codigo, local = txt("codigo", 40, "Código"), txt("local", 100, "Localização")
    # fornecedor: escolhido do cadastro (fornecedorId) — ou, sem esse campo (importação, dados antigos), o nome em texto
    if "fornecedorId" in d:
        fid = d.get("fornecedorId")
        if fid in (None, "", 0, "0"):
            fid, fornecedor = None, ""
        else:
            try:
                fid = int(fid)
            except (TypeError, ValueError):
                raise ValueError("Fornecedor inválido.")
            fr = c.execute("SELECT nome, ativo FROM eq_fornecedores WHERE id=?", (fid,)).fetchone()
            if not fr or (not fr["ativo"] and fid != atual_forn):
                raise ValueError("Fornecedor inválido ou inativo (veja Cadastros › Fornecedores).")
            fornecedor = fr["nome"]
    else:
        fornecedor = txt("fornecedor", 100, "Fornecedor")
        fr = c.execute("SELECT id, nome FROM eq_fornecedores WHERE lower(nome)=lower(?)", (fornecedor,)).fetchone() if fornecedor else None
        fid, fornecedor = (fr["id"], fr["nome"]) if fr else (None, fornecedor)
    grupo, familia = txt("grupo", 60, "Família"), txt("familia", 60, "Grupo")
    if familia and not grupo:
        raise ValueError("Indique a família a que o grupo pertence.")
    grupo, familia = resolver_grupo_familia(c, grupo, familia)  # têm de existir em Cadastros › Famílias e grupos
    conv, vistas = [], set()
    for x in (d.get("conv") if isinstance(d.get("conv"), list) else [])[:30]:
        try:
            cu, f = int(x.get("unId")), float(x.get("fator"))
        except (TypeError, ValueError, AttributeError):
            raise ValueError("Conversão inválida: escolha a unidade e indique quantas unidades-base contém.")
        if cu == unid:
            raise ValueError("A unidade de conversão tem de ser diferente da unidade do material.")
        if cu in vistas:
            raise ValueError("Cada unidade de conversão só pode aparecer uma vez.")
        if not 0 < f < 1e9:
            raise ValueError("O número de unidades que cada conversão contém tem de ser maior que zero.")
        if not c.execute("SELECT 1 FROM eq_unidades WHERE id=?", (cu,)).fetchone():
            raise ValueError("Unidade de conversão inexistente.")
        vistas.add(cu)
        conv.append((cu, round(f, 4)))
    return {"nome": nome, "unid": unid, "qtd": round(qtd, 3), "ativo": 1 if d.get("ativo", True) else 0, "obs": _txt(d.get("obs")).strip()[:1000], "conv": conv,
            "codigo": codigo, "fornecedor": fornecedor, "fornecedor_id": fid, "local": local, "grupo": grupo, "familia": familia, "custo": round(custo, 4)}


def _conv_txt(c, conv):
    nomes = {r["id"]: r["sigla"] or r["nome"] for r in c.execute("SELECT id, nome, sigla FROM eq_unidades")}
    return "; ".join("1 %s = %s" % (nomes.get(cu, "?"), ("%g" % f)) for cu, f in sorted(conv)) or "nenhuma"


def _codigo_livre(c, codigo, mid=None):
    if codigo and c.execute("SELECT 1 FROM eq_materiais WHERE lower(codigo)=lower(?) AND id<>?", (codigo, mid or 0)).fetchone():
        raise ErroHTTP(409, "Já existe um material com o código «%s»." % codigo)


def proximo_codigo(c):
    """Próximo código sequencial (1, 2, 3…): o maior código só com algarismos + 1, saltando os que já estejam em uso."""
    usados = {(r["codigo"] or "").strip().lower() for r in c.execute("SELECT codigo FROM eq_materiais")}
    n = max([int(k) for k in usados if k.isdigit() and len(k) < 12] or [0]) + 1
    while str(n) in usados:
        n += 1
    return str(n)


def _sigla_un(c, unid):
    r = c.execute("SELECT nome, sigla FROM eq_unidades WHERE id=?", (unid,)).fetchone()
    return (r["sigla"] or r["nome"]) if r else ""


def _mov(c, mid, tipo, qtd, motivo, quem, interv=None, eq=None, custo=None, quando=None, forn=None, doc=""):
    """Altera o stock de um material (em unidades-base, «qtd» com sinal) e regista o movimento. Devolve o novo saldo.
    Se o stock passar a ficar negativo, avisa quem trata dos materiais.
    «quando» (data do movimento), «forn» = (id, nome) do fornecedor e «doc» (nº da fatura/guia) só são usados nas compras e entradas registadas à mão."""
    m = c.execute("SELECT * FROM eq_materiais WHERE id=?", (mid,)).fetchone()
    if not m:
        return None
    antes = float(m["quantidade"] or 0)
    saldo = round(antes + float(qtd), 3)
    c.execute("UPDATE eq_materiais SET quantidade=? WHERE id=?", (saldo, mid))
    c.execute("INSERT INTO eq_mov(quando,material_id,material,tipo,qtd,saldo,custo,unidade,motivo,utilizador,interv_id,equipamento_id,equipamento,fornecedor_id,fornecedor,documento) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
              (quando or agora(), mid, m["nome"], tipo, round(float(qtd), 3), saldo, float(m["custo"] or 0) if custo is None else custo, _sigla_un(c, m["unidade_id"]),
               (motivo or "")[:300], quem, interv, eq[0] if eq else None, eq[1] if eq else "", forn[0] if forn else None, forn[1] if forn else "", (doc or "")[:60]))
    if antes >= 0 and saldo < 0 and m["ativo"]:
        un = _sigla_un(c, m["unidade_id"])
        _notificar(c, "mat:%d" % mid, m["nome"], None, None, None,
                   "Stock negativo: %s ficou com %g %s" % (m["nome"], saldo, un), quem or "(automático)", "equip_stock")
    return saldo


def criar_eq_material(c, u, d):
    x = _dados_material(c, d)
    try:
        with c:
            if not x["codigo"]:  # sem código indicado: usa o próximo da sequência
                x["codigo"] = proximo_codigo(c)
            _codigo_livre(c, x["codigo"])
            mid = c.execute("INSERT INTO eq_materiais(nome,unidade_id,quantidade,ativo,obs,codigo,fornecedor,fornecedor_id,localizacao,grupo,familia,custo,criado_por,criado_em) "
                            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            (x["nome"], x["unid"], 0, x["ativo"], x["obs"], x["codigo"], x["fornecedor"], x["fornecedor_id"], x["local"], x["grupo"], x["familia"], x["custo"],
                             u["username"], agora())).lastrowid
            for cu, f in x["conv"]:
                c.execute("INSERT INTO eq_mat_conv(material_id,unidade_id,fator) VALUES(?,?,?)", (mid, cu, f))
            if x["qtd"] > 0:
                _mov(c, mid, "entrada", x["qtd"], "Stock inicial", u["username"])
            un = c.execute("SELECT nome FROM eq_unidades WHERE id=?", (x["unid"],)).fetchone()[0]
            auditar(c, u["username"], "criar", "eq_material", mid, x["nome"],
                    _campos_txt(("Código", x["codigo"]), ("Família", x["grupo"]), ("Grupo", x["familia"]), ("Unidade", un), ("Quantidade", x["qtd"]),
                                ("Custo unitário", x["custo"] or ""), ("Fornecedor", x["fornecedor"]), ("Localização", x["local"]), ("Conversões", _conv_txt(c, x["conv"]))))
            _bump_equip(c)
    except bd.ErroIntegridade:
        raise ErroHTTP(409, "Já existe um material com esse nome.")
    return mid


def atualizar_eq_material(c, u, mid, d):
    try:
        with c:
            old = c.execute("SELECT m.*, un.nome AS unome FROM eq_materiais m JOIN eq_unidades un ON un.id=m.unidade_id WHERE m.id=?", (mid,)).fetchone()
            if not old:
                raise ErroHTTP(404, "Material não encontrado.")
            x = _dados_material(c, d, old["unidade_id"], old["fornecedor_id"])
            _codigo_livre(c, x["codigo"], mid)
            antes = sorted((r["unidade_id"], round(r["fator"], 4)) for r in c.execute("SELECT unidade_id, fator FROM eq_mat_conv WHERE material_id=?", (mid,)))
            difs = {}
            if old["nome"] != x["nome"]:
                difs["Nome"] = [old["nome"], x["nome"]]
            if old["unidade_id"] != x["unid"]:
                difs["Unidade"] = [old["unome"], c.execute("SELECT nome FROM eq_unidades WHERE id=?", (x["unid"],)).fetchone()[0]]
            if round(old["quantidade"], 3) != x["qtd"]:
                difs["Quantidade em stock"] = [("%g" % old["quantidade"]), ("%g" % x["qtd"])]
            if bool(old["ativo"]) != bool(x["ativo"]):
                difs["Estado"] = ["Ativo" if old["ativo"] else "Inativo", "Ativo" if x["ativo"] else "Inativo"]
            if (old["obs"] or "") != x["obs"]:
                difs["Observações"] = [old["obs"] or "", x["obs"]]
            for chave, col, rot in (("codigo", "codigo", "Código"), ("fornecedor", "fornecedor", "Fornecedor"), ("local", "localizacao", "Localização"), ("grupo", "grupo", "Família"), ("familia", "familia", "Grupo")):
                if (old[col] or "") != x[chave]:
                    difs[rot] = [old[col] or "", x[chave]]
            for chave, col, rot in (("custo", "custo", "Custo unitário"),):
                if round(old[col] or 0, 4) != round(x[chave], 4):
                    difs[rot] = [("%g" % (old[col] or 0)), ("%g" % x[chave])]
            if antes != sorted(x["conv"]):
                difs["Conversões"] = [_conv_txt(c, antes), _conv_txt(c, x["conv"])]
            if not difs:
                return
            c.execute("UPDATE eq_materiais SET nome=?,unidade_id=?,ativo=?,obs=?,codigo=?,fornecedor=?,fornecedor_id=?,localizacao=?,grupo=?,familia=?,custo=?,alterado_por=?,alterado_em=? WHERE id=?",
                      (x["nome"], x["unid"], x["ativo"], x["obs"], x["codigo"], x["fornecedor"], x["fornecedor_id"], x["local"], x["grupo"], x["familia"], x["custo"], u["username"], agora(), mid))
            if round(old["quantidade"], 3) != x["qtd"]:
                if not pode_ajustar_stock(u):
                    raise ErroHTTP(403, "Não tem permissão para alterar o stock (peça a opção «ajustar o stock dos materiais»).")
                _mov(c, mid, "ajuste", round(x["qtd"] - float(old["quantidade"]), 3), "Edição do cadastro", u["username"])
            c.execute("DELETE FROM eq_mat_conv WHERE material_id=?", (mid,))
            for cu, f in x["conv"]:
                c.execute("INSERT INTO eq_mat_conv(material_id,unidade_id,fator) VALUES(?,?,?)", (mid, cu, f))
            auditar(c, u["username"], "alterar", "eq_material", mid, x["nome"], json.dumps(difs, ensure_ascii=False))
            _bump_equip(c)
    except bd.ErroIntegridade:
        raise ErroHTTP(409, "Já existe um material com esse nome.")


LOTE_MATERIAIS = ("grupo", "familia", "fornecedorId", "local", "ativo")


def editar_lote_materiais(c, u, ids, campos):
    """Edição em lote: aplica os mesmos campos a vários materiais (família e grupo, fornecedor, localização, estado).
    Devolve {alterados, erros:[…]}; cada material fica na auditoria como numa edição normal."""
    if not isinstance(ids, list) or not ids:
        raise ErroHTTP(400, "Selecione pelo menos um material.")
    if not isinstance(campos, dict) or not campos:
        raise ErroHTTP(400, "Escolha pelo menos um campo para alterar.")
    nao = [k for k in campos if k not in LOTE_MATERIAIS]
    if nao:
        raise ErroHTTP(400, "Campo não permitido em lote: %s." % ", ".join(nao))
    if "grupo" in campos and "familia" not in campos:
        campos = dict(campos, familia="")  # mudar de família limpa o grupo, que pertencia à família anterior
    ok, erros = 0, []
    for mid in ids:
        try:
            mid = int(mid)
        except (TypeError, ValueError):
            continue
        r = c.execute("SELECT * FROM eq_materiais WHERE id=?", (mid,)).fetchone()
        if not r:
            erros.append("Material %s não encontrado." % mid)
            continue
        d = {"nome": r["nome"], "unId": r["unidade_id"], "qtd": r["quantidade"], "ativo": bool(r["ativo"]), "obs": r["obs"] or "", "codigo": r["codigo"] or "",
             "fornecedorId": r["fornecedor_id"], "local": r["localizacao"] or "", "grupo": r["grupo"] or "", "familia": r["familia"] or "",
             "custo": r["custo"] or 0,
             "conv": [{"unId": x["unidade_id"], "fator": x["fator"]} for x in c.execute("SELECT unidade_id, fator FROM eq_mat_conv WHERE material_id=?", (mid,))]}
        d.update(campos)
        try:
            atualizar_eq_material(c, u, mid, d)
            ok += 1
        except (ValueError, ErroHTTP) as x:
            erros.append("%s: %s" % (r["nome"], getattr(x, "msg", None) or x))
    with c:
        auditar(c, u["username"], "editar em lote", "eq_material", None, "%d material(is)" % ok, json.dumps({"campos": sorted(campos), "ids": ids}, ensure_ascii=False))
    return {"alterados": ok, "erros": erros}


def mov_material(c, u, mid, d):
    """Entrada (compra/receção) ou ajuste (contagem, perda) de stock de um material, na unidade-base ou numa de conversão."""
    tipo = _txt(d.get("tipo"))
    if tipo not in ("entrada", "ajuste"):
        raise ValueError("Tipo de movimento inválido.")
    if tipo == "ajuste" and not pode_ajustar_stock(u):
        raise ErroHTTP(403, "Não tem permissão para ajustar o stock (peça a opção «ajustar o stock dos materiais»).")
    motivo = " ".join(_txt(d.get("motivo")).split())[:300]
    with c:
        m = c.execute("SELECT * FROM eq_materiais WHERE id=?", (mid,)).fetchone()
        if not m:
            raise ErroHTTP(404, "Material não encontrado.")
        try:
            uid = int(d.get("uid") or m["unidade_id"])
        except (TypeError, ValueError):
            raise ValueError("Unidade inválida.")
        fator = 1.0
        if uid != m["unidade_id"]:
            cv = c.execute("SELECT fator FROM eq_mat_conv WHERE material_id=? AND unidade_id=?", (mid, uid)).fetchone()
            if not cv:
                raise ValueError("A unidade escolhida não existe para este material.")
            fator = float(cv["fator"])
        if tipo == "entrada":
            q = _num_pos(d.get("q"))
            if not 0 < q < 1e9:
                raise ValueError("Indique a quantidade que entrou (maior que zero).")
            delta = round(q * fator, 3)
            novo_custo = None
            if str(d.get("custo", "")).strip() != "":
                cu_ = _num_pos(d.get("custo"))
                if not 0 <= cu_ < 1e9:
                    raise ValueError("O custo tem de ser um número igual ou maior que zero.")
                novo_custo = round(cu_ / fator, 4)  # custo da unidade-base
            if novo_custo is not None:
                c.execute("UPDATE eq_materiais SET custo=? WHERE id=?", (novo_custo, mid))
            saldo = _mov(c, mid, "entrada", delta, motivo or "Entrada de stock", u["username"], custo=novo_custo)
            det = "+%g %s (%s)" % (q, _sigla_un(c, uid), motivo or "entrada")
        else:
            if not motivo:
                raise ValueError("Indique o motivo do ajuste (contagem, perda, avaria…).")
            q = _num_pos(d.get("q"))
            if not 0 <= q < 1e9:
                raise ValueError("Indique o stock contado (zero ou mais).")
            novo = round(q * fator, 3)
            delta = round(novo - float(m["quantidade"] or 0), 3)
            if delta == 0:
                raise ValueError("O stock contado é igual ao que já está registado.")
            saldo = _mov(c, mid, "ajuste", delta, motivo, u["username"])
            det = "%g → %g (%s)" % (m["quantidade"], saldo, motivo)
        c.execute("UPDATE eq_materiais SET alterado_por=?, alterado_em=? WHERE id=?", (u["username"], agora(), mid))
        auditar(c, u["username"], "alterar", "eq_material", mid, m["nome"], json.dumps({"Stock (%s)" % tipo: ["", det]}, ensure_ascii=False))
        _bump_equip(c)
    return {"saldo": saldo}


def apagar_eq_material(c, u, mid):
    with c:
        old = c.execute("SELECT * FROM eq_materiais WHERE id=?", (mid,)).fetchone()
        if not old:
            raise ErroHTTP(404, "Material não encontrado.")
        # «usado» = tem movimentos de stock além do automático (stock inicial / edição do cadastro): saídas em intervenções, entradas, ajustes
        usos = c.execute("SELECT COUNT(*) FROM eq_mov WHERE material_id=? AND motivo NOT IN ('Stock inicial','Edição do cadastro')", (mid,)).fetchone()[0]
        proteger(c, "O material «%s» já foi usado: tem %d movimento(s) de stock." % (old["nome"], usos), usos)
        _lixo_registo(c, "material", old, old["nome"], u["username"])
        c.execute("DELETE FROM eq_mat_conv WHERE material_id=?", (mid,))
        c.execute("DELETE FROM eq_mat_hab WHERE material_id=?", (mid,))
        c.execute("DELETE FROM eq_materiais WHERE id=?", (mid,))  # o histórico das intervenções e dos movimentos guarda o nome e as quantidades
        auditar(c, u["username"], "eliminar", "eq_material", mid, old["nome"], _campos_txt(("Quantidade em stock", "%g" % old["quantidade"])))
        _bump_equip(c)


def listar_movimentos(c, u, q):
    """Movimentos de stock (mais recentes primeiro), com filtros e paginação no servidor."""
    onde, par = [], []
    g = lambda k: (q.get(k) or [""])[0]
    if g("mat").isdigit():
        onde.append("material_id=?"); par.append(int(g("mat")))
    if g("tipo") in ("entrada", "compra", "ajuste", "saida", "saida_man", "estorno", "estorno_man"):
        onde.append("tipo=?"); par.append(g("tipo"))
    if g("forn").isdigit():
        onde.append("fornecedor_id=?"); par.append(int(g("forn")))
    if g("de"):
        onde.append("quando>=?"); par.append(_data_valida(g("de"), "0000-00-00") + " 00:00:00")
    if g("ate"):
        onde.append("quando<=?"); par.append(_data_valida(g("ate"), "9999-12-31") + " 23:59:59")
    if g("q"):
        onde.append("(lower(material) LIKE ? OR lower(motivo) LIKE ? OR lower(equipamento) LIKE ? OR lower(fornecedor) LIKE ? OR lower(documento) LIKE ?)"); par += ["%" + g("q").lower() + "%"] * 5
    w = (" WHERE " + " AND ".join(onde)) if onde else ""
    total = c.execute("SELECT COUNT(*) FROM eq_mov" + w, par).fetchone()[0]
    try:
        tam = max(1, min(5000, int(g("tam") or 25)))
        pag = max(0, int(g("pag") or 0))
    except ValueError:
        tam, pag = 25, 0
    linhas = [{"id": r["id"], "quando": r["quando"], "mid": r["material_id"], "mat": r["material"], "tipo": r["tipo"], "qtd": r["qtd"], "saldo": r["saldo"],
               "custo": r["custo"], "un": r["unidade"], "motivo": r["motivo"] or "", "por": r["utilizador"] or "", "eq": r["equipamento"] or "",
               "iid": r["interv_id"], "eid": r["equipamento_id"], "fid": r["fornecedor_id"], "forn": r["fornecedor"] or "", "doc": r["documento"] or "",
               "est": r["est"], "estde": r["estorno_de"], "an": r["an"] or r["anul"] or "", "nf": r["nf"]}
              for r in c.execute("SELECT m.*, (SELECT e.id FROM eq_mov e WHERE e.estorno_de=m.id LIMIT 1) AS est, (SELECT e.anul FROM eq_mov e WHERE e.estorno_de=m.id LIMIT 1) AS an, (SELECT COUNT(*) FROM eq_mov_ficheiros f WHERE f.mov_id=m.id) AS nf FROM eq_mov m"
                                 + w + " ORDER BY m.id DESC LIMIT ? OFFSET ?", par + [tam, pag * tam])]
    return {"total": total, "linhas": linhas}


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.avisos.notificacoes import _notificar
from sgq.comum.registos.revisao import _data_valida
from sgq.documental.estado import _campos_txt
from sgq.maquinas.intervencoes import _num_pos
from sgq.maquinas.permissoes import pode_ajustar_stock
from sgq.maquinas.uso import proteger
from sgq.maquinas.util import _bump_equip
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import _txt, agora
from sgq.maquinas.grupos import resolver_grupo_familia
from sgq.comum.registos.lixeira import _lixo_registo
