"""E-mail: configuração SMTP, fila de envio, envio de pendentes e e-mail de teste."""

import base64
import datetime
import email.utils
import json
import os
import re
import smtplib
import time


# ---------------------------------------------------------------- e-mail: várias contas SMTP e a conta de cada módulo
EMAIL_DISPONIVEL = True

# Módulos que podem ter a sua própria conta de e-mail (a chave é a mesma das secções do programa)
MODULOS_EMAIL = [("doc", "Gestão documental (tarefas e prazos)"), ("nc", "Não conformidades"), ("maq", "Máquinas"), ("rmm", "RMM"), ("sol", "Soldadura"),
                 ("ge", "Gestão estratégica"), ("orc", "Orçamentação"), ("aut", "Auditorias"), ("dos", "Dossiers")]

# Dados de partida por provedor (o servidor diz a porta e a segurança; a pessoa só preenche o utilizador e a senha)
PROVEDORES = {"gmail": ("smtp.gmail.com", 587, "starttls"), "microsoft": ("smtp.office365.com", 587, "starttls"), "uol": ("smtps.uol.com.br", 587, "starttls"),
              "hostinger": ("smtp.hostinger.com", 465, "ssl"), "kinghost": ("smtpi.kinghost.net", 587, "starttls"), "outro": ("", 587, "starttls")}

CONTA_PADRAO = {"nome": "", "ativo": True, "servidor": "", "porta": 587, "seguranca": "starttls", "usuario": "", "senha": "", "remetente": "", "nomeRemetente": ""}


def modulo_do_tipo(tipo):
    """A que módulo pertence uma notificação (decide a conta de e-mail usada). Notificações do sistema (cópias, atualizações) não vão por e-mail."""
    t = tipo or ""
    for pre, m in (("sol_", "sol"), ("ge_", "ge"), ("orc_", "orc"), ("aut_", "aut"), ("rmm_", "rmm"), ("nc_", "nc"), ("equip", "maq"), ("mat", "maq")):
        if t.startswith(pre):
            return m
    if t.startswith("sistema") or t in ("copia_falha",):
        return None
    return "doc"  # tarefas do Planeamento: criada, alterada, concluída, excluída, a vencer, em atraso…


def _json_meta(c, chave, padrao):
    try:
        r = c.execute("SELECT valor FROM meta WHERE chave=?", (chave,)).fetchone()
        return json.loads(r[0]) if r and r[0] else padrao
    except (ValueError, TypeError):
        return padrao


def _meta_txt(c, chave):
    r = c.execute("SELECT valor FROM meta WHERE chave=?", (chave,)).fetchone()
    return (r[0] or "") if r else ""


def _migrar_smtp_antigo(c):
    """Passa a única conta SMTP que havia antes (meta «smtp») para a lista de contas, uma só vez."""
    if c.execute("SELECT 1 FROM meta WHERE chave='email_contas'").fetchone():
        return
    velho = _json_meta(c, "smtp", {})
    contas, mods = [], {}
    if velho.get("servidor"):
        contas.append({**CONTA_PADRAO, "id": 1, "nome": "Conta principal", "ativo": bool(velho.get("ativo")), "servidor": velho.get("servidor", ""), "porta": velho.get("porta", 587),
                       "seguranca": velho.get("seguranca", "starttls"), "usuario": velho.get("usuario", ""), "senha": velho.get("senha", ""),
                       "remetente": velho.get("remetente", ""), "nomeRemetente": velho.get("nomeRemetente", "")})
        if velho.get("ativo"):
            mods["doc"] = 1
    with c:
        _meta(c, "email_contas", json.dumps(contas, ensure_ascii=False))
        _meta(c, "email_modulos", json.dumps(mods))
        if velho.get("urlBase"):
            _meta(c, "email_urlbase", velho["urlBase"])


def ler_contas(c, publico=True):
    _migrar_smtp_antigo(c)
    contas = [{**CONTA_PADRAO, **x} for x in _json_meta(c, "email_contas", [])]
    for x in contas:
        x["senha"] = decifrar(x["senha"] or "")  # na base a senha está cifrada (cifra.py)
    if publico:
        for x in contas:
            x["temSenha"] = bool(x["senha"])
            x["senha"] = ""
    return contas


def ler_atribuicao(c):
    """{modulo: id da conta} e «todos» (uma só conta para todos os módulos, ou 0)."""
    mods = {k: int(v) for k, v in _json_meta(c, "email_modulos", {}).items() if str(v).isdigit() and k in dict(MODULOS_EMAIL)}
    try:
        todos = int((_json_meta(c, "email_todos", 0)) or 0)
    except (ValueError, TypeError):
        todos = 0
    return mods, todos


def conta_do_modulo(c, modulo):
    """A conta (completa, com senha) que o módulo usa, ou None se não tem conta ou ela está desligada."""
    if not modulo:
        return None
    mods, todos = ler_atribuicao(c)
    cid = todos or mods.get(modulo)
    if not cid:
        return None
    return next((x for x in ler_contas(c, publico=False) if x["id"] == cid and x["ativo"]), None)


def validar_conta(d, atual=None):
    cfg = dict(CONTA_PADRAO)
    cfg["nome"] = _txt(d.get("nome")).strip()[:80]
    if not cfg["nome"]:
        raise ValueError("Indique o nome da conta (por exemplo, «Soldadura»).")
    cfg["ativo"] = d.get("ativo") is not False
    cfg["servidor"] = _txt(d.get("servidor")).strip()[:200]
    if not cfg["servidor"]:
        raise ValueError("Indique o servidor SMTP.")
    cfg["porta"] = _int_entre(d.get("porta", 587), 1, 65535, "Porta")
    cfg["seguranca"] = _txt(d.get("seguranca", "starttls"))
    if cfg["seguranca"] not in ("nenhuma", "starttls", "ssl"):
        raise ValueError("Segurança da ligação inválida.")
    cfg["usuario"] = _txt(d.get("usuario")).strip()[:200]
    cfg["senha"] = "" if d.get("limparSenha") else (_txt(d.get("senha")) or (atual or {}).get("senha", ""))
    cfg["remetente"] = _txt(d.get("remetente")).strip().lower()[:120]
    if not RE_EMAIL.match(cfg["remetente"]):
        raise ValueError("Indique um e-mail de remetente válido.")
    cfg["nomeRemetente"] = _txt(d.get("nomeRemetente")).strip()[:80]
    return cfg


def _guardar_contas(c, contas):
    """Grava as contas; a senha vai sempre cifrada (as contas chegam aqui com a senha em claro, vinda de ler_contas)."""
    _meta(c, "email_contas", json.dumps([{**x, "senha": cifrar(x.get("senha") or "")} for x in contas], ensure_ascii=False))


def cifrar_senhas_existentes():
    """Migração (corre ao arrancar): cifra senhas que ainda estejam em texto simples e apaga a senha da antiga conta única («smtp»)."""
    c = ligar()
    try:
        brutas = _json_meta(c, "email_contas", [])
        velho = _json_meta(c, "smtp", {})
        with c:
            if any(x.get("senha") and not str(x["senha"]).startswith(PREFIXO) for x in brutas):
                _guardar_contas(c, [{**CONTA_PADRAO, **x, "senha": decifrar(x.get("senha") or "")} for x in brutas])
            if velho.get("senha"):
                velho["senha"] = ""
                _meta(c, "smtp", json.dumps(velho, ensure_ascii=False))
    finally:
        c.close()


def _rot_conta(x):
    return {"Nome": x["nome"], "Estado": "ativa" if x["ativo"] else "desligada", "Servidor SMTP": x["servidor"], "Porta": str(x["porta"]), "Segurança": x["seguranca"],
            "Utilizador": x["usuario"] or "(nenhum)", "Remetente": x["remetente"], "Nome do remetente": x["nomeRemetente"] or "(nenhum)"}


def gravar_conta(c, u, cid, d):
    """Cria (cid=None) ou altera uma conta. Devolve o estado completo."""
    with c:
        contas = ler_contas(c, publico=False)
        antigo = next((x for x in contas if x["id"] == cid), None) if cid else None
        if cid and not antigo:
            raise ErroHTTP(404, "Conta não encontrada.")
        nova = validar_conta(d, antigo)
        if any(x["nome"].lower() == nova["nome"].lower() and x["id"] != cid for x in contas):
            raise ValueError("Já existe uma conta com esse nome.")
        if antigo:
            nova["id"] = cid
            contas = [nova if x["id"] == cid else x for x in contas]
            a, b = _rot_conta(antigo), _rot_conta(nova)
            difs = {k: [a[k], b[k]] for k in a if a[k] != b[k]}
            if nova["senha"] != antigo["senha"]:
                difs["Palavra-passe"] = ["(guardada)" if antigo["senha"] else "(vazia)", "(alterada)" if nova["senha"] else "(removida)"]
            if difs:
                auditar(c, u["username"], "alterar", "email", str(cid), "Conta de e-mail «%s»" % nova["nome"], json.dumps(difs, ensure_ascii=False))
        else:
            nova["id"] = max([x["id"] for x in contas] + [0]) + 1
            contas.append(nova)
            auditar(c, u["username"], "criar", "email", str(nova["id"]), "Conta de e-mail «%s»" % nova["nome"], json.dumps({"Remetente": [None, nova["remetente"]]}, ensure_ascii=False))
        _guardar_contas(c, contas)
    return estado_email(c)


def apagar_conta(c, u, cid):
    with c:
        contas = ler_contas(c, publico=False)
        x = next((z for z in contas if z["id"] == cid), None)
        if not x:
            raise ErroHTTP(404, "Conta não encontrada.")
        _guardar_contas(c, [z for z in contas if z["id"] != cid])
        mods, todos = ler_atribuicao(c)
        _meta(c, "email_modulos", json.dumps({k: v for k, v in mods.items() if v != cid}))
        if todos == cid:
            _meta(c, "email_todos", "0")
        c.execute("DELETE FROM fila_email WHERE enviado_em IS NULL AND conta_id=?", (cid,))
        auditar(c, u["username"], "apagar", "email", str(cid), "Conta de e-mail «%s»" % x["nome"], json.dumps({"Remetente": [x["remetente"], None]}, ensure_ascii=False))
    return estado_email(c)


def gravar_atribuicao(c, u, d):
    """Que conta usa cada módulo. «todos» = uma só conta para todos os módulos (tem prioridade)."""
    ids = {x["id"] for x in ler_contas(c, publico=False)}
    ant_m, ant_t = ler_atribuicao(c)
    mods = {}
    for k, v in (d.get("modulos") or {}).items():
        if k not in dict(MODULOS_EMAIL):
            continue
        v = int(v or 0)
        if v:
            if v not in ids:
                raise ValueError("Conta inexistente para o módulo «%s»." % dict(MODULOS_EMAIL)[k])
            mods[k] = v
    todos = int(d.get("todos") or 0)
    if todos and todos not in ids:
        raise ValueError("Conta inexistente.")
    url = _txt(d.get("urlBase")).strip()[:200]
    if url and not re.match(r"^https?://", url):
        raise ValueError("O endereço do sistema deve começar por http:// ou https://")
    nome = {x["id"]: x["nome"] for x in ler_contas(c, publico=False)}
    with c:
        _meta(c, "email_modulos", json.dumps(mods))
        _meta(c, "email_todos", str(todos))
        _meta(c, "email_urlbase", url)
        difs = {}
        for k, rot in MODULOS_EMAIL:
            a, b = nome.get(ant_m.get(k), "(nenhuma)"), nome.get(mods.get(k), "(nenhuma)")
            if a != b:
                difs[rot] = [a, b]
        if ant_t != todos:
            difs["Mesma conta para todos os módulos"] = [nome.get(ant_t, "(não)"), nome.get(todos, "(não)")]
        if difs:
            auditar(c, u["username"], "alterar", "email", None, "Conta de e-mail por módulo", json.dumps(difs, ensure_ascii=False))
    return estado_email(c)


def estado_email(c):
    n = lambda sql, p=(): c.execute(sql, p).fetchone()[0]
    ontem = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
    erros = [{"em": r["ultima_tentativa"] or r["criado_em"], "para": r["destino"], "erro": r["erro"] or ""} for r in c.execute(
        "SELECT destino, erro, ultima_tentativa, criado_em FROM fila_email WHERE enviado_em IS NULL AND erro IS NOT NULL ORDER BY id DESC LIMIT 5")]
    mods, todos = ler_atribuicao(c)
    return {"contas": ler_contas(c), "modulos": mods, "todos": todos, "urlBase": _meta_txt(c, "email_urlbase"), "lista": [list(x) for x in MODULOS_EMAIL],
            "provedores": {k: list(v) for k, v in PROVEDORES.items()},
            "pendentes": n("SELECT COUNT(*) FROM fila_email WHERE enviado_em IS NULL AND tentativas<5"),
            "enviados24h": n("SELECT COUNT(*) FROM fila_email WHERE enviado_em>=?", (ontem,)),
            "falhados": n("SELECT COUNT(*) FROM fila_email WHERE enviado_em IS NULL AND tentativas>=5"), "erros": erros,
            "pessoasComEmail": n("SELECT COUNT(*) FROM pessoas WHERE ativo=1 AND email IS NOT NULL AND email<>''")}


def enfileirar_email(c, modulo, destino, assunto, corpo, notificacao_id=None, anexos=None):
    """Põe um e-mail na fila para ser enviado pela conta do módulo. «destino» pode ter vários endereços separados por vírgula (uma só mensagem para todos).
    «anexos» = [{nome, tipo, dados (base64)}] (só nas fichas enviadas à mão). Devolve False (sem erro) se o módulo não tem conta ativa ou não há endereço válido."""
    conta = conta_do_modulo(c, modulo)
    enderecos = list(dict.fromkeys(x.strip().lower() for x in (destino or "").split(",") if RE_EMAIL.match(x.strip().lower())))
    if not conta or not enderecos:
        return False
    c.execute("INSERT INTO fila_email(notificacao_id,destino,assunto,corpo,criado_em,conta_id,modulo,anexos) VALUES(?,?,?,?,?,?,?,?)",
              (notificacao_id, ", ".join(enderecos), assunto, corpo, agora(), conta["id"], modulo, json.dumps(anexos) if anexos else None))
    return True


def _enfileirar_emails(c, nid, titulo, rid, rnome, prazo, mensagem, origem, tipo):
    """Põe na fila os e-mails desta notificação (na mesma transação), pela conta do módulo a que ela pertence.
    Só vai para quem tem e-mail na ficha da pessoa. Sem conta para o módulo, não se envia nada."""
    modulo = modulo_do_tipo(tipo)
    if not modulo or not conta_do_modulo(c, modulo):
        return
    tarefa = modulo == "doc"
    if tarefa and tipo in ("alterada", "concluida", "excluida"):  # administradores (sempre) + o responsável da tarefa
        alvos = list(c.execute("SELECT p.nome, p.email, u.username FROM utilizadores u JOIN pessoas p ON p.id=u.pessoa_id "
                               "WHERE u.papel='admin' AND u.ativo=1 AND p.ativo=1 AND p.email IS NOT NULL AND p.email<>''").fetchall())
        if rid:
            alvos += c.execute("SELECT p.nome, p.email, u.username FROM pessoas p LEFT JOIN utilizadores u ON u.pessoa_id=p.id "
                               "WHERE p.id=? AND p.ativo=1 AND p.email IS NOT NULL AND p.email<>''", (rid,)).fetchall()
    elif rid:
        alvos = c.execute("SELECT p.nome, p.email, u.username FROM pessoas p LEFT JOIN utilizadores u ON u.pessoa_id=p.id "
                          "WHERE p.id=? AND p.ativo=1 AND p.email IS NOT NULL AND p.email<>''", (rid,)).fetchall()
    else:
        return
    sistema = ler_aparencia(c)["titulo"]
    url = _meta_txt(c, "email_urlbase")
    vistos = set()
    for a in alvos:
        if (a["username"] or "").lower() == (origem or "").lower() or a["email"] in vistos:
            continue  # quem fez a ação não precisa de ser avisado dela por e-mail
        vistos.add(a["email"])
        if tarefa:
            linhas = ["Olá %s," % a["nome"], "", mensagem + ".", "", "Tarefa: " + titulo]
            if prazo:
                linhas.append("Prazo: " + "/".join(reversed(prazo.split("-"))))
            if rnome:
                linhas.append("Responsável: " + rnome)
            if origem and not origem.startswith("("):
                linhas.append("Registado por: " + origem)
        else:  # avisos automáticos dos módulos: o próprio texto do aviso
            linhas = ["Olá %s," % a["nome"], "", titulo, "", mensagem]
        if url:
            linhas += ["", "Abrir o sistema: " + url]
        linhas += ["", "--", "%s · mensagem automática, não responda a este e-mail." % sistema]
        enfileirar_email(c, modulo, a["email"], "[%s] %s: %s" % (sistema, mensagem, titulo) if tarefa else "[%s] %s" % (sistema, titulo), "\n".join(linhas), nid)


