"""Soldadura › Reciclagem: o que se apaga (certificados e ficheiros) fica guardado e pode ser restaurado.

· Um certificado apagado leva a sua linha e os ficheiros da sua versão (se era a ÚNICA versão, todos os do certificado).
· Ao restaurar, o certificado volta a ser a versão em vigor do seu grupo (a que vigorava passa a histórico), a menos que já haja uma versão mais recente."""

from sgq.comum.registos.lixeira import _existe, _guardar_lixo, _id_livre, _inserir, _linha_dict, _lixo_registo, _tam_b64
from sgq.nucleo.erros import ErroHTTP

ENTIDADES = ("sol_certificado", "sol_ficheiro", "sol_eps", "sol_imagem")


def guardar_certificado(c, u, row):
    """Guarda na Reciclagem o certificado que vai ser apagado (e os ficheiros, se for a única versão do certificado)."""
    unico = c.execute("SELECT COUNT(*) FROM sol_certificados WHERE grupo=?", (row["grupo"],)).fetchone()[0] == 1
    # única versão: leva todos os ficheiros do certificado; senão, só os desta versão (cada versão tem o seu PDF)
    fich = [_linha_dict(c, "sol_ficheiros", f) for f in c.execute("SELECT * FROM sol_ficheiros WHERE grupo=? ORDER BY id", (row["grupo"],))] if unico else \
           [_linha_dict(c, "sol_ficheiros", f) for f in c.execute("SELECT * FROM sol_ficheiros WHERE cert_id=? ORDER BY id", (row["id"],))]
    imagens = [r[0] for r in c.execute("SELECT imagem_id FROM sol_cert_imagens WHERE grupo=?", (row["grupo"],))] if unico else []
    # certificado inteiro (única versão): leva também as validações e o histórico (senão ficariam soltos na base, a aparecer em «Validações» sem certificado)
    vals = [_linha_dict(c, "sol_validacoes", v) for v in c.execute("SELECT * FROM sol_validacoes WHERE grupo=? ORDER BY id", (row["grupo"],))] if unico else []
    hists = [_linha_dict(c, "sol_historico", h) for h in c.execute("SELECT * FROM sol_historico WHERE grupo=? ORDER BY id", (row["grupo"],))] if unico else []
    dados = {"row": _linha_dict(c, "sol_certificados", row), "ficheiros": fich, "imagens": imagens, "validacoes": vals, "historico": hists}
    for f in fich:
        f["tamanho"] = f.get("tamanho") or _tam_b64(f.get("conteudo"))
    info = {"soldador": row["soldador_nome"], "versao": row["versao"], "ficheiros": len(fich), "bytes": sum(f["tamanho"] or 0 for f in fich), "validacoes": len(vals)}
    _guardar_lixo(c, "sol_certificado", row["id"], "%s – %s" % (row["soldador_nome"], row["codigo"]), dados, info, u["username"])


def guardar_eps(c, u, row):
    """Guarda na Reciclagem a EPS que vai ser apagada (com o anexo: imagem ou PDF)."""
    dados = {"row": _linha_dict(c, "sol_eps", row)}
    info = {"anexo": row["imagem_nome"] or ("sim" if row["imagem"] else ""), "bytes": len(bytes(row["imagem"])) if row["imagem"] else 0}
    _guardar_lixo(c, "sol_eps", row["n"], "EPS %s – %s" % (row["n"], row["titulo"] or ""), dados, info, u["username"])


def restaurar_eps(c, d, titulo):
    row = dict(d["row"])
    if c.execute("SELECT 1 FROM sol_eps WHERE n=?", (row["n"],)).fetchone():
        raise ErroHTTP(409, "Já existe a EPS %s — não é possível restaurar enquanto existir." % row["n"])
    _inserir(c, "sol_eps", row)
    return titulo


