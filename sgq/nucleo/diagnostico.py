"""Diagnóstico para o administrador: leitura do registo do servidor (dados/servidor.log e os 3 anteriores) com filtros, e lista de novidades por versão."""

import datetime
import os
import re

_RE_ENTRADA = re.compile(r"^(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}:\d{2})  (DEBUG|INFO|WARNING|ERROR|CRITICAL)\s?(.*)$")
NIVEIS = ("INFO", "WARNING", "ERROR", "CRITICAL")
_ORDEM = {"DEBUG": 0, "INFO": 1, "WARNING": 2, "ERROR": 3, "CRITICAL": 4}
MAX_LINHAS = 500


def _ficheiros():
    """servidor.log.3 … servidor.log (do mais antigo para o mais recente)."""
    base = os.path.join(DADOS, "servidor.log")
    return [f for f in (base + ".3", base + ".2", base + ".1", base) if os.path.isfile(f)]


# Mensagens que o registo antigo guardou como ERROR mas que não são falhas do servidor (o navegador fechou a ligação; sistema em manutenção)
_RUIDO = re.compile(r"WinError 1005[34]|WinError 10038|ConnectionAbortedError|ConnectionResetError|BrokenPipeError|-> 503 O sistema está em manutenção")


# Falhas do ambiente/operação (não são erros de programação): porta ocupada, PostgreSQL inacessível, e-mail/SMTP, cópias de segurança, atualizações e reversões
_AMBIENTE = re.compile(r"A porta \d+|Já há um SGQ|PostgreSQL|E-mail|SMTP|[Cc]ópia|Atualização|atualização|Reversão|reversão|não respondeu a si próprio|Reinício")


def categoria(e):
    """«programa» = erro do programa (exceções, erros 5xx, tarefas que falham); «ambiente» = problemas de operação (porta, base de dados fora do ar,
    e-mail, cópias, atualizações); «aviso» = restantes avisos; «info» = informação."""
    n, t = e["nivel"], e["texto"]
    if n in ("DEBUG", "INFO"):
        return "info"
    if "Traceback (most recent call last)" in t or t.startswith("Erro não tratado"):
        return "programa"
    if _AMBIENTE.search(t):
        return "ambiente"
    return "programa" if n in ("ERROR", "CRITICAL") else "aviso"


def _semana(dia=""):
    """(segunda, domingo) da semana que contém «dia» (AAAA-MM-DD; vazio = hoje), como AAAA-MM-DD."""
    try:
        d = datetime.date.fromisoformat(dia) if dia else datetime.date.today()
    except ValueError:
        d = datetime.date.today()
    seg = d - datetime.timedelta(days=d.weekday())
    return seg.isoformat(), (seg + datetime.timedelta(days=6)).isoformat()


def _entradas(desde=""):
    """Entradas (uma entrada pode ter várias linhas, p.ex. um traceback), da mais antiga para a mais recente.
    Com «desde» (AAAA-MM-DD) nem se abrem os ficheiros que não foram escritos depois dessa data (não pesa no servidor)."""
    out = []
    for f in _ficheiros():
        if desde:
            try:
                if datetime.date.fromtimestamp(os.path.getmtime(f)).isoformat() < desde:
                    continue
            except OSError:
                continue
        try:
            with open(f, encoding="utf-8", errors="replace") as fh:
                for linha in fh:
                    linha = linha.rstrip("\n")
                    m = _RE_ENTRADA.match(linha)
                    if m:
                        out.append({"data": m.group(1), "hora": m.group(2), "nivel": m.group(3), "texto": m.group(4)})
                    elif out:
                        out[-1]["texto"] += "\n" + linha
        except OSError:
            continue
    for e in out:  # já com o texto completo (a mensagem costuma vir nas linhas seguintes)
        if e["nivel"] == "ERROR" and _RUIDO.search(e["texto"]):
            e["nivel"] = "INFO"  # ruído do registo antigo: já não conta como erro
    return out


