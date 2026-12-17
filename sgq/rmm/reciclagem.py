"""Reciclagem do RMM: o que se apaga no RMM fica guardado e pode ser restaurado (Administração do RMM › Reciclagem).

Guarda-se uma cópia de tudo o que depende do registo apagado, para voltar tal como estava:
  - RMM apagado: a ficha, a foto, os anexos e os movimentos (de posse);
  - verificação em rascunho apagada: a verificação, as leituras e os anexos;
  - anexo, foto, tipo, família e grupo de RMM (estes quatro usam o mecanismo comum «REGISTOS» de sgq/comum/registos/lixeira.py).
Ao restaurar, o que apontava para algo que entretanto deixou de existir (tipo, detentor, padrão, critério) fica vazio em vez de falhar.
Os dois ecrãs que listam, mostram e restauram são os de Máquinas e da Gestão documental (lixeira.py); aqui só está o que é próprio do RMM."""

from sgq.comum.registos.lixeira import _existe, _guardar_lixo, _id_livre, _inserir, _linha_dict, _lixo_registo, _restaurar_registo
from sgq.nucleo.erros import ErroHTTP

# Tipos de registo do RMM na Reciclagem (a secção «rmm» do filtro)
ENTIDADES = ("rmm_equipamento", "rmm_calibracao", "rmm_ficheiro", "rmm_foto", "rmm_tipo", "rmm_grupo", "rmm_familia", "rmm_criterio")


def _bytes(lista):
    return sum(f.get("tamanho") or 0 for f in lista)


# ---------------------------------------------------------------- guardar (chamado antes de apagar)
def guardar_equipamento(c, eq, quem):
    """RMM apagado: guarda a ficha, a foto, os anexos e os movimentos."""
    eid = eq["id"]
    foto = c.execute("SELECT * FROM rmm_fotos WHERE equipamento_id=?", (eid,)).fetchone()
    fich = [_linha_dict(c, "rmm_ficheiros", f) for f in c.execute("SELECT * FROM rmm_ficheiros WHERE equipamento_id=? ORDER BY id", (eid,)).fetchall()]
    mov = [_linha_dict(c, "rmm_movimentos", m) for m in c.execute("SELECT * FROM rmm_movimentos WHERE equipamento_id=? ORDER BY id", (eid,)).fetchall()]
    dados = {"equip": _linha_dict(c, "rmm_equipamentos", eq), "foto": _linha_dict(c, "rmm_fotos", foto) if foto else None, "ficheiros": fich, "movimentos": mov}
    _guardar_lixo(c, "rmm_equipamento", eid, "%s – %s" % (eq["codigo"], eq["designacao"]), dados,
                  {"ficheiros": len(fich), "bytes": _bytes(fich), "foto": bool(foto)}, quem)


def guardar_calibracao(c, cal, codigo, quem):
    """Verificação em rascunho apagada: guarda-a com as leituras e os anexos."""
    cid = cal["id"]
    leit = [_linha_dict(c, "rmm_leituras", x) for x in c.execute("SELECT * FROM rmm_leituras WHERE calibracao_id=? ORDER BY id", (cid,)).fetchall()]
    fich = [_linha_dict(c, "rmm_ficheiros", f) for f in c.execute("SELECT * FROM rmm_ficheiros WHERE calibracao_id=? ORDER BY id", (cid,)).fetchall()]
    dados = {"cal": _linha_dict(c, "rmm_calibracoes", cal), "leituras": leit, "ficheiros": fich, "equip_ref": codigo}
    _guardar_lixo(c, "rmm_calibracao", cid, "%s · verificação de %s (rascunho)" % (codigo, cal["data"]), dados,
                  {"ficheiros": len(fich), "bytes": _bytes(fich)}, quem)


def guardar_ficheiro(c, f, quem):
    """Anexo de um RMM (ou de uma verificação) retirado."""
    if f["equipamento_id"]:
        e = c.execute("SELECT codigo FROM rmm_equipamentos WHERE id=?", (f["equipamento_id"],)).fetchone()
        pai = e["codigo"] if e else "RMM"
    else:
        e = c.execute("SELECT e.codigo FROM rmm_calibracoes k JOIN rmm_equipamentos e ON e.id=k.equipamento_id WHERE k.id=?", (f["calibracao_id"],)).fetchone()
        pai = "verificação de %s" % (e["codigo"] if e else "RMM")
    _lixo_registo(c, "rmm_ficheiro", f, "%s · %s" % (pai, f["nome"]), quem, {"pai": pai})


