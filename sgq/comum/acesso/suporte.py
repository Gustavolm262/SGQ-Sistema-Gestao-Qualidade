"""Ferramentas do suporte (Manutenção › Ferramentas): «ver como» outro utilizador, verificação de integridade dos dados e histórico de um registo.

Tudo aqui só é pedido por quem tem a Manutenção liberada (ver PREFIXOS em manutencao.py: «/api/suporte»). A verificação só LÊ; as correções são
poucas, seguras (apagar o que já não aponta para nada) e ficam na Auditoria."""

from sgq.nucleo.auditoria import auditar
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.util import agora


# ---------------------------------------------------------------- ver como
def utilizadores_ver_como(c, atual):
    """Utilizadores ativos que o suporte pode ver (todos menos o próprio)."""
    return [{"id": r["id"], "username": r["username"], "nome": r["nome"] or r["username"], "papel": r["papel"]}
            for r in c.execute("SELECT u.id, u.username, u.papel, p.nome FROM utilizadores u LEFT JOIN pessoas p ON p.id=u.pessoa_id "
                               "WHERE u.ativo=1 ORDER BY LOWER(u.username)").fetchall() if r["username"].lower() != str(atual).lower()]


# ---------------------------------------------------------------- integridade
# Cada verificação: id, título, explicação, gravidade se houver casos (erro | aviso | info), SQL que lista os casos (1.ª coluna = texto de exemplo),
# e, se existir, o SQL da correção segura (apaga só o que já não aponta para nada).
def _verificacoes():
    agora_ = agora()
    return [
        dict(id="acesso_util", titulo="Acessos a registos dados a utilizadores que já não existem", gravidade="aviso",
             explica="Restrições de acesso (quem pode ver um registo) que apontam para um utilizador apagado. Não fazem mal, só ocupam espaço.",
             sql="SELECT entidade || ' ' || registo FROM acesso_registo WHERE tipo='utilizador' AND ref NOT IN (SELECT id FROM utilizadores)",
             corrige="DELETE FROM acesso_registo WHERE tipo='utilizador' AND ref NOT IN (SELECT id FROM utilizadores)"),
        dict(id="acesso_setor", titulo="Acessos a registos dados a setores que já não existem", gravidade="aviso",
             explica="O mesmo, para setores apagados.",
             sql="SELECT entidade || ' ' || registo FROM acesso_registo WHERE tipo='setor' AND ref NOT IN (SELECT id FROM setores)",
             corrige="DELETE FROM acesso_registo WHERE tipo='setor' AND ref NOT IN (SELECT id FROM setores)"),
        dict(id="sessoes_exp", titulo="Sessões de login já expiradas", gravidade="info",
             explica="Ninguém as usa; são limpas sozinhas, mas pode limpar já.",
             sql="SELECT 'sessão de ' || criado_em FROM sessoes WHERE expira_em < ?", args=(agora_,),
             corrige="DELETE FROM sessoes WHERE expira_em < ?", args_corrige=(agora_,)),
        dict(id="sem_admin", titulo="Não há nenhum administrador ativo", gravidade="erro",
             explica="Sem administradores ninguém consegue gerir utilizadores. Ative ou crie um administrador (ou use o utilizador «suporte»).",
             sql="SELECT 'sem administrador' WHERE NOT EXISTS (SELECT 1 FROM utilizadores WHERE papel='admin' AND ativo=1)"),
        dict(id="util_sem_pessoa", titulo="Utilizadores ativos sem uma pessoa associada", gravidade="info",
             explica="Sem pessoa, o nome nas fichas e nas notificações aparece como o nome de utilizador. Associe-o em Configurações › Pessoas e acessos.",
             sql="SELECT username FROM utilizadores WHERE ativo=1 AND pessoa_id IS NULL AND LOWER(username) <> 'suporte' ORDER BY username"),
        dict(id="email_preso", titulo="E-mails que não conseguem sair (muitas tentativas falhadas)", gravidade="aviso",
             explica="Mensagens que falharam 5 ou mais vezes. Veja o erro em Configurações › E-mail (conta, servidor, palavra-passe).",
             sql="SELECT destino || ' – ' || COALESCE(erro, '') FROM fila_email WHERE enviado_em IS NULL AND tentativas >= 5 ORDER BY id DESC"),
        dict(id="pessoas_duplicadas", titulo="Pessoas ativas com o mesmo nome", gravidade="info",
             explica="Podem ser a mesma pessoa registada duas vezes (e as fichas ficam repartidas por dois cadastros).",
             sql="SELECT MIN(nome) FROM pessoas WHERE ativo=1 GROUP BY LOWER(TRIM(nome)) HAVING COUNT(*) > 1"),
        dict(id="email_invalido", titulo="Pessoas com um e-mail que não parece válido", gravidade="aviso",
             explica="O envio por e-mail para estas pessoas vai falhar. Corrija o e-mail em Pessoas.",
             sql="SELECT nome || ' – ' || email FROM pessoas WHERE ativo=1 AND COALESCE(email, '') <> '' AND email NOT LIKE ?", args=("%_@_%._%",)),
    ]


