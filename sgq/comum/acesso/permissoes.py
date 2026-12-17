"""Sistema de permissões: módulos e níveis (nada/ver/editar), extras (ex.: ajustar stock), normalização e cálculo das permissões efetivas de cada utilizador."""

import json


# Módulos com nível de acesso próprio: «nada» (aba escondida), «ver» (só consulta) ou «editar».
MODULOS = {"docs": "Documentos", "req": "Matriz de conformidade", "plan": "Planeamento", "equ": "Execuções, intervenções e matriz", "nor": "Normas e prazos",
           "rmm": "RMM: lista, verificações, plano e etiquetas", "rmmcr": "RMM: critérios de aceitação", "rmmadm": "RMM: administração (alertas, histórico, importação e acessos)",
           "nc": "NC e Ações: registos, causas e ações", "ncfec": "NC e Ações: eficácia, fecho e arquivo", "nccfg": "NC e Ações: configuração (tipos, listas e campos)",
           "eqeq": "Cadastro de equipamentos (planos, fotos e anexos)", "eqtp": "Tipos de intervenção preventiva",
           "eqmt": "Materiais", "equn": "Unidades de medida", "eqrel": "Relatórios de Máquinas", "docrel": "Relatórios da gestão documental",
           "sol": "Soldadura: certificados, EPS, prazos e PDF", "solrel": "Soldadura: relatórios", "soladm": "Soldadura: administração (alertas e Reciclagem)",
           "ge": "Gestão Estratégica: indicadores, dados de base e riscos", "gerev": "Gestão Estratégica: revisão pela gestão", "gerel": "Gestão Estratégica: relatórios",
           "geadm": "Gestão Estratégica: administração (metas, cadastros, avisos e Reciclagem)",
           "orc": "Orçamentação: orçamentos, linhas e documento do cliente", "orccus": "Orçamentação: custos, margens e parâmetros de cálculo",
           "orcadm": "Orçamentação: administração (avisos de validade e Reciclagem)",
           "aut": "Auditorias: programa, constatações, eficácia, documentos, lacunas, roteiro e requisitos", "autrel": "Auditorias: relatórios", "autadm": "Auditorias: administração (avisos, textos e Reciclagem)",
           "dos": "Dossiers: dossiers de qualidade por obra, índice e documentos", "dosadm": "Dossiers: administração (modelo de índice e Reciclagem)"}

EQ_CAD_MODS = {"equip": "eqeq", "tipos": "eqtp", "mat": "eqmt", "un": "equn"}  # cadastros de Máquinas, cada um com o seu nível

# As 3 secções principais do programa (ecrã inicial). Cada utilizador tem acesso a umas e não a outras; cada secção tem os seus
# módulos e opções extra. A secção é DERIVADA dos módulos (acesso a algum módulo dela = acesso à secção), por isso não há coluna nova.
SECOES = {"doc": "Gestão documental", "nc": "Não conformidades e ações", "maq": "Máquinas", "rmm": "RMM", "sol": "Soldadura", "ge": "Gestão Estratégica", "orc": "Orçamentação", "aut": "Auditorias", "dos": "Dossiers"}

SECAO_MODULOS = {"doc": ("docs", "req", "plan", "nor", "docrel"), "maq": ("equ", "eqeq", "eqtp", "eqmt", "equn", "eqrel"), "rmm": ("rmm", "rmmcr", "rmmadm"),
                 "nc": ("nc", "ncfec", "nccfg"), "sol": ("sol", "solrel", "soladm"), "ge": ("ge", "gerev", "gerel", "geadm"), "orc": ("orc", "orccus", "orcadm"), "aut": ("aut", "autrel", "autadm"), "dos": ("dos", "dosadm")}

EQ_LEGADO = {"eqEquipamentos": "eqeq", "eqTipos": "eqtp", "eqMateriais": "eqmt", "eqUnidades": "equn"}  # caixas de uma versão anterior → níveis

