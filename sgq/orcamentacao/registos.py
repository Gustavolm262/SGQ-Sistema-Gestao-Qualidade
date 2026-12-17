"""Orçamentação › escrita: orçamentos (com as linhas), revisões, parâmetros e configuração dos avisos. Tudo o que se apaga vai para a Reciclagem."""

import datetime
import json
import re

from sgq.comum.ajudas_modulo import aud, escolha, inteiro, json_ou, meta_get, numero, pessoa_valida, texto, txt
from sgq.comum.registos.lixeira import _lixo_registo
from sgq.nucleo.bd_acesso import _meta
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import agora
from sgq.orcamentacao import base as B
from sgq.orcamentacao import calculo as K
from sgq.orcamentacao import dados as D
from sgq.orcamentacao.permissoes import edita_custos, pode_criar

TIPOS = ("kg", "rev", "cal", "proj", "gen")
MAX_LINHAS = 500
MAX_IMG = 2_500_000  # caracteres da imagem da capa (data URL)
CHAVES_SEC = ("capa", "carta", "prop", "cond", "vazios")
CHAVES_SP = {r[0] for _, campos in B.SPEC for r in campos if not r[0].startswith("@")}
CHAVES_SP_LONGAS = {"espec", "obs"}


ROT_CAB = {"num": "Nº", "rev": "Revisão", "cliente": "Cliente", "obra": "Obra", "local": "Local", "data": "Data", "km": "Distância (km)", "esq": "Tratamento por defeito", "exc": "Classe de execução",
           "valid": "Validade (dias)", "mont_sel": "Escalão de montagem", "estado": "Estado", "pag": "Condições de pagamento", "prazo_sem": "Prazo (semanas)", "por": "Orçamentista", "contacto": "Identificação do cliente (A/C)",
           "email": "E-mail do cliente", "descr": "Descrição do projeto", "extra": "Notas adicionais"}
ROT_LIN = {"tipo": "Tipo", "cap": "Capítulo", "map": "Item do mapa", "desc": "Descrição", "un": "Unidade", "qtd": "Quantidade", "mat": "Material", "cat": "Tipo de fabrico", "mont": "Montagem", "trat": "Tratamento",
           "perf": "Perfil", "n": "Nº de peças", "comp": "Comprimento", "aqm": "Preço de aquisição", "prod": "Produtividade", "pm": "Preço do material", "cmat": "Material da caleira", "ctipo": "Tipo de caleira",
           "custo": "Custo unitário", "marg": "Margem", "ov": "Valores manuais", "cc": "Calculadora"}


def _eq(a, b):
    """Iguais para o histórico: 1000 e 1000.0 e «1000» são o mesmo valor; None e «» também."""
    if a in (None, "") and b in (None, ""):
        return True
    try:
        return float(a) == float(b)
    except (TypeError, ValueError):
        return a == b


def _v(x):
    if x is None:
        return ""
    if isinstance(x, (dict, list)):
        return json.dumps(x, ensure_ascii=False)[:300]
    if isinstance(x, float) and x == int(x):
        x = int(x)
    return str(x)[:300]


def _hist(c, u, oid, acao, campo="", antes="", depois=""):
    c.execute("INSERT INTO orc_historico(orc_id, em, por, acao, campo, antes, depois) VALUES(?,?,?,?,?,?,?)", (oid, agora(), u["username"], acao, campo, _v(antes), _v(depois)))


def _dif_linhas(antes, novas):
    """Diferenças entre as linhas guardadas {id: dados} e as novas [(id, dados)]: lista de (acao, campo, antes, depois)."""
    out = []
    manter = {lid for lid, _ in novas if lid}
    for lid, old in antes.items():
        if lid not in manter:
            out.append(("Linha apagada", (old.get("desc") or old.get("tipo") or "")[:80], "", ""))
    for lid, l in novas:
        nome = (l.get("desc") or l.get("tipo") or "")[:80]
        if not lid or lid not in antes:
            out.append(("Linha acrescentada", nome, "", "%s, %s %s" % (l.get("cap", ""), l.get("qtd", ""), l.get("un", ""))))
            continue
        old = antes[lid]
        for k in sorted(set(old) | set(l)):
            if not _eq(old.get(k), l.get(k)):
                out.append(("Linha alterada", "%s: %s" % (nome, ROT_LIN.get(k, k)), old.get(k), l.get(k)))
    if [lid for lid in antes if lid in {i for i, _ in novas}] != [lid for lid, _ in novas if lid in antes]:
        out.append(("Linhas reordenadas", "", "", ""))
    return out


