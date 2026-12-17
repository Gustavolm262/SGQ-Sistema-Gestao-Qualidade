"""Configuração do módulo: tipos de registo, listas de opções e campos do formulário (que campos existem, em que tipos aparecem, se são obrigatórios).

Na primeira utilização os valores de origem (constantes.py) são gravados nas tabelas; daí em diante manda a base de dados."""

import json
import re
import time

from sgq.nc.constantes import CAMPOS, CATEGORIAS, LISTAS, NOMES_LISTAS, SECCOES, SECCOES_LISTA, TIPOS

CAMPOS_EM_TODOS = ("ref", "tipo")  # sem estes dois não se cria um registo: não se escondem de nenhum tipo
TIPOS_CAMPO_NOVO = ("t", "a", "d", "n")  # os campos criados pela pessoa só podem ser texto, texto longo, data ou número
_RE_CHAVE = re.compile(r"^x_[a-z0-9]{1,16}$")


def _txt(v):
    return "" if v is None else str(v).strip()


# ---------------------------------------------------------------- valores de origem
def semear(c):
    """Grava os tipos, listas e campos de origem nas tabelas que ainda estejam vazias (corre ao arrancar; não mexe no que já existe)."""
    if not c.execute("SELECT 1 FROM nc_tipos LIMIT 1").fetchone():
        for i, (nome, cat) in enumerate(TIPOS):
            c.execute("INSERT INTO nc_tipos(nome, categoria, ordem) VALUES(?,?,?)", (nome, cat, i))
    if not c.execute("SELECT 1 FROM nc_listas LIMIT 1").fetchone():
        for lista, valores in LISTAS.items():
            for i, v in enumerate(valores):
                c.execute("INSERT INTO nc_listas(lista, valor, ordem) VALUES(?,?,?)", (lista, v, i))
    if not c.execute("SELECT 1 FROM nc_campos LIMIT 1").fetchone():
        por_cat = {}
        for r in c.execute("SELECT id, categoria FROM nc_tipos"):
            por_cat.setdefault(r["categoria"], []).append(r["id"])
        for i, (k, rot, t, sec, cats, grupo, obrig) in enumerate(CAMPOS):
            cid = c.execute("INSERT INTO nc_campos(chave, rotulo, tipo, seccao, grupo, obrigatorio, ordem) VALUES(?,?,?,?,?,?,?)",
                            (k, rot, t, sec, grupo, obrig, i)).lastrowid
            for cat in cats:
                for tid in por_cat.get(cat, []):
                    c.execute("INSERT INTO nc_campo_tipos(campo_id, tipo_id) VALUES(?,?)", (cid, tid))


# ---------------------------------------------------------------- leitura
def tipos(c):
    usos = {r["tipo_id"]: r["n"] for r in c.execute("SELECT tipo_id, COUNT(*) AS n FROM nc_registos GROUP BY tipo_id")}
    return [{"id": r["id"], "nome": r["nome"], "categoria": r["categoria"], "ativo": bool(r["ativo"]), "usos": usos.get(r["id"], 0)}
            for r in c.execute("SELECT id, nome, categoria, ativo FROM nc_tipos ORDER BY ordem, id")]


def listas(c):
    out = {k: [] for k in LISTAS}
    for r in c.execute("SELECT lista, valor FROM nc_listas ORDER BY lista, ordem, id"):
        if r["lista"] in out:
            out[r["lista"]].append(r["valor"])
    return out


def campos(c):
    nome_tipo = {r["id"]: r["nome"] for r in c.execute("SELECT id, nome FROM nc_tipos")}
    vis = {}
    for r in c.execute("SELECT campo_id, tipo_id FROM nc_campo_tipos"):
        vis.setdefault(r["campo_id"], []).append(nome_tipo.get(r["tipo_id"], ""))
    ordem_tipos = [t["nome"] for t in tipos(c)]
    return [{"id": r["id"], "k": r["chave"], "l": r["rotulo"], "t": r["tipo"], "s": r["seccao"], "g": r["grupo"], "o": bool(r["obrigatorio"]),
             "sis": not r["chave"].startswith("x_"), "tp": sorted([x for x in vis.get(r["id"], []) if x], key=ordem_tipos.index)}
            for r in c.execute("SELECT id, chave, rotulo, tipo, seccao, grupo, obrigatorio FROM nc_campos ORDER BY ordem, id")]


# onde cada lista é usada nos registos: (tabela, coluna). Só os campos do programa (os campos criados pela pessoa não entram na contagem).
_USO_LISTA = {"ident": ("nc_registos", "identificado_por"), "dep": ("nc_registo_dep", "departamento"), "m": ("nc_causas", "m"),
              "tacao": ("nc_acoes", "tipo"), "origem": ("nc_registos", "resp_origem"), "dest": ("nc_registos", "resp_dest")}


