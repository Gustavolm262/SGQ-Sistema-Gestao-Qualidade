"""Perfis de permissões predefinidos (Consulta, Colaborador, …) e respetiva gestão."""

import json
from sgq.nucleo import bd


# ---------------------------------------------------------------- perfis (predefinições de permissões)
PERFIS_INICIAIS = [
    ("Consulta", "Só consulta: vê tudo, não altera nada.",
     {"docs": "ver", "req": "ver", "plan": "ver", "equ": "ver", "nor": "ver"}, {}),
    ("Colaborador", "Edita documentos e tarefas; consulta a matriz, os equipamentos e as normas.",
     {"docs": "editar", "req": "ver", "plan": "editar", "equ": "ver", "nor": "ver"}, {}),
    ("Gestor da qualidade", "Edita tudo, gere as normas, apaga anexos e consulta a auditoria.",
     {"docs": "editar", "req": "ver", "plan": "editar", "equ": "editar", "nor": "editar"}, {"excluirAnexos": True, "acessoAuditoria": True, "gerirEquipamentos": True}),
    ("Gestor de configurações", "Gere pessoas, áreas, listas e alertas; consulta a auditoria. Não mexe em contas, cópias nem aparência.",
     {"docs": "editar", "req": "ver", "plan": "editar", "equ": "ver", "nor": "ver"},
     {"config": {"pessoas": "editar", "listas": "editar", "alertas": "editar", "auditoria": "ver"}}),
]

# Perfis do módulo Equipamentos (acrescentados também a instalações antigas, uma só vez)
PERFIS_EQUIPAMENTOS = [
    ("Técnico de manutenção", "Só trabalha nos Equipamentos: regista intervenções, avarias e materiais. Não altera planos nem cadastro.",
     {"docs": "nada", "req": "nada", "plan": "nada", "equ": "editar", "nor": "nada"}, {}),
    ("Gestor de equipamentos", "Gere os Equipamentos (cadastro, planos, tipos e apagar registos) e consulta o resto.",
     {"docs": "ver", "req": "ver", "plan": "ver", "equ": "editar", "nor": "ver"}, {"gerirEquipamentos": True}),
]


def _perfil_json(r):
    ex = json.loads(r["extras"] or "{}")
    cfg = json.loads(r["config"]) if r["config"] else ex.pop("config", None)
    p = _normalizar_perm({"modulos": json.loads(r["modulos"] or "{}"), **({"config": cfg} if cfg is not None else {}), **ex})
    return {"id": r["id"], "nome": r["nome"], "descricao": r["descricao"] or "", "permissoes": p,
            "criadoPor": r["criado_por"] or "", "alteradoPor": r["alterado_por"] or ""}


def listar_perfis(c):
    return [_perfil_json(r) for r in c.execute("SELECT * FROM perfis ORDER BY lower(nome)")]


def semear_perfis(c):
    primeira = not c.execute("SELECT 1 FROM meta WHERE chave='perfis_semeados'").fetchone()
    if not primeira and c.execute("SELECT 1 FROM meta WHERE chave='perfis_equip'").fetchone():
        return
    with c:
        for nome, desc, mods, extras in (PERFIS_INICIAIS if primeira else []) + PERFIS_EQUIPAMENTOS:
            if not c.execute("SELECT 1 FROM perfis WHERE nome=?", (nome,)).fetchone():
                extras = dict(extras)
                cfg = extras.pop("config", None)
                c.execute("INSERT INTO perfis(nome,descricao,modulos,extras,config,criado_por,criado_em) VALUES(?,?,?,?,?,?,?)",
                          (nome, desc, json.dumps(mods), json.dumps(extras), json.dumps(cfg) if cfg else None, "(carga inicial)", agora()))
        _meta(c, "perfis_semeados", "1")
        _meta(c, "perfis_equip", "1")


def _dados_perfil(d):
    nome = _txt(d.get("nome")).strip()
    if not 2 <= len(nome) <= 60:
        raise ValueError("O nome do perfil deve ter entre 2 e 60 caracteres.")
    p = _normalizar_perm(d.get("permissoes"))
    return nome, _txt(d.get("descricao")).strip()[:300], p


def _guardar_perfil(c, u, pid, d):
    nome, desc, p = _dados_perfil(d)
    mods = json.dumps(p["modulos"])
    extras = json.dumps({k: p[k] for k in EXTRAS})
    cfgj = json.dumps(p["config"])
    try:
        with c:
            if pid is None:
                pid = c.execute("INSERT INTO perfis(nome,descricao,modulos,extras,config,criado_por,criado_em) VALUES(?,?,?,?,?,?,?)",
                                (nome, desc, mods, extras, cfgj, u["username"], agora())).lastrowid
                auditar(c, u["username"], "criar", "perfil", pid, nome,
                        "; ".join("%s: %s" % kv for kv in _rotulos_perm(p).items() if kv[1] not in ("nada", "não")))
            else:
                old = c.execute("SELECT * FROM perfis WHERE id=?", (pid,)).fetchone()
                if not old:
                    raise ErroHTTP(404, "Perfil não encontrado.")
                antes = _perfil_json(old)
                c.execute("UPDATE perfis SET nome=?, descricao=?, modulos=?, extras=?, config=?, alterado_por=?, alterado_em=? WHERE id=?",
                          (nome, desc, mods, extras, cfgj, u["username"], agora(), pid))
                difs = _difs_perm(antes["permissoes"], p)
                if antes["nome"] != nome:
                    difs["Nome"] = [antes["nome"], nome]
                if antes["descricao"] != desc:
                    difs["Descrição"] = [antes["descricao"], desc]
                if difs:
                    auditar(c, u["username"], "alterar", "perfil", pid, nome, json.dumps(difs, ensure_ascii=False))
    except bd.ErroIntegridade:
        raise ErroHTTP(409, "Já existe um perfil com esse nome.")
    return pid


def apagar_perfil(c, u, pid):
    with c:
        old = c.execute("SELECT * FROM perfis WHERE id=?", (pid,)).fetchone()
        if not old:
            raise ErroHTTP(404, "Perfil não encontrado.")
        _lixo_registo(c, "perfil", old, old["nome"], u["username"])
        c.execute("DELETE FROM perfis WHERE id=?", (pid,))
        auditar(c, u["username"], "eliminar", "perfil", pid, old["nome"], "os utilizadores que o usaram mantêm as permissões que já tinham")


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.acesso.permissoes import EXTRAS, _difs_perm, _normalizar_perm, _rotulos_perm
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import _meta
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import _txt, agora
from sgq.comum.registos.lixeira import _lixo_registo
