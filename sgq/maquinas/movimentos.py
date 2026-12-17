"""Máquinas › Materiais › Novo movimento: compra, entrada e saída de stock registadas à mão (com fornecedor, valor e documento)."""
import json
import os
from datetime import datetime

TIPOS = {"compra": "Compra", "entrada": "Entrada", "saida_man": "Saída"}  # (o estorno tem o tipo «estorno_man»)
TIPOS_ROT = dict(TIPOS, estorno_man="Estorno")
#  # «saida_man» = saída registada à mão (as das intervenções são «saida»)


def _data_mov(txt):
    """Data do movimento (AAAA-MM-DD, não pode ser futura). Vazio = agora."""
    txt = _txt(txt)
    if not txt:
        return None
    try:
        dia = datetime.strptime(txt[:10], "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("Data inválida.")
    if dia > datetime.now().date():
        raise ValueError("A data do movimento não pode ser no futuro.")
    return dia.strftime("%Y-%m-%d") + " " + agora()[11:]


def novo_movimento(c, u, d):
    """Regista uma compra, entrada ou saída de um material. Compra e entrada somam ao stock (e, se houver valor, atualizam o custo do material);
    a saída tira do stock e pede o motivo (e exige a permissão de ajustar o stock). A compra exige o fornecedor."""
    tipo = {"saida": "saida_man"}.get(_txt(d.get("tipo")), _txt(d.get("tipo")))
    if tipo not in TIPOS:
        raise ValueError("Escolha o tipo de movimento: compra, entrada ou saída.")
    if tipo == "saida_man" and not pode_ajustar_stock(u):
        raise ErroHTTP(403, "Não tem permissão para registar saídas de stock (peça a opção «ajustar o stock dos materiais»).")
    try:
        mid = int(d.get("mid"))
    except (TypeError, ValueError):
        raise ValueError("Escolha o material.")
    motivo = " ".join(_txt(d.get("motivo")).split())[:300]
    doc = " ".join(_txt(d.get("documento")).split())[:60]
    quando = _data_mov(d.get("data"))
    with c:
        m = c.execute("SELECT * FROM eq_materiais WHERE id=?", (mid,)).fetchone()
        if not m:
            raise ValueError("O material escolhido não existe.")
        if not m["ativo"]:
            raise ValueError("O material está inativo: ative-o antes de registar movimentos.")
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
        q = _num_pos(d.get("q"))
        if not 0 < q < 1e9:
            raise ValueError("Indique a quantidade (maior que zero).")
        delta = round(q * fator, 3)
        forn = None
        if tipo != "saida_man":
            fid = d.get("fornecedorId")
            if str(fid or "").strip() != "":
                try:
                    f = c.execute("SELECT * FROM eq_fornecedores WHERE id=?", (int(fid),)).fetchone()
                except (TypeError, ValueError):
                    f = None
                if not f:
                    raise ValueError("O fornecedor escolhido não existe.")
                if not f["ativo"]:
                    raise ValueError("O fornecedor «%s» está inativo." % f["nome"])
                forn = (f["id"], f["nome"])
            elif tipo == "compra":
                raise ValueError("Escolha o fornecedor da compra.")
        custo = None
        if tipo != "saida_man" and str(d.get("valor", "")).strip() != "":
            v = _num_pos(d.get("valor"))
            if not 0 <= v < 1e9:
                raise ValueError("O valor tem de ser um número igual ou maior que zero.")
            custo = round(v / fator, 4)  # custo da unidade-base
            if _txt(d.get("valorTipo")) == "total":
                custo = round(v / (q * fator), 4)
        if tipo == "saida_man":
            if not motivo:
                raise ValueError("Indique o motivo da saída (consumo, perda, empréstimo…).")
            if float(m["quantidade"] or 0) - delta < 0:
                raise ValueError("Stock insuficiente: há %g %s e a saída é de %g." % (m["quantidade"], _sigla_un(c, m["unidade_id"]), delta))
            delta = -delta
        elif custo is not None:
            c.execute("UPDATE eq_materiais SET custo=? WHERE id=?", (custo, mid))
        saldo = _mov(c, mid, tipo, delta, motivo or TIPOS[tipo], u["username"], custo=custo if tipo == "saida_man" else (custo or 0.0), quando=quando, forn=forn, doc=doc)  # compra/entrada sem valor ficam «sem valor» (0), não com o custo atual do material
        c.execute("UPDATE eq_materiais SET alterado_por=?, alterado_em=? WHERE id=?", (u["username"], agora(), mid))
        det = "%+g %s%s%s" % (q if delta > 0 else -q, _sigla_un(c, uid), (" · " + forn[1]) if forn else "", (" · doc. " + doc) if doc else "")
        auditar(c, u["username"], "alterar", "eq_material", mid, m["nome"], json.dumps({"Stock (%s)" % TIPOS[tipo].lower(): ["", det]}, ensure_ascii=False))
        mov_id = c.execute("SELECT MAX(id) FROM eq_mov WHERE material_id=?", (mid,)).fetchone()[0]
        _bump_equip(c)
    return {"saldo": saldo, "id": mov_id}


def _estornar_dentro(c, u, mov_id, motivo, modo="estorno"):
    """O lançamento inverso (dentro de uma transação já aberta). Devolve (saldo, id do estorno).
    modo «estorno» = corrige algo que aconteceu; «cancelamento» = a compra/entrada/saída não chegou a concretizar-se (o stock volta ao que era)."""
    canc = modo == "cancelamento"
    o = c.execute("SELECT * FROM eq_mov WHERE id=?", (mov_id,)).fetchone()
    if not o:
        raise ErroHTTP(404, "Movimento não encontrado.")
    if o["tipo"] not in TIPOS:
        raise ValueError("Só se cancelam ou estornam compras, entradas e saídas registadas à mão. Os ajustes corrigem-se com um novo ajuste e as saídas das intervenções apagando ou corrigindo a intervenção.")
    if c.execute("SELECT 1 FROM eq_mov WHERE estorno_de=?", (mov_id,)).fetchone():
        raise ValueError("Este movimento já foi cancelado ou estornado.")
    m = c.execute("SELECT * FROM eq_materiais WHERE id=?", (o["material_id"],)).fetchone() if o["material_id"] else None
    if not m:
        raise ValueError("O material deste movimento já não existe no cadastro.")
    delta = -float(o["qtd"])
    if float(m["quantidade"] or 0) + delta < 0:
        raise ValueError("Não há stock suficiente para estornar: há %g %s e o movimento foi de %+g." % (m["quantidade"], o["unidade"], o["qtd"]))
    forn = (o["fornecedor_id"], o["fornecedor"]) if o["fornecedor"] else None
    saldo = _mov(c, o["material_id"], "estorno_man", round(delta, 3), ("Cancelamento: " if canc else "Estorno: ") + motivo, u["username"], custo=o["custo"] or 0.0, forn=forn, doc=o["documento"] or "")
    novo = c.execute("SELECT MAX(id) FROM eq_mov WHERE material_id=?", (o["material_id"],)).fetchone()[0]
    c.execute("UPDATE eq_mov SET estorno_de=?, anul=? WHERE id=?", (mov_id, "cancelamento" if canc else "", novo))
    c.execute("UPDATE eq_materiais SET alterado_por=?, alterado_em=? WHERE id=?", (u["username"], agora(), o["material_id"]))
    auditar(c, u["username"], "alterar", "eq_material", o["material_id"], m["nome"],
            json.dumps({("Cancelamento de %s" if canc else "Estorno de %s") % TIPOS[o["tipo"]].lower(): ["%+g %s" % (o["qtd"], o["unidade"]), motivo]}, ensure_ascii=False))
    _bump_equip(c)
    return saldo, novo


def estornar_movimento(c, u, mov_id, d):
    """Anula uma compra, entrada ou saída registada à mão com o lançamento inverso, ligado ao original (o original não se apaga nem se altera:
    fica marcado como «estornado»). Exige o motivo e a opção de ajustar o stock; uma compra/entrada só se estorna se ainda houver stock para a tirar."""
    if not pode_ajustar_stock(u):
        raise ErroHTTP(403, "Não tem permissão para estornar movimentos (peça a opção «ajustar o stock dos materiais»).")
    motivo = " ".join(_txt(d.get("motivo")).split())[:300]
    modo = "cancelamento" if _txt(d.get("modo")) == "cancelamento" else "estorno"
    if not motivo:
        raise ValueError("Indique o motivo do " + ("cancelamento." if modo == "cancelamento" else "estorno."))
    with c:
        saldo, novo = _estornar_dentro(c, u, mov_id, motivo, modo)
    return {"saldo": saldo, "id": novo}


def apagar_movimento(c, u, mov_id, d):
    """«Apagar»: tira da lista um movimento registado à mão. Se ainda não foi cancelado nem estornado, cancela-o primeiro (pede o motivo), para o stock
    ficar certo; depois o original, o estorno e os anexos vão juntos para a Reciclagem (restaurar devolve tudo como estava; o stock não muda)."""
    if not pode_ajustar_stock(u):
        raise ErroHTTP(403, "Não tem permissão para apagar movimentos (peça a opção «ajustar o stock dos materiais»).")
    motivo = " ".join(_txt(d.get("motivo")).split())[:300]
    with c:
        o = c.execute("SELECT * FROM eq_mov WHERE id=?", (mov_id,)).fetchone()
        if not o:
            raise ErroHTTP(404, "Movimento não encontrado.")
        if o["tipo"] not in TIPOS:
            raise ValueError("Só se apagam compras, entradas e saídas registadas à mão (e o seu estorno, apagando o movimento original).")
        est = c.execute("SELECT id FROM eq_mov WHERE estorno_de=?", (mov_id,)).fetchone()
        if not est:
            if not motivo:
                raise ValueError("Indique o motivo do cancelamento.")
            _estornar_dentro(c, u, mov_id, motivo, "cancelamento")
            est = c.execute("SELECT id FROM eq_mov WHERE estorno_de=?", (mov_id,)).fetchone()
        c.execute("UPDATE eq_mov_ficheiros SET mov_id=? WHERE mov_id=?", (mov_id, est["id"]))  # anexos do estorno seguem com o original
        o = c.execute("SELECT * FROM eq_mov WHERE id=?", (mov_id,)).fetchone()
        titulo = "%s n.º %d · %s · %+g %s" % (TIPOS[o["tipo"]], mov_id, o["material"], o["qtd"], o["unidade"])
        _lixo_registo(c, "eq_mov", o, titulo, u["username"])
        c.execute("DELETE FROM eq_mov_ficheiros WHERE mov_id=?", (mov_id,))
        c.execute("DELETE FROM eq_mov WHERE id=?", (est["id"],))
        c.execute("DELETE FROM eq_mov WHERE id=?", (mov_id,))
        if o["material_id"]:
            auditar(c, u["username"], "remover", "eq_material", o["material_id"], o["material"],
                    json.dumps({"Movimento n.º %d apagado (%s)" % (mov_id, TIPOS[o["tipo"]].lower()): ["%+g %s" % (o["qtd"], o["unidade"]), motivo or "já estornado"]}, ensure_ascii=False))
        _bump_equip(c)
    return {"ok": True}


# ---------------------------------------------------------------- anexos do movimento (fatura, guia…)
def listar_mov_ficheiros(c, mov_id):
    return [{"id": f["id"], "nome": f["nome"], "tamanho": f["tamanho"], "por": f["criado_por"] or "", "em": f["criado_em"] or "", "url": "/api/equip/movfich/%d" % f["id"]}
            for f in c.execute("SELECT id, nome, tamanho, criado_por, criado_em FROM eq_mov_ficheiros WHERE mov_id=? ORDER BY id", (mov_id,))]


def anexar_mov_ficheiro(c, u, mov_id, nome, mime, dados):
    if not dados:
        raise ValueError("O ficheiro está vazio.")
    nome = os.path.basename(nome or "") or "ficheiro"
    with c:
        o = c.execute("SELECT id, material_id, material, tipo FROM eq_mov WHERE id=?", (mov_id,)).fetchone()
        if not o:
            raise ErroHTTP(404, "Movimento não encontrado.")
        fid = c.execute("INSERT INTO eq_mov_ficheiros(mov_id,nome,mime,tamanho,conteudo,criado_por) VALUES(?,?,?,?,?,?)", (mov_id, nome, (mime or "")[:100], len(dados), dados, u["username"])).lastrowid
        auditar(c, u["username"], "anexar", "eq_material", o["material_id"], o["material"], "Movimento n.º %d: %s" % (mov_id, nome))
        _bump_equip(c)
    return fid


def ficheiro_mov(c, fid):
    return c.execute("SELECT nome, mime, conteudo FROM eq_mov_ficheiros WHERE id=?", (fid,)).fetchone()


def apagar_mov_ficheiro(c, u, fid):
    with c:
        f = c.execute("SELECT f.*, m.material, m.material_id FROM eq_mov_ficheiros f JOIN eq_mov m ON m.id=f.mov_id WHERE f.id=?", (fid,)).fetchone()
        if not f:
            raise ErroHTTP(404, "Ficheiro não encontrado.")
        _lixo_registo(c, "eq_mov_ficheiro", c.execute("SELECT * FROM eq_mov_ficheiros WHERE id=?", (fid,)).fetchone(), "%s · movimento n.º %d · %s" % (f["material"], f["mov_id"], f["nome"]), u["username"], {"pai": f["material"]})
        c.execute("DELETE FROM eq_mov_ficheiros WHERE id=?", (fid,))
        auditar(c, u["username"], "remover", "eq_material", f["material_id"], f["material"], "Movimento n.º %d: %s" % (f["mov_id"], f["nome"]))
        _bump_equip(c)


from sgq.comum.registos.lixeira import _lixo_registo
from sgq.maquinas.intervencoes import _num_pos
from sgq.maquinas.materiais import _mov, _sigla_un
from sgq.maquinas.permissoes import pode_ajustar_stock
from sgq.maquinas.util import _bump_equip
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import _txt, agora
