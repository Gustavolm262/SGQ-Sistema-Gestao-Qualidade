"""Permissões por registo: restringir UM documento ou UMA não conformidade a certos setores e/ou utilizadores.

Regras (iguais para todos os tipos de registo):
- Um registo sem linhas na tabela `acesso_registo` é de acesso normal: quem tem o módulo vê-o.
- Com linhas, só o veem: os administradores, os utilizadores listados e os utilizadores cuja pessoa pertence a um setor listado.
- Quem grava a restrição entra sempre na lista (para não ficar sem acesso ao que acabou de restringir).
- Aplica-se no SERVIDOR (listas, ficheiros, alterações, apagar), não só no ecrã.
"""

from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.auditoria import auditar

# entidade -> (módulo que a edita, consulta que confirma que o registo existe, nome para a Auditoria)
ENTIDADES = {
    "documento": ("docs", "SELECT cod || ' – ' || titulo FROM documentos WHERE id=?", "documento"),
    "nc": ("nc", "SELECT ref FROM nc_registos WHERE ref=?", "nc"),
}


def _setor(c, u):
    if not u.get("pessoaId"):
        return None
    r = c.execute("SELECT setor_id FROM pessoas WHERE id=?", (u["pessoaId"],)).fetchone()
    return r[0] if r else None


def restritos(c, entidade):
    """Os ids de todos os registos com acesso restrito (de qualquer utilizador)."""
    return {r[0] for r in c.execute("SELECT DISTINCT registo FROM acesso_registo WHERE entidade=?", (entidade,))}


def ocultos(c, u, entidade):
    """Os ids dos registos que ESTE utilizador não pode ver (vazio para administradores e quando não há restrições)."""
    if u.get("papel") == "admin":
        return set()
    todos = restritos(c, entidade)
    if not todos:
        return set()
    setor = _setor(c, u)
    permitidos = {r[0] for r in c.execute(
        "SELECT registo FROM acesso_registo WHERE entidade=? AND ((tipo='utilizador' AND ref=?) OR (tipo='setor' AND ref=?))",
        (entidade, u["id"], setor if setor is not None else -1))}
    return todos - permitidos


def exigir(c, u, entidade, registo):
    """403 se o utilizador não pode ver este registo."""
    if str(registo) in ocultos(c, u, entidade):
        raise ErroHTTP(403, "Este registo tem acesso restrito e não está na lista de quem o pode ver. Peça acesso a quem o criou ou a um administrador.")


def exigir_varios(c, u, entidade, registos):
    oc = ocultos(c, u, entidade)
    if oc and any(str(r) in oc for r in registos):
        raise ErroHTTP(403, "Este registo tem acesso restrito e não está na lista de quem o pode ver. Peça acesso a quem o criou ou a um administrador.")


def resumo_acesso(c, u, entidade):
    """Texto estável com o que este utilizador não vê: entra nas «assinaturas» que decidem se um ecrã recarrega (se a restrição mudar, recarrega)."""
    return ",".join(sorted(ocultos(c, u, entidade)))


def ler(c, u, entidade, registo):
    """O que o ecrã «Acesso» precisa: a restrição atual e as opções a escolher."""
    if entidade not in ENTIDADES:
        raise ErroHTTP(400, "Tipo de registo inválido.")
    existe = c.execute(ENTIDADES[entidade][1], (registo,)).fetchone()
    if not existe:
        raise ErroHTTP(404, "Registo não encontrado.")
    exigir(c, u, entidade, registo)
    linhas = c.execute("SELECT tipo, ref FROM acesso_registo WHERE entidade=? AND registo=?", (entidade, registo)).fetchall()
    return {"restrito": bool(linhas),
            "setores": [r["ref"] for r in linhas if r["tipo"] == "setor"],
            "utilizadores": [r["ref"] for r in linhas if r["tipo"] == "utilizador"],
            "opcoesSetores": [{"id": r["id"], "nome": r["nome"]} for r in c.execute("SELECT id, nome FROM setores WHERE ativo=1 ORDER BY lower(nome)")],
            "opcoesUtilizadores": [{"id": r["id"], "nome": r["username"] + ((" — " + r["pnome"]) if r["pnome"] else "")} for r in c.execute(
                "SELECT u.id, u.username, p.nome AS pnome FROM utilizadores u LEFT JOIN pessoas p ON p.id=u.pessoa_id WHERE u.ativo=1 ORDER BY lower(u.username)")]}


def gravar(c, u, entidade, registo, setores, utilizadores):
    """Define a restrição (listas vazias = acesso normal). Quem grava entra sempre na lista."""
    if entidade not in ENTIDADES:
        raise ErroHTTP(400, "Tipo de registo inválido.")
    existe = c.execute(ENTIDADES[entidade][1], (registo,)).fetchone()
    if not existe:
        raise ErroHTTP(404, "Registo não encontrado.")
    exigir(c, u, entidade, registo)
    try:
        sids = sorted({int(x) for x in (setores or [])})
        uids = sorted({int(x) for x in (utilizadores or [])})
    except (TypeError, ValueError):
        raise ErroHTTP(400, "Lista de setores ou utilizadores inválida.")
    if sids and not c.execute("SELECT COUNT(*) FROM setores WHERE id IN (%s)" % ",".join("?" * len(sids)), tuple(sids)).fetchone()[0] == len(sids):
        raise ErroHTTP(400, "Há um setor que já não existe. Atualize a página e escolha de novo.")
    if uids and not c.execute("SELECT COUNT(*) FROM utilizadores WHERE id IN (%s)" % ",".join("?" * len(uids)), tuple(uids)).fetchone()[0] == len(uids):
        raise ErroHTTP(400, "Há um utilizador que já não existe. Atualize a página e escolha de novo.")
    antes = c.execute("SELECT COUNT(*) FROM acesso_registo WHERE entidade=? AND registo=?", (entidade, registo)).fetchone()[0]
    c.execute("DELETE FROM acesso_registo WHERE entidade=? AND registo=?", (entidade, registo))
    if sids or uids:
        if u["id"] not in uids:
            uids.append(u["id"])
        for s in sids:
            c.execute("INSERT INTO acesso_registo(entidade,registo,tipo,ref) VALUES(?,?,?,?)", (entidade, registo, "setor", s))
        for x in uids:
            c.execute("INSERT INTO acesso_registo(entidade,registo,tipo,ref) VALUES(?,?,?,?)", (entidade, registo, "utilizador", x))
    texto = ("restringiu o acesso a %d setor(es) e %d utilizador(es)" % (len(sids), len(uids))) if (sids or uids) else ("tirou a restrição de acesso" if antes else "sem alterações")
    auditar(c, u["username"], "alterar", ENTIDADES[entidade][2], registo, str(existe[0]), "Acesso: " + texto)
    return {"ok": True, "restrito": bool(sids or uids)}