def guardar_foto(c, eq, quem):
    """Foto de um RMM retirada (se existir)."""
    foto = c.execute("SELECT * FROM rmm_fotos WHERE equipamento_id=?", (eq["id"],)).fetchone()
    if foto:
        _lixo_registo(c, "rmm_foto", foto, "%s · foto" % eq["codigo"], quem, {"pai": eq["codigo"]})


def guardar_tipo(c, t, quem):
    _lixo_registo(c, "rmm_tipo", c.execute("SELECT * FROM rmm_tipos WHERE id=?", (t["id"],)).fetchone() or t, t["nome"], quem)


def guardar_criterio(c, k, quem, extra):
    """Critério de aceitação apagado. «extra»: RMMs que o usavam, versão anterior reativada e n.º de verificações que o usaram."""
    dados = {"crit": _linha_dict(c, "rmm_criterios", k), "equips": extra.get("equips", []), "prev": extra.get("prev")}
    _guardar_lixo(c, "rmm_criterio", k["id"], "%s · v%s" % (k["nome"], k["versao"]), dados,
                  {"rmms": len(dados["equips"]), "verificacoes": extra.get("usos", 0)}, quem)


def guardar_catalogo(c, tipo, old, titulo, quem, extra=None):
    """Família («grupo») ou grupo («familia») apagados do cadastro de famílias e grupos de RMM (chamado pelo Catalogo)."""
    _lixo_registo(c, "rmm_grupo" if tipo == "grupo" else "rmm_familia", old, titulo, quem, extra)


# ---------------------------------------------------------------- restaurar
def _ou_nulo(c, tabela, valor):
    return valor if valor is not None and _existe(c, tabela, "id", valor) else None


def _restaurar_equipamento(c, d):
    eq = dict(d["equip"])
    if c.execute("SELECT 1 FROM rmm_equipamentos WHERE lower(codigo)=lower(?)", (eq["codigo"],)).fetchone():
        raise ErroHTTP(409, "Já existe um RMM com o código «%s» — não é possível restaurar enquanto existir." % eq["codigo"])
    eq["tipo_id"] = _ou_nulo(c, "rmm_tipos", eq.get("tipo_id"))
    eq["detentor_id"] = _ou_nulo(c, "pessoas", eq.get("detentor_id"))
    eq["padrao_id"] = _ou_nulo(c, "rmm_equipamentos", eq.get("padrao_id"))
    eq["criterio_id"] = _ou_nulo(c, "rmm_criterios", eq.get("criterio_id"))
    livre = _id_livre(c, "rmm_equipamentos", eq.get("id"))
    nid = _inserir(c, "rmm_equipamentos", eq, sem=() if livre else ("id",)).lastrowid or livre
    if d.get("foto"):
        _inserir(c, "rmm_fotos", dict(d["foto"], equipamento_id=nid))
    for f in d.get("ficheiros", []):
        _inserir(c, "rmm_ficheiros", dict(f, equipamento_id=nid, calibracao_id=None), sem=("id",))
    for m in d.get("movimentos", []):
        _inserir(c, "rmm_movimentos", dict(m, equipamento_id=nid), sem=("id",))
    return "%s – %s" % (eq["codigo"], eq["designacao"])


def _restaurar_calibracao(c, d):
    cal = dict(d["cal"])
    if not _existe(c, "rmm_equipamentos", "id", cal.get("equipamento_id")):
        raise ErroHTTP(409, "O RMM desta verificação já não existe. Restaure primeiro o RMM (se também foi apagado) ou crie-o de novo.")
    cal["executante_id"] = _ou_nulo(c, "pessoas", cal.get("executante_id"))
    livre = _id_livre(c, "rmm_calibracoes", cal.get("id"))
    nid = _inserir(c, "rmm_calibracoes", cal, sem=() if livre else ("id",)).lastrowid or livre
    for x in d.get("leituras", []):
        _inserir(c, "rmm_leituras", dict(x, calibracao_id=nid), sem=("id",))
    for f in d.get("ficheiros", []):
        _inserir(c, "rmm_ficheiros", dict(f, calibracao_id=nid, equipamento_id=None), sem=("id",))
    return "%s · verificação de %s" % (d.get("equip_ref") or "", cal["data"])


