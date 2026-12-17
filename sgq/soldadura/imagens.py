"""Soldadura › cadastro de imagens: as imagens da qualificação (guardadas uma só vez cada) e a sua ligação aos certificados."""

import json
import os

from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import _meta
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import agora
from sgq.soldadura.base import PASTA, aud, meta_get, txt
from sgq.soldadura.calculo import chave


EXT_IMAGEM = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp")


def e_imagem(nome, mime):
    """Um anexo é «imagem» (ganha miniatura e conta na coluna «Imagem») se o tipo ou a extensão o disserem. SVG fica de fora (não se mostra em linha)."""
    m = (mime or "").lower()
    if m.startswith("image/"):
        return "svg" not in m
    return (nome or "").lower().endswith(EXT_IMAGEM)


# ---------------------------------------------------------------- cadastro de imagens
EXT_MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp", ".bmp": "image/bmp"}


MAX_IMAGEM = 10 * 1048576


def imagens_catalogo(c):
    """O cadastro de imagens (sem o conteúdo), com o nº de certificados que usam cada uma."""
    uso = {r["imagem_id"]: r["n"] for r in c.execute("SELECT imagem_id, COUNT(*) AS n FROM sol_cert_imagens GROUP BY imagem_id")}
    return [{"id": r["id"], "nome": r["nome"], "desc": r["descricao"] or "", "mime": r["mime"] or "", "tamanho": r["tamanho"] or 0, "uso": uso.get(r["id"], 0),
             "por": r["criado_por"] or "", "em": (r["criado_em"] or "")[:10]}
            for r in c.execute("SELECT id, nome, descricao, mime, tamanho, criado_por, criado_em FROM sol_imagens ORDER BY nome, id")]


def _nome_img_livre(c, nome, ignorar=0):
    if c.execute("SELECT 1 FROM sol_imagens WHERE LOWER(nome)=? AND id<>?", (nome.lower(), ignorar)).fetchone():
        raise ErroHTTP(409, "Já existe uma imagem chamada «%s» no cadastro." % nome)


def criar_imagem(c, u, nome, mime, dados, desc=""):
    nome = txt(nome).replace("\\", "/").split("/")[-1][:200]
    if not nome:
        raise ErroHTTP(400, "Indique o nome da imagem.")
    mime = (mime or "").lower()
    if not mime.startswith("image/") or "svg" in mime:
        mime = EXT_MIME.get(os.path.splitext(nome)[1].lower(), "")
    if not mime:
        raise ErroHTTP(400, "Só se aceitam imagens (PNG, JPG, GIF, WebP ou BMP).")
    if not dados:
        raise ErroHTTP(400, "A imagem está vazia.")
    if len(dados) > MAX_IMAGEM:
        raise ErroHTTP(400, "A imagem é grande demais (máximo 10 MB).")
    _nome_img_livre(c, nome)
    iid = c.execute("INSERT INTO sol_imagens(nome,descricao,mime,tamanho,conteudo,criado_por,criado_em) VALUES(?,?,?,?,?,?,?)",
                    (nome, txt(desc)[:300], mime, len(dados), dados, u["username"], agora())).lastrowid
    aud(c, u, "criar", "sol_imagem", iid, nome)
    return next(x for x in imagens_catalogo(c) if x["id"] == iid)


