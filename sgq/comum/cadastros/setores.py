"""Setores (antes também «áreas»): nome, cor, estado, visibilidade por módulo; criar, editar, apagar e migração dos dados antigos."""

import json
import re
from sgq.nucleo import bd

_COR = re.compile(r"^#[0-9a-fA-F]{6}$")


def migrar_setores(c):
    """O setor das pessoas era texto livre: cada valor distinto passa a ser um setor do cadastro e a pessoa fica ligada a ele (idempotente)."""
    for (nome,) in c.execute("SELECT DISTINCT TRIM(setor) FROM pessoas WHERE setor_id IS NULL AND TRIM(COALESCE(setor,''))<>''").fetchall():
        r = c.execute("SELECT id FROM setores WHERE nome=?", (nome,)).fetchone()
        sid = r[0] if r else c.execute("INSERT INTO setores(nome,ativo,criado_por,criado_em) VALUES(?,1,?,?)", (nome[:60], "(migração)", agora())).lastrowid
        c.execute("UPDATE pessoas SET setor_id=? WHERE setor_id IS NULL AND TRIM(COALESCE(setor,''))=?", (sid, nome))


def unificar_areas(c):
    """As antigas «áreas» passaram a ser setores (uma só lista, com cor): cada área junta-se ao setor com o mesmo nome (ou cria-o) e tudo o que
    apontava para a área (equipamentos, pessoas, tarefas, itens da Reciclagem) passa a apontar para o setor. Corre uma só vez."""
    if c.execute("SELECT 1 FROM meta WHERE chave='unif_area_setor'").fetchone():
        return
    mapa = {}
    for a in c.execute("SELECT * FROM areas ORDER BY id").fetchall():
        r = c.execute("SELECT id, cor FROM setores WHERE lower(nome)=lower(?)", (a["nome"],)).fetchone()
        if r:
            sid = r["id"]
            if not r["cor"] and a["cor"]:
                c.execute("UPDATE setores SET cor=? WHERE id=?", (a["cor"], sid))
        else:
            sid = c.execute("INSERT INTO setores(nome,ativo,cor,criado_por,criado_em) VALUES(?,?,?,?,?)", (a["nome"][:60], a["ativo"], a["cor"], "(migração das áreas)", agora())).lastrowid
        mapa[a["id"]] = sid
        nome_setor = c.execute("SELECT nome FROM setores WHERE id=?", (sid,)).fetchone()["nome"]
        if nome_setor != a["nome"]:
            c.execute("UPDATE tarefas SET area=? WHERE area=?", (nome_setor, a["nome"]))
    for aid, sid in mapa.items():
        c.execute("UPDATE equipamentos SET setor_id=? WHERE area_id=?", (sid, aid))
        c.execute("UPDATE pessoas SET setor_id=?, setor=(SELECT nome FROM setores WHERE id=?) WHERE area_id=? AND setor_id IS NULL", (sid, sid, aid))
    c.execute("UPDATE equipamentos SET area_id=NULL")
    c.execute("UPDATE pessoas SET area_id=NULL")
    for r in c.execute("SELECT id, dados FROM lixeira WHERE entidade='area'").fetchall():  # áreas apagadas que estavam na Reciclagem: passam a ser setores apagados
        c.execute("UPDATE lixeira SET entidade='setor' WHERE id=?", (r["id"],))
    c.execute("INSERT INTO meta(chave,valor) VALUES('unif_area_setor','1') ON CONFLICT(chave) DO NOTHING")


def migrar_setores_exec(c):
    """A escolha «setores que executam» passou das Alertas de Máquinas para cada setor («Visível em Máquinas»): converte a escolha antiga, uma só vez."""
    r = c.execute("SELECT valor FROM meta WHERE chave='equip_cfg'").fetchone()
    if not r:
        return
    try:
        cfg = json.loads(r[0])
    except (ValueError, TypeError):
        return
    if "setoresExec" not in cfg:
        return
    ids = [i for i in cfg.pop("setoresExec") if isinstance(i, int)]
    if ids:
        c.execute("UPDATE setores SET vis_maq=0 WHERE id NOT IN (%s)" % ",".join("?" * len(ids)), tuple(ids))
    c.execute("UPDATE meta SET valor=? WHERE chave='equip_cfg'", (json.dumps(cfg),))


# ---------------------------------------------------------------- setores (Configurações › Setores; usados no cadastro das pessoas)
def listar_setores(c):
    return [{"id": r["id"], "nome": r["nome"], "ativo": bool(r["ativo"]), "pessoas": r["np"], "cor": r["cor"] or "", "emUso": r["nt"], "equip": r["ne"],
             "visDoc": bool(r["vis_doc"]), "visMaq": bool(r["vis_maq"]), "visRmm": bool(r["vis_rmm"]), "visSol": bool(r["vis_sol"]),
             "visEst": bool(r["vis_est"]), "visOrc": bool(r["vis_orc"]), "visAud": bool(r["vis_aud"])} for r in c.execute(
        "SELECT s.id, s.nome, s.ativo, s.cor, s.vis_doc, s.vis_maq, s.vis_rmm, s.vis_sol, s.vis_est, s.vis_orc, s.vis_aud, (SELECT COUNT(*) FROM pessoas p WHERE p.setor_id=s.id) AS np, "
        "(SELECT COUNT(*) FROM tarefas t WHERE t.area=s.nome) AS nt, (SELECT COUNT(*) FROM equipamentos e WHERE e.setor_id=s.id) AS ne FROM setores s ORDER BY lower(s.nome)")]


