"""Soldadura: certificados (com versões), EPS, anexos e configuração. Toda a leitura/gravação da base de dados.
O resto vive em ficheiros próprios (base, validacoes, juntar, imagens); este ficheiro junta-os todos, por isso o resto do programa continua a usar «dados.X»."""

import datetime
import hashlib
import json
import os

from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import _meta
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import agora
from sgq.soldadura import calculo
from sgq.soldadura.base import CAMPOS_TXT, LE_PADRAO, LI_PADRAO, ORIGENS, PASTA, ROTULOS, _data, _lista, _numero, aud, hist, historico_cert, meta_get, txt  # noqa: F401
from sgq.soldadura.calculo import chave, pd
from sgq.soldadura.imagens import (EXT_IMAGEM, EXT_MIME, MAX_IMAGEM, _imagem_cadastro, _nome_img_livre, apagar_imagem, criar_imagem, definir_imagens, e_imagem,  # noqa: F401
                                   editar_imagem, imagens_catalogo, ligar_imagens_iniciais, migrar_imagens_catalogo)
from sgq.soldadura.juntar import candidatos_juntar, juntar_certificado, separar_versao  # noqa: F401
from sgq.soldadura.permissoes import pode_manter_valido_sol
from sgq.soldadura.validacoes import (TIPOS_VAL, _val_dict, anular_validacao, gerar_internas, limpar_validacoes_duplicadas, registar_validacao, situacao_validacoes, validacoes, validacoes_iniciais)  # noqa: F401


def limpar_qual(q):
    """Qualificação do certificado (para cruzar com as EPS): só os campos conhecidos, com os tipos certos. Vazio = sem qualificação registada."""
    if not isinstance(q, dict) or not any(q.get(k) not in (None, "", [], False) for k in q):
        return None
    ml = txt(q.get("ml")).lower()
    return {"pr": _lista(q.get("pr")), "tp": _lista(q.get("tp")), "j": [x.upper() for x in _lista(q.get("j"))], "ml": ml if ml in ("ml", "sl") else "",
            "ps": [x.upper() for x in _lista(q.get("ps"))], "pv": txt(q.get("pv")), "tm": _numero(q.get("tm"), "Espessura mínima"),
            "tx": _numero(q.get("tx"), "Espessura máxima"), "dia": txt(q.get("dia")), "tb": bool(q.get("tb")), "ch": bool(q.get("ch")), "op": bool(q.get("op")),
            "eps": sorted({int(x) for x in _lista(q.get("eps")) if txt(x).isdigit()}), "lig": bool(q.get("lig"))}


def _qual_de(s):
    try:
        return json.loads(s) if s else None
    except ValueError:
        return None


def _pessoa_soldador(c, pid, atual=None):
    """A pessoa do cadastro a que o certificado se liga: tem de existir, estar ativa (ou já ser a ligada) e ser de um setor da Soldadura com nº de soldador."""
    p = c.execute("SELECT p.id, p.nome, p.ativo, p.num_soldador, s.vis_sol, s.nome AS setor FROM pessoas p LEFT JOIN setores s ON s.id=p.setor_id WHERE p.id=?", (pid,)).fetchone()
    if not p:
        raise ErroHTTP(400, "Pessoa não encontrada no cadastro.")
    if not p["ativo"] and pid != atual:
        raise ErroHTTP(400, "A pessoa «%s» está inativa." % p["nome"])
    if not p["vis_sol"] and pid != atual:
        raise ErroHTTP(400, "A pessoa «%s» não é de um setor da Soldadura (Configurações › Setores › «Soldadura»)." % p["nome"])
    if not txt(p["num_soldador"]):
        raise ErroHTTP(400, "A pessoa «%s» ainda não tem nº de soldador (Configurações › Pessoas)." % p["nome"])
    return p


def validar(d, c=None, atual_pessoa=None, antigo=None):
    """Valida os dados de um certificado (criar/editar/nova versão) e devolve os campos prontos a gravar.
    Com «pessoa_id» o soldador é uma pessoa do cadastro (o nome e o nº vêm dela). Sem pessoa, o nº que já pertença a uma pessoa liga-se sozinho."""
    d = dict(d)
    f = {}
    f["pessoa_id"] = None
    if c is not None:
        pid = d.get("pessoa_id")
        if pid in (None, "", 0, "0"):
            r = c.execute("SELECT id FROM pessoas WHERE lower(num_soldador)=lower(?)", (txt(d.get("soldador_num")),)).fetchone() if txt(d.get("soldador_num")) else None
            pid = r["id"] if r else None
        if pid:
            try:
                pid = int(pid)
            except (TypeError, ValueError):
                raise ErroHTTP(400, "Pessoa inválida.")
            p = _pessoa_soldador(c, pid, atual_pessoa)
            d["soldador_nome"], d["soldador_num"], f["pessoa_id"] = p["nome"], p["num_soldador"], pid
    f.update({k: txt(d.get(k)) for k in CAMPOS_TXT})
    for k, mx, nome in (("soldador_num", 30, "O número do soldador"), ("soldador_nome", 120, "O nome do soldador"), ("codigo", 60, "O número do certificado"), ("processo", 200, "O processo"),
                        ("junta", 200, "A junta"), ("posicoes", 200, "As posições"), ("obs", 1000, "As observações")):
        if len(f[k]) > mx:
            raise ErroHTTP(400, "%s tem texto a mais (máximo %d caracteres)." % (nome, mx))
    for k, nome in (("soldador_num", "O número do soldador"), ("soldador_nome", "O nome do soldador"), ("codigo", "O número do certificado")):
        if not f[k]:
            raise ErroHTTP(400, "%s é obrigatório." % nome)
    f["execucao"] = _data(d.get("execucao"), "Data de execução do ensaio")
    f["vencimento"] = _data(d.get("vencimento"), "Data de vencimento", True)
    f["ult_validacao"] = _data(d.get("ult_validacao"), "Última validação")
    f["prox_validacao"] = _data(d.get("prox_validacao"), "Próxima validação")
    if f["execucao"] and f["vencimento"] < f["execucao"]:
        raise ErroHTTP(400, "O vencimento não pode ser anterior à data de execução do ensaio.")
    hoje = datetime.date.today().isoformat()
    # datas no futuro só se recusam quando mudam (certificados antigos continuam a poder ser editados)
    for k, nome in (("execucao", "A data de execução do ensaio"), ("ult_validacao", "A data da última validação")):
        if f[k] and f[k] > hoje and (antigo is None or (antigo[k] or "") != f[k]):
            raise ErroHTTP(400, "%s não pode ser no futuro." % nome)
    if f["ult_validacao"] and f["execucao"] and f["ult_validacao"] < f["execucao"] and (antigo is None or (antigo["ult_validacao"] or "") != f["ult_validacao"]):
        raise ErroHTTP(400, "A última validação não pode ser anterior à execução do ensaio.")
    if d.get("qual") not in (None, "", {}, []) and not isinstance(d.get("qual"), dict):
        raise ErroHTTP(400, "A qualificação (gama) está num formato inválido.")
    f["em_prazos"] = 1 if d.get("em_prazos", True) not in (False, 0, "0") else 0
    f["manter_valido"] = 1 if d.get("manter_valido") else 0
    f["chave"] = chave(f["codigo"])
    q = limpar_qual(d.get("qual"))
    f["qual"] = json.dumps(q, ensure_ascii=False) if q else ""
    return f


