"""Contas de utilizador: criar, editar, permissões individuais."""

import json
from sgq.nucleo import bd


# ---------------------------------------------------------------- utilizadores
def listar_utilizadores(c):
    return [{"id": r["id"], "username": r["username"], "pessoaId": r["pessoa_id"], "pessoa": r["pnome"] or "",
             "papel": r["papel"], "ativo": bool(r["ativo"]), "ultimoLogin": r["ultimo_login"] or "",
             "criadoPor": r["criado_por"] or "", "criadoEm": r["criado_em"] or "",
             "permissoes": _permissoes(c, r["id"], r["papel"])}
            for r in c.execute("SELECT u.*, p.nome AS pnome FROM utilizadores u LEFT JOIN pessoas p ON p.id=u.pessoa_id "
                               "ORDER BY lower(u.username)")]


def _norm_pessoa(c, valor, apagar=None):
    if valor in (None, "", 0):
        return None
    pid = int(valor)
    if not c.execute("SELECT 1 FROM pessoas WHERE id=?", (pid,)).fetchone():
        raise ValueError("Pessoa inexistente.")
    outro = c.execute("SELECT username FROM utilizadores WHERE pessoa_id=? AND id<>?", (pid, -1 if apagar is None else apagar)).fetchone()
    if outro:
        raise ErroHTTP(409, "Essa pessoa já tem o utilizador '%s'." % outro["username"])
    return pid


def _limitar_perm(ator, novas, atuais):
    """Quem não é administrador não pode dar a ninguém (nem a si) mais acesso do que ele próprio tem."""
    if ator["papel"] == "admin":
        return
    minhas = ator.get("permissoes") or _perm_nenhuma()
    for grupo, nomes in (("modulos", MODULOS), ("config", CFG_SECOES)):
        for k, nome in nomes.items():
            if _RANK[novas[grupo][k]] > max(_RANK[minhas[grupo][k]], _RANK[atuais[grupo][k]]):
                raise ErroHTTP(403, "Não pode dar mais acesso do que o que tem: «%s»." % nome)
    for k, nome in EXTRAS.items():
        if novas[k] and not minhas[k] and not atuais[k]:
            raise ErroHTTP(403, "Não pode dar uma permissão que não tem: «%s»." % nome)


def guardar_permissoes(c, uid, papel, d):
    p = _perm_admin() if papel == "admin" else _normalizar_perm(d.get("permissoes"))
    vals = (1 if p["acessoUtilizadores"] else 0, 1 if p["acessoAuditoria"] else 0, 1 if p["excluirAnexos"] else 0,
            1 if p["gerirNormas"] else 0, 1 if p["acessoConfiguracoes"] else 0, json.dumps(p["modulos"]),
            json.dumps(p["config"]), json.dumps({k: p[k] for k in EXTRAS}))
    c.execute("INSERT INTO utilizador_permissoes(utilizador_id,acesso_utilizadores,acesso_auditoria,excluir_anexos,gerir_normas,acesso_configuracoes,modulos,config,extras) "
              "VALUES(?,?,?,?,?,?,?,?,?) "
              "ON CONFLICT(utilizador_id) DO UPDATE SET acesso_utilizadores=excluded.acesso_utilizadores, acesso_auditoria=excluded.acesso_auditoria, "
              "excluir_anexos=excluded.excluir_anexos, gerir_normas=excluded.gerir_normas, acesso_configuracoes=excluded.acesso_configuracoes, "
              "modulos=excluded.modulos, config=excluded.config, extras=excluded.extras", (uid,) + vals)


def criar_utilizador(c, adm, d):
    nome = _txt(d.get("username")).strip()
    if not RE_USER.match(nome):
        raise ValueError("O utilizador deve ter 3 a 40 caracteres (letras, números, ponto, hífen ou sublinhado).")
    papel = d.get("papel", "utilizador")
    if papel not in ("admin", "utilizador"):
        raise ValueError("Papel inválido.")
    senha = d.get("senha")
    validar_senha(senha)
    if adm["papel"] != "admin":
        if papel == "admin":
            raise ErroHTTP(403, "Só um administrador pode criar administradores.")
        _limitar_perm(adm, _normalizar_perm(d.get("permissoes")), _perm_nenhuma())
    try:
        with c:
            pid = _norm_pessoa(c, d.get("pessoaId"))
            uid = c.execute("INSERT INTO utilizadores(username,pessoa_id,papel,senha_hash,criado_por,criado_em) VALUES(?,?,?,?,?,?)",
                            (nome, pid, papel, hash_senha(senha), adm["username"], agora())).lastrowid
            guardar_permissoes(c, uid, papel, d)
            det = "papel: " + papel
            if papel != "admin":
                det += "; " + "; ".join("%s: %s" % kv for kv in _rotulos_perm(_permissoes(c, uid, papel)).items() if kv[1] not in ("nada", "não"))
            auditar(c, adm["username"], "criar", "utilizador", uid, nome, det)
    except bd.ErroIntegridade:
        raise ErroHTTP(409, "Já existe um utilizador com esse nome.")
    return uid