def detalhe_eps(d):
    x = d["row"]
    return (("EPS", x.get("n")), ("Título", x.get("titulo")), ("Processos", x.get("processos")), ("Junta", x.get("junta")), ("Posição", x.get("posicao")),
            ("Espessuras", x.get("espessuras")), ("RQPS", x.get("rqps")), ("Versão", x.get("versao")), ("Anexo", x.get("imagem_nome") or ("sim" if x.get("imagem") else "")))


def guardar_imagem(c, u, row):
    """Uma imagem do cadastro de imagens que se apaga (só se nenhum certificado a usa)."""
    _lixo_registo(c, "sol_imagem", row, row["nome"], u["username"])


def guardar_ficheiro(c, u, f, titulo):
    """Um ficheiro anexado que se remove."""
    _lixo_registo(c, "sol_ficheiro", f, titulo, u["username"])


def restaurar(c, d, titulo):
    row = dict(d["row"])
    if c.execute("SELECT 1 FROM sol_certificados WHERE chave=? AND atual=1 AND grupo<>?", (row.get("chave"), row.get("grupo") or 0)).fetchone():
        raise ErroHTTP(409, "Já existe outro certificado com o número «%s» — não é possível restaurar enquanto existir." % row.get("codigo"))
    grupo = row.get("grupo")
    existentes = c.execute("SELECT id, versao, atual FROM sol_certificados WHERE grupo=?", (grupo,)).fetchall() if grupo else []
    mais_novo = any(x["versao"] > row["versao"] for x in existentes)
    if existentes and not mais_novo:
        c.execute("UPDATE sol_certificados SET atual=0 WHERE grupo=?", (grupo,))
    row["atual"] = 0 if mais_novo else 1
    livre = _id_livre(c, "sol_certificados", row.get("id"))
    novo = _inserir(c, "sol_certificados", row, sem=() if livre else ("id",)).lastrowid or livre
    if not existentes:  # certificado inteiro (única versão): o grupo é o próprio id (que pode ter mudado)
        c.execute("UPDATE sol_certificados SET grupo=? WHERE id=?", (novo, novo))
        grupo = novo
    for iid in d.get("imagens", []):  # volta a ligar as imagens do cadastro que ainda existam
        if c.execute("SELECT 1 FROM sol_imagens WHERE id=?", (iid,)).fetchone() and not c.execute("SELECT 1 FROM sol_cert_imagens WHERE grupo=? AND imagem_id=?", (grupo, iid)).fetchone():
            c.execute("INSERT INTO sol_cert_imagens(grupo,imagem_id) VALUES(?,?)", (grupo, iid))
    mapa_val = {}  # número antigo da validação -> número novo (os anexos das validações apontam para ele)
    for v in d.get("validacoes", []):
        livre = _id_livre(c, "sol_validacoes", v.get("id"))
        mapa_val[v.get("id")] = _inserir(c, "sol_validacoes", dict(v, grupo=grupo), sem=() if livre else ("id",)).lastrowid or livre
    for h in d.get("historico", []):
        _inserir(c, "sol_historico", dict(h, grupo=grupo), sem=("id",))
    for f in d.get("ficheiros", []):
        _inserir(c, "sol_ficheiros", dict(f, grupo=grupo, cert_id=novo, val_id=mapa_val.get(f.get("val_id"), f.get("val_id") if not mapa_val else None)), sem=("id",))
    return titulo


def detalhe(d):
    x = d["row"]
    return (("Soldador", "%s (nº %s)" % (x.get("soldador_nome"), x.get("soldador_num"))), ("Certificado", x.get("codigo")), ("Versão", x.get("versao")),
            ("Processo", x.get("processo")), ("Junta", x.get("junta")), ("Posições", x.get("posicoes")), ("Execução", x.get("execucao")), ("Vencimento", x.get("vencimento")),
            ("Última validação", x.get("ult_validacao")), ("Próxima validação", x.get("prox_validacao")), ("Observações", x.get("obs")),
            ("Ficheiros", len(d.get("ficheiros", [])) or ""))