def _restaurar_ficheiro(c, d):
    f = dict(d["row"])
    if f.get("equipamento_id") and not _existe(c, "rmm_equipamentos", "id", f["equipamento_id"]):
        raise ErroHTTP(409, "O RMM deste anexo já não existe.")
    if f.get("calibracao_id") and not _existe(c, "rmm_calibracoes", "id", f["calibracao_id"]):
        raise ErroHTTP(409, "A verificação deste anexo já não existe.")
    _inserir(c, "rmm_ficheiros", f, sem=("id",))


def _restaurar_criterio(c, d):
    k = dict(d["crit"])
    if c.execute("SELECT 1 FROM rmm_criterios WHERE grupo=? AND versao=?", (k["grupo"], k["versao"])).fetchone():
        raise ErroHTTP(409, "Já existe este critério (mesma versão) — não é possível restaurar.")
    k["tipo_id"] = _ou_nulo(c, "rmm_tipos", k.get("tipo_id"))
    prev = d.get("prev")
    atual = c.execute("SELECT id FROM rmm_criterios WHERE grupo=? AND ativo=1", (k["grupo"],)).fetchone()
    voltar = bool(k.get("ativo")) and prev and atual and atual["id"] == prev["id"]  # a versão anterior foi reativada ao apagar: desfaz-se
    if k.get("ativo") and atual and not voltar:
        k["ativo"] = 0  # já há outra versão atual: este fica no histórico
    livre = _id_livre(c, "rmm_criterios", k.get("id"))
    nid = _inserir(c, "rmm_criterios", k, sem=() if livre else ("id",)).lastrowid or livre
    if voltar:
        c.execute("UPDATE rmm_criterios SET ativo=?, valido_ate=? WHERE id=?", (prev.get("ativo") or 0, prev.get("valido_ate"), prev["id"]))
        c.execute("UPDATE rmm_equipamentos SET criterio_id=? WHERE criterio_id=?", (nid, prev["id"]))
    for eid in d.get("equips", []):
        c.execute("UPDATE rmm_equipamentos SET criterio_id=? WHERE id=? AND criterio_id IS NULL", (nid, eid))
    return "%s · v%s" % (k["nome"], k["versao"])


def restaurar(c, entidade, d, titulo):
    """Volta a pôr no RMM o que está na Reciclagem. Devolve a referência para a auditoria."""
    if entidade == "rmm_equipamento":
        return _restaurar_equipamento(c, d)
    if entidade == "rmm_calibracao":
        return _restaurar_calibracao(c, d)
    if entidade == "rmm_criterio":
        return _restaurar_criterio(c, d)
    if entidade == "rmm_ficheiro":
        _restaurar_ficheiro(c, d)
    else:  # foto, tipo, família e grupo: mecanismo comum
        _restaurar_registo(c, entidade, d, titulo)
    return titulo


def detalhe(entidade, d):
    """Campos mostrados em «Ver» (os registos simples já têm os seus, em REGISTOS)."""
    if entidade == "rmm_equipamento":
        x = d["equip"]
        return (("Código", x.get("codigo")), ("Designação", x.get("designacao")), ("Marca", x.get("marca")), ("Modelo", x.get("modelo")),
                ("N.º de série", x.get("n_serie")), ("Detentor", x.get("detentor")), ("Localização", x.get("localizacao")), ("Estado", x.get("estado")),
                ("Observações", x.get("obs")), ("Foto", "sim" if d.get("foto") else ""), ("Movimentos", len(d.get("movimentos", [])) or ""))
    if entidade == "rmm_criterio":
        x = d["crit"]
        return (("Critério", x.get("nome")), ("Versão", x.get("versao")), ("Limite", ("±%g %s" % (x.get("valor") or 0, x.get("unidade") or "")).strip()),
                ("Regra", x.get("regra")), ("Fonte", x.get("fonte")), ("Notas", x.get("notas")), ("Em vigor desde", x.get("valido_desde")),
                ("RMMs que o usavam", len(d.get("equips", [])) or ""))
    x = d["cal"]
    return (("RMM", d.get("equip_ref")), ("Tipo", x.get("tipo")), ("Data", x.get("data")), ("Estado", x.get("estado")),
            ("Leituras", len(d.get("leituras", [])) or ""), ("Observações", x.get("obs")))
