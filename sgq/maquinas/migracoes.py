"""Migrações e cargas iniciais de equipamentos (movimentos, unidades, «semear» dados)."""

import datetime


def migrar_movimentos(c):
    """Uma só vez: cria os movimentos de stock (saídas) das intervenções já concluídas com materiais do cadastro, para o relatório de consumo."""
    if c.execute("SELECT 1 FROM meta WHERE chave='eq_mov_migrados'").fetchone():
        return
    rows = c.execute("SELECT i.id, i.fim, i.materiais, i.concluido_por, i.utilizador, e.id AS eid, e.cod, e.descricao FROM eq_intervencoes i "
                     "JOIN equipamentos e ON e.id=i.equipamento_id WHERE i.fim IS NOT NULL ORDER BY i.id").fetchall()
    for r in rows:
        for m in _json_lista(r["materiais"]):
            if isinstance(m, dict) and m.get("mid") and m.get("qb"):
                c.execute("INSERT INTO eq_mov(quando,material_id,material,tipo,qtd,saldo,custo,unidade,motivo,utilizador,interv_id,equipamento_id,equipamento) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          (r["fim"], int(m["mid"]), m.get("n") or "?", "saida", -round(float(m["qb"]), 3), None, 0, m.get("ub") or "", "Intervenção (histórico)",
                           r["concluido_por"] or r["utilizador"], r["id"], r["eid"], _eq_ref(r)))
    _meta(c, "eq_mov_migrados", "1")


def semear_unidades(c):
    """Unidades de medida iniciais (uma só vez; depois cada uma pode ser renomeada ou apagada em Cadastros › Unidades)."""
    if c.execute("SELECT 1 FROM meta WHERE chave='eq_unidades_semeadas'").fetchone():
        return
    if not c.execute("SELECT 1 FROM eq_unidades LIMIT 1").fetchone():
        for nome, sigla in (("Unidade", "un"), ("Litro", "l"), ("Mililitro", "ml"), ("Quilograma", "kg"), ("Grama", "g"), ("Metro", "m"), ("Caixa", "cx"), ("Embalagem", "emb")):
            c.execute("INSERT INTO eq_unidades(nome,sigla,ativo,criado_por,criado_em) VALUES(?,?,1,?,?)", (nome, sigla, "(carga inicial)", agora()))
    _meta(c, "eq_unidades_semeadas", "1")
    c.commit()


def migrar_fornecedores(c):
    """Uma só vez: os nomes de fornecedor que já estavam escritos à mão nos materiais passam para o cadastro de fornecedores e os materiais ficam ligados a eles."""
    if c.execute("SELECT 1 FROM meta WHERE chave='eq_fornecedores_migrados'").fetchone():
        return
    vistos = {}
    for r in c.execute("SELECT id, fornecedor FROM eq_materiais WHERE fornecedor_id IS NULL AND trim(fornecedor)<>'' ORDER BY id").fetchall():
        nome = " ".join((r["fornecedor"] or "").split())
        chave = nome.casefold()
        if chave not in vistos:
            ex = c.execute("SELECT id FROM eq_fornecedores WHERE lower(nome)=lower(?)", (nome,)).fetchone()
            vistos[chave] = ex["id"] if ex else c.execute("INSERT INTO eq_fornecedores(nome,ativo,criado_por,criado_em) VALUES(?,1,?,?)", (nome[:100], "(migração)", agora())).lastrowid
        c.execute("UPDATE eq_materiais SET fornecedor_id=?, fornecedor=? WHERE id=?", (vistos[chave], nome[:100], r["id"]))
    _meta(c, "eq_fornecedores_migrados", "1")
    c.commit()


# --- carga inicial (equipamentos e planos do ficheiro «Gestão de Equipamentos»)
def semear_equip(c, u):
    from sgq.maquinas import dados_equipamentos as de
    with c:
        if c.execute("SELECT 1 FROM equipamentos").fetchone():
            raise ErroHTTP(409, "Já existem equipamentos registados: a carga inicial só serve para o módulo vazio.")
        ids, linhas = {}, 0
        for t in de.TIPOS:
            r = c.execute("SELECT id FROM eq_tipos WHERE lower(texto)=lower(?)", (t,)).fetchone()
            ids[t] = r[0] if r else c.execute("INSERT INTO eq_tipos(texto,ativo,criado_por,criado_em) VALUES(?,1,?,?)", (t, u["username"], agora())).lastrowid
        for cod, desc, marca, serie, plano in de.EQUIPAMENTOS:
            eid = c.execute("INSERT INTO equipamentos(cod,descricao,marca,serie,criado_por,criado_em) VALUES(?,?,?,?,?,?)", (cod, desc, marca, serie, u["username"], agora())).lastrowid
            for texto, n, un, ult in plano:
                c.execute("INSERT INTO eq_plano(equipamento_id,tipo_id,n,u,ultima) VALUES(?,?,?,?,?)", (eid, ids[texto], n, un, ult))
                linhas += 1
        _gerar_avisos_equip(c, datetime.date.today(), silencioso=True)  # o que já está em atraso fica na aba Hoje; os avisos começam daqui para a frente
        auditar(c, u["username"], "criar", "equipamento", None, "Carga inicial de equipamentos",
                "Código: %d equipamentos; Intervenções preventivas: %d no catálogo; Plano: %d linhas" % (len(de.EQUIPAMENTOS), len(de.TIPOS), linhas))
        _bump_equip(c)
    return len(de.EQUIPAMENTOS), len(de.TIPOS), linhas


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.maquinas.avisos import _gerar_avisos_equip
from sgq.maquinas.equipamentos import _eq_ref, _json_lista
from sgq.maquinas.util import _bump_equip
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import _meta
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import agora