SECAO_EXTRAS = {"doc": ("excluirAnexos", "docApagar", "planApagar", "docCriar", "planCriar", "docExportar"), "maq": ("eqApagarInterv", "eqAjustarStock", "eqEditarTempo", "gerirEquipamentos", "eqExportar"), "rmm": ("rmmAnular", "rmmCriar", "rmmExportar"), "nc": ("ncImportar", "ncApagar", "ncCriar", "ncExportar"), "sol": ("solApagar", "solCriar", "solExportar", "solManterValido"), "ge": ("geApagar", "geCriar", "geExportar", "geDadosTodos"), "orc": ("orcApagar", "orcCriar", "orcExportar"), "aut": ("autApagar", "autCriar", "autExportar"), "dos": ("dosApagar", "dosCriar", "dosExportar")}

NIVEIS = ("nada", "ver", "editar")

_RANK = {"nada": 0, "ver": 1, "editar": 2}

EXTRAS = {"excluirAnexos": "Apagar anexos dos documentos", "restaurarCopias": "Restaurar cópias de segurança",
          "gerirEquipamentos": "Gestão completa de Máquinas (todas as permissões de Máquinas e os avisos)",
          "eqApagarInterv": "Máquinas: apagar intervenções já concluídas",
          "eqAjustarStock": "Máquinas: ajustar o stock dos materiais (contagem, inventário e correções)",
          "eqEditarTempo": "Máquinas: indicar ou corrigir o tempo das intervenções (horas e minutos)",
          "rmmAnular": "RMM: anular calibrações concluídas, forçar um padrão fora de validade, remover ficheiros e apagar RMMs",
          "ncImportar": "NC e Ações: importar registos (Excel e programa anterior)",
          "solApagar": "Soldadura: apagar certificados e remover ficheiros (vão para a Reciclagem)",
          "solManterValido": "Soldadura: marcar um certificado para continuar válido mesmo que outro, mais recente, cubra tudo o que ele qualifica",
          "docApagar": "Documentos: apagar documentos (vão para a Reciclagem)",
          "planApagar": "Planeamento: apagar tarefas (vão para a Reciclagem)",
          "ncApagar": "NC e Ações: apagar registos (vão para a Reciclagem)",
          "docCriar": "Documentos: criar documentos novos",
          "planCriar": "Planeamento: criar tarefas novas",
          "ncCriar": "NC e Ações: abrir registos novos",
          "rmmCriar": "RMM: criar RMMs novos",
          "solCriar": "Soldadura: criar certificados novos",
          "docExportar": "Gestão documental: exportar (Excel, relatórios)",
          "eqExportar": "Máquinas: exportar (Excel, relatórios)",
          "ncExportar": "NC e Ações: exportar (Excel, relatórios)",
          "rmmExportar": "RMM: exportar (Excel, PDF das fichas)",
          "solExportar": "Soldadura: exportar (Excel, CSV, PDF das fichas)",
          "geCriar": "Gestão Estratégica: criar riscos e oportunidades novos",
          "geApagar": "Gestão Estratégica: apagar riscos e oportunidades (vão para a Reciclagem)",
          "geExportar": "Gestão Estratégica: exportar (Excel, PDF da revisão pela gestão)",
          "geDadosTodos": "Gestão Estratégica: preencher os dados de base de qualquer responsável (sem esta opção, só os seus)",
          "orcCriar": "Orçamentação: criar orçamentos e revisões novos",
          "orcApagar": "Orçamentação: apagar orçamentos (vão para a Reciclagem)",
          "orcExportar": "Orçamentação: imprimir o documento do cliente e exportar",
          "autCriar": "Auditorias: criar registos novos",
          "autApagar": "Auditorias: apagar registos (vão para a Reciclagem)",
          "autExportar": "Auditorias: exportar as listas",
          "dosCriar": "Dossiers: criar dossiers novos",
          "dosApagar": "Dossiers: apagar dossiers e documentos (vão para a Reciclagem)",
          "dosExportar": "Dossiers: gerar e descarregar o PDF do dossier"}

# «Apagar» separado de «editar»: quem edita um módulo só apaga se tiver esta opção. Contas e perfis anteriores (sem a opção guardada)
# mantêm o que já podiam fazer: quem editava, apagava.
APAGAR_MODS = {"docApagar": "docs", "planApagar": "plan", "ncApagar": "nc",
               "docCriar": "docs", "planCriar": "plan", "ncCriar": "nc", "rmmCriar": "rmm", "solCriar": "sol", "geCriar": "ge", "geApagar": "ge", "orcCriar": "orc", "orcApagar": "orc", "autCriar": "aut", "autApagar": "aut", "dosCriar": "dos", "dosApagar": "dos"}  # (também «criar»: mesma regra)
# «Exportar»: vale com qualquer acesso (até «só consulta») a algum módulo da secção; contas anteriores mantêm o que podiam (quem via, exportava).
EXPORTAR_SECAO = {"docExportar": "doc", "ncExportar": "nc", "eqExportar": "maq", "rmmExportar": "rmm", "solExportar": "sol", "geExportar": "ge", "orcExportar": "orc", "autExportar": "aut", "dosExportar": "dos"}

# Secções de Configurações, cada uma com o seu nível: «nada» (não aparece), «ver» (só consulta) ou «editar».
CFG_SECOES = {"pessoas": "Pessoas", "utilizadores": "Utilizadores (contas e palavras-passe)", "perfis": "Perfis",
              "listas": "Listas", "alertas": "Alertas", "aparencia": "Aparência",
              "auditoria": "Auditoria", "lixeira": "Reciclagem", "copias": "Cópias de segurança", "email": "E-mail (contas e envio)"}

CFG_SO_VER = {"auditoria"}  # a Auditoria só se consulta


def _normalizar_perm(perms):
    """Valida e completa um conjunto de permissões. Sem «modulos» (pedidos antigos) tudo fica em «editar», menos as Normas
    (só «editar» com gerirNormas) e a Matriz (só consulta). Sem «config» (contas antigas) as secções de Configurações
    derivam das opções antigas (acessoConfiguracoes / acessoUtilizadores / acessoAuditoria)."""
    perms = perms if isinstance(perms, dict) else {}
    dado = perms.get("modulos") if isinstance(perms.get("modulos"), dict) else None
    mods = {}
    for k, nome in MODULOS.items():
        if dado is not None:
            v = dado.get(k, "nada")
            if k in EQ_LEGADO.values() and k not in dado:  # contas/perfis antigos: quem geria edita os cadastros, os outros só consultam
                velho = any(perms.get(a) is True for a, m in EQ_LEGADO.items() if m == k)
                v = "editar" if (perms.get("gerirEquipamentos") is True or velho) else ("ver" if dado.get("equ", "nada") != "nada" else "nada")
        elif k == "nor":
            v = "editar" if perms.get("gerirNormas") is True else "ver"
        elif k == "equ" or k in EQ_LEGADO.values():
            v = "ver"
        elif k in ("rmm", "rmmcr", "rmmadm", "nc", "ncfec", "nccfg", "sol", "solrel", "soladm", "ge", "gerev", "gerel", "geadm", "orc", "orccus", "orcadm", "aut", "autrel", "autadm", "dos", "dosadm"):
            v = "nada"  # secção nova: contas antigas não ganham acesso sozinhas
        else:
            v = "editar"
        if v not in NIVEIS:
            raise ValueError("Nível de acesso inválido para «%s»." % nome)
        mods[k] = "ver" if (k == "req" and v == "editar") else v  # a Matriz é só de consulta
    # Relatórios: nível próprio. Contas/perfis anteriores a esta opção mantêm o que já podiam fazer (editar = quem editava os cadastros
    # de que os relatórios dependem; senão só consulta)
    if dado is None or "eqrel" not in dado:
        mods["eqrel"] = "editar" if "editar" in (mods["eqeq"], mods["eqmt"]) else ("ver" if mods["equ"] != "nada" else "nada")
    if dado is None or "docrel" not in dado:
        mods["docrel"] = "editar" if mods["docs"] == "editar" else ("ver" if any(mods[m] != "nada" for m in ("docs", "req", "plan", "nor")) else "nada")
    if not any(mods[m] != "nada" for m in ("docs", "req", "plan", "nor")):
        mods["docrel"] = "nada"  # relatórios sem módulos para ler não fazem sentido (nem dão acesso à secção)
    if mods["rmm"] == "nada":  # sem acesso ao RMM não há critérios nem administração
        mods["rmmcr"] = mods["rmmadm"] = "nada"
    if dado is None or "gerel" not in dado:
        mods["gerel"] = mods["gerev"]  # contas/perfis anteriores à permissão própria dos relatórios: ficam com o que já tinham (era a da revisão pela gestão)
    if mods["sol"] == "nada":  # sem acesso aos certificados não há relatórios nem administração da Soldadura
        mods["solrel"] = mods["soladm"] = "nada"
    if mods["ge"] == "nada":  # sem acesso aos indicadores não há revisão pela gestão nem administração da Gestão Estratégica
        mods["gerev"] = mods["gerel"] = mods["geadm"] = "nada"
    if mods["orc"] == "nada":  # sem acesso aos orçamentos não há custos nem administração da Orçamentação
        mods["orccus"] = mods["orcadm"] = "nada"
    if dado is None or "autrel" not in dado:
        mods["autrel"] = mods["aut"]  # contas/perfis anteriores à permissão própria dos relatórios: ficam com o nível que já tinham nas Auditorias
    if mods["aut"] == "nada":  # sem acesso às auditorias não há relatórios nem administração
        mods["autrel"] = mods["autadm"] = "nada"
    if mods["dos"] == "nada":  # sem acesso aos dossiers não há administração
        mods["dosadm"] = "nada"
    if mods["nc"] == "nada":  # sem acesso aos registos não há eficácia, fecho nem configuração
        mods["ncfec"] = mods["nccfg"] = "nada"
    if mods["equ"] == "nada":  # sem acesso a Máquinas não há cadastros
        for k in EQ_LEGADO.values():
            mods[k] = "nada"
        mods["eqrel"] = "nada"
    # «secoes» (opcional) desligadas à força limpam os módulos dessa secção (um pedido incoerente nunca dá acesso a mais)
    sec_dado = perms.get("secoes") if isinstance(perms.get("secoes"), dict) else {}
    for sk, mk in SECAO_MODULOS.items():
        if sec_dado.get(sk) is False:
            for m in mk:
                mods[m] = "nada"
    cfg_dado = perms.get("config") if isinstance(perms.get("config"), dict) else None
    cfg = {}
    for k, nome in CFG_SECOES.items():
        if cfg_dado is not None:
            v = cfg_dado.get(k, "nada")
            if k == "pessoas" and cfg_dado.get("areas") in NIVEIS and NIVEIS.index(cfg_dado["areas"]) > NIVEIS.index(v if v in NIVEIS else "nada"):
                v = cfg_dado["areas"]  # as antigas «Áreas» agora são Setores (que se gerem com «Pessoas»): mantém-se o nível mais alto dos dois
        elif k in ("pessoas", "listas", "alertas", "aparencia"):
            v = "editar" if perms.get("acessoConfiguracoes") is True else "nada"
        elif k in ("utilizadores", "perfis"):
            v = "ver" if perms.get("acessoUtilizadores") is True else "nada"
        elif k == "auditoria":
            v = "ver" if perms.get("acessoAuditoria") is True else "nada"
        else:
            v = "nada"
        if v not in NIVEIS:
            raise ValueError("Nível de acesso inválido para «%s»." % nome)
        cfg[k] = "ver" if (k in CFG_SO_VER and v == "editar") else v
    out = {"modulos": mods, "config": cfg}
    for k in EXTRAS:
        out[k] = perms.get(k) is True
    if "eqAjustarStock" not in perms:  # contas anteriores: quem editava os materiais podia ajustar o stock
        out["eqAjustarStock"] = mods["eqmt"] == "editar"
    out["gerirNormas"] = mods["nor"] == "editar"
    for k in ("gerirEquipamentos", "eqApagarInterv", "eqAjustarStock", "eqEditarTempo"):
        out[k] = out[k] and mods["equ"] == "editar"
    for k, m in APAGAR_MODS.items():
        if k not in perms:
            out[k] = mods[m] == "editar"  # conta/perfil anterior: quem editava, apagava
        out[k] = out[k] and mods[m] == "editar"
    for k, sk in EXPORTAR_SECAO.items():
        tem = any(mods.get(m, "nada") != "nada" for m in SECAO_MODULOS[sk])
        if k not in perms:
            out[k] = tem  # conta/perfil anterior: quem via, exportava
        out[k] = out[k] and tem
    out["ncImportar"] = out["ncImportar"] and mods["nc"] == "editar"
    out["solApagar"] = out["solApagar"] and mods["sol"] == "editar"
    out["solManterValido"] = out["solManterValido"] and mods["sol"] == "editar"
    out["geDadosTodos"] = out["geDadosTodos"] and mods["ge"] == "editar"
    out["rmmAnular"] = out["rmmAnular"] and mods["rmm"] == "editar"  # só fazem sentido a quem pode editar o módulo
    out["secoes"] = {sk: any(mods[m] != "nada" for m in mk) for sk, mk in SECAO_MODULOS.items()}
    for sk, ex in SECAO_EXTRAS.items():
        if not out["secoes"][sk]:
            for k in ex:
                out[k] = False  # sem acesso à secção não há opções extra dela
    # opções derivadas (a interface e as contas antigas ainda as usam)
    out["acessoUtilizadores"] = cfg["utilizadores"] != "nada" or cfg["perfis"] != "nada"
    out["acessoAuditoria"] = cfg["auditoria"] != "nada"
    out["acessoConfiguracoes"] = any(v != "nada" for v in cfg.values())
    return out


def _perm_admin():
    return _normalizar_perm({"modulos": {k: ("ver" if k == "req" else "editar") for k in MODULOS},
                             "config": {k: ("ver" if k in CFG_SO_VER else "editar") for k in CFG_SECOES}, **{k: True for k in EXTRAS}})


def _perm_nenhuma():
    return _normalizar_perm({"modulos": {k: "nada" for k in MODULOS}, "config": {}})


def _permissoes(c, uid, papel):
    if papel == "admin":
        return _perm_admin()
    r = c.execute("SELECT acesso_utilizadores, acesso_auditoria, excluir_anexos, gerir_normas, acesso_configuracoes, modulos, config, extras "
                  "FROM utilizador_permissoes WHERE utilizador_id=?", (uid,)).fetchone()
    if not r:
        return _perm_nenhuma()
    base = {"acessoUtilizadores": bool(r[0]), "acessoAuditoria": bool(r[1]), "excluirAnexos": bool(r[2]),
            "acessoConfiguracoes": bool(r[4]), "gerirNormas": bool(r[3])}
    for idx, chave in ((5, "modulos"), (6, "config")):
        if r[idx]:
            try:
                base[chave] = json.loads(r[idx])
            except ValueError:
                pass
    if r[7]:
        try:
            base.update({k: v for k, v in json.loads(r[7]).items() if k in EXTRAS or k in EQ_LEGADO})
        except ValueError:
            pass
    return _normalizar_perm(base)  # contas antigas (sem módulos / sem config): derivam das opções antigas


def nivel_modulo(u, mod):
    if u["papel"] == "admin":
        return "ver" if mod == "req" else "editar"
    return ((u.get("permissoes") or {}).get("modulos") or {}).get(mod, "nada")


def nivel_cfg(u, sec):
    """Nível do utilizador numa secção de Configurações."""
    if u["papel"] == "admin":
        return "ver" if sec in CFG_SO_VER else "editar"
    return ((u.get("permissoes") or {}).get("config") or {}).get(sec, "nada")


def _rotulos_perm(p):
    """Permissões em texto legível (rótulo -> valor), para a auditoria mostrar «Documentos: ver → editar»."""
    o = {MODULOS[k]: p["modulos"][k] for k in MODULOS}
    o.update({"Configurações · " + CFG_SECOES[k]: p["config"][k] for k in CFG_SECOES})
    o.update({EXTRAS[k]: "sim" if p[k] else "não" for k in EXTRAS})
    return o


def _difs_perm(antes, depois):
    a, b = _rotulos_perm(antes), _rotulos_perm(depois)
    return {"Permissão · " + k: [a[k], b[k]] for k in a if a[k] != b[k]}