def _dados_setor(d):
    nome = " ".join(_txt(d.get("nome")).split())
    if not nome:
        raise ValueError("Indique o nome do setor.")
    if len(nome) > 60:
        raise ValueError("O nome do setor pode ter no máximo 60 caracteres.")
    cor = _txt(d.get("cor")).strip()
    if cor and not _COR.match(cor):
        raise ValueError("Cor inválida (use o formato #rrggbb).")
    return nome, 1 if d.get("ativo", True) else 0, [1 if d.get(k, True) else 0 for k in ("visDoc", "visMaq", "visRmm", "visEst", "visOrc", "visAud")] + [1 if d.get("visSol") else 0], cor.lower()  # a Soldadura é opcional: só os setores marcados


# chaves na mesma ordem dos valores devolvidos por _dados_setor (vis)
_VIS_CHAVES = ("visDoc", "visMaq", "visRmm", "visEst", "visOrc", "visAud", "visSol")


def criar_setor(c, u, d):
    nome, ativo, vis, cor = _dados_setor(d)
    try:
        with c:
            sid = c.execute("INSERT INTO setores(nome,ativo,cor,vis_doc,vis_maq,vis_rmm,vis_est,vis_orc,vis_aud,vis_sol,criado_por,criado_em) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                             (nome, ativo, cor or None, vis[0], vis[1], vis[2], vis[3], vis[4], vis[5], vis[6], u["username"], agora())).lastrowid
            auditar(c, u["username"], "criar", "setor", sid, nome, ("cor: " + cor) if cor else None)
            _bump(c)
    except bd.ErroIntegridade:
        raise ErroHTTP(409, "Já existe um setor com esse nome.")
    return sid


def atualizar_setor(c, u, sid, d):
    nome, ativo, vis, cor = _dados_setor(d)
    try:
        with c:
            old = c.execute("SELECT * FROM setores WHERE id=?", (sid,)).fetchone()
            if not old:
                raise ErroHTTP(404, "Setor não encontrado.")
            difs = {}
            if old["nome"] != nome:
                difs["nome"] = [old["nome"], nome]
            if bool(old["ativo"]) != bool(ativo):
                difs["ativo"] = ["Ativo" if old["ativo"] else "Inativo", "Ativo" if ativo else "Inativo"]
            if (old["cor"] or "") != cor:
                difs["cor"] = [old["cor"] or "(cor do sistema)", cor or "(cor do sistema)"]
            if "visSol" not in d:
                vis[6] = old["vis_sol"]  # sem o campo (ecrãs antigos), mantém
            for k, col, rot in (("visDoc", "vis_doc", "Gestão documental"), ("visMaq", "vis_maq", "Máquinas"), ("visRmm", "vis_rmm", "RMM"),
                                 ("visEst", "vis_est", "Gestão Estratégica"), ("visOrc", "vis_orc", "Orçamentação"), ("visAud", "vis_aud", "Auditorias"),
                                 ("visSol", "vis_sol", "Soldadura")):
                novo_v = vis[_VIS_CHAVES.index(k)]
                if bool(old[col]) != bool(novo_v):
                    difs["Visível em " + rot] = ["sim" if old[col] else "não", "sim" if novo_v else "não"]
            if not difs:
                return
            c.execute("UPDATE setores SET nome=?,ativo=?,cor=?,vis_doc=?,vis_maq=?,vis_rmm=?,vis_est=?,vis_orc=?,vis_aud=?,vis_sol=?,alterado_por=?,alterado_em=? WHERE id=?",
                      (nome, ativo, cor or None, vis[0], vis[1], vis[2], vis[3], vis[4], vis[5], vis[6], u["username"], agora(), sid))
            if "nome" in difs:  # as pessoas guardam também o nome do setor (listas, pesquisa, exportações): acompanham a mudança
                c.execute("UPDATE pessoas SET setor=? WHERE setor_id=?", (nome, sid))
                c.execute("UPDATE tarefas SET area=? WHERE area=?", (nome, old["nome"]))  # as tarefas guardam o nome do setor: acompanham a mudança
            auditar(c, u["username"], "alterar", "setor", sid, nome, json.dumps(difs, ensure_ascii=False))
            _bump(c)
    except bd.ErroIntegridade:
        raise ErroHTTP(409, "Já existe um setor com esse nome.")


def apagar_setor(c, u, sid):
    with c:
        old = c.execute("SELECT * FROM setores WHERE id=?", (sid,)).fetchone()
        if not old:
            raise ErroHTTP(404, "Setor não encontrado.")
        n = c.execute("SELECT COUNT(*) FROM tarefas WHERE area=?", (old["nome"],)).fetchone()[0]
        if n:
            raise ErroHTTP(409, "O setor «%s» está em uso em %d tarefa(s). Ponha-o Inativo em vez de o apagar." % (old["nome"], n))
        ne = c.execute("SELECT COUNT(*) FROM equipamentos WHERE setor_id=?", (sid,)).fetchone()[0]
        if ne:
            raise ErroHTTP(409, "O setor «%s» está em uso em %d equipamento(s). Ponha-o Inativo em vez de o apagar." % (old["nome"], ne))
        npes = c.execute("SELECT COUNT(*) FROM pessoas WHERE setor_id=?", (sid,)).fetchone()[0]
        c.execute("UPDATE pessoas SET setor_id=NULL, setor='' WHERE setor_id=?", (sid,))
        _lixo_registo(c, "setor", old, old["nome"], u["username"])
        c.execute("DELETE FROM setores WHERE id=?", (sid,))
        auditar(c, u["username"], "eliminar", "setor", sid, old["nome"], ("%d pessoa(s) ficaram sem setor" % npes) if npes else None)
        _bump(c)


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.documental.normas import _bump
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import _txt, agora
from sgq.comum.registos.lixeira import _lixo_registo