def _num_ou_vazio(v, nome, minimo=None, maximo=None):
    n = numero(v, nome, minimo, maximo)
    return "" if n is None else n


def _linha(d, existente=None, pode_custos=True):
    """Valida e limpa uma linha. Só guarda campos conhecidos. Sem acesso aos custos, a margem e os valores manuais ficam como estavam."""
    if not isinstance(d, dict):
        raise ErroHTTP(400, "Linha inválida.")
    tipo = escolha(d.get("tipo"), TIPOS, "Tipo de linha")
    cap = txt(d.get("cap"))
    if cap not in B.CAPS:
        raise ErroHTTP(400, "Capítulo inválido.")
    mp = txt(d.get("map"))
    if mp:
        m = re.fullmatch(r"(\d+)\.(\d+)", mp)
        ci = int(m.group(1)) - 1 if m else -1
        if not m or not 0 <= ci < len(B.CAPS) or not 1 <= int(m.group(2)) <= len(B.MAPA.get(B.CAPS[ci], [])):
            mp = ""
        else:
            cap = B.CAPS[ci]  # o item do mapa decide o capítulo (como no programa original)
    l = {"tipo": tipo, "cap": cap, "map": mp, "desc": texto(d.get("desc"), "Descrição", 2000), "un": texto(d.get("un"), "Unidade", 20),
         "qtd": _num_ou_vazio(d.get("qtd"), "Quantidade", 0, 1e8)}
    if tipo == "kg":
        l.update(mat=escolha(d.get("mat") or "perfil", B.MATN, "Material"), cat=escolha(d.get("cat") or "pesada", B.FABN, "Tipo de fabrico"),
                 mont=escolha(d.get("mont") or "pesada", ("pesada", "ligeira", "none"), "Montagem"), trat=escolha(d.get("trat"), B.TRN, "Tratamento", True),
                 perf=texto(d.get("perf"), "Perfil", 60), n=_num_ou_vazio(d.get("n"), "Nº de peças", 0, 1e5), comp=_num_ou_vazio(d.get("comp"), "Comprimento (m)", 0, 1000))
        if l["mat"] == "outro":
            l["aqm"] = _num_ou_vazio(d.get("aqm"), "Preço de aquisição", 0, 1e5)
    elif tipo == "rev":
        l.update(prod=escolha(d.get("prod") or "cob_painel", B.PRODN, "Produtividade"), pm=_num_ou_vazio(d.get("pm"), "Preço do material", 0, 1e5))
    elif tipo == "cal":
        l.update(cmat=escolha(d.get("cmat") or "magn", B.CALN, "Material da caleira"), ctipo=escolha(d.get("ctipo") or "dupla", ("simples", "dupla"), "Tipo de caleira"))
    elif tipo == "gen":
        l["custo"] = _num_ou_vazio(d.get("custo"), "Custo unitário", -1e7, 1e7)
    if pode_custos:
        l["marg"] = _num_ou_vazio(d.get("marg"), "Margem", -100, 1000)
        ov = {}
        for k, v in (d.get("ov") or {}).items() if isinstance(d.get("ov"), dict) else ():
            if k in B.LBL and v not in (None, ""):
                ov[k] = numero(v, "Valor manual (%s)" % B.LBL[k], -1e7, 1e7)
        if ov:
            l["ov"] = ov
        cc = {}  # os números usados em cada calculadora do Resumo de custos (para a poder reabrir): {coluna: {campo: valor}}
        for k, v in (d.get("cc") or {}).items() if isinstance(d.get("cc"), dict) else ():
            if k in B.LBL and isinstance(v, dict) and len(v) <= 20:
                cc[k] = {str(a)[:20]: (b if isinstance(b, (int, float)) and not isinstance(b, bool) and abs(b) < 1e12 else str(b)[:60]) for a, b in v.items() if b is not None}
        if cc:
            l["cc"] = cc
    else:
        l["marg"] = (existente or {}).get("marg", "")
        if (existente or {}).get("ov"):
            l["ov"] = existente["ov"]
        if (existente or {}).get("cc"):
            l["cc"] = existente["cc"]
    return l


def _cabecalho(c, d, atual=None):
    num = texto(d.get("num"), "Nº do orçamento", 60, True)
    rev = inteiro(d.get("rev", 0), "Revisão", 0, 99)
    q = "SELECT id FROM orc_orcamentos WHERE lower(num)=lower(?) AND rev=?" + (" AND id<>?" if atual else "")
    if c.execute(q, (num, rev) + ((atual["id"],) if atual else ())).fetchone():
        raise ErroHTTP(409, "Já existe o orçamento %s revisão %d." % (num, rev))
    data = txt(d.get("data"))
    try:
        datetime.date.fromisoformat(data)
    except ValueError:
        raise ErroHTTP(400, "Data do orçamento inválida.")
    pid = pessoa_valida(c, d.get("pessoaId"), "Orçamentista", setor="orc")
    por = texto(d.get("por"), "Orçamentista", 100)
    if pid and not por:
        por = c.execute("SELECT nome FROM pessoas WHERE id=?", (pid,)).fetchone()["nome"]
    email = texto(d.get("email"), "E-mail do cliente", 150)
    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ErroHTTP(400, "E-mail do cliente inválido.")
    sec = {k: bool((d.get("sec") or {}).get(k, k != "vazios")) for k in CHAVES_SEC} if isinstance(d.get("sec"), dict) else {k: k != "vazios" for k in CHAVES_SEC}  # «itens por preencher» começa desligado
    sp = {}
    if isinstance(d.get("sp"), dict):
        for k, v in d["sp"].items():
            if k in CHAVES_SP:
                sp[k] = texto(v, "Especificação (%s)" % k, 4000 if k in CHAVES_SP_LONGAS else 300)
    prazo = inteiro(d.get("prazoSem"), "Prazo de execução", 1, 104, obrig=False)
    ajustes = {}
    if isinstance(d.get("ajustes"), dict):
        for k, v in d["ajustes"].items():
            if k not in B.LBL:
                continue
            n = numero(v, "Ajuste (%s)" % B.LBL[k], -1e7, 1e7)
            if n:
                ajustes[k] = n
    return {"num": num, "rev": rev, "cliente": texto(d.get("cliente"), "Cliente", 150, True), "obra": texto(d.get("obra"), "Obra", 200, True), "local": texto(d.get("local"), "Local", 200),
            "data": data, "pessoa_id": pid, "por": por, "km": numero(d.get("km", 100), "Distância", 0, 100000) or 0, "esq": escolha(d.get("esq") or "C3-M", B.TRN, "Tratamento por defeito"),
            "exc": escolha(d.get("exc") or "EXC2", ("EXC1", "EXC2", "EXC3", "EXC4"), "Classe de execução"), "extra": texto(d.get("extra"), "Notas adicionais", 4000),
            "valid": inteiro(d.get("valid", 30), "Validade", 0, 3650), "mont_sel": escolha(d.get("montSel") or "auto", ("auto", "t1", "t2", "t3"), "Escalão de montagem"),
            "contacto": texto(d.get("contacto"), "Identificação do cliente", 150), "email": email, "prazo_sem": prazo, "pag": texto(d.get("pag"), "Condições de pagamento", 300),
            "descr": texto(d.get("desc"), "Descrição do projeto", 4000), "sec": json.dumps(sec), "sp": json.dumps(sp, ensure_ascii=False),
            "estado": escolha(d.get("estado") or "Em elaboração", D.ESTADOS, "Estado"), "ajustes": json.dumps(ajustes)}


def _imagem(v):
    v = txt(v)
    if not v:
        return ""
    if not re.match(r"data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+$", v) or len(v) > MAX_IMG:
        raise ErroHTTP(400, "Imagem da capa inválida ou demasiado grande (máximo cerca de 1,8 MB).")
    return v


def guardar(c, u, d, id_=None):
    """Cria ou grava um orçamento inteiro (cabeçalho e linhas). Devolve a ficha já calculada."""
    atual = None
    if id_ is not None:
        atual = c.execute("SELECT * FROM orc_orcamentos WHERE id=?", (id_,)).fetchone()
        if not atual:
            raise ErroHTTP(404, "Orçamento não encontrado.")
        ver = txt(d.get("versao"))
        if not ver:
            raise ErroHTTP(409, "Falta a versão do orçamento (para evitar gravar por cima de alterações de outra pessoa). Abra o orçamento outra vez e repita.")
        if ver != "%s#%s" % (atual["alterado_em"] or atual["criado_em"] or "", atual["ver"] or 0):
            raise ErroHTTP(409, "Este orçamento foi alterado por outra pessoa entretanto. Foi recarregado: confirme o que escreveu e repita.")
    h = _cabecalho(c, d, atual)
    brutas = d.get("lines") if isinstance(d.get("lines"), list) else []
    if len(brutas) > MAX_LINHAS:
        raise ErroHTTP(400, "Um orçamento tem no máximo %d linhas." % MAX_LINHAS)
    custos = edita_custos(u)
    existentes = {r["id"]: json_ou(r["dados"], {}) for r in c.execute("SELECT id, dados FROM orc_linhas WHERE orc_id=? ORDER BY ordem, id", (id_,))} if id_ else {}
    novas = []
    for b in brutas:
        lid = b.get("id") if isinstance(b, dict) and isinstance(b.get("id"), int) and b.get("id") in existentes else None
        novas.append((lid, _linha(b, existentes.get(lid), custos)))
    if not custos and id_ is None:
        for _, l in novas:
            l["marg"] = ""
            l.pop("ov", None)
    agora_ = agora()
    img = None if "img" not in d else _imagem(d.get("img"))
    if atual is not None:
        antes_l = {i: l for i, l in existentes.items()}
        dif_l = _dif_linhas(antes_l, novas)
        dif_c = [k for k in ROT_CAB if k != "estado" and not _eq(atual[k], h[k])]
        if json_ou(atual["sec"], {}) != json_ou(h["sec"], {}):
            dif_c.append("sec")
        if json_ou(atual["sp"], {}) != json_ou(h["sp"], {}):
            dif_c.append("sp")
        if json_ou(atual["ajustes"], {}) != json_ou(h["ajustes"], {}):
            dif_c.append("ajustes")
        if img is not None and img != (atual["img"] or ""):
            dif_c.append("img")
        if atual["estado"] in D.FECHADOS and (dif_c or dif_l):
            raise ErroHTTP(409, "Este orçamento está «%s» e fechado para alterações. Para o mudar, volte o estado a «Em elaboração» (reabrir) ou crie uma nova revisão." % atual["estado"])
        if atual["estado"] in D.FECHADOS and h["estado"] == "Em elaboração" and not pode_criar(u):
            raise ErroHTTP(403, "Só quem pode criar orçamentos e revisões pode reabrir um orçamento fechado. Peça ao administrador (Configurações › Utilizadores).")
    if atual is None:
        id_ = c.execute("INSERT INTO orc_orcamentos(num, rev, cliente, obra, local, data, pessoa_id, por, km, esq, exc, extra, valid, mont_sel, contacto, email, prazo_sem, pag, descr, sec, sp, img, estado, ajustes, criado_por, criado_em) "
                        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (h["num"], h["rev"], h["cliente"], h["obra"], h["local"], h["data"], h["pessoa_id"], h["por"], h["km"], h["esq"], h["exc"], h["extra"], h["valid"], h["mont_sel"], h["contacto"], h["email"],
                         h["prazo_sem"], h["pag"], h["descr"], h["sec"], h["sp"], img or "", h["estado"], h["ajustes"], u["username"], agora_)).lastrowid
        aud(c, u, "criar", "orc_orcamento", id_, "%s rev. %d – %s" % (h["num"], h["rev"], h["obra"]), {"cliente": h["cliente"]})
        _hist(c, u, id_, "Criado", "", "", "%s rev. %d – %s" % (h["num"], h["rev"], h["obra"]))
    else:
        c.execute("UPDATE orc_orcamentos SET num=?, rev=?, cliente=?, obra=?, local=?, data=?, pessoa_id=?, por=?, km=?, esq=?, exc=?, extra=?, valid=?, mont_sel=?, contacto=?, email=?, prazo_sem=?, pag=?, descr=?, sec=?, sp=?, ajustes=?, "
                  + ("img=?, " if img is not None else "") + "estado=?, alterado_por=?, alterado_em=?, ver=ver+1 WHERE id=?",
                  (h["num"], h["rev"], h["cliente"], h["obra"], h["local"], h["data"], h["pessoa_id"], h["por"], h["km"], h["esq"], h["exc"], h["extra"], h["valid"], h["mont_sel"], h["contacto"], h["email"],
                   h["prazo_sem"], h["pag"], h["descr"], h["sec"], h["sp"], h["ajustes"]) + ((img,) if img is not None else ()) + (h["estado"], u["username"], agora_, id_))
        dif = {k: [atual[k], h[k]] for k in ("num", "rev", "cliente", "obra", "local", "data", "km", "esq", "exc", "valid", "mont_sel", "estado", "pag", "prazo_sem") if atual[k] != h[k]}
        if json_ou(atual["ajustes"], {}) != json_ou(h["ajustes"], {}):
            dif["ajustes"] = [json_ou(atual["ajustes"], {}), json_ou(h["ajustes"], {})]
        antes = {r["id"]: r["dados"] for r in c.execute("SELECT id, dados FROM orc_linhas WHERE orc_id=?", (id_,))}
        if len(antes) != len(novas) or any(antes.get(lid) != json.dumps(l, ensure_ascii=False) for lid, l in novas if lid):
            dif["linhas"] = [len(antes), len(novas)]
        if dif:
            aud(c, u, "alterar", "orc_orcamento", id_, "%s rev. %d – %s" % (h["num"], h["rev"], h["obra"]), dif)
        for k in ROT_CAB:
            if not _eq(atual[k], h[k]):
                _hist(c, u, id_, "Alterado", ROT_CAB[k], atual[k], h[k])
        for k, rot in (("sec", "Secções do documento do cliente"), ("sp", "Especificação do cliente")):
            if k in dif_c:
                _hist(c, u, id_, "Alterado", rot)
        if "ajustes" in dif_c:
            _hist(c, u, id_, "Alterado", "Ajustes (Resumo de custos)", json_ou(atual["ajustes"], {}), json_ou(h["ajustes"], {}))
        if "img" in dif_c:
            _hist(c, u, id_, "Alterado", "Imagem da capa")
        for acao, campo, a_, d_ in dif_l:
            _hist(c, u, id_, acao, campo, a_, d_)
        manter = {lid for lid, _ in novas if lid}
        for lid in list(existentes):
            if lid not in manter:
                c.execute("DELETE FROM orc_linhas WHERE id=?", (lid,))
    for i, (lid, l) in enumerate(novas):
        dados_ = json.dumps(l, ensure_ascii=False)
        if lid:
            c.execute("UPDATE orc_linhas SET ordem=?, dados=? WHERE id=?", (i, dados_, lid))
        else:
            c.execute("INSERT INTO orc_linhas(orc_id, ordem, dados) VALUES(?,?,?)", (id_, i, dados_))
    if h["estado"] in D.FECHADOS and (atual is None or atual["estado"] not in D.FECHADOS):
        fotografar(c, id_)
    elif h["estado"] not in D.FECHADOS:
        c.execute("UPDATE orc_orcamentos SET par_hash=NULL, total_env=NULL, par_em=NULL WHERE id=?", (id_,))
    return D.ficha(c, u, id_)