def usos_listas(c):
    """{lista: {opção: n.º de registos que a usam}}, para avisar antes de tirar uma opção que está em uso."""
    out = {}
    for lista, (tab, col) in _USO_LISTA.items():
        out[lista] = {r["v"]: r["n"] for r in c.execute("SELECT %s AS v, COUNT(*) AS n FROM %s WHERE %s IS NOT NULL AND %s<>'' GROUP BY %s" % (col, tab, col, col, col))}
    return out


def ler(c):
    return {"seccoes": SECCOES, "seccoesLista": SECCOES_LISTA, "categorias": CATEGORIAS, "nomesListas": NOMES_LISTAS,
            "tipos": tipos(c), "listas": listas(c), "usosListas": usos_listas(c), "campos": campos(c)}


def chaves_personalizadas(c):
    """{(chave, grupo): tipo} dos campos criados pela pessoa (só estes vão para a coluna «extras» dos registos)."""
    return {(r["chave"], r["grupo"]): r["tipo"] for r in c.execute("SELECT chave, grupo, tipo FROM nc_campos WHERE chave LIKE 'x_%'")}


# ---------------------------------------------------------------- gravação
def gravar(c, u, d):
    """Substitui a configuração pelo que veio do ecrã (tipos, listas e campos). Valida tudo antes de gravar; devolve o resumo das alterações."""
    notas = []
    # ---- tipos
    novos = d.get("tipos")
    if not isinstance(novos, list) or not novos:
        raise ErroHTTP(400, "Tem de existir pelo menos um tipo de registo.")
    atuais = {t["id"]: t for t in tipos(c)}
    vistos, ids_novos = set(), set()
    for t in novos:
        nome, cat = _txt(t.get("nome")), t.get("categoria")
        if not nome or len(nome) > 60:
            raise ErroHTTP(400, "Cada tipo de registo precisa de um nome (até 60 letras).")
        if cat not in CATEGORIAS:
            raise ErroHTTP(400, "Categoria inválida no tipo «%s»." % nome)
        if nome.lower() in vistos:
            raise ErroHTTP(400, "O tipo «%s» está repetido." % nome)
        vistos.add(nome.lower())
        if t.get("id") is not None:
            if t["id"] not in atuais:
                raise ErroHTTP(400, "Tipo desconhecido (recarregue a página).")
            ids_novos.add(t["id"])
    if not any(t.get("ativo", True) for t in novos):
        raise ErroHTTP(400, "Pelo menos um tipo de registo tem de ficar ativo.")
    for tid, t in atuais.items():
        if tid not in ids_novos and t["usos"]:
            raise ErroHTTP(400, "O tipo «%s» tem %d registo(s): não se pode apagar. Desative-o para deixar de o oferecer." % (t["nome"], t["usos"]))
    # os nomes antigos livres antes de renomear (nome é único): faz-se em duas passagens
    for tid in set(atuais) - ids_novos:
        c.execute("DELETE FROM nc_tipos WHERE id=?", (tid,))
        notas.append("tipo «%s» apagado" % atuais[tid]["nome"])
    for i, t in enumerate(novos):
        if t.get("id") is not None and atuais[t["id"]]["nome"] != _txt(t["nome"]):
            c.execute("UPDATE nc_tipos SET nome=? WHERE id=?", ("~" + str(t["id"]) + "~" + _txt(t["nome"]), t["id"]))
    nome_id = {}
    for i, t in enumerate(novos):
        nome, ativo = _txt(t["nome"]), 1 if t.get("ativo", True) else 0
        if t.get("id") is None:
            tid = c.execute("INSERT INTO nc_tipos(nome, categoria, ordem, ativo) VALUES(?,?,?,?)", (nome, t["categoria"], i, ativo)).lastrowid
            notas.append("tipo «%s» criado" % nome)
        else:
            tid = t["id"]
            antes = atuais[tid]
            if antes["nome"] != nome:
                notas.append("tipo «%s» renomeado para «%s»" % (antes["nome"], nome))
            c.execute("UPDATE nc_tipos SET nome=?, categoria=?, ordem=?, ativo=? WHERE id=?", (nome, t["categoria"], i, ativo, tid))
        nome_id[nome] = tid
    # ---- listas
    L = d.get("listas") if isinstance(d.get("listas"), dict) else {}
    for lista in LISTAS:
        if lista not in L:
            continue
        vals = []
        for v in L[lista] if isinstance(L[lista], list) else []:
            v = _txt(v)
            if v and v not in vals:
                if len(v) > 100:
                    raise ErroHTTP(400, "Opção demasiado longa em «%s»." % NOMES_LISTAS[lista])
                vals.append(v)
        if len(vals) > 200:
            raise ErroHTTP(400, "Demasiadas opções em «%s» (máximo 200)." % NOMES_LISTAS[lista])
        if vals != listas(c)[lista]:
            c.execute("DELETE FROM nc_listas WHERE lista=?", (lista,))
            for i, v in enumerate(vals):
                c.execute("INSERT INTO nc_listas(lista, valor, ordem) VALUES(?,?,?)", (lista, v, i))
            notas.append("lista «%s» alterada" % NOMES_LISTAS[lista])
    # ---- campos
    cs = d.get("campos")
    if not isinstance(cs, list):
        raise ErroHTTP(400, "Pedido inválido (campos).")
    atuais_c = {x["id"]: x for x in campos(c)}
    ids_c = {x.get("id") for x in cs if x.get("id") is not None}
    for cid, x in atuais_c.items():
        if cid not in ids_c:
            if x["sis"]:
                raise ErroHTTP(400, "O campo «%s» é do programa e não se pode apagar (esconda-o dos tipos onde não faz sentido)." % x["l"])
            c.execute("DELETE FROM nc_campos WHERE id=?", (cid,))
            _limpar_extras(c, x["k"])
            notas.append("campo «%s» apagado" % x["l"])
    for i, x in enumerate(cs):
        rot = _txt(x.get("l"))
        if not rot or len(rot) > 80:
            raise ErroHTTP(400, "Cada campo precisa de um nome (até 80 letras).")
        tps = [_txt(n) for n in (x.get("tp") or [])]
        if any(n not in nome_id for n in tps):
            raise ErroHTTP(400, "O campo «%s» refere um tipo de registo que não existe." % rot)
        obrig = 1 if x.get("o") else 0
        if x.get("id") is None:
            t = x.get("t")
            sec = x.get("s")
            if t not in TIPOS_CAMPO_NOVO or sec not in SECCOES or sec in SECCOES_LISTA:
                raise ErroHTTP(400, "Campo novo inválido.")
            chave = "x_" + format(int(time.time() * 1000) % (36 ** 8), "x") + str(i)
            if not _RE_CHAVE.match(chave):
                chave = "x_" + str(int(time.time() * 1000))[-10:]
            cid = c.execute("INSERT INTO nc_campos(chave, rotulo, tipo, seccao, grupo, obrigatorio, ordem) VALUES(?,?,?,?,?,?,?)",
                            (chave, rot, t, sec, "", obrig, i)).lastrowid
            notas.append("campo «%s» criado" % rot)
        else:
            cid = x["id"]
            if cid not in atuais_c:
                raise ErroHTTP(400, "Campo desconhecido (recarregue a página).")
            if atuais_c[cid]["k"] in CAMPOS_EM_TODOS and not atuais_c[cid]["g"] and tps and set(tps) != set(nome_id):
                raise ErroHTTP(400, "O campo «%s» é indispensável e tem de aparecer em todos os tipos de registo." % rot)
            if atuais_c[cid]["l"] != rot:
                notas.append("campo «%s» renomeado para «%s»" % (atuais_c[cid]["l"], rot))
            c.execute("UPDATE nc_campos SET rotulo=?, obrigatorio=?, ordem=? WHERE id=?", (rot, obrig, i, cid))
        c.execute("DELETE FROM nc_campo_tipos WHERE campo_id=?", (cid,))
        if tps and set(tps) != set(nome_id):  # sem linhas = aparece em todos os tipos
            for n in tps:
                c.execute("INSERT INTO nc_campo_tipos(campo_id, tipo_id) VALUES(?,?)", (cid, nome_id[n]))
    auditar(c, u["username"], "alterar", "nc_config", None, "Configuração", "; ".join(notas) or "sem alterações")
    return notas


def _limpar_extras(c, chave):
    """Tira o valor de um campo apagado dos registos (e das causas/ações) que o tinham."""
    for tabela in ("nc_registos", "nc_causas", "nc_acoes"):
        for r in c.execute("SELECT id, extras FROM %s WHERE extras LIKE ?" % tabela, ('%"' + chave + '"%',)).fetchall():
            try:
                e = json.loads(r["extras"] or "{}")
            except ValueError:
                continue
            if chave in e:
                del e[chave]
                c.execute("UPDATE %s SET extras=? WHERE id=?" % tabela, (json.dumps(e, ensure_ascii=False) if e else None, r["id"]))


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP
