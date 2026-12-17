"""RMM › Relatórios: dados dos dois pipelines (RMMs e verificações) para o desenhador de relatórios e etiquetas, e os modelos iniciais
(etiqueta «CALIBRADO», plano de verificações e lista de RMMs), criados uma vez para o RMM nunca ficar sem eles."""

from sgq.rmm.dados import listar_equipamentos, txt

PIPES = {
    "rmm_equip": ("RMM", "rmm", [
        ("codigo", "Código", "t"), ("designacao", "Designação", "t"), ("tipo", "Tipo", "t"), ("grupo", "Família", "t"), ("familia", "Grupo", "t"),
        ("marca", "Marca", "t"), ("modelo", "Modelo", "t"), ("n_serie", "Nº de série", "t"), ("detentor", "Detentor", "t"), ("setor", "Setor do detentor", "t"),
        ("localizacao", "Localização", "t"), ("calibracao", "Verificação (interna/externa)", "t"), ("periodicidade", "Periodicidade (meses)", "n"), ("estado", "Estado do RMM", "t"),
        ("estado_cal", "Estado da verificação", "t"), ("ultima", "Última verificação", "d"), ("resultado_ultima", "Resultado da última", "t"), ("proxima", "Próxima verificação", "d"),
        ("mes_proxima", "Mês da próxima (AAAA-MM)", "t"), ("dias", "Dias até à validade", "n"), ("no_plano", "No plano de verificação (Sim/Não)", "t"), ("padrao", "Padrão usado (código)", "t"),
        ("criterio", "Critério de aceitação", "t"), ("e_padrao", "É padrão (Sim/Não)", "t"), ("obs", "Observações", "t"),
        ("cod_qr", "Código QR (valor)", "t"), ("lig_qr", "Ligação ao programa (para o QR abrir a ficha)", "t"), ("cod_barras", "Código de barras (valor)", "t")]),
    "rmm_cal": ("Verificações do RMM", "rmm", [
        ("equipamento", "RMM (código)", "t"), ("designacao", "Designação do RMM", "t"), ("tipo_eq", "Tipo de RMM", "t"), ("grupo", "Família", "t"),
        ("data", "Data da verificação", "d"), ("tipo", "Tipo de verificação", "t"), ("estado", "Estado do registo", "t"), ("resultado", "Resultado", "t"), ("proxima", "Próxima verificação", "d"),
        ("entidade", "Laboratório / entidade", "t"), ("certificado", "Nº do certificado", "t"), ("executante", "Executante", "t"), ("padrao", "Padrão usado", "t"),
        ("criterio", "Critério aplicado", "t"), ("acao", "Ação tomada", "t"), ("impacto", "Análise de impacto", "t"), ("origem", "Origem do registo", "t"), ("obs", "Observações", "t")]),
}
MODULO_PIPES = ("rmm_equip", "rmm_cal")


def dados(c, u, pipe):
    if pipe == "rmm_equip":
        out = []
        for x in listar_equipamentos(c):
            prox = x["proxima"] or ""
            no_plano = bool(x["sujeito"] and x["estado"] == "Ativo" and x["periodicidade"])
            out.append({"id": x["id"], "codigo": x["codigo"], "designacao": x["designacao"], "tipo": x["tipo"], "grupo": x.get("grupo") or "", "familia": x.get("familia") or "",
                        "marca": x["marca"] or "", "modelo": x["modelo"] or "", "n_serie": x["n_serie"] or "", "detentor": x["detentor"] or "", "setor": x["detentor_setor"] or "",
                        "localizacao": x["localizacao"] or "", "calibracao": x["modo"] or "", "periodicidade": x["periodicidade"] or 0, "estado": x["estado"], "estado_cal": x["estado_cal"],
                        "ultima": x["ultima"] or "", "resultado_ultima": x["ultima_resultado"] or "", "proxima": prox, "mes_proxima": prox[:7] if prox else "Sem data",
                        "dias": x["dias"] if x["dias"] is not None else "", "no_plano": "Sim" if no_plano else "Não", "padrao": x["padrao_cod"] or "", "criterio": x["criterio_nome"] or "",
                        "e_padrao": "Sim" if x["e_padrao"] else "Não", "obs": x["obs"] or "", "cod_qr": "SGQ:R:" + x["codigo"], "lig_qr": "#qr=rmm:%d" % x["id"], "cod_barras": x["codigo"]})
        return out
    tipos = {r["id"]: r["nome"] for r in c.execute("SELECT id, nome FROM rmm_tipos")}
    out = []
    for r in c.execute("SELECT k.*, e.codigo AS ecod, e.designacao AS edes, e.tipo_id AS etipo, e.grupo AS egrupo FROM rmm_calibracoes k JOIN rmm_equipamentos e ON e.id=k.equipamento_id ORDER BY k.data DESC, k.id DESC"):
        out.append({"id": r["id"], "equipamento": r["ecod"], "designacao": r["edes"], "tipo_eq": tipos.get(r["etipo"], ""), "grupo": r["egrupo"] or "", "data": r["data"], "tipo": r["tipo"],
                    "estado": r["estado"], "resultado": r["resultado"] or "", "proxima": r["proxima"] or "", "entidade": r["entidade"] or "", "certificado": r["certificado"] or "",
                    "executante": r["executante"] or "", "padrao": r["padrao_cod"] or "", "criterio": r["crit_nome"] or "", "acao": r["acao"] or "", "impacto": r["impacto"] or "",
                    "origem": r["origem"] or "", "obs": r["obs"] or ""})
    return out


# ---------------------------------------------------------------- modelos iniciais
def _it(i, b, t, x, y, w, h, **kw):
    return dict({"id": i, "b": b, "t": t, "x": x, "y": y, "w": w, "h": h, "fs": 11}, **kw)


def _base(**kw):
    bp = {b: {"fundo": "", "linha": b == "det", "zebra": False} for b in ("tit", "cab", "gh", "det", "gf", "res")}
    return dict({"grp": "", "ord": "", "ff": "", "fo": "=", "fv": "", "z": 1, "h": {"tit": 50, "cab": 26, "gh": 30, "det": 24, "gf": 30, "res": 50}, "bp": bp,
                 "et": {"modo": "rolo", "cols": 2, "gx": 2, "gy": 2, "mg": 8}, "it": []}, **kw)


def _modelo_etiqueta():
    d = _base(z=2, ff="estado_cal", fv="Em dia", ord="codigo")
    d["h"]["det"] = 151
    d["et"] = {"modo": "folha", "cols": 3, "gx": 2, "gy": 2, "mg": 8}
    it = [_it(1, "det", "text", 0, 4, 227, 26, text="CALIBRADO", fs=17, bd=True, al="center", fundo="#1f6f43", cor="#ffffff"),
          _it(2, "det", "text", 8, 40, 56, 20, text="Cód.:", fs=11), _it(3, "det", "field", 64, 38, 100, 22, k="codigo", fs=13, bd=True),
          _it(4, "det", "text", 8, 66, 56, 20, text="Data:", fs=11), _it(5, "det", "field", 64, 64, 100, 22, k="ultima", fs=12, fmt="d", bd=True),
          _it(6, "det", "text", 8, 92, 56, 20, text="Próxima:", fs=11), _it(7, "det", "field", 64, 90, 100, 22, k="proxima", fs=12, fmt="d", bd=True),
          _it(8, "det", "qr", 168, 40, 52, 52, k="cod_qr"), _it(9, "det", "field", 8, 122, 211, 20, k="designacao", fs=9)]
    d["it"] = it
    return "Etiqueta de verificação", "rmm_equip", "etiqueta", 60, 40, d


def _modelo_plano():
    d = _base(grp="mes_proxima", ord="proxima", ff="no_plano", fv="Sim")
    d["bp"]["cab"]["fundo"] = "#e3ebef"
    d["bp"]["gh"]["fundo"] = "#f1f5f7"
    d["bp"]["gf"]["linha"] = False
    uw = 1047  # largura útil de uma folha A4 em paisagem (px)
    cols = [("codigo", "Código", 0.09, ""), ("designacao", "RMM", 0.30, ""), ("tipo", "Tipo", 0.15, ""), ("calibracao", "Verificação", 0.09, ""),
            ("detentor", "Detentor", 0.17, ""), ("proxima", "Próxima", 0.10, "d"), ("estado_cal", "Estado", 0.10, "")]
    it, n, x = [], 1, 0
    it.append(_it(n, "tit", "text", 0, 8, 700, 30, text="Plano de verificações", fs=20, bd=True)); n += 1
    it.append(_it(n, "tit", "sys", 800, 14, 247, 20, s="data", al="right")); n += 1
    it.append(_it(n, "gh", "field", 0, 5, 600, 22, k="mes_proxima", fs=13, bd=True)); n += 1
    it.append(_it(n, "gf", "text", 0, 5, 200, 20, text="RMMs neste mês:", fs=10)); n += 1
    it.append(_it(n, "gf", "field", 200, 5, 80, 20, k="codigo", fn="cnt", bd=True, fs=10)); n += 1
    for k, lab, f, fm in cols:
        w = round(uw * f)
        it.append(_it(n, "cab", "text", x, 3, w, 20, text=lab, bd=True)); n += 1
        it.append(_it(n, "det", "field", x, 2, w, 20, k=k, fmt=fm)); n += 1
        x += w
    d["it"] = it
    return "Plano de verificações", "rmm_equip", "a4", 297, 210, d