# Código curto de cada tipo de problema (aparece no registo e em docs/se-nao-abre.md, com a solução de cada um)
_CODIGOS = [
    ("SGQ-PORTA", re.compile(r"A porta \d+|Já há um SGQ|WinError 10048|Address already in use")),
    ("SGQ-EMAIL", re.compile(r"E-mail|SMTP|smtp")),
    ("SGQ-COPIA", re.compile(r"[Cc]ópia|backup|pg_dump|pg_restore")),
    ("SGQ-ATUAL", re.compile(r"[Aa]tualiza|[Rr]eversão|não respondeu a si próprio")),
    ("SGQ-BD", re.compile(r"PostgreSQL|base de dados|psycopg|pool|connection|ligação à base")),
    ("SGQ-REDE", re.compile(r"cliente fechou|ConnectionError|Broken pipe|timed out")),
    ("SGQ-REINICIO", re.compile(r"Reinício|reinício|Servidor arrancado")),
]


def codigo(e):
    """Código do tipo de problema (SGQ-PORTA, SGQ-EMAIL…); «SGQ-PROG» para um erro do próprio programa sem tipo conhecido."""
    t = e.get("texto", "")
    for c, rx in _CODIGOS:
        if rx.search(t):
            return c
    return "SGQ-PROG" if e.get("nivel") in ("ERROR", "CRITICAL") else ""


def ler_log(nivel="", de="", ate="", texto="", limite=200, semana="", cat=""):
    """Entradas mais recentes primeiro. «nivel»: mostra esse nível e os mais graves (WARNING, ERROR…); «cat»: programa, ambiente, aviso ou info (vazio = tudo);
    «texto»: contém. Os avisos e as falhas do ambiente que se repetem iguais aparecem uma só vez, com o número de ocorrências.
    Por omissão mostra só UMA semana (segunda a domingo; «semana» = um dia dessa semana, vazio = a atual); «de»/«ate» (AAAA-MM-DD) escolhem outro intervalo."""
    if not de and not ate:
        de, ate = _semana(semana)
    minimo = _ORDEM.get((nivel or "").upper(), 0)
    t = (texto or "").strip().lower()
    limite = max(1, min(int(limite or 200), MAX_LINHAS))
    res = []
    total = 0
    vistos = {}
    for e in reversed(_entradas(de)):
        e["cat"] = categoria(e)
        e["codigo"] = codigo(e)
        if cat and e["cat"] != cat:
            continue
        if _ORDEM.get(e["nivel"], 1) < minimo:
            continue
        if de and e["data"] < de:
            continue
        if ate and e["data"] > ate:
            continue
        if t and t not in e["texto"].lower():
            continue
        if e["cat"] in ("ambiente", "aviso"):  # repetições iguais juntam-se numa só linha (a mais recente), com a contagem
            k = (e["nivel"], e["texto"])
            if k in vistos:
                vistos[k]["n"] += 1
                vistos[k]["primeira"] = "%s %s" % (e["data"], e["hora"])
                continue
            e["n"] = 1
            vistos[k] = e
        total += 1
        if len(res) < limite:
            res.append(e)
    tamanho = sum(os.path.getsize(f) for f in _ficheiros())
    return {"entradas": res, "total": total, "tamanho": tamanho, "ficheiros": len(_ficheiros()), "de": de, "ate": ate}


def limpar_log():
    """Esvazia o registo (servidor.log e os 3 anteriores). Devolve quantos ficheiros tinha."""
    n = 0
    base = os.path.join(DADOS, "servidor.log")
    for f in (base + ".3", base + ".2", base + ".1"):
        try:
            os.remove(f)
            n += 1
        except OSError:
            pass
    try:
        if os.path.getsize(base):
            open(base, "w").close()  # o ficheiro atual continua aberto pelo registo: esvazia-se em vez de apagar
            n += 1
    except OSError:
        pass
    return n


def log_completo():
    """Texto de todo o registo disponível (para descarregar e enviar ao suporte)."""
    partes = []
    for f in _ficheiros():
        try:
            with open(f, encoding="utf-8", errors="replace") as fh:
                partes.append(fh.read())
        except OSError:
            continue
    return "".join(partes).encode("utf-8")