def _duplicado(c, f, grupo=None):
    r = c.execute("SELECT id, soldador_nome FROM sol_certificados WHERE chave=? AND atual=1 AND grupo<>?", (f["chave"], grupo or 0)).fetchone()
    if r:
        raise ErroHTTP(409, "Já existe um certificado com o número «%s» (de %s)." % (f["codigo"], r["soldador_nome"]))


# ---------------------------------------------------------------- configuração e alertas
def config(c):
    def n(k, p):
        try:
            return max(0, int(meta_get(c, k, str(p))))
        except ValueError:
            return p
    try:
        dest = [int(x) for x in json.loads(meta_get(c, "sol_dest", "[]") or "[]")]
    except (ValueError, TypeError):
        dest = []
    return {"avisoExterno": n("sol_aviso_ext", LE_PADRAO), "avisoInterno": n("sol_aviso_int", LI_PADRAO), "alertasAtivos": meta_get(c, "sol_alertas", "1") == "1",
            "ultimoAlerta": meta_get(c, "sol_alerta_dia", ""), "destinatariosIds": dest,
            "avisarVencidas": meta_get(c, "sol_av_venc", "1") == "1", "avisarPorVencer": meta_get(c, "sol_av_breve", "1") == "1", "avisarEmDia": meta_get(c, "sol_av_ok", "1") == "1",
            "pessoas": [{"id": r["id"], "nome": r["nome"]} for r in c.execute("SELECT id, nome FROM pessoas WHERE ativo=1 ORDER BY nome")]}



def guardar_config(c, u, d):
    try:
        le, li = int(d.get("avisoExterno")), int(d.get("avisoInterno"))
    except (TypeError, ValueError):
        raise ErroHTTP(400, "Os dias de aviso têm de ser números inteiros.")
    if not (0 <= le <= 730 and 0 <= li <= 365):
        raise ErroHTTP(400, "Dias de aviso fora do limite (externo até 730, interno até 365).")
    _meta(c, "sol_aviso_ext", str(le))
    _meta(c, "sol_aviso_int", str(li))
    _meta(c, "sol_alertas", "1" if d.get("alertasAtivos", True) else "0")
    for chave_, k in (("avisarVencidas", "sol_av_venc"), ("avisarPorVencer", "sol_av_breve"), ("avisarEmDia", "sol_av_ok")):
        if chave_ in d:
            _meta(c, k, "1" if d.get(chave_) not in (False, 0, "0", None) else "0")
    if "destinatariosIds" in d:
        ids = sorted({int(x) for x in (d.get("destinatariosIds") or []) if str(x).isdigit()})
        _meta(c, "sol_dest", json.dumps(ids))
    aud(c, u, "alterar", "sol_config", None, "alertas", {"avisoExterno": le, "avisoInterno": li, "alertas": bool(d.get("alertasAtivos", True)),
                                                         "vencidas": d.get("avisarVencidas"), "porVencer": d.get("avisarPorVencer"), "emDia": d.get("avisarEmDia")})


# ---------------------------------------------------------------- leitura
def _linha_cert(r, n_fich=0):
    return {"id": r["id"], "grupo": r["grupo"], "versao": r["versao"], "num": r["soldador_num"], "nome": r["soldador_nome"], "codigo": r["codigo"],
            "processo": r["processo"] or "", "junta": r["junta"] or "", "posicoes": r["posicoes"] or "", "execucao": r["execucao"] or "", "vencimento": r["vencimento"] or "",
            "ult": r["ult_validacao"] or "", "prox": r["prox_validacao"] or "", "obs": r["obs"] or "", "pessoaId": r["pessoa_id"], "prazos": 1 if r["em_prazos"] else 0, "origem": r["origem"] or "",
            "qual": _qual_de(r["qual"]), "nfich": n_fich, "manterValido": bool(r["manter_valido"])}