def atualizar_utilizador(c, adm, uid, d):
    with c:
        old = c.execute("SELECT u.*, p.nome AS pnome FROM utilizadores u LEFT JOIN pessoas p ON p.id=u.pessoa_id WHERE u.id=?",
                        (uid,)).fetchone()
        if not old:
            raise ErroHTTP(404, "Utilizador não encontrado.")
        if e_suporte({"papel": old["papel"], "username": old["username"]}) and not e_suporte(adm):  # a conta do suporte (palavra-passe, estado, papel, permissões) só ela própria a altera
            raise ErroHTTP(403, "A conta do suporte só pode ser alterada pelo próprio suporte.")
        if adm["papel"] != "admin":
            if old["papel"] == "admin" or d.get("papel", old["papel"]) == "admin":
                raise ErroHTTP(403, "Só um administrador pode alterar administradores.")
            if uid == adm["id"]:
                raise ErroHTTP(403, "Não pode alterar a sua própria conta (peça a outro responsável).")
        papel = d.get("papel", old["papel"])
        if papel not in ("admin", "utilizador"):
            raise ValueError("Papel inválido.")
        ativo = 1 if d.get("ativo", bool(old["ativo"])) else 0
        pid = _norm_pessoa(c, d["pessoaId"], uid) if "pessoaId" in d else old["pessoa_id"]
        if uid == adm["id"] and (not ativo or papel != "admin"):
            raise ErroHTTP(409, "Não pode retirar a si próprio o acesso de administrador.")
        senha = d.get("senha")
        if senha:
            validar_senha(senha)
        difs = {}
        if papel != old["papel"]:
            difs["papel"] = [old["papel"], papel]
        if bool(ativo) != bool(old["ativo"]):
            difs["ativo"] = ["Ativo" if old["ativo"] else "Desativado", "Ativo" if ativo else "Desativado"]
        if pid != old["pessoa_id"]:
            novo = c.execute("SELECT nome FROM pessoas WHERE id=?", (pid,)).fetchone() if pid else None
            difs["pessoa"] = [_txt(old["pnome"]), novo["nome"] if novo else ""]
        antes_perm = _permissoes(c, uid, old["papel"])
        if adm["papel"] != "admin":
            _limitar_perm(adm, _normalizar_perm(d.get("permissoes")), antes_perm)
        c.execute("UPDATE utilizadores SET pessoa_id=?, papel=?, ativo=? WHERE id=?", (pid, papel, ativo, uid))
        guardar_permissoes(c, uid, papel, d)
        depois_perm = _permissoes(c, uid, papel)
        difs.update(_difs_perm(antes_perm, depois_perm))
        if c.execute("SELECT COUNT(*) FROM utilizadores WHERE papel='admin' AND ativo=1").fetchone()[0] == 0:
            raise ErroHTTP(409, "Tem de existir pelo menos um administrador ativo.")
        if senha:
            c.execute("UPDATE utilizadores SET senha_hash=? WHERE id=?", (hash_senha(senha), uid))
            auditar(c, adm["username"], "repor_senha", "utilizador", uid, old["username"])
        if not ativo or (senha and uid != adm["id"]):
            c.execute("DELETE FROM sessoes WHERE utilizador_id=?", (uid,))
        if difs:
            auditar(c, adm["username"], "alterar", "utilizador", uid, old["username"], json.dumps(difs, ensure_ascii=False))


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.acesso.permissoes import (CFG_SECOES,
    EXTRAS,
    MODULOS,
    _RANK,
    _difs_perm,
    _normalizar_perm,
    _perm_admin,
    _perm_nenhuma,
    _permissoes,
    _rotulos_perm)
from sgq.comum.acesso.manutencao import e_suporte
from sgq.comum.acesso.seguranca import hash_senha, validar_senha
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.constantes import RE_USER
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import _txt, agora