def _modelo_lista():
    d = _base(ord="codigo")
    d["bp"]["cab"]["fundo"] = "#e3ebef"
    d["bp"]["det"]["zebra"] = True
    uw = 718  # largura útil de uma folha A4 em retrato (px)
    cols = [("codigo", "Código", 0.12, ""), ("designacao", "RMM", 0.38, ""), ("detentor", "Detentor", 0.20, ""), ("proxima", "Validade", 0.14, "d"), ("estado_cal", "Estado", 0.16, "")]
    it, n, x = [], 1, 0
    it.append(_it(n, "tit", "text", 0, 8, 460, 30, text="RMMs de monitorização e medição", fs=18, bd=True)); n += 1
    it.append(_it(n, "tit", "sys", 480, 14, 238, 20, s="data", al="right")); n += 1
    for k, lab, f, fm in cols:
        w = round(uw * f)
        it.append(_it(n, "cab", "text", x, 3, w, 20, text=lab, bd=True)); n += 1
        it.append(_it(n, "det", "field", x, 2, w, 20, k=k, fmt=fm)); n += 1
        x += w
    d["it"] = it
    return "Lista de RMMs", "rmm_equip", "a4", 210, 297, d


def etiqueta_qr(campo_codigo, campo_nome, rotulo, pipe, nome):
    """Modelo inicial «Etiqueta QR»: 60 × 40 mm, QR que abre a ficha no programa (campo «lig_qr»), código e designação. Serve ao RMM e às Máquinas."""
    d = _base(z=2, ord=campo_codigo)
    d["h"]["det"] = 151
    d["et"] = {"modo": "rolo", "cols": 1, "gx": 2, "gy": 2, "mg": 4}
    d["it"] = [_it(1, "det", "qr", 6, 6, 104, 104, k="lig_qr"),
               _it(2, "det", "field", 116, 8, 106, 26, k=campo_codigo, fs=15, bd=True),
               _it(3, "det", "field", 116, 38, 106, 70, k=campo_nome, fs=10),
               _it(4, "det", "text", 6, 120, 215, 22, text=rotulo, fs=9, al="center")]
    return nome, pipe, "etiqueta", 60, 40, d


def _modelo_etiqueta_qr():
    return etiqueta_qr("codigo", "designacao", "Leia o QR com o telemóvel para abrir a ficha", "rmm_equip", "Etiqueta QR do RMM")


def sementes(c):
    """Cria uma vez (por base de dados) os modelos iniciais do RMM. Quem os apagar ou alterar não os volta a ver recriados."""
    from sgq.comum.saidas.relatorios import rel_gravar
    from sgq.rmm.dados import meta_get
    if not meta_get(c, "rmm_rel_sementes_qr"):  # entrega 2026.38.4: etiqueta com o QR que abre a ficha (bases que já tinham os outros modelos recebem só este)
        nome, pipe, tipo, larg, alt, df = _modelo_etiqueta_qr()
        if not c.execute("SELECT 1 FROM eq_relatorios WHERE lower(nome)=lower(?)", (nome,)).fetchone():
            rel_gravar(c, {"username": "sistema"}, None, {"nome": nome, "pipe": pipe, "tipo": tipo, "larg": larg, "alt": alt, "def": df}, "rmm")
        with c:
            _meta(c, "rmm_rel_sementes_qr", "1")
    if meta_get(c, "rmm_rel_sementes"):
        return
    for fn in (_modelo_etiqueta, _modelo_plano, _modelo_lista):
        nome, pipe, tipo, larg, alt, df = fn()
        if c.execute("SELECT 1 FROM eq_relatorios WHERE lower(nome)=lower(?)", (nome,)).fetchone():
            nome += " (RMM)"  # o nome dos relatórios é único em todo o sistema
        if not c.execute("SELECT 1 FROM eq_relatorios WHERE lower(nome)=lower(?)", (nome,)).fetchone():
            rel_gravar(c, {"username": "sistema"}, None, {"nome": nome, "pipe": pipe, "tipo": tipo, "larg": larg, "alt": alt, "def": df}, "rmm")
    with c:
        _meta(c, "rmm_rel_sementes", "1")


from sgq.nucleo.bd_acesso import _meta  # noqa: E402