def certificados_atuais(c):
    nf = {r["cert_id"]: r["n"] for r in c.execute("SELECT cert_id, COUNT(*) AS n FROM sol_ficheiros WHERE outro=0 GROUP BY cert_id")}  # PDF/imagens de cada VERSÃO
    nv = {r["grupo"]: r["n"] for r in c.execute("SELECT grupo, COUNT(*) AS n FROM sol_certificados GROUP BY grupo")}
    # imagens do cadastro ligadas ao certificado (coluna «Imagem» e filtro das listas): só os números e nomes, nunca o conteúdo
    imgs = {}
    for r in c.execute("SELECT ci.grupo, i.id, i.nome FROM sol_cert_imagens ci JOIN sol_imagens i ON i.id=ci.imagem_id ORDER BY i.nome, i.id"):
        imgs.setdefault(r["grupo"], []).append({"id": r["id"], "nome": r["nome"]})
    prev = {r["grupo"] for r in c.execute("SELECT DISTINCT grupo FROM sol_validacoes WHERE tipo='int' AND prevista=1 AND anulada=0")}  # tem validações internas previstas por confirmar
    out = []
    for r in c.execute("SELECT * FROM sol_certificados WHERE atual=1 ORDER BY soldador_nome, codigo"):
        x = _linha_cert(r, nf.get(r["id"], 0))
        x["prev"] = r["grupo"] in prev
        x["nversoes"] = nv.get(r["grupo"], 1)
        x["imgs"] = imgs.get(r["grupo"], [])
        x["nimg"] = len(x["imgs"])
        out.append(x)
    return out


def lista_eps(c, com_imagem=False):
    out = []
    for r in c.execute("SELECT n, titulo, processos, junta, posicao, espessuras, rqps, multipasse, especial, versao, tm, tx, mime, imagem_nome, "
                       "CASE WHEN imagem IS NULL THEN 0 ELSE 1 END AS tem FROM sol_eps ORDER BY n"):
        out.append({"img": bool(r["tem"]), "mime": r["mime"] or "", "arq": r["imagem_nome"] or "", "n": r["n"], "t": r["titulo"] or "", "pr": [x for x in (r["processos"] or "").split(",") if x], "j": r["junta"] or "", "p": r["posicao"] or "",
                    "th": r["espessuras"] or "", "q": r["rqps"] or "", "m": bool(r["multipasse"]), "sp": r["especial"] or "", "v": r["versao"] or "",
                    "tm": r["tm"] if r["tm"] is not None else 0, "tx": r["tx"]})
    return out


JUNTAS = ("BW", "FW", "STUD")


ESPECIAIS = ("", "tub", "chs", "car", "rob", "rep", "saw")


def guardar_eps(c, u, n, d):
    """Cria (n=None) ou altera uma EPS. O nº identifica a EPS nos certificados («eps» da qualificação), por isso não se muda depois de criada."""
    novo = n is None
    if novo:
        try:
            n = int(txt(d.get("n")))
        except ValueError:
            raise ErroHTTP(400, "O nº da EPS é obrigatório (um número inteiro).")
        if n < 1:
            raise ErroHTTP(400, "O nº da EPS tem de ser maior que zero.")
        if c.execute("SELECT 1 FROM sol_eps WHERE n=?", (n,)).fetchone():
            raise ErroHTTP(409, "Já existe a EPS %d." % n)
    elif not c.execute("SELECT 1 FROM sol_eps WHERE n=?", (n,)).fetchone():
        raise ErroHTTP(404, "EPS não encontrada.")
    titulo = txt(d.get("t"))
    if not titulo:
        raise ErroHTTP(400, "O nome da EPS é obrigatório.")
    pr = _lista(d.get("pr"))
    if not pr:
        raise ErroHTTP(400, "Indique pelo menos um processo (ex.: 135 ou 138).")
    junta = txt(d.get("j")).upper()
    if junta not in JUNTAS:
        raise ErroHTTP(400, "Junta inválida (use BW, FW ou STUD).")
    pos = txt(d.get("p"))
    pos = "all" if pos.lower() in ("all", "todas") else pos.upper()
    if not pos:
        raise ErroHTTP(400, "A posição é obrigatória («all» para todas, ou por exemplo PA).")
    esp = txt(d.get("sp"))
    if esp not in ESPECIAIS:
        raise ErroHTTP(400, "Tipo especial inválido.")
    tm, tx = _numero(d.get("tm"), "Espessura mínima"), _numero(d.get("tx"), "Espessura máxima")
    if tm is None:
        raise ErroHTTP(400, "A espessura mínima é obrigatória.")
    if tx is not None and tx < tm:
        raise ErroHTTP(400, "A espessura máxima não pode ser menor que a mínima.")
    val = (titulo, ",".join(pr), junta, pos, txt(d.get("th")), txt(d.get("q")), 1 if d.get("m") else 0, esp, txt(d.get("v")), tm, tx)
    if novo:
        c.execute("INSERT INTO sol_eps(titulo,processos,junta,posicao,espessuras,rqps,multipasse,especial,versao,tm,tx,n) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", val + (n,))
    else:
        c.execute("UPDATE sol_eps SET titulo=?,processos=?,junta=?,posicao=?,espessuras=?,rqps=?,multipasse=?,especial=?,versao=?,tm=?,tx=? WHERE n=?", val + (n,))
    aud(c, u, "criar" if novo else "editar", "sol_eps", n, "EPS %d – %s" % (n, titulo))
    return n


def anexar_eps(c, u, n, nome, mime, dados):
    """Troca o anexo (PDF ou imagem da folha) de uma EPS."""
    r = c.execute("SELECT titulo FROM sol_eps WHERE n=?", (n,)).fetchone()
    if not r:
        raise ErroHTTP(404, "EPS não encontrada.")
    mime = tipo_anexo(nome, dados)
    if not (mime == "application/pdf" or mime.startswith("image/")):
        raise ErroHTTP(400, "Só se aceitam PDF ou imagens (JPG, PNG…).")
    c.execute("UPDATE sol_eps SET imagem=?, mime=?, imagem_nome=? WHERE n=?", (dados, mime, nome, n))
    aud(c, u, "anexar", "sol_eps", n, "EPS %d – %s" % (n, r["titulo"]), nome)


