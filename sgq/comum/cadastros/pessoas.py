"""Pessoas: criar, editar, apagar, ausências e substitutos, e ligação ao setor."""

import datetime
import email.utils
import json
import re
import unicodedata


# ---------------------------------------------------------------- pessoas
def limpar_extra(x):
    if x is None:
        return {}
    if not isinstance(x, dict) or len(x) > 30:
        raise ValueError("Campos adicionais inválidos.")
    out = {}
    for k, v in x.items():
        k, v = str(k).strip()[:60], str(v).strip()[:500]
        if k and v:
            out[k] = v
    return out


def _pessoa_json(r):
    return {"id": r["id"], "nome": r["nome"], "setor": r["setor"] or "", "setorId": r["setor_id"], "ativo": bool(r["ativo"]), "email": r["email"] or "",
            "codigo": r["codigo"] or "", "cargo": r["cargo"] or "", "obs": r["obs"] or "", "numSoldador": r["num_soldador"] or "",
            "areaId": r["setor_id"], "area": r["setor"] or "",
            "ausencia": {"de": r["ausente_de"] or "", "ate": r["ausente_ate"] or "", "substitutoId": r["substituto_id"]},
            "extra": json.loads(r["extra"] or "{}"), "utilizador": r["username"],
            "criadoPor": r["criado_por"] or "", "criadoEm": r["criado_em"] or "",
            "altPor": r["alterado_por"] or "", "altEm": r["alterado_em"] or ""}


def listar_pessoas(c):
    return [_pessoa_json(r) for r in c.execute(
        "SELECT p.*, u.username FROM pessoas p LEFT JOIN utilizadores u ON u.pessoa_id=p.id ORDER BY lower(p.nome)")]


def _dados_pessoa(d):
    nome = _txt(d.get("nome")).strip()
    if not nome:
        raise ValueError("Indique o nome.")
    email = _txt(d.get("email")).strip().lower()
    if email and (len(email) > 120 or not RE_EMAIL.match(email)):
        raise ValueError("O e-mail «%s» não é válido." % email[:60])
    codigo = _txt(d.get("codigo")).strip()
    if not codigo:
        raise ValueError("Indique o código da pessoa.")
    if not RE_CODIGO.match(codigo):
        raise ValueError("O código «%s» não é válido: use até 20 letras, números, ponto, hífen ou sublinhado (sem espaços)." % codigo[:30])
    cargo = " ".join(_txt(d.get("cargo")).split())
    if not cargo:
        raise ValueError("Indique o cargo.")
    if len(cargo) > 80:
        raise ValueError("O cargo é demasiado longo (máx. 80 caracteres).")
    obs = _txt(d.get("obs")).strip()
    if len(obs) > 1000:
        raise ValueError("As observações são demasiado longas (máx. 1000 caracteres).")
    return nome, "", 1 if d.get("ativo", True) else 0, limpar_extra(d.get("extra")), email, codigo, cargo, obs


def migrar_campos_pessoa(c):
    """Cargo, e-mail e observações passaram a campos próprios: o que estava escrito nos «campos adicionais» com esses nomes passa para eles (uma só vez)."""
    if c.execute("SELECT 1 FROM meta WHERE chave='pessoa_campos'").fetchone():
        return
    destinos = {"cargo": "cargo", "funcao": "cargo", "email": "email", "emaildetrabalho": "email", "observacoes": "obs", "observacao": "obs", "obs": "obs", "notas": "obs"}
    for r in c.execute("SELECT id, extra, email, cargo, obs FROM pessoas").fetchall():
        try:
            ex = json.loads(r["extra"] or "{}")
        except ValueError:
            continue
        novo, resto = {"email": r["email"], "cargo": r["cargo"], "obs": r["obs"]}, {}
        for k, v in ex.items():
            kn = re.sub(r"[^a-z]", "", unicodedata.normalize("NFD", k.lower()).encode("ascii", "ignore").decode())
            d = destinos.get(kn)
            if d and not novo[d] and (d != "email" or RE_EMAIL.match(v.lower())):
                novo[d] = v.lower() if d == "email" else v
            else:
                resto[k] = v
        if resto != ex:
            c.execute("UPDATE pessoas SET extra=?, email=?, cargo=?, obs=? WHERE id=?", (json.dumps(resto, ensure_ascii=False), novo["email"], novo["cargo"], novo["obs"], r["id"]))
    c.execute("INSERT INTO meta(chave,valor) VALUES('pessoa_campos','1') ON CONFLICT(chave) DO NOTHING")


RE_CODIGO = re.compile(r"^[A-Za-z0-9._-]{1,20}$")


def _codigo_livre(c, codigo, pid=None):
    r = c.execute("SELECT id, nome FROM pessoas WHERE lower(codigo)=lower(?)" + (" AND id<>?" if pid else ""), (codigo, pid) if pid else (codigo,)).fetchone()
    if r:
        raise ValueError("O código «%s» já é de %s." % (codigo, r["nome"]))


def proximo_codigo(c):
    """Último código numérico em uso + 1 (os códigos com letras não contam). Sem nenhum, começa em 1."""
    mx = 0
    for (cod,) in c.execute("SELECT codigo FROM pessoas WHERE codigo IS NOT NULL").fetchall():
        if cod and cod.isdigit() and len(cod) <= 9:
            mx = max(mx, int(cod))
    return str(mx + 1)


def _setor_da_pessoa(c, d, atual=None):
    """Setor da pessoa: (id, nome). Vem de «setorId» (tem de existir; um setor inativo só serve se for o que a pessoa já tinha)
    ou, por compatibilidade (importações), de «setor» em texto — que é procurado pelo nome e criado se ainda não existir."""
    if "setorId" in d:
        v = d.get("setorId")
        if v in (None, ""):
            return None, ""
        try:
            sid = int(v)
        except (TypeError, ValueError):
            raise ValueError("Setor inválido.")
        r = c.execute("SELECT id, nome, ativo FROM setores WHERE id=?", (sid,)).fetchone()
        if not r:
            raise ValueError("Setor não encontrado.")
        if not r["ativo"] and sid != atual:
            raise ValueError("O setor «%s» está inativo." % r["nome"])
        return sid, r["nome"]
    nome = " ".join(_txt(d.get("setor")).split())[:60]
    return _setor_por_nome(c, nome, "(importação)") if nome else (None, "")


def _setor_por_nome(c, nome, quem):
    r = c.execute("SELECT id, nome FROM setores WHERE nome=?", (nome,)).fetchone()
    if r:
        return r["id"], r["nome"]
    return c.execute("INSERT INTO setores(nome,ativo,criado_por,criado_em) VALUES(?,1,?,?)", (nome, quem, agora())).lastrowid, nome


RE_DATA = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _dados_ausencia(c, d, pid=None):
    """Ausência com substituto: (de, ate, substituto_id). Sem datas nem substituto = sem ausência."""
    a = d.get("ausencia") if isinstance(d.get("ausencia"), dict) else {}
    de, ate = _txt(a.get("de")).strip(), _txt(a.get("ate")).strip()
    sub_id = a.get("substitutoId")
    if not (de or ate or sub_id):
        return None, None, None
    if not (RE_DATA.match(de) and RE_DATA.match(ate)):
        raise ValueError("Ausência: indique as datas «de» e «até».")
    try:
        datetime.date.fromisoformat(de), datetime.date.fromisoformat(ate)
    except ValueError:
        raise ValueError("Ausência: data inválida.")
    if ate < de:
        raise ValueError("Ausência: a data «até» não pode ser anterior à data «de».")
    if not sub_id:
        raise ValueError("Ausência: escolha quem substitui.")
    sub_id = int(sub_id)
    if pid is not None and sub_id == pid:
        raise ValueError("Ausência: a pessoa não pode ser o seu próprio substituto.")
    r = c.execute("SELECT ativo FROM pessoas WHERE id=?", (sub_id,)).fetchone()
    if not r or not r["ativo"]:
        raise ValueError("Ausência: o substituto tem de ser uma pessoa ativa.")
    return de, ate, sub_id


def _texto_ausencia(c, de, ate, sub_id):
    if not de:
        return "(sem ausência)"
    r = c.execute("SELECT nome FROM pessoas WHERE id=?", (sub_id,)).fetchone()
    return "%s a %s, substituto: %s" % (de, ate, r["nome"] if r else "?")


def _num_soldador(c, d, setor_id, old=None, pid=None):
    """Nº de soldador da pessoa (só existe em pessoas de setores marcados para a Soldadura; é único). Sem o campo no pedido, mantém o que existe."""
    atual = _txt(old["num_soldador"]).strip() if old else ""
    novo = " ".join(_txt(d.get("numSoldador")).split()) if "numSoldador" in d else atual
    if len(novo) > 20:
        raise ValueError("O nº de soldador pode ter no máximo 20 caracteres.")
    if novo and novo != atual:
        s = c.execute("SELECT vis_sol FROM setores WHERE id=?", (setor_id,)).fetchone() if setor_id else None
        if not (s and s["vis_sol"]):
            raise ValueError("O nº de soldador só se indica em pessoas de um setor marcado para a Soldadura (Configurações › Setores › «Soldadura»).")
        if c.execute("SELECT 1 FROM pessoas WHERE lower(num_soldador)=lower(?) AND id<>?", (novo, pid or 0)).fetchone():
            raise ValueError("O nº de soldador «%s» já pertence a outra pessoa." % novo)
    if atual and not novo and pid:
        n = c.execute("SELECT COUNT(DISTINCT grupo) FROM sol_certificados WHERE pessoa_id=?", (pid,)).fetchone()[0]
        if n:
            raise ValueError("Esta pessoa tem %d certificado(s) de soldador ligado(s): não se pode tirar o nº de soldador (nem passá-la para um setor fora da Soldadura)." % n)
    return novo