def _ficheiros_vazios(c):
    """Colunas de ficheiros (bytea) com conteúdo de 0 bytes: um PDF/foto que se perdeu ao gravar."""
    casos = []
    for r in c.execute("SELECT table_schema AS e, table_name AS t, column_name AS n FROM information_schema.columns "
                       "WHERE data_type='bytea' AND table_schema NOT IN ('pg_catalog','information_schema') ORDER BY 1,2,3").fetchall():
        try:
            n = c.execute('SELECT COUNT(*) AS n FROM "%s"."%s" WHERE octet_length("%s") = 0' % (r["e"], r["t"], r["n"])).fetchone()["n"]
        except Exception:
            continue
        if n:
            casos.append("%s.%s (%s): %d ficheiro(s) vazio(s)" % (r["e"], r["t"], r["n"], n))
    return casos


def verificar_integridade(c):
    """Corre todas as verificações (só leitura). Cada uma: {id, titulo, explica, gravidade, n, exemplos[até 8], corrigivel}; n = 0 quer dizer que está tudo bem."""
    out = []
    for v in _verificacoes():
        try:
            linhas = [str(r[0]) for r in c.execute(v["sql"], v.get("args", ())).fetchall()]
        except Exception as x:
            linhas = []
            v = dict(v, explica=v["explica"] + " (Não foi possível verificar: %s)" % str(x)[:120])
        out.append({"id": v["id"], "titulo": v["titulo"], "explica": v["explica"], "gravidade": v["gravidade"] if linhas else "ok", "n": len(linhas),
                    "exemplos": linhas[:8], "corrigivel": bool(v.get("corrige")) and bool(linhas)})
    vazios = _ficheiros_vazios(c)
    out.append({"id": "ficheiros_vazios", "titulo": "Ficheiros ou fotos guardados vazios (0 bytes)", "explica": "Um anexo que se perdeu ao gravar: abre vazio. Peça para anexar de novo.",
                "gravidade": "aviso" if vazios else "ok", "n": len(vazios), "exemplos": vazios[:8], "corrigivel": False})
    from sgq.nucleo.guia_bd import T
    novas = [r[0] for r in c.execute("SELECT n.nspname || '.' || c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
                                      "WHERE c.relkind='r' AND n.nspname NOT IN ('pg_catalog','information_schema','pg_toast') ORDER BY 1").fetchall() if r[0] not in T]
    out.append({"id": "sem_guia", "titulo": "Tabelas sem descrição no guia da base de dados", "explica": "Tabelas novas: quem programa deve descrevê-las em guia_bd.py.",
                "gravidade": "info" if novas else "ok", "n": len(novas), "exemplos": novas[:8], "corrigivel": False})
    return {"em": agora(), "verificacoes": out, "problemas": sum(1 for x in out if x["gravidade"] in ("erro", "aviso"))}


def corrigir_integridade(c, u, ids):
    """Aplica só as correções seguras pedidas (e que existem). Devolve {id: quantos}; regista na Auditoria."""
    feito = {}
    por_id = {v["id"]: v for v in _verificacoes()}
    for i in ids or []:
        v = por_id.get(i)
        if not v or not v.get("corrige"):
            continue
        n = c.execute("SELECT COUNT(*) FROM (%s) x" % v["sql"], v.get("args", ())).fetchone()[0]
        if n:
            with c:
                c.execute(v["corrige"], v.get("args_corrige", ()))
                auditar(c, u["username"], "corrigir", "integridade", None, v["id"], "%s: %d registo(s) limpos" % (v["titulo"], n))
        feito[i] = n
    return feito


# ---------------------------------------------------------------- histórico de um registo
def historico_registo(c, q):
    """Tudo o que a Auditoria sabe sobre um registo (pela referência, ex. «RMM-0012», ou por texto do detalhe) e o que foi apagado e está na Reciclagem."""
    q = (q or "").strip()
    if len(q) < 2:
        raise ErroHTTP(400, "Escreva pelo menos 2 letras ou números (por exemplo o número do registo).")
    like = "%" + q.lower() + "%"
    aud = [{"id": r["id"], "quando": r["quando"], "utilizador": r["utilizador"], "acao": r["acao"], "entidade": r["entidade"], "ref": r["referencia"] or "",
            "detalhe": (r["detalhe"] or "")[:400]}
           for r in c.execute("SELECT id, quando, utilizador, acao, entidade, referencia, detalhe FROM auditoria "
                              "WHERE LOWER(COALESCE(referencia,'')) LIKE ? OR LOWER(COALESCE(detalhe,'')) LIKE ? OR COALESCE(entidade_id,'') = ? "
                              "ORDER BY id DESC LIMIT 200", (like, like, q)).fetchall()]
    apag = [{"id": r["id"], "entidade": r["entidade"], "titulo": r["titulo"], "por": r["apagado_por"] or "", "em": r["apagado_em"] or ""}
            for r in c.execute("SELECT id, entidade, titulo, apagado_por, apagado_em FROM lixeira WHERE LOWER(titulo) LIKE ? OR ref_id = ? ORDER BY id DESC LIMIT 50",
                               (like, q)).fetchall()]
    return {"q": q, "auditoria": aud, "apagados": apag, "limite": 200}