def resumo_erros(dias=7):
    """Quantos erros/avisos nos últimos dias (para o separador mostrar logo se há problemas)."""
    desde = (datetime.date.today() - datetime.timedelta(days=dias)).isoformat()
    erros = avisos = ambiente = 0
    for e in _entradas(desde):
        if e["data"] < desde:
            continue
        c = categoria(e)
        if c == "programa":
            erros += 1
        elif c == "ambiente":
            ambiente += 1
        elif c == "aviso":
            avisos += 1
    return {"erros": erros, "ambiente": ambiente, "avisos": avisos, "dias": dias}


from sgq.nucleo.constantes import DADOS


def _acrescentar_estado_bd(z):
    """Ao pacote do suporte junta (sem dados de pessoas nem senhas): saúde do sistema, tamanho de cada tabela, verificação de integridade e erros dos últimos 7 dias.
    Cada parte falha sozinha (fica uma nota no ficheiro) para o pacote nunca deixar de ser gerado."""
    import json
    from sgq.nucleo.bd_acesso import ligar

    def parte(nome, fn):
        try:
            z.writestr(nome, fn())
        except Exception as x:
            z.writestr(nome, "Não foi possível gerar esta parte: %s\n" % x)

    c = ligar()
    try:
        def saude():
            from sgq.comum.acesso.saude import estado_saude
            return json.dumps(estado_saude(c), ensure_ascii=False, indent=2)

        def tabelas():
            from sgq.nucleo.guia_bd import listar_tabelas
            g = listar_tabelas(c)
            lin = ["Banco: %s · %.1f MB · %s" % (g["bd"], g["bytes"] / 1048576, g["versao"]), "", "%-48s %10s %12s  %s" % ("tabela", "linhas", "peso (KB)", "o que guarda")]
            for t in sorted(g["tabelas"], key=lambda t: -t["total"]):
                lin.append("%-48s %10d %12d  %s" % (t["nome"], t["linhas"], t["total"] // 1024, t["descricao"]))
            return "\n".join(lin) + "\n"

        def integridade():
            from sgq.comum.acesso.suporte import verificar_integridade
            r = verificar_integridade(c)
            lin = ["Verificação de integridade em %s: %d problema(s)" % (r["em"], r["problemas"]), ""]
            for v in r["verificacoes"]:
                lin.append("[%s] %s (%d)" % (v["gravidade"], v["titulo"], v["n"]))
            return "\n".join(lin) + "\n"

        parte("saude.json", saude)
        parte("base-de-dados.txt", tabelas)
        parte("integridade.txt", integridade)
    finally:
        c.close()
    parte("erros-recentes.txt", lambda: "\n\n".join("%s %s [%s] %s" % (e["data"], e["hora"], e["codigo"] or e["nivel"], e["texto"]) for e in ler_log("WARNING", "", "", "", 200, "", "programa")["entradas"]) or "Sem erros do programa esta semana.")


def pacote_suporte():
    """Um .zip para enviar ao suporte: registos do servidor, estado das atualizações (histórico, pendente, reversão automática) e o estado dos ficheiros do site.
    Não leva a base de dados, o config.ini nem senhas."""
    import io
    import platform
    import zipfile
    from sgq.nucleo.versao import VERSAO, estado_ficheiros
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        linhas = ["SGQ versão do servidor: %s" % VERSAO, "Python: %s" % platform.python_version(), "Sistema: %s" % platform.platform(),
                  "Gerado em: %s" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "", "Ficheiros do site (build instalado / esperado):"]
        for x in estado_ficheiros():
            linhas.append("  %s  %s / %s  %s" % ("ok " if x["ok"] else "ERRO", x["tem"], x["esperado"], x["f"]))
        z.writestr("estado.txt", "\n".join(linhas) + "\n")
        for f in _ficheiros():
            z.write(f, "registos/" + os.path.basename(f))
        _acrescentar_estado_bd(z)
        pasta = os.path.join(DADOS, "atualizacoes")
        for nome in ("historico.json", "pendente.json", "reversao-automatica.json"):
            caminho = os.path.join(pasta, nome)
            if os.path.isfile(caminho):
                z.write(caminho, "atualizacoes/" + nome)
    return buf.getvalue()