def _enviar_smtp(cfg, mensagens):
    """Envia uma ou mais mensagens (destino, assunto, corpo) numa só ligação. Devolve a lista de erros (None = enviada)."""
    resultados = []
    srv = smtplib.SMTP_SSL(cfg["servidor"], cfg["porta"], timeout=25) if cfg["seguranca"] == "ssl" else smtplib.SMTP(cfg["servidor"], cfg["porta"], timeout=25)
    try:
        srv.ehlo()
        if cfg["seguranca"] == "starttls":
            srv.starttls()
            srv.ehlo()
        if cfg["usuario"]:
            srv.login(cfg["usuario"], cfg["senha"])
        for destino, assunto, corpo, *resto in mensagens:
            m = email.message.EmailMessage()
            m["From"] = email.utils.formataddr((cfg["nomeRemetente"] or "", cfg["remetente"]))
            m["To"] = destino
            m["Subject"] = assunto
            m["Date"] = email.utils.formatdate(localtime=True)
            m.set_content(corpo)
            for a in (resto[0] if resto else None) or []:
                tipo, _, sub_ = (a.get("tipo") or "application/octet-stream").partition("/")
                m.add_attachment(base64.b64decode(a["dados"]), maintype=tipo, subtype=sub_ or "octet-stream", filename=a["nome"])
            try:
                srv.send_message(m)
                resultados.append(None)
            except Exception as x:
                resultados.append(str(x)[:300])
    finally:
        try:
            srv.quit()
        except Exception:
            pass
    return resultados


