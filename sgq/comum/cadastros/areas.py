"""Lista de «áreas» para as telas das tarefas e dos equipamentos: as áreas passaram a ser os próprios setores (um só cadastro, em Configurações › Setores)."""


def listar_areas(c):
    """Os setores no formato que as tarefas e os equipamentos usam (id, nome, ativo, cor, em uso e pessoas)."""
    return [{"id": r["id"], "nome": r["nome"], "ativo": bool(r["ativo"]), "cor": r["cor"] or "",
             "emUso": r["n"], "pessoas": r["np"], "visDoc": bool(r["vis_doc"]), "visMaq": bool(r["vis_maq"]), "visRmm": bool(r["vis_rmm"]), "visSol": bool(r["vis_sol"])} for r in c.execute(
        "SELECT s.id, s.nome, s.ativo, s.cor, s.vis_doc, s.vis_maq, s.vis_rmm, s.vis_sol, (SELECT COUNT(*) FROM tarefas t WHERE t.area=s.nome) AS n, "
        "(SELECT COUNT(*) FROM pessoas p WHERE p.setor_id=s.id) AS np FROM setores s ORDER BY lower(s.nome)")]