def fotografar(c, id_):
    """Guarda, quando o orçamento fecha, a impressão digital dos Parâmetros e o total dessa altura (para avisar se os Parâmetros mudarem depois)."""
    r = c.execute("SELECT * FROM orc_orcamentos WHERE id=?", (id_,)).fetchone()
    o = D._cabecalho(r)
    o["lines"] = D.linhas(c, id_)
    P = D.parametros(c)
    c.execute("UPDATE orc_orcamentos SET par_hash=?, total_env=?, par_em=? WHERE id=?", (D.hash_parametros(P), K.calcular(o, P)["T"], agora(), id_))


def fotografar_pendentes(c):
    """Orçamentos que já estavam fechados antes de existir a fotografia: fica a de agora (só se avisa de mudanças daqui para a frente)."""
    for r in c.execute("SELECT id FROM orc_orcamentos WHERE par_hash IS NULL AND estado <> 'Em elaboração'").fetchall():
        fotografar(c, r["id"])


def nova_revisao(c, u, id_):
    """Copia um orçamento para uma revisão nova (número de revisão seguinte do mesmo Nº), com a data de hoje e o estado «Em elaboração»."""
    o = D.ficha(c, {"papel": "admin", "username": u["username"]}, id_)
    if not o:
        raise ErroHTTP(404, "Orçamento não encontrado.")
    ultima = c.execute("SELECT MAX(rev) FROM orc_orcamentos WHERE lower(num)=lower(?)", (o["num"],)).fetchone()[0] or 0
    o.update({"rev": ultima + 1, "data": datetime.date.today().isoformat(), "estado": "Em elaboração", "versao": ""})
    o["lines"] = [{k: v for k, v in l.items() if k != "id"} for l in o["lines"]]
    o.pop("calc", None)
    r = guardar(c, {"papel": "admin", "username": u["username"], "permissoes": {}}, o)
    _hist(c, u, r["id"], "Revisão criada", "", "", "a partir da rev. %d" % x_rev(c, id_))
    for a in c.execute("SELECT id, rev, estado FROM orc_orcamentos WHERE lower(num)=lower(?) AND id<>? AND rev<? AND estado IN ('Em elaboração','Enviado')", (o["num"], r["id"], r["rev"])).fetchall():
        c.execute("UPDATE orc_orcamentos SET estado='Substituído', alterado_por=?, alterado_em=?, ver=ver+1 WHERE id=?", (u["username"], agora(), a["id"]))
        if not c.execute("SELECT par_hash FROM orc_orcamentos WHERE id=?", (a["id"],)).fetchone()["par_hash"]:
            fotografar(c, a["id"])
        _hist(c, u, a["id"], "Alterado", "Estado", a["estado"], "Substituído (criada a revisão %d)" % r["rev"])
    return D.ficha(c, u, r["id"])


def x_rev(c, id_):
    return c.execute("SELECT rev FROM orc_orcamentos WHERE id=?", (id_,)).fetchone()["rev"]


def duplicar(c, u, id_, num):
    """Copia um orçamento para um Nº novo (revisão 0, «Em elaboração», data de hoje): para uma obra parecida com outra."""
    o = D.ficha(c, {"papel": "admin", "username": u["username"]}, id_)
    if not o:
        raise ErroHTTP(404, "Orçamento não encontrado.")
    num = texto(num, "Nº do novo orçamento", 60, True)
    antigo = "%s rev. %d" % (o["num"], o["rev"])
    o.update({"num": num, "rev": 0, "data": datetime.date.today().isoformat(), "estado": "Em elaboração", "versao": ""})
    o["lines"] = [{k: v for k, v in l.items() if k != "id"} for l in o["lines"]]
    for k in ("calc", "historico"):
        o.pop(k, None)
    r = guardar(c, {"papel": "admin", "username": u["username"], "permissoes": {}}, o)
    _hist(c, u, r["id"], "Duplicado", "", "", "de %s" % antigo)
    return D.ficha(c, u, r["id"])


def apagar(c, u, id_):
    r = c.execute("SELECT * FROM orc_orcamentos WHERE id=?", (id_,)).fetchone()
    if not r:
        raise ErroHTTP(404, "Orçamento não encontrado.")
    titulo = "%s rev. %d – %s" % (r["num"], r["rev"], r["obra"])
    _lixo_registo(c, "orc_orcamento", r, titulo, u["username"])
    c.execute("DELETE FROM orc_orcamentos WHERE id=?", (id_,))  # as linhas saem em cascata (ficam guardadas na Reciclagem)
    aud(c, u, "apagar", "orc_orcamento", id_, titulo, "enviado para a Reciclagem")


# ---------------------------------------------------------------- parâmetros
def _percorrer(d, prefixo=""):
    for k, v in d.items():
        if isinstance(v, dict):
            yield from _percorrer(v, prefixo + k + ".")
        else:
            yield prefixo + k, v