def _ref(v):
    return pd(v) or datetime.date.today()


def tudo(c, ref=None, le=None, li=None):
    """Tudo o que o ecrã precisa, calculado para a data de referência e os dias de aviso pedidos (por omissão, os guardados na configuração)."""
    cfg = config(c)
    le = cfg["avisoExterno"] if le is None else le
    li = cfg["avisoInterno"] if li is None else li
    r = _ref(ref)
    certs = certificados_atuais(c)
    eps = lista_eps(c)
    calc, hab = calculo.calcular(certs, eps, r, le, li)
    kp = {"ee": 0, "es": 0, "ie": 0, "is": 0}
    for x in calc:
        if not x["prazos"]:
            continue
        kp["ee"] += x["se"] == 0
        kp["es"] += x["se"] == 1
        kp["ie"] += x["si"] == 0 and x["se"] != 0
        kp["is"] += x["si"] == 1 and x["se"] != 0
    notas = [{"titulo": n["titulo"], "itens": [i for i in n["texto"].split("\n") if i]} for n in c.execute("SELECT titulo, texto FROM sol_notas ORDER BY ordem, id")]
    for e in eps:
        e["hab"] = [[cid, q] for cid, q in hab.get(e["n"], [])]
    return {"ref": r.isoformat(), "le": le, "li": li, "config": cfg, "certs": calc, "kpis": {k: int(v) for k, v in kp.items()}, "eps": eps, "notas": notas,
            "pessoas": len({x["num"] for x in calc}), "vals": validacoes(c), "imagens": imagens_catalogo(c)}


def historico(c, grupo):
    return [dict(_linha_cert(r), atual=bool(r["atual"]), notas=r["notas_versao"] or "", por=r["alterado_por"] or r["criado_por"] or "", em=r["alterado_em"] or r["criado_em"] or "")
            for r in c.execute("SELECT * FROM sol_certificados WHERE grupo=? ORDER BY versao DESC", (grupo,))]


MAX_ANEXO = 25 * 1048576   # por ficheiro
MAX_ANEXOS_CERT = 60       # por certificado (todas as versões)
_MAGIA = ((b"%PDF-", "application/pdf"), (b"\xff\xd8\xff", "image/jpeg"), (b"\x89PNG\r\n\x1a\n", "image/png"), (b"GIF8", "image/gif"), (b"BM", "image/bmp"))