def criar_pessoa(c, u, d):
    nome, setor, ativo, extra, email, codigo, cargo, obs = _dados_pessoa(d)
    with c:
        _codigo_livre(c, codigo)
        de, ate, sub_id = _dados_ausencia(c, d)
        setor_id, setor = _setor_da_pessoa(c, d)
        num = _num_soldador(c, d, setor_id)
        pid = c.execute("INSERT INTO pessoas(nome,setor,setor_id,ativo,extra,email,codigo,cargo,obs,ausente_de,ausente_ate,substituto_id,num_soldador,criado_por,criado_em) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (nome, setor, setor_id, ativo, json.dumps(extra, ensure_ascii=False), email or None, codigo, cargo, obs or None, de, ate, sub_id, num or None, u["username"], agora())).lastrowid
        auditar(c, u["username"], "criar", "pessoa", pid, nome,
                _campos_txt(("Código", codigo), ("Cargo", cargo), ("Setor", setor), ("Observações", obs), ("E-mail", email), ("Nº de soldador", num), ("Estado", "Ativa" if ativo else "Inativa"),
                            ("Ausência", _texto_ausencia(c, de, ate, sub_id) if de else "")))
    return pid


def atualizar_pessoa(c, u, pid, d):
    nome, setor, ativo, extra, email, codigo, cargo, obs = _dados_pessoa(d)
    with c:
        _codigo_livre(c, codigo, pid)
        old = c.execute("SELECT * FROM pessoas WHERE id=?", (pid,)).fetchone()
        if not old:
            raise ErroHTTP(404, "Pessoa não encontrada.")
        ex_old = json.loads(old["extra"] or "{}")
        de, ate, sub_id = (_dados_ausencia(c, d, pid) if "ausencia" in d else (old["ausente_de"], old["ausente_ate"], old["substituto_id"]))  # o ecrã já não gere ausências: sem o campo, mantém o que existe
        setor_id, setor = _setor_da_pessoa(c, d, old["setor_id"])
        num = _num_soldador(c, d, setor_id, old, pid)
        difs = {}
        if _txt(old["num_soldador"]) != num:
            difs["nº de soldador"] = [_txt(old["num_soldador"]), num]
        if (old["ausente_de"], old["ausente_ate"], old["substituto_id"]) != (de, ate, sub_id):
            difs["ausencia"] = [_texto_ausencia(c, old["ausente_de"], old["ausente_ate"], old["substituto_id"]), _texto_ausencia(c, de, ate, sub_id)]
        if old["nome"] != nome:
            difs["nome"] = [old["nome"], nome]
        if _txt(old["setor"]) != setor or old["setor_id"] != setor_id:
            difs["setor"] = [_txt(old["setor"]), setor]
        if bool(old["ativo"]) != bool(ativo):
            difs["ativo"] = ["Ativa" if old["ativo"] else "Inativa", "Ativa" if ativo else "Inativa"]
        for k, rot, novo in (("codigo", "Código", codigo), ("cargo", "Cargo", cargo), ("obs", "Observações", obs)):
            if _txt(old[k]) != novo:
                difs[k] = [_txt(old[k]), novo]
        if _txt(old["email"]) != email:
            difs["email"] = [_txt(old["email"]), email]
        if ex_old != extra:
            difs["extra"] = [json.dumps(ex_old, ensure_ascii=False), json.dumps(extra, ensure_ascii=False)]
        if not difs:
            return
        c.execute("UPDATE pessoas SET nome=?,setor=?,setor_id=?,ativo=?,extra=?,email=?,ausente_de=?,ausente_ate=?,substituto_id=?,codigo=?,cargo=?,obs=?,num_soldador=?,alterado_por=?,alterado_em=? WHERE id=?",
                  (nome, setor, setor_id, ativo, json.dumps(extra, ensure_ascii=False), email or None, de, ate, sub_id, codigo, cargo, obs or None, num or None, u["username"], agora(), pid))
        if "nome" in difs or "nº de soldador" in difs:  # os certificados de soldador ligados à pessoa acompanham o nome e o número
            c.execute("UPDATE sol_certificados SET soldador_nome=?, soldador_num=? WHERE pessoa_id=?", (nome, num or "", pid))
        if "nome" in difs:  # mantém a cópia do nome nos documentos e tarefas
            c.execute("UPDATE documentos SET responsavel=? WHERE responsavel_id=?", (nome, pid))
            c.execute("UPDATE tarefas SET responsavel=? WHERE responsavel_id=?", (nome, pid))
        auditar(c, u["username"], "alterar", "pessoa", pid, nome, json.dumps(difs, ensure_ascii=False))


LOTE_PESSOAS = ("setorId", "cargo", "ativo", "obs", "extra_chave")


def editar_lote_pessoas(c, u, ids, campos):
    """Edição em lote: aplica os mesmos campos a várias pessoas (setor, cargo, estado, observações, um campo adicional, ausência).
    Devolve {alterados, erros:[…]}; cada pessoa fica na auditoria como numa edição normal."""
    if not isinstance(ids, list) or not ids:
        raise ErroHTTP(400, "Selecione pelo menos uma pessoa.")
    if not isinstance(campos, dict) or not campos:
        raise ErroHTTP(400, "Escolha pelo menos um campo para alterar.")
    nao = [k for k in campos if k not in LOTE_PESSOAS + ("extra_valor",)]
    if nao:
        raise ErroHTTP(400, "Campo não permitido em lote: %s." % ", ".join(nao))
    chave = " ".join(_txt(campos.get("extra_chave")).split())
    if "extra_chave" in campos and not chave:
        raise ErroHTTP(400, "Indique o nome do campo adicional.")
    ok, erros = 0, []
    for pid in ids:
        try:
            pid = int(pid)
        except (TypeError, ValueError):
            continue
        r = c.execute("SELECT p.*, u.username FROM pessoas p LEFT JOIN utilizadores u ON u.pessoa_id=p.id WHERE p.id=?", (pid,)).fetchone()
        if not r:
            erros.append("Pessoa %s não encontrada." % pid)
            continue
        d = _pessoa_json(r)
        for k in ("setorId", "cargo", "ativo", "obs"):
            if k in campos:
                d[k] = campos[k]
        if "extra_chave" in campos:
            ex = dict(d["extra"])
            valor = _txt(campos.get("extra_valor")).strip()
            if valor:
                ex[chave] = valor
            else:
                ex.pop(chave, None)  # valor em branco remove o campo
            d["extra"] = ex
        try:
            atualizar_pessoa(c, u, pid, d)
            ok += 1
        except (ValueError, ErroHTTP) as x:
            erros.append("%s: %s" % (r["nome"], getattr(x, "msg", None) or x))
    with c:
        auditar(c, u["username"], "editar em lote", "pessoa", None, "%d pessoa(s)" % ok, json.dumps({"campos": sorted(campos), "ids": ids}, ensure_ascii=False))
    return {"alterados": ok, "erros": erros}


def apagar_pessoa(c, u, pid):
    with c:
        old = c.execute("SELECT * FROM pessoas WHERE id=?", (pid,)).fetchone()
        if not old:
            raise ErroHTTP(404, "Pessoa não encontrada.")
        lig = c.execute("SELECT username FROM utilizadores WHERE pessoa_id=?", (pid,)).fetchone()
        if lig:
            raise ErroHTTP(409, "Esta pessoa tem o utilizador '%s'. Desative o utilizador e desligue-o da pessoa primeiro." % lig["username"])
        ns = c.execute("SELECT COUNT(DISTINCT grupo) FROM sol_certificados WHERE pessoa_id=?", (pid,)).fetchone()[0]
        if ns:
            raise ErroHTTP(409, "Esta pessoa tem %d certificado(s) de soldador ligado(s) (Soldadura). Desative a pessoa em vez de a apagar, ou apague/religue primeiro os certificados." % ns)
        c.execute("UPDATE pessoas SET ausente_de=NULL, ausente_ate=NULL, substituto_id=NULL WHERE substituto_id=?", (pid,))  # quem era substituído fica sem substituto
        _lixo_registo(c, "pessoa", old, old["nome"], u["username"])
        c.execute("DELETE FROM pessoas WHERE id=?", (pid,))
        auditar(c, u["username"], "eliminar", "pessoa", pid, old["nome"],
                _campos_txt(("Código", old["codigo"]), ("Cargo", old["cargo"]), ("Setor", old["setor"]), ("E-mail", old["email"])))


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.personalizacao.aparencia import RE_EMAIL
from sgq.documental.estado import _campos_txt
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import _txt, agora
from sgq.comum.registos.lixeira import _lixo_registo