def editar_imagem(c, u, iid, d):
    r = c.execute("SELECT id, nome FROM sol_imagens WHERE id=?", (iid,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Imagem não encontrada.")
    nome = txt(d.get("nome"))[:200]
    if not nome:
        raise ErroHTTP(400, "Indique o nome da imagem.")
    _nome_img_livre(c, nome, iid)
    c.execute("UPDATE sol_imagens SET nome=?, descricao=? WHERE id=?", (nome, txt(d.get("desc"))[:300], iid))
    aud(c, u, "editar", "sol_imagem", iid, nome, {"nome anterior": r["nome"]} if r["nome"] != nome else "")
    return next(x for x in imagens_catalogo(c) if x["id"] == iid)


def apagar_imagem(c, u, iid):
    """Só se apaga uma imagem que nenhum certificado usa (vai para a Reciclagem e pode ser restaurada)."""
    r = c.execute("SELECT * FROM sol_imagens WHERE id=?", (iid,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Imagem não encontrada.")
    n = c.execute("SELECT COUNT(*) FROM sol_cert_imagens WHERE imagem_id=?", (iid,)).fetchone()[0]
    if n:
        raise ErroHTTP(409, "A imagem «%s» está em uso por %d certificado%s. Retire-a desses certificados antes de a apagar." % (r["nome"], n, "" if n == 1 else "s"))
    from sgq.soldadura.reciclagem import guardar_imagem
    guardar_imagem(c, u, r)
    c.execute("DELETE FROM sol_imagens WHERE id=?", (iid,))
    aud(c, u, "apagar", "sol_imagem", iid, r["nome"], "enviada para a Reciclagem")


def definir_imagens(c, grupo, ids):
    """Define as imagens do cadastro ligadas ao certificado (todas as versões). Substitui as ligações anteriores."""
    if ids is None:
        ids = []
    if not isinstance(ids, list):
        raise ErroHTTP(400, "Lista de imagens inválida.")
    novos = sorted({int(x) for x in ids if str(x).strip().isdigit()})
    for iid in novos:
        if not c.execute("SELECT 1 FROM sol_imagens WHERE id=?", (iid,)).fetchone():
            raise ErroHTTP(400, "Uma das imagens escolhidas já não existe no cadastro.")
    c.execute("DELETE FROM sol_cert_imagens WHERE grupo=?", (grupo,))
    for iid in novos:
        c.execute("INSERT INTO sol_cert_imagens(grupo,imagem_id) VALUES(?,?)", (grupo, iid))


def _imagem_cadastro(c, cache, nome, caminho, ag):
    """Id da imagem no cadastro (cria-a, com o conteúdo do ficheiro, se ainda não existir)."""
    r = c.execute("SELECT id FROM sol_imagens WHERE LOWER(nome)=?", (nome.lower(),)).fetchone()
    if r:
        return r["id"]
    if caminho not in cache:
        with open(caminho, "rb") as f:
            cache[caminho] = f.read()
    dados = cache[caminho]
    return c.execute("INSERT INTO sol_imagens(nome,descricao,mime,tamanho,conteudo,criado_por,criado_em) VALUES(?,?,?,?,?,?,?)",
                     (nome, "", EXT_MIME.get(os.path.splitext(nome)[1].lower(), "image/png"), len(dados), dados, "importação inicial", ag)).lastrowid


def migrar_imagens_catalogo(c):
    """Uma só vez (marca «sol_img_catalogo»): as imagens que a importação inicial tinha anexado a cada certificado (cópias, uma por certificado)
    passam para o CADASTRO DE IMAGENS: cada imagem fica uma só vez e os certificados ligam-se a ela. As cópias soltas saem dos anexos."""
    if meta_get(c, "sol_img_catalogo"):
        return 0
    n, ag = 0, agora()
    for f in c.execute("SELECT id, grupo, nome, mime, conteudo FROM sol_ficheiros WHERE criado_por=? ORDER BY id", ("importação inicial",)).fetchall():
        if not e_imagem(f["nome"], f["mime"]):
            continue
        r = c.execute("SELECT id FROM sol_imagens WHERE LOWER(nome)=?", (f["nome"].lower(),)).fetchone()
        if r:
            iid = r["id"]
        else:
            dados = bytes(f["conteudo"])
            iid = c.execute("INSERT INTO sol_imagens(nome,descricao,mime,tamanho,conteudo,criado_por,criado_em) VALUES(?,?,?,?,?,?,?)",
                            (f["nome"], "", f["mime"] or EXT_MIME.get(os.path.splitext(f["nome"])[1].lower(), "image/png"), len(dados), dados, "importação inicial", ag)).lastrowid
        if not c.execute("SELECT 1 FROM sol_cert_imagens WHERE grupo=? AND imagem_id=?", (f["grupo"], iid)).fetchone():
            c.execute("INSERT INTO sol_cert_imagens(grupo,imagem_id) VALUES(?,?)", (f["grupo"], iid))
        c.execute("DELETE FROM sol_ficheiros WHERE id=?", (f["id"],))
        n += 1
    _meta(c, "sol_img_catalogo", "1")
    return n


def ligar_imagens_iniciais(c):
    """Liga, uma única vez (marca «sol_imagens_ligadas» na tabela meta), as imagens da qualificação aos certificados, segundo o mapa
    «imagens/mapa_certificado_imagem.csv» (colunas imagem; certificado; soldador…) e as imagens da mesma pasta. As imagens entram no
    CADASTRO DE IMAGENS (uma vez cada) e os certificados ligam-se a elas. O certificado é achado pelo número; linhas sem número («None»),
    com certificado que não existe ou com imagem em falta são saltadas. Quem retirar uma imagem de um certificado depois não a vê voltar.
    Devolve (ligações feitas, linhas saltadas)."""
    if meta_get(c, "sol_imagens_ligadas"):
        return 0, 0
    pasta = os.path.join(PASTA, "imagens")
    mapa = os.path.join(pasta, "mapa_certificado_imagem.csv")
    if not os.path.isfile(mapa):
        return 0, 0
    import csv
    grupos = {chave(r["codigo"]): r["grupo"] for r in c.execute("SELECT codigo, grupo FROM sol_certificados WHERE atual=1")}
    ligadas = saltadas = 0
    ag = agora()
    cache = {}
    with open(mapa, encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh, delimiter=";"):
            cod, img = (r.get("certificado") or "").strip(), (r.get("imagem") or "").strip()
            g = grupos.get(chave(cod)) if cod and cod.lower() not in ("none", "null", "nan", "-") else None
            caminho = os.path.join(pasta, os.path.basename(img))
            if not g or not img or not os.path.isfile(caminho):
                saltadas += 1
                continue
            iid = _imagem_cadastro(c, cache, os.path.basename(img), caminho, ag)
            if c.execute("SELECT 1 FROM sol_cert_imagens WHERE grupo=? AND imagem_id=?", (g, iid)).fetchone():
                continue
            c.execute("INSERT INTO sol_cert_imagens(grupo,imagem_id) VALUES(?,?)", (g, iid))
            ligadas += 1
    if ligadas:
        auditar(c, "sistema", "importar", "sol_imagem", None, "Cadastro de imagens",
                json.dumps({"ligações às imagens": ligadas, "linhas saltadas": saltadas}, ensure_ascii=False))
    _meta(c, "sol_imagens_ligadas", "1")
    _meta(c, "sol_img_catalogo", "1")
    return ligadas, saltadas