def tipo_anexo(nome, dados, outro=False):
    """Confere pelo CONTEÚDO (não pelo que o navegador diz) se o ficheiro é PDF ou imagem; em «outros anexos» aceita também Word, Excel e PowerPoint.
    Devolve o tipo certo ou recusa (400). Impede, por exemplo, programas (.exe) ou páginas (.html) dentro da base de dados."""
    if not dados:
        raise ErroHTTP(400, "O ficheiro está vazio.")
    if len(dados) > MAX_ANEXO:
        raise ErroHTTP(400, "O ficheiro é grande demais (máximo %d MB). Reduza-o ou divida-o." % (MAX_ANEXO // 1048576))
    for m, t in _MAGIA:
        if dados[:len(m)] == m and (t != "image/bmp" or (nome or "").lower().endswith(".bmp")):
            return t
    if dados[:4] == b"RIFF" and dados[8:12] == b"WEBP":
        return "image/webp"
    ext = os.path.splitext(nome or "")[1].lower()
    if outro and dados[:4] == b"PK\x03\x04" and ext in (".docx", ".xlsx", ".pptx"):
        return "application/vnd.openxmlformats-officedocument"
    if outro and dados[:4] == b"\xd0\xcf\x11\xe0" and ext in (".doc", ".xls", ".ppt"):
        return "application/msword" if ext == ".doc" else "application/vnd.ms-excel" if ext == ".xls" else "application/vnd.ms-powerpoint"
    raise ErroHTTP(400, "Só se aceitam PDF e imagens (JPG, PNG, GIF, WebP) e, em «Outros anexos», também Word, Excel e PowerPoint. Este ficheiro não é de nenhum desses tipos.")


def _versao(r):
    """Impressão digital do que se edita no certificado: se mudou desde que a ficha foi aberta, a gravação é recusada (409) para não apagar a alteração de outra pessoa."""
    chaves = ("soldador_num", "soldador_nome", "codigo", "processo", "junta", "posicoes", "execucao", "vencimento", "ult_validacao", "prox_validacao", "obs", "em_prazos", "qual", "pessoa_id")
    return hashlib.sha1("|".join("%s" % (r[k] if r[k] is not None else "") for k in chaves).encode("utf-8")).hexdigest()[:16]


def _confirmar_versao(old, d):
    v = txt(d.get("versao"))
    if v and v != _versao(old):
        raise ErroHTTP(409, "Este certificado foi alterado por outra pessoa (ou por uma validação) depois de abrir a ficha. Foi recarregado: confirme o que escreveu e repita.")


def obter(c, cid):
    r = c.execute("SELECT * FROM sol_certificados WHERE id=?", (cid,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Certificado não encontrado.")
    x = _linha_cert(r)
    x.update(versaoReg=_versao(r), historico=historico_cert(c, r["grupo"]), atual=bool(r["atual"]), notas=r["notas_versao"] or "", ficheiros=ficheiros(c, r["grupo"]), versoes=historico(c, r["grupo"]), validacoes=validacoes(c, r["grupo"]),
             imagens=[{"id": i["id"], "nome": i["nome"]} for i in c.execute("SELECT i.id, i.nome FROM sol_cert_imagens ci JOIN sol_imagens i ON i.id=ci.imagem_id WHERE ci.grupo=? ORDER BY i.nome", (r["grupo"],))])
    return x


def ficheiros(c, grupo):
    """Todos os ficheiros do certificado (de todas as versões); «certId» diz a que versão pertence cada um."""
    return [{"id": f["id"], "certId": f["cert_id"], "valId": f["val_id"], "nome": f["nome"], "mime": f["mime"] or "", "tamanho": f["tamanho"] or 0, "por": f["criado_por"] or "", "em": f["criado_em"] or "", "outro": bool(f["outro"])}
            for f in c.execute("SELECT id, cert_id, val_id, outro, nome, mime, tamanho, criado_por, criado_em FROM sol_ficheiros WHERE grupo=? ORDER BY id DESC", (grupo,))]


def ficheiros_por_versao(c):
    """Uma só vez (marca «sol_fich_versao»): liga cada ficheiro antigo à VERSÃO a que pertence. Antes, os ficheiros eram do certificado inteiro (todas as
    versões); agora cada versão guarda o seu PDF. Cada ficheiro vai para a versão mais recente que já existia quando foi anexado (senão, a em vigor)."""
    if meta_get(c, "sol_fich_versao"):
        return 0
    n = 0
    for f in c.execute("SELECT id, grupo, criado_em FROM sol_ficheiros WHERE cert_id IS NULL").fetchall():
        vs = c.execute("SELECT id, versao, atual, criado_em FROM sol_certificados WHERE grupo=? ORDER BY versao", (f["grupo"],)).fetchall()
        if not vs:
            continue
        alvo = next((v for v in vs if v["atual"]), vs[-1])
        if len(vs) > 1 and f["criado_em"]:
            ant = [v for v in vs if (v["criado_em"] or "") <= f["criado_em"]]
            alvo = ant[-1] if ant else vs[0]
        c.execute("UPDATE sol_ficheiros SET cert_id=? WHERE id=?", (alvo["id"], f["id"]))
        n += 1
    _meta(c, "sol_fich_versao", "1")
    return n


# ---------------------------------------------------------------- escrita
def _campos_sql(f):
    ks = list(CAMPOS_TXT) + ["execucao", "vencimento", "ult_validacao", "prox_validacao", "em_prazos", "manter_valido", "chave", "qual", "pessoa_id"]
    return ks, [f[k] for k in ks]


def criar(c, u, d):
    if not pode_manter_valido_sol(u):
        d = dict(d, manter_valido=False)
    f = validar(d, c)
    _duplicado(c, f)
    ks, vs = _campos_sql(f)
    agora_ = agora()
    cid = c.execute("INSERT INTO sol_certificados(%s,grupo,versao,atual,origem,criado_por,criado_em) VALUES(%s,0,1,1,'manual',?,?)" % (",".join(ks), ",".join("?" * len(ks))),
                    tuple(vs) + (u["username"], agora_)).lastrowid
    c.execute("UPDATE sol_certificados SET grupo=? WHERE id=?", (cid, cid))
    if "imagens" in d:
        definir_imagens(c, cid, d.get("imagens"))
    gerar_internas(c, u, cid)  # validações internas de 6 em 6 meses a partir da execução do ensaio (as futuras ficam «previstas»)
    aud(c, u, "criar", "sol_certificado", cid, "%s – %s" % (f["soldador_nome"], f["codigo"]))
    hist(c, u, cid, "Criado", motivo="%s – %s" % (f["soldador_nome"], f["codigo"]))
    return cid


def _atual(c, cid):
    r = c.execute("SELECT * FROM sol_certificados WHERE id=?", (cid,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Certificado não encontrado.")
    if not r["atual"]:
        raise ErroHTTP(409, "Esta é uma versão anterior (só de consulta). Edite a versão em vigor.")
    return r


def editar(c, u, cid, d):
    """Corrige a versão em vigor (engano de escrita, dado em falta). Para uma renovação ou mudança com valor de certificado use «Nova versão»."""
    old = _atual(c, cid)
    _confirmar_versao(old, d)
    if not pode_manter_valido_sol(u):
        d = dict(d, manter_valido=old["manter_valido"])
    f = validar(d, c, old["pessoa_id"], old)
    _duplicado(c, f, old["grupo"])
    ks, vs = _campos_sql(f)
    c.execute("UPDATE sol_certificados SET %s, alterado_por=?, alterado_em=? WHERE id=?" % ",".join("%s=?" % k for k in ks), tuple(vs) + (u["username"], agora(), cid))
    for k in ks:
        if k not in ("chave", "pessoa_id") and "%s" % (old[k] if old[k] is not None else "") != "%s" % (f[k] if f[k] is not None else ""):
            hist(c, u, old["grupo"], "Alterado", ROTULOS.get(k, k), "Sim" if k in ("em_prazos", "manter_valido") and old[k] else "Não" if k in ("em_prazos", "manter_valido") else (old[k] or "") if k != "qual" else "(gama)",
                 "Sim" if k in ("em_prazos", "manter_valido") and f[k] else "Não" if k in ("em_prazos", "manter_valido") else (f[k] or "") if k != "qual" else "(gama alterada)")
    if "imagens" in d:
        definir_imagens(c, old["grupo"], d.get("imagens"))
    # execução mudou, ou ainda não há validações internas: gera (ou refaz) as internas de 6 em 6 meses (só se a «última validação» estiver vazia)
    sem_int = not c.execute("SELECT 1 FROM sol_validacoes WHERE grupo=? AND tipo='int' AND anulada=0", (old["grupo"],)).fetchone()
    gerar_internas(c, u, cid, refazer=(old["execucao"] or "") != (f["execucao"] or "")) if ((old["execucao"] or "") != (f["execucao"] or "") or sem_int) else None
    mud = [k for k in ks if k != "chave" and (old[k] or "") != (f[k] or "")]
    aud(c, u, "alterar", "sol_certificado", cid, "%s – %s" % (f["soldador_nome"], f["codigo"]), {"alterado": {k: [old[k], f[k]] for k in mud if k != "qual"} | ({"qual": "alterada"} if "qual" in mud else {})})


def nova_versao(c, u, cid, d):
    """Guarda uma versão nova do certificado (renovação, revalidação, alteração de gama). A anterior passa a histórico (só de consulta)."""
    old = _atual(c, cid)
    _confirmar_versao(old, d)
    notas = txt(d.get("notas_versao"))
    if not notas:
        raise ErroHTTP(400, "Indique o motivo da nova versão (por exemplo, «Revalidação de 2026-11-30»).")
    if not pode_manter_valido_sol(u):
        d = dict(d, manter_valido=old["manter_valido"])
    f = validar(d, c, old["pessoa_id"], old)
    _duplicado(c, f, old["grupo"])
    ks, vs = _campos_sql(f)
    ver = c.execute("SELECT MAX(versao) FROM sol_certificados WHERE grupo=?", (old["grupo"],)).fetchone()[0] + 1
    c.execute("UPDATE sol_certificados SET atual=0 WHERE grupo=?", (old["grupo"],))
    nid = c.execute("INSERT INTO sol_certificados(%s,grupo,versao,atual,origem,notas_versao,criado_por,criado_em) VALUES(%s,?,?,1,?,?,?,?)" % (",".join(ks), ",".join("?" * len(ks))),
                    tuple(vs) + (old["grupo"], ver, old["origem"] or "manual", notas, u["username"], agora())).lastrowid
    if "imagens" in d:
        definir_imagens(c, old["grupo"], d.get("imagens"))
    gerar_internas(c, u, nid)
    aud(c, u, "nova versão", "sol_certificado", nid, "%s – %s" % (f["soldador_nome"], f["codigo"]), {"versao": ver, "motivo": notas})
    hist(c, u, old["grupo"], "Nova versão", "Versão", old["versao"], ver, notas)
    return nid


# ---------------------------------------------------------------- apagar (Reciclagem)
def impacto(c, cid):
    r = c.execute("SELECT * FROM sol_certificados WHERE id=?", (cid,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Certificado não encontrado.")
    nv = c.execute("SELECT COUNT(*) FROM sol_certificados WHERE grupo=?", (r["grupo"],)).fetchone()[0]
    nf = c.execute("SELECT COUNT(*) FROM sol_ficheiros WHERE grupo=?" if nv == 1 else "SELECT COUNT(*) FROM sol_ficheiros WHERE cert_id=?", (r["grupo"] if nv == 1 else cid,)).fetchone()[0]
    motivos = []
    if not r["atual"]:
        motivos.append("É uma versão anterior: só se pode apagar a versão em vigor.")
    if nv > 1:
        motivos.append("Tem %d versões. Ao apagar a versão em vigor, a anterior volta a vigorar." % nv)
    if nf:
        motivos.append("Tem %d ficheiro%s anexado%s, que irá%s para a Reciclagem junto com %s." % (nf, "" if nf == 1 else "s", "" if nf == 1 else "s", "" if nf == 1 else "o", "o certificado" if nv == 1 else "esta versão"))
    return {"id": cid, "codigo": r["codigo"], "nome": r["soldador_nome"], "atual": bool(r["atual"]), "versoes": nv, "ficheiros": nf, "motivos": motivos,
            "pedeReferencia": nv > 1 or nf > 0}


def restaurar_versao(c, u, cid):
    """Faz de uma versão anterior a versão em vigor. As versões mais recentes (posteriores a ela) vão para a Reciclagem,
    de onde se podem recuperar; os ficheiros anexados pertencem ao certificado (grupo) e ficam como estão."""
    from sgq.soldadura.reciclagem import guardar_certificado
    r = c.execute("SELECT * FROM sol_certificados WHERE id=?", (cid,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Certificado não encontrado.")
    if r["atual"]:
        raise ErroHTTP(409, "Esta já é a versão em vigor.")
    mais_novas = c.execute("SELECT * FROM sol_certificados WHERE grupo=? AND versao>? ORDER BY versao DESC", (r["grupo"], r["versao"])).fetchall()
    for n in mais_novas:
        guardar_certificado(c, u, n)
        c.execute("DELETE FROM sol_certificados WHERE id=?", (n["id"],))
    c.execute("UPDATE sol_certificados SET atual=0 WHERE grupo=?", (r["grupo"],))
    c.execute("UPDATE sol_certificados SET atual=1 WHERE id=?", (cid,))
    aud(c, u, "restaurar", "sol_certificado", cid, "%s – %s" % (r["soldador_nome"], r["codigo"]),
        "versão %s voltou a vigorar; %d versão(ões) mais recente(s) enviada(s) para a Reciclagem" % (r["versao"], len(mais_novas)))
    return cid


def apagar(c, u, cid, confirmar):
    from sgq.soldadura.reciclagem import guardar_certificado
    im = impacto(c, cid)
    if not im["atual"]:
        raise ErroHTTP(409, "Só se pode apagar a versão em vigor do certificado.")
    if im["pedeReferencia"] and txt(confirmar).upper() != "CONFIRMO":
        raise ErroHTTP(400, "Para apagar este certificado escreva CONFIRMO na confirmação.")
    r = c.execute("SELECT * FROM sol_certificados WHERE id=?", (cid,)).fetchone()
    guardar_certificado(c, u, r)
    c.execute("DELETE FROM sol_certificados WHERE id=?", (cid,))
    ant = c.execute("SELECT id FROM sol_certificados WHERE grupo=? ORDER BY versao DESC", (r["grupo"],)).fetchone()
    if ant:
        c.execute("UPDATE sol_certificados SET atual=1 WHERE id=?", (ant["id"],))
    if not ant:
        c.execute("DELETE FROM sol_cert_imagens WHERE grupo=?", (r["grupo"],))
        c.execute("DELETE FROM sol_validacoes WHERE grupo=?", (r["grupo"],))  # foram para a Reciclagem com o certificado
        c.execute("DELETE FROM sol_historico WHERE grupo=?", (r["grupo"],))
    else:
        hist(c, u, r["grupo"], "Versão apagada", "Versão", r["versao"], "(apagada)", "A versão anterior voltou a vigorar")
    c.execute("DELETE FROM sol_ficheiros WHERE grupo=?" if not ant else "DELETE FROM sol_ficheiros WHERE cert_id=?", (r["grupo"] if not ant else cid,))  # os ficheiros vão com a versão
    aud(c, u, "apagar", "sol_certificado", cid, "%s – %s" % (r["soldador_nome"], r["codigo"]), "enviado para a Reciclagem")


def apagar_eps(c, u, n):
    """Apaga uma EPS (vai para a Reciclagem, com o anexo, e pode ser restaurada). Os certificados não mudam: só deixam de a ver nas habilitações."""
    from sgq.soldadura.reciclagem import guardar_eps
    r = c.execute("SELECT * FROM sol_eps WHERE n=?", (n,)).fetchone()
    if not r:
        raise ErroHTTP(404, "EPS não encontrada.")
    guardar_eps(c, u, r)
    c.execute("DELETE FROM sol_eps WHERE n=?", (n,))
    aud(c, u, "apagar", "sol_eps", n, "EPS %s – %s" % (n, r["titulo"] or ""), "enviada para a Reciclagem")


# ---------------------------------------------------------------- ligar os soldadores às pessoas do cadastro
def _norm(s):
    import unicodedata
    return " ".join("".join(ch for ch in unicodedata.normalize("NFD", txt(s).lower()) if unicodedata.category(ch) != "Mn").split())


def _pessoas_sol(c):
    return [dict(r) for r in c.execute("SELECT p.id, p.nome, p.num_soldador, p.ativo FROM pessoas p JOIN setores s ON s.id=p.setor_id WHERE s.vis_sol=1 AND p.ativo=1 ORDER BY lower(p.nome)")]


def por_ligar(c):
    """Soldadores dos certificados que ainda são só texto (nº e nome), com a pessoa sugerida (mesmo nº de soldador, ou o mesmo nome)."""
    pes = _pessoas_sol(c)
    por_num = {_norm(p["num_soldador"]): p for p in pes if txt(p["num_soldador"])}
    por_nome = {}
    for p in pes:
        por_nome.setdefault(_norm(p["nome"]), []).append(p)
    out = []
    for r in c.execute("SELECT soldador_num AS num, MIN(soldador_nome) AS nome, COUNT(DISTINCT grupo) AS n FROM sol_certificados WHERE pessoa_id IS NULL GROUP BY soldador_num ORDER BY MIN(lower(soldador_nome))"):
        sug = por_num.get(_norm(r["num"]))
        if not sug and len(por_nome.get(_norm(r["nome"]), [])) == 1:
            sug = por_nome[_norm(r["nome"])][0]
        out.append({"num": r["num"], "nome": r["nome"], "certificados": r["n"], "sugerida": sug["id"] if sug else None})
    return {"soldadores": out, "pessoas": [{"id": p["id"], "nome": p["nome"], "numSoldador": p["num_soldador"] or ""} for p in pes]}


def ligar_pessoas(c, u, mapa=None):
    """Liga os certificados (por nº de soldador) às pessoas escolhidas; sem «mapa» liga os que têm sugestão. A pessoa sem nº de soldador fica com o do certificado.
    Devolve {ligados, conflitos: [texto]}."""
    pend = {x["num"]: x for x in por_ligar(c)["soldadores"]}
    if mapa is None:
        mapa = {n: x["sugerida"] for n, x in pend.items() if x["sugerida"]}
    ligados, conflitos = 0, []
    for num, pid in mapa.items():
        if num not in pend or not pid:
            continue
        p = c.execute("SELECT p.id, p.nome, p.num_soldador, s.vis_sol FROM pessoas p LEFT JOIN setores s ON s.id=p.setor_id WHERE p.id=?", (int(pid),)).fetchone()
        if not p or not p["vis_sol"]:
            conflitos.append("%s: a pessoa escolhida não é de um setor da Soldadura." % pend[num]["nome"])
            continue
        n_p = txt(p["num_soldador"])
        if n_p and _norm(n_p) != _norm(num):
            conflitos.append("%s (nº %s): a pessoa «%s» já tem o nº de soldador %s." % (pend[num]["nome"], num, p["nome"], n_p))
            continue
        if not n_p:
            if c.execute("SELECT 1 FROM pessoas WHERE lower(num_soldador)=lower(?) AND id<>?", (num, p["id"])).fetchone():
                conflitos.append("%s: o nº %s já pertence a outra pessoa." % (pend[num]["nome"], num))
                continue
            c.execute("UPDATE pessoas SET num_soldador=? WHERE id=?", (num, p["id"]))
        n = c.execute("UPDATE sol_certificados SET pessoa_id=?, soldador_nome=?, soldador_num=? WHERE pessoa_id IS NULL AND soldador_num=?", (p["id"], p["nome"], txt(c.execute("SELECT num_soldador FROM pessoas WHERE id=?", (p["id"],)).fetchone()[0]), num)).rowcount
        ligados += 1
        aud(c, u, "ligar", "sol_soldador", p["id"], p["nome"], {"num": num, "linhas": n})
    return {"ligados": ligados, "conflitos": conflitos}


def criar_pessoas(c, u, setor_id=None):
    """Cria no cadastro de Pessoas os soldadores dos certificados que ainda não têm pessoa (nome e nº de soldador do certificado) e liga-os.
    O setor tem de estar marcado para a Soldadura (sem «setor_id» usa o primeiro). Devolve {criados, ligados, conflitos}."""
    from sgq.comum.cadastros.pessoas import criar_pessoa, proximo_codigo
    setores = [dict(r) for r in c.execute("SELECT id, nome FROM setores WHERE vis_sol=1 AND ativo=1 ORDER BY lower(nome)")]
    if not setores:
        raise ErroHTTP(400, "Não há nenhum setor marcado para a Soldadura. Em Configurações › Setores marque «Soldadura» no setor dos soldadores.")
    if setor_id in (None, ""):
        setor_id = setores[0]["id"]
    elif int(setor_id) not in [s["id"] for s in setores]:
        raise ErroHTTP(400, "O setor escolhido não está marcado para a Soldadura.")
    criados, conflitos = 0, []
    for x in por_ligar(c)["soldadores"]:
        if x["sugerida"]:
            continue
        if c.execute("SELECT nome FROM pessoas WHERE lower(num_soldador)=lower(?)", (x["num"],)).fetchone():
            conflitos.append("%s (nº %s): o nº já pertence a outra pessoa; ligue-o à mão." % (x["nome"], x["num"]))
            continue
        try:
            criar_pessoa(c, u, {"nome": x["nome"], "setorId": int(setor_id), "numSoldador": x["num"], "codigo": proximo_codigo(c), "cargo": "Soldador", "ativo": True})
            criados += 1
        except ValueError as ex:
            conflitos.append("%s: %s" % (x["nome"], ex))
    with c:
        r = ligar_pessoas(c, u)
    return {"criados": criados, "ligados": r["ligados"], "conflitos": conflitos + r["conflitos"]}


# ---------------------------------------------------------------- carga inicial
def semear(c):
    """Na primeira vez traz para a base de dados os certificados, as EPS (com imagens) e os avisos de dados do ficheiro «Certificados de soldadores».
    Corre uma vez (marca na tabela meta); quem apagar ou alterar não os volta a ver recriados."""
    if meta_get(c, "sol_semeado"):
        return
    if c.execute("SELECT 1 FROM sol_certificados LIMIT 1").fetchone():
        _meta(c, "sol_semeado", "1")
        return
    with open(os.path.join(PASTA, "dados_iniciais.json"), encoding="utf-8") as fh:
        seed = json.load(fh)
    ag = agora()
    for x in seed["certificados"]:
        cid = c.execute("INSERT INTO sol_certificados(grupo,versao,atual,soldador_num,soldador_nome,codigo,chave,processo,junta,posicoes,execucao,vencimento,ult_validacao,prox_validacao,"
                        "obs,em_prazos,origem,qual,criado_por,criado_em) VALUES(0,1,1,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (x["num"], x["nome"], x["codigo"], chave(x["codigo"]), x["processo"], x["junta"], x["posicoes"], x["execucao"], x["vencimento"], x["ult"], x["prox"], x["obs"],
                         x["prazos"], x["origem"], json.dumps(x["qual"], ensure_ascii=False) if x["qual"] else "", "importação inicial", ag)).lastrowid
        c.execute("UPDATE sol_certificados SET grupo=? WHERE id=?", (cid, cid))
    for e in seed["eps"]:
        img, mime = None, None
        caminho = os.path.join(PASTA, "eps", "eps-%02d.jpg" % e["n"])
        if os.path.exists(caminho):
            with open(caminho, "rb") as fh:
                img, mime = fh.read(), "image/jpeg"
        c.execute("INSERT INTO sol_eps(n,titulo,processos,junta,posicao,espessuras,rqps,multipasse,especial,versao,tm,tx,imagem,mime) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  (e["n"], e["t"], ",".join(e["pr"]), e["j"], e["p"], e["th"], e["q"], 1 if e["m"] else 0, e["sp"], e["v"], e["tm"], e["tx"], img, mime))
    for i, n in enumerate(seed["notas"]):
        c.execute("INSERT INTO sol_notas(titulo,texto,ordem) VALUES(?,?,?)", (n["titulo"], "\n".join(n["itens"]), i))
    _meta(c, "sol_semeado", "1")


def arquivar(c, u, ids, arquivar_=True):
    """Passa certificados em vigor para «arquivo» (deixam de contar nos prazos e nos alertas) ou volta a controlá-los. Devolve quantos mudaram."""
    n = 0
    for cid in ids:
        r = c.execute("SELECT * FROM sol_certificados WHERE id=? AND atual=1", (cid,)).fetchone()
        novo = 0 if arquivar_ else 1
        if not r or (1 if r["em_prazos"] else 0) == novo:
            continue
        c.execute("UPDATE sol_certificados SET em_prazos=?, alterado_por=?, alterado_em=? WHERE id=?", (novo, u["username"], agora(), cid))
        aud(c, u, "alterar", "sol_certificado", cid, "%s – %s" % (r["soldador_nome"], r["codigo"]),
            "Passou para arquivo (vencido): deixa de contar nos prazos e alertas" if arquivar_ else "Voltou a ser controlado nos prazos e alertas")
        n += 1
    return n