def guardar_parametros(c, u, d):
    """Grava os parâmetros: {p: {…números…}, custom: [...], cgrupos: [...], apoio: {…}}. Só aceita os parâmetros conhecidos, e só números não negativos."""
    p = d.get("p") if isinstance(d.get("p"), dict) else {}
    antes = D.parametros_completos(c)
    novo = K.parametros_padrao()
    novo = K.fundir(antes)
    mudou = {}
    for chave, v in _percorrer(p):
        ref = novo
        ks = chave.split(".")
        for k in ks[:-1]:
            if not isinstance(ref, dict) or k not in ref:
                ref = None
                break
            ref = ref[k]
        if ref is None or ks[-1] not in ref or isinstance(ref[ks[-1]], dict):
            raise ErroHTTP(400, "Parâmetro desconhecido: %s." % chave[:40])
        n = numero(v, "Parâmetro %s" % chave, 0, 1e9)
        n = 0.0 if n is None else n
        if ref[ks[-1]] != n:
            mudou[chave] = [ref[ks[-1]], n]
            ref[ks[-1]] = n
    custom = antes["custom"]
    if "custom" in d:
        lista = d.get("custom")
        if not isinstance(lista, list) or len(lista) > 300:
            raise ErroHTTP(400, "Parâmetros adicionais inválidos.")
        custom = [{"id": texto(x.get("id"), "Id", 20) or "p%d" % i, "g": texto(x.get("g"), "Categoria", 120), "nome": texto(x.get("nome"), "Nome do parâmetro", 120),
                   "un": texto(x.get("un"), "Unidade", 20), "valor": numero(x.get("valor"), "Valor", -1e9, 1e9) or 0} for i, x in enumerate(lista) if isinstance(x, dict)]
        mudou["adicionais"] = [len(antes["custom"]), len(custom)]
    cgrupos = antes["cgrupos"]
    if "cgrupos" in d:
        cgrupos = [texto(g, "Categoria", 120, True) for g in (d.get("cgrupos") or [])][:50]
    apoio = antes["apoio"]
    if "apoio" in d:
        if not isinstance(d.get("apoio"), dict):
            raise ErroHTTP(400, "Folha de apoio inválida.")
        apoio = {k: {"f": texto(v.get("f"), "Folha de apoio", 1500), "n": texto(v.get("n"), "Folha de apoio", 1500)} for k, v in d["apoio"].items() if k in B.APOIO and isinstance(v, dict)}
        mudou["apoio"] = True
    novo["custom"], novo["cgrupos"], novo["apoio"] = custom, cgrupos, apoio
    _meta(c, D.CHAVE_PARAM, json.dumps(novo, ensure_ascii=False))
    if mudou:
        aud(c, u, "alterar", "orc_parametros", None, "parâmetros de cálculo", mudou)
    return D.parametros_completos(c)


def repor_parametros(c, u):
    """Repõe os valores do programa original, mantendo os parâmetros adicionais e a folha de apoio."""
    antes = D.parametros_completos(c)
    novo = K.parametros_padrao()
    novo["custom"], novo["cgrupos"], novo["apoio"] = antes["custom"], antes["cgrupos"], antes["apoio"]
    _meta(c, D.CHAVE_PARAM, json.dumps(novo, ensure_ascii=False))
    aud(c, u, "alterar", "orc_parametros", None, "parâmetros repostos para os valores do Excel", "repostos")
    return D.parametros_completos(c)


# ---------------------------------------------------------------- avisos
def guardar_config(c, u, d):
    try:
        dias = int(d.get("diasAntes"))
    except (TypeError, ValueError):
        raise ErroHTTP(400, "Os dias de aviso têm de ser um número inteiro.")
    if not 0 <= dias <= 365:
        raise ErroHTTP(400, "Os dias de aviso têm de estar entre 0 e 365.")
    atual = D.config(c)
    novo = {"alertasAtivos": bool(d.get("alertasAtivos", atual["alertasAtivos"])), "avisarValidade": bool(d.get("avisarValidade", atual["avisarValidade"])),
            "avisarOrcamentista": bool(d.get("avisarOrcamentista", atual["avisarOrcamentista"])), "diasAntes": dias,
            "destinatariosIds": sorted({int(x) for x in (d.get("destinatariosIds", atual["destinatariosIds"]) or []) if str(x).isdigit()})}
    _meta(c, D.CHAVE_AVISOS, json.dumps(novo))
    aud(c, u, "alterar", "orc_config", None, "avisos", novo)