def enviar_pendentes():
    """Envia os e-mails da fila (até 20 de cada vez), cada um pela conta do seu módulo. Em caso de erro tenta de novo mais tarde (até 5 vezes, com intervalos crescentes)."""
    c = ligar()
    try:
        from sgq.comum.acesso.retencao import valor
        limite = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=valor(c, "email_dias"))).strftime("%Y-%m-%d %H:%M:%S")
        with c:
            c.execute("DELETE FROM fila_email WHERE criado_em < ?", (limite,))
        contas = {x["id"]: x for x in ler_contas(c, publico=False)}
        agora_u = datetime.datetime.now(datetime.timezone.utc)
        prontos = []
        for r in c.execute("SELECT * FROM fila_email WHERE enviado_em IS NULL AND tentativas<5 ORDER BY id LIMIT 60").fetchall():
            if r["tentativas"] and r["ultima_tentativa"]:
                espera = datetime.timedelta(minutes=2 ** r["tentativas"])  # 2, 4, 8, 16 min
                if agora_u - datetime.datetime.strptime(r["ultima_tentativa"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=datetime.timezone.utc) < espera:
                    continue
            prontos.append(r)
            if len(prontos) >= 20:
                break
    finally:
        c.close()
    if not prontos:
        return 0
    res = {}
    por_conta = {}
    for r in prontos:
        conta = contas.get(r["conta_id"])
        if not conta or not conta["ativo"]:
            res[r["id"]] = "A conta de e-mail deste módulo não existe ou está desligada."
        else:
            por_conta.setdefault(conta["id"], []).append(r)
    for cid, rs in por_conta.items():
        try:
            out = _enviar_smtp(contas[cid], [(r["destino"], r["assunto"], r["corpo"], json.loads(r["anexos"]) if r["anexos"] else None) for r in rs])
        except Exception as x:
            out = [str(x)[:300]] * len(rs)
        for r, erro in zip(rs, out):
            res[r["id"]] = erro
    c = ligar()
    try:
        with c:
            for r in prontos:
                erro = res.get(r["id"])
                if erro is None:
                    c.execute("UPDATE fila_email SET enviado_em=?, erro=NULL, ultima_tentativa=?, tentativas=tentativas+1, anexos=NULL WHERE id=?", (agora(), agora(), r["id"]))
                else:
                    c.execute("UPDATE fila_email SET erro=?, ultima_tentativa=?, tentativas=tentativas+1 WHERE id=?", (erro, agora(), r["id"]))
        n_ok = sum(1 for v in res.values() if v is None)
        if n_ok:
            LOG.info("E-mail: %d mensagem(ns) enviada(s)", n_ok)
        if n_ok < len(res):
            LOG.warning("E-mail: %d mensagem(ns) falharam (%s)", len(res) - n_ok, next(v for v in res.values() if v))
    finally:
        c.close()
    return len(prontos)


def enviar_teste(c, u, d):
    """Envia uma mensagem de teste com os dados do formulário (ainda não guardados) ou, sem eles, com a conta guardada «id»."""
    para = _txt(d.get("para")).strip().lower()
    if not RE_EMAIL.match(para):
        raise ValueError("Indique um e-mail válido para o teste.")
    cid = int(d.get("id") or 0)
    atual = next((x for x in ler_contas(c, publico=False) if x["id"] == cid), None) if cid else None
    cfg = validar_conta(d.get("conta") or (atual or {}), atual)
    try:
        r = _enviar_smtp(cfg, [(para, "Teste de e-mail do " + ler_aparencia(c)["titulo"],
                                "Esta é uma mensagem de teste da conta «%s».\n\nSe a recebeu, o envio de e-mail por esta conta está a funcionar." % cfg["nome"])])[0]
    except Exception as x:
        r = str(x)[:300]
    with c:
        auditar(c, u["username"], "alterar", "email", str(cid) if cid else None, "Conta de e-mail «%s»" % cfg["nome"],
                json.dumps({"Teste de envio para %s" % para: ["", "enviado" if r is None else "falhou"]}, ensure_ascii=False))
    if r is not None:
        raise ErroHTTP(502, "Não foi possível enviar: %s" % r)


# módulo de e-mail -> chave de permissão que dá acesso a ver as fichas desse módulo (quem não vê o módulo não envia fichas dele)
PERMISSAO_DO_MODULO = {"doc": "docs", "nc": "nc", "maq": "eqeq", "rmm": "rmm", "sol": "sol", "ge": "ge", "orc": "orc", "aut": "aut", "dos": "dos"}


def destinos_email(c, modulo):
    """Pessoas ativas com e-mail na ficha (Configurações › Pessoas): são os destinatários possíveis de «Enviar por e-mail».
    Devolve também se o módulo já tem uma conta de e-mail ativa (sem conta, o botão avisa em vez de enviar)."""
    pessoas = [{"id": r["id"], "nome": r["nome"], "email": r["email"], "setor": r["setor"] or ""}
               for r in c.execute("SELECT id, nome, email, setor FROM pessoas WHERE ativo=1 AND email IS NOT NULL AND email<>'' ORDER BY nome").fetchall()]
    conta = conta_do_modulo(c, modulo)
    return {"pessoas": pessoas, "temConta": bool(conta), "remetente": conta["remetente"] if conta else ""}


def _validar_anexos(lista):
    """Anexos de uma ficha: só PDF, até 3 ficheiros e 10 MB no total. Cada um é {nome, dados (base64)}."""
    out, total = [], 0
    for a in (lista or [])[:3]:
        if not isinstance(a, dict):
            continue
        nome = re.sub(r"[^\w.\- ()]", "_", _txt(a.get("nome")).strip())[:80] or "anexo.pdf"
        if not nome.lower().endswith(".pdf"):
            nome += ".pdf"
        try:
            raw = base64.b64decode(_txt(a.get("dados")), validate=True)
        except ValueError:
            raise ValueError("O anexo «%s» está danificado." % nome)
        if not raw.startswith(b"%PDF"):
            raise ValueError("O anexo «%s» não é um PDF." % nome)
        total += len(raw)
        if total > 10 * 1024 * 1024:
            raise ValueError("Os anexos passam o limite de 10 MB (o PDF é grande demais para seguir por e-mail).")
        out.append({"nome": nome, "tipo": "application/pdf", "dados": _txt(a.get("dados"))})
    return out


def enviar_ficha(c, u, d):
    """«Enviar por e-mail» a partir da ficha de um registo: põe na fila UMA mensagem para as pessoas escolhidas (e os endereços escritos à mão), pela conta do módulo.
    d = {modulo, pessoas:[ids], extras:[e-mails], anexos:[{nome, dados}], assunto, mensagem, titulo, itens:[[rótulo, valor]…], ligacao}. Devolve {"enfileirados": n de destinatários}."""
    modulo = _txt(d.get("modulo")).strip()
    if modulo not in PERMISSAO_DO_MODULO:
        raise ValueError("Módulo desconhecido.")
    if nivel_modulo(u, PERMISSAO_DO_MODULO[modulo]) == "nada":
        raise ErroHTTP(403, "Não tem permissão para aceder a este módulo.")
    if not conta_do_modulo(c, modulo):
        raise ValueError("Este módulo ainda não tem conta de e-mail. Peça a um administrador para a escolher em Configurações › E-mail.")
    ids = []
    for x in d.get("pessoas") or []:
        try:
            ids.append(int(x))
        except (TypeError, ValueError):
            pass
    ids = list(dict.fromkeys(ids))
    if len(ids) > 30:
        raise ValueError("Escolha no máximo 30 pessoas de cada vez.")
    alvos = c.execute("SELECT id, nome, email FROM pessoas WHERE ativo=1 AND email IS NOT NULL AND email<>'' AND id IN (%s)" % ",".join("?" * len(ids)), ids).fetchall() if ids else []
    extras = []
    for x in d.get("extras") or []:
        x = _txt(x).strip().lower()
        if not x:
            continue
        if not RE_EMAIL.match(x):
            raise ValueError("O endereço «%s» não é válido." % x[:60])
        extras.append(x)
    extras = list(dict.fromkeys(extras))
    if len(extras) > 10:
        raise ValueError("Escreva no máximo 10 endereços avulsos.")
    enderecos = list(dict.fromkeys([r["email"].lower() for r in alvos] + extras))
    if not enderecos:
        raise ValueError("Escolha pelo menos uma pessoa ou escreva um endereço de e-mail.")
    anexos = _validar_anexos(d.get("anexos"))
    sistema = ler_aparencia(c)["titulo"]
    titulo = _txt(d.get("titulo")).strip()[:200] or "Ficha"
    assunto = _txt(d.get("assunto")).strip()[:200] or "%s: %s" % (sistema, titulo)
    linhas = []
    msg = _txt(d.get("mensagem")).strip()[:5000]
    if msg:
        linhas += [msg, ""]
    linhas += [titulo, "-" * min(len(titulo), 60)]
    for it in (d.get("itens") or [])[:80]:
        if isinstance(it, (list, tuple)) and len(it) == 2:
            rot, val = _txt(it[0]).strip()[:80], _txt(it[1]).strip()[:1500]
            if rot and val:
                linhas.append("%s: %s" % (rot, val))
    if anexos:
        linhas += ["", "Segue em anexo: %s." % ", ".join(a["nome"] for a in anexos)]
    base = _meta_txt(c, "email_urlbase").strip().rstrip("/")
    lig = _txt(d.get("ligacao")).strip()[:200]
    if base:
        linhas += ["", "Abrir no programa: %s%s" % (base, "/" + lig if lig.startswith("#") else "")]
    linhas += ["", "Enviado por %s através do %s." % (u.get("nome") or u["username"], sistema)]
    corpo = "\n".join(linhas)
    with c:
        enfileirar_email(c, modulo, ", ".join(enderecos), assunto, corpo, anexos=anexos)
        auditar(c, u["username"], "enviar", "email", None, "E-mail «%s»" % assunto,
                json.dumps({"Destinatários": ["", ", ".join(enderecos)], "Módulo": ["", modulo], "Anexos": ["", ", ".join(a["nome"] for a in anexos) or "(nenhum)"]}, ensure_ascii=False))
    return {"enfileirados": len(enderecos)}


def _ciclo_email():
    try:
        cifrar_senhas_existentes()
    except Exception as x:
        LOG.error("E-mail (cifrar senhas): %s", x)
    while True:
        try:
            enviar_pendentes()
        except Exception as x:
            LOG.error("E-mail: %s", x)
        time.sleep(max(1, int(os.environ.get("SGQ_CICLO_EMAIL", "15"))))


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.acesso.permissoes import nivel_modulo
from sgq.comum.avisos.cifra import PREFIXO, cifrar, decifrar
from sgq.comum.personalizacao.aparencia import RE_EMAIL, ler_aparencia
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import _meta, ligar
from sgq.nucleo.copias import _int_entre
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.log import LOG
from sgq.nucleo.util import _txt, agora
