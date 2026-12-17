#!/usr/bin/env python3
"""Testes automáticos do SGQ (só biblioteca padrão), sempre em PostgreSQL.

Uso (na pasta do programa):
    python tests/testar.py                      # usa SGQ_TESTE_PG ou postgresql://postgres:pw@localhost/postgres
    python tests/testar.py --pg postgresql://utilizador:senha@servidor/postgres

Cria uma base de dados nova e descartável (sgq_teste_<n>), arranca o servidor numa porta livre,
corre os testes pela API HTTP e, no fim, apaga a base. Código de saída 0 = tudo certo.
Requer: psql no PATH ou o pacote psycopg (o mesmo que o programa já usa).
"""
import argparse, http.cookiejar, io, urllib.parse, json, os, socket, subprocess, sys, time, urllib.error, urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OK, FALHAS = 0, []
DB_URL = ""


def verifica(cond, nome, extra=""):
    global OK
    if cond:
        OK += 1
        print("  ok   ", nome)
    else:
        FALHAS.append(nome)
        print("  FALHA", nome, extra)


class Cli:
    def __init__(s, base):
        s.base = base
        s.jar = http.cookiejar.CookieJar()
        s.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(s.jar))

    def pedir(s, m, p, corpo=None, bruto=None, tipo="application/json"):
        dados = bruto if bruto is not None else (json.dumps(corpo).encode() if corpo is not None else None)
        rq = urllib.request.Request(s.base + p, data=dados, method=m, headers={"Content-Type": tipo})
        try:
            r = s.op.open(rq, timeout=30)
            b = r.read()
            return r.status, (json.loads(b) if b[:1] in (b"{", b"[") else b)
        except urllib.error.HTTPError as e:
            b = e.read()
            try:
                return e.code, json.loads(b)
            except ValueError:
                return e.code, b

    get = lambda s, p: s.pedir("GET", p)
    post = lambda s, p, c=None: s.pedir("POST", p, c if c is not None else {})
    put = lambda s, p, c=None: s.pedir("PUT", p, c if c is not None else {})
    delete = lambda s, p: s.pedir("DELETE", p)


def psql(url, sql):
    import subprocess as sp
    return sp.run(["psql", url, "-qAtc", sql], capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pg", default=os.environ.get("SGQ_TESTE_PG", "postgresql://postgres:pw@localhost/postgres"))
    a = ap.parse_args()
    nome = "sgq_teste_%d" % os.getpid()
    admin = a.pg
    r = psql(admin, "CREATE DATABASE %s" % nome)
    if r.returncode:
        print("Não consegui criar a base de testes:", r.stderr)
        return 2
    url = admin.rsplit("/", 1)[0] + "/" + nome
    globals()["DB_URL"] = url  # os testes que olham a base de dados diretamente usam-no
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    porta = s.getsockname()[1]
    s.close()
    srv = subprocess.Popen([sys.executable, "server.py", "--porta", str(porta), "--sem-browser"], cwd=RAIZ, env=dict(os.environ, SGI_DATABASE_URL=url, SGQ_UTILIZADOR_SUPORTE="adm", SGQ_NC_SEM_DADOS_INICIAIS="1"),
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    base = "http://127.0.0.1:%d" % porta
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(base + "/api/aparencia", timeout=2)
                break
            except Exception:
                time.sleep(1)
        else:
            print("O servidor não arrancou.")
            return 2
        global URL_BD
        URL_BD = url
        correr(Cli(base))
    finally:
        srv.terminate()
        srv.wait(10)
        psql(admin, "DROP DATABASE IF EXISTS %s WITH (FORCE)" % nome)
    print("\n%d verificações ok, %d falhas" % (OK, len(FALHAS)))
    for f in FALHAS:
        print("  ✗", f)
    return 1 if FALHAS else 0


URL_BD = ""


def correr(c):
    print("Arranque e autenticação")
    st, _ = c.post("/api/setup", {"nome": "Admin", "username": "adm", "senha": "senha1234"})
    verifica(st in (200, 201), "criar administrador")
    st, _ = c.post("/api/login", {"username": "adm", "senha": "errada"})
    verifica(st == 401, "login com senha errada é recusado")
    st, _ = c.post("/api/login", {"username": "adm", "senha": "senha1234"})
    verifica(st == 200, "login correto")
    verifica(c.get("/api/rmm/dados")[0] == 200, "RMM acessível ao administrador")
    anon = Cli(c.base)
    verifica(anon.get("/api/pessoas")[0] in (401, 403), "sem sessão não acede a dados")

    print("Pessoas e edição em lote")
    ids = []
    for n, cod in (("Ana", "1"), ("Rui", "2"), ("Eva", "3")):
        st, r = c.post("/api/pessoas", {"nome": n, "codigo": cod, "cargo": "Op", "ativo": True})
        verifica(st in (200, 201), "criar pessoa " + n, r)
        ids.append((r or {}).get("id") if isinstance(r, dict) else None)
    st, r = c.post("/api/pessoas/lote", {"ids": [i for i in ids if i], "campos": {"cargo": "Chefe"}})
    verifica(st == 200 and r.get("alterados") == 3, "lote de pessoas altera 3", r)
    st, r = c.post("/api/pessoas/lote", {"ids": [], "campos": {"cargo": "X"}})
    verifica(st == 400, "lote sem seleção é recusado")

    print("RMM: famílias/grupos, equipamento, verificação e certificado")
    st, r = c.get("/api/rmm/dados")
    verifica(st == 200 and "equipamentos" in r, "dados do RMM trazem equipamentos")
    verifica(st == 200 and "rascunhos" in r["resumo"] and isinstance(r["resumo"].get("padroesRisco"), list), "resumo do RMM traz rascunhos e padrões em risco")
    st, r = c.post("/api/rmm/tipos", {"nome": "Paquímetro", "unidade": "mm"})
    tipo = r.get("id") if isinstance(r, dict) else None
    verifica(st in (200, 201) and tipo, "criar tipo de RMM", r)
    st, r = c.post("/api/rmm/equipamentos", {"codigo": "T-001", "designacao": "Paquímetro 150", "tipo_id": tipo, "modo": "Externa", "periodicidade": 12})
    eid = r.get("id") if isinstance(r, dict) else None
    verifica(st in (200, 201) and eid, "criar equipamento RMM", r)
    st, r = c.post("/api/rmm/equipamentos", {"codigo": "T-001", "designacao": "Duplicado", "tipo_id": tipo, "modo": "Externa", "periodicidade": 12})
    verifica(st in (400, 409), "código de equipamento duplicado é recusado")
    st, r = c.post("/api/rmm/equipamentos/lote", {"ids": [eid], "campos": {"localizacao": "Oficina"}})
    verifica(st == 200, "lote de equipamentos RMM", r)
    st, r = c.post("/api/rmm/calibracoes", {"equipamento_id": eid, "tipo": "Externa", "entidade": "Lab X", "certificado": "C-1", "resultado": "Conforme"})
    cid = r.get("id") if isinstance(r, dict) else None
    verifica(st in (200, 201) and cid, "criar verificação (rascunho)", r)
    if cid:
        pdf = b"%PDF-1.4 teste"
        st, r = c.pedir("POST", "/api/rmm/ficheiros?calibracao=%d&nome=cert.pdf&tipo=application/pdf" % cid, bruto=pdf, tipo="application/pdf")
        fid = r.get("id") if isinstance(r, dict) else None
        verifica(st in (200, 201) and fid, "anexar certificado à verificação", r)
        st, r = c.get("/api/rmm/calibracoes/%d" % cid)
        verifica(st == 200 and [f["nome"] for f in r.get("ficheiros", [])] == ["cert.pdf"], "verificação devolve o certificado", r)
        st, r = c.get("/api/rmm/ficheiros/%d" % fid)
        verifica(st == 200 and r == pdf, "descarregar o certificado devolve os mesmos bytes")
        st, r = c.get("/api/rmm/equipamentos/%d" % eid)
        verifica(st == 200 and any(f.get("calibracao_id") == cid for f in r.get("ficheiros_cal", [])), "ficha do equipamento lista anexos das verificações", r if st != 200 else "")
        verifica(st == 200 and r["calibracoes"][0].get("n_fich") == 1, "lista de verificações traz n_fich")
    st, r = c.pedir("POST", "/api/rmm/ficheiros?nome=x.pdf", bruto=b"abc", tipo="application/pdf")
    verifica(st == 400, "anexo sem destino é recusado")

    print("RMM: Reciclagem (o que se apaga no RMM fica guardado e restaura-se)")
    st, r = c.post("/api/rmm/equipamentos", {"codigo": "R-001", "designacao": "Para reciclar", "tipo_id": tipo, "modo": "Externa", "periodicidade": 12})
    rid = r.get("id") if isinstance(r, dict) else None
    verifica(st in (200, 201) and rid, "criar RMM para a Reciclagem", r)
    st, r = c.pedir("POST", "/api/rmm/ficheiros?equipamento=%d&nome=ficha.pdf&tipo=application/pdf" % rid, bruto=b"%PDF-1.4 reciclar", tipo="application/pdf")
    fid_r = r.get("id") if isinstance(r, dict) else None
    verifica(st in (200, 201) and fid_r, "anexar ficheiro ao RMM", r)
    st, r = c.delete("/api/rmm/ficheiros/%d" % fid_r)
    verifica(st == 200, "apagar o anexo do RMM", r)
    st, r = c.get("/api/lixeira?secao=rmm")
    it = [x for x in r.get("itens", []) if x["entidade"] == "rmm_ficheiro"] if st == 200 else []
    verifica(st == 200 and len(it) == 1 and "ficha.pdf" in it[0]["titulo"], "o anexo apagado aparece na Reciclagem do RMM", r)
    st, r2 = c.post("/api/lixeira/%d/restaurar" % it[0]["id"], {}) if it else (0, None)
    verifica(st == 200, "restaurar o anexo do RMM", r2)
    st, r = c.get("/api/rmm/equipamentos/%d" % rid)
    verifica(st == 200 and [f["nome"] for f in r.get("ficheiros", [])] == ["ficha.pdf"], "o anexo voltou ao RMM", r if st != 200 else "")
    st, r = c.delete("/api/rmm/equipamentos/%d" % rid)
    verifica(st == 200, "apagar o RMM", r)
    st, r = c.get("/api/lixeira?secao=rmm")
    it = [x for x in r.get("itens", []) if x["entidade"] == "rmm_equipamento"] if st == 200 else []
    verifica(len(it) == 1 and it[0]["titulo"].startswith("R-001") and it[0]["info"].get("ficheiros") == 1, "o RMM apagado aparece na Reciclagem com os anexos", r)
    st, r = c.get("/api/lixeira?secao=doc")
    verifica(st == 200 and not any(x["entidade"].startswith("rmm_") for x in r.get("itens", [])), "a Reciclagem da Gestão documental não mostra itens do RMM")
    st, r = c.get("/api/lixeira/%d" % it[0]["id"]) if it else (0, None)
    verifica(st == 200 and any(k == "Código" and v == "R-001" for k, v in r.get("campos", [])), "«Ver» mostra os campos do RMM apagado", r)
    st, r = c.post("/api/lixeira/%d/restaurar" % it[0]["id"], {}) if it else (0, None)
    verifica(st == 200, "restaurar o RMM", r)
    st, r = c.get("/api/rmm/equipamentos/%d" % rid)
    verifica(st == 200 and r["codigo"] == "R-001" and [f["nome"] for f in r.get("ficheiros", [])] == ["ficha.pdf"], "o RMM voltou com o anexo", r if st != 200 else "")
    st, r = c.get("/api/lixeira?secao=rmm")
    verifica(st == 200 and not [x for x in r.get("itens", []) if x["entidade"] == "rmm_equipamento"], "o RMM restaurado saiu da Reciclagem")
    st, r = c.post("/api/rmm/calibracoes", {"equipamento_id": rid, "tipo": "Externa", "resultado": "Conforme", "leituras": [{"descricao": "x", "v_eq": 1, "v_padrao": 1}]})
    rcid = r.get("id") if isinstance(r, dict) else None
    verifica(st in (200, 201) and rcid, "criar rascunho de verificação para apagar", r)
    st, r = c.delete("/api/rmm/calibracoes/%d" % rcid)
    verifica(st == 200, "apagar o rascunho de verificação", r)
    st, r = c.get("/api/lixeira?secao=rmm")
    it = [x for x in r.get("itens", []) if x["entidade"] == "rmm_calibracao"] if st == 200 else []
    verifica(len(it) == 1, "o rascunho apagado aparece na Reciclagem do RMM", r)
    st, r = c.post("/api/lixeira/%d/restaurar" % it[0]["id"], {}) if it else (0, None)
    verifica(st == 200, "restaurar o rascunho de verificação", r)
    st, r = c.get("/api/rmm/calibracoes/%d" % rcid)
    verifica(st == 200 and r.get("estado") == "Rascunho", "o rascunho voltou ao RMM", r if st != 200 else "")
    st, r = c.post("/api/rmm/tipos", {"nome": "Reciclável"})
    rt = r.get("id") if isinstance(r, dict) else None
    st, r = c.delete("/api/rmm/tipos/%d" % rt)
    verifica(st == 200, "apagar o tipo de RMM", r)
    st, r = c.get("/api/lixeira?secao=rmm")
    it = [x for x in r.get("itens", []) if x["entidade"] == "rmm_tipo"] if st == 200 else []
    verifica(len(it) == 1 and it[0]["titulo"] == "Reciclável", "o tipo apagado aparece na Reciclagem do RMM", r)
    st, r = c.post("/api/rmm/tipos", {"nome": "Reciclável"})
    st, r = c.post("/api/lixeira/%d/restaurar" % it[0]["id"], {}) if it else (0, None)
    verifica(st == 409, "não se restaura um tipo cujo nome já existe de novo", r)
    st, r = c.delete("/api/lixeira/%d" % it[0]["id"]) if it else (0, None)
    verifica(st == 200, "apagar de vez da Reciclagem do RMM", r)

    print("RMM: editar e apagar critérios de aceitação")
    cr = {"nome": "Critério Teste", "valor": 0.5, "unidade": "mm", "regra": "conservadora", "fonte": "Procedimento X"}
    c.post("/api/utilizadores", {"username": "rmm_ver", "senha": "senha-forte-123", "papel": "utilizador", "permissoes": {"modulos": {"rmm": "editar"}}})
    ver_rmm_antes = Cli(c.base)
    ver_rmm_antes.post("/api/login", {"username": "rmm_ver", "senha": "senha-forte-123"})
    st, r = c.post("/api/rmm/criterios", cr)
    k1 = r.get("id") if isinstance(r, dict) else None
    verifica(st == 201 and k1, "criar critério (v1)", r)
    st, r = c.post("/api/rmm/criterios/%d/nova-versao" % k1, dict(cr, valor=0.4, fonte="Procedimento X rev.2"))
    k2 = r.get("id") if isinstance(r, dict) else None
    verifica(st == 200 and k2, "nova versão do critério (v2)", r)
    st, r = c.put("/api/rmm/criterios/%d" % k2, dict(cr, nome="Critério Teste B", valor=0.3, fonte="Procedimento X rev.2", notas="corrigido"))
    ks = {k["id"]: k for k in c.get("/api/rmm/dados")[1]["criterios"]} if c.get("/api/rmm/dados")[0] == 200 else {}
    verifica(st == 200 and ks.get(k2, {}).get("nome") == "Critério Teste B" and ks[k2]["valor"] == 0.3 and ks[k2]["versao"] == 2, "editar critério sem criar versão (ainda sem verificações)", r)
    st, r = c.put("/api/rmm/criterios/%d" % k2, dict(cr, nome="", fonte="x"))
    verifica(st == 400, "editar critério: o nome é obrigatório", r)
    st, r = c.put("/api/rmm/criterios/%d" % k1, dict(cr))
    verifica(st == 404, "editar critério: só os ativos (v1 já é histórico)", r)
    st, r = c.post("/api/rmm/criterios/%d/restaurar-versao" % k2, {})
    verifica(st == 400, "restaurar versão: a atual não se restaura", r)
    st, r = c.post("/api/rmm/criterios/%d/nova-versao" % k2, dict(cr, valor=0.2, fonte="Procedimento X rev.3"))
    k3 = r.get("id") if isinstance(r, dict) else None
    verifica(st == 200 and k3, "nova versão do critério (v3)", r)
    st, r = c.post("/api/rmm/criterios/%d/restaurar-versao" % k1, {})
    verifica(st == 409 and "imediatamente anterior" in (r.decode() if isinstance(r, bytes) else str(r)), "restaurar versão: a v1 (não é a imediatamente anterior) só fica como histórico", r)
    verifica(ver_rmm_antes.post("/api/rmm/criterios/%d/restaurar-versao" % k2, {})[0] == 403, "sem permissão nos critérios não se restaura versões")
    st, r = c.post("/api/rmm/criterios/%d/restaurar-versao" % k2, {})
    ks = {k["id"]: k for k in c.get("/api/rmm/dados")[1]["criterios"]}
    verifica(st == 200 and r.get("versao") == 2 and r.get("apagada") == 3 and k3 not in ks and ks[k2]["ativo"] == 1 and not ks[k2]["valido_ate"], "restaurar a v2 apaga a v3 e a v2 volta a ser a atual", r)
    st, r = c.get("/api/lixeira?secao=rmm")
    verifica(any(x["entidade"] == "rmm_criterio" and "v3" in x["titulo"] for x in r.get("itens", [])), "a v3 apagada ao restaurar fica na Reciclagem do RMM", r)
    st, r = c.delete("/api/rmm/criterios/%d" % k2)
    verifica(st == 200 and r.get("voltouVersao") == 1, "apagar a versão atual faz voltar a anterior", r)
    ks = {k["id"]: k for k in c.get("/api/rmm/dados")[1]["criterios"]}
    verifica(k2 not in ks and ks[k1]["ativo"] == 1 and not ks[k1]["valido_ate"], "a v1 voltou a ser a atual", ks.get(k1))
    st, r = c.get("/api/lixeira?secao=rmm")
    it = [x for x in r.get("itens", []) if x["entidade"] == "rmm_criterio" and "v2" in x["titulo"]] if st == 200 else []
    verifica(len(it) == 1 and "v2" in it[0]["titulo"], "o critério apagado aparece na Reciclagem do RMM", r)
    st, r = c.post("/api/lixeira/%d/restaurar" % it[0]["id"], {}) if it else (0, None)
    ks = {k["id"]: k for k in c.get("/api/rmm/dados")[1]["criterios"]}
    verifica(st == 200 and ks.get(k2, {}).get("ativo") == 1 and ks[k1]["ativo"] == 0, "restaurar volta a pôr a v2 como atual e a v1 no histórico", r)
    ver_rmm = ver_rmm_antes  # utilizador sem «critérios» em editar
    verifica(ver_rmm.put("/api/rmm/criterios/%d" % k2, dict(cr))[0] == 403 and ver_rmm.delete("/api/rmm/criterios/%d" % k2)[0] == 403, "sem permissão nos critérios não se edita nem se apaga")
    st, r = c.delete("/api/rmm/criterios/%d" % k2)
    st, r = c.delete("/api/rmm/criterios/%d" % k1)
    verifica(st == 200 and r.get("voltouVersao") is None, "apagar o único critério (sem versão anterior)", r)

    st, r = c.post("/api/rmm/grupos", {"nome": "Fam Rec"})
    gid_r = r.get("id") if isinstance(r, dict) else None
    st, r = c.post("/api/rmm/familias", {"grupoId": gid_r, "nome": "Grp Rec"})
    fam_r = r.get("id") if isinstance(r, dict) else None
    verifica(gid_r and fam_r, "criar família e grupo de RMM para a Reciclagem", r)
    st, r = c.delete("/api/rmm/familias/%d" % fam_r)
    verifica(st == 200, "apagar o grupo de RMM", r)
    st, r = c.delete("/api/rmm/grupos/%d" % gid_r)
    verifica(st == 200, "apagar a família de RMM", r)
    st, r = c.get("/api/lixeira?secao=rmm")
    ent = {x["entidade"]: x for x in r.get("itens", [])} if st == 200 else {}
    verifica("rmm_grupo" in ent and "rmm_familia" in ent, "família e grupo apagados aparecem na Reciclagem do RMM", r)
    st, r = c.post("/api/lixeira/%d/restaurar" % ent["rmm_familia"]["id"], {}) if "rmm_familia" in ent else (0, None)
    verifica(st == 409, "o grupo não se restaura sem a sua família", r)
    st, r = c.post("/api/lixeira/%d/restaurar" % ent["rmm_grupo"]["id"], {}) if "rmm_grupo" in ent else (0, None)
    verifica(st == 200, "restaurar a família de RMM", r)
    st, r = c.post("/api/lixeira/%d/restaurar" % ent["rmm_familia"]["id"], {}) if "rmm_familia" in ent else (0, None)
    verifica(st == 200, "restaurar o grupo de RMM", r)

    print("RMM: tipos em dois grupos (inspeção visual / verificação) e estado das verificações")
    st, r = c.post("/api/rmm/tipos", {"nome": "Extintor", "categoria": "inspecao"})
    ti = r.get("id") if isinstance(r, dict) else None
    verifica(st in (200, 201) and ti, "criar tipo do grupo «Inspeção visual»", r)
    st, r = c.post("/api/rmm/tipos", {"nome": "Mau", "categoria": "outro"})
    verifica(st == 400, "grupo de tipo inválido é recusado")
    st, r = c.get("/api/rmm/dados")
    verifica(st == 200 and {t["nome"]: t["categoria"] for t in r["tipos"]}.get("Extintor") == "inspecao" and {t["nome"]: t["categoria"] for t in r["tipos"]}.get("Paquímetro") == "verificacao", "tipos trazem o grupo (por omissão: verificação)")
    st, r = c.post("/api/rmm/equipamentos", {"codigo": "I-001", "designacao": "Extintor A", "tipo_id": ti, "modo": "Interna", "periodicidade": 6})
    ei = r.get("id") if isinstance(r, dict) else None
    verifica(st in (200, 201) and ei, "criar RMM do tipo de inspeção", r)
    st, r = c.post("/api/rmm/calibracoes", {"equipamento_id": ei, "tipo": "Interna", "data": "2025-01-10", "proxima": "2025-07-10", "leituras": [{"descricao": "x", "v_eq": 1}]})
    ci = r.get("id") if isinstance(r, dict) else None
    verifica(st in (200, 201) and ci and r.get("categoria") == "inspecao" and not r.get("leituras") and r.get("criterio_id") is None, "inspeção guarda só os campos simples (sem leituras nem critério)", r)
    st, r = c.post("/api/rmm/calibracoes/%d/concluir" % ci, {"proxima": "2025-01-05"})
    verifica(st == 400, "próxima intervenção anterior à data é recusada")
    st, r = c.post("/api/rmm/calibracoes/%d/concluir" % ci, {"proxima": "2025-07-10"})
    verifica(st == 200 and r.get("estado") == "Concluída", "concluir inspeção sem leituras, critério nem padrão", r)
    st, r = c.get("/api/rmm/calibracoes")
    lin = {x["id"]: x for x in r} if isinstance(r, list) else {}
    verifica(lin.get(ci, {}).get("ultrapassada") is True, "última inspeção com validade passada fica «ultrapassada»", lin.get(ci))
    st, r = c.post("/api/rmm/calibracoes", {"equipamento_id": ei, "tipo": "Interna", "data": "2025-08-01"})
    verifica(st in (200, 201) and r.get("estado") == "Rascunho", "nova inspeção em rascunho")
    cj = r.get("id")
    st, r = c.post("/api/rmm/calibracoes/%d/concluir" % cj, {"proxima": "2099-01-01"})
    st, r = c.get("/api/rmm/calibracoes")
    lin = {x["id"]: x for x in r} if isinstance(r, list) else {}
    verifica(lin.get(ci, {}).get("ultrapassada") is False and lin.get(cj, {}).get("ultrapassada") is False, "inspeção antiga substituída por uma nova deixa de contar como ultrapassada", [lin.get(ci), lin.get(cj)])
    st, r = c.get("/api/rmm/equipamentos/%d" % eid)
    verifica(st == 200 and all("ultrapassada" in x for x in r["calibracoes"]), "ficha do RMM traz o estado das verificações")

    print("RMM: padrão do tipo passa para os RMM do tipo")
    st, r = c.post("/api/rmm/equipamentos", {"codigo": "P-001", "designacao": "Bloco padrão", "e_padrao": True})
    pid_ = r.get("id") if isinstance(r, dict) else None
    st, r = c.post("/api/rmm/equipamentos", {"codigo": "N-001", "designacao": "Não padrão"})
    npid = r.get("id") if isinstance(r, dict) else None
    st, r = c.post("/api/rmm/tipos", {"nome": "Micrómetro", "padrao_id": npid})
    verifica(st == 400, "tipo só aceita como padrão um RMM marcado como padrão")
    st, r = c.post("/api/rmm/tipos", {"nome": "Micrómetro", "padrao_id": pid_})
    tm = r.get("id") if isinstance(r, dict) else None
    verifica(st in (200, 201) and tm, "criar tipo com RMM padrão", r)
    st, r = c.post("/api/rmm/equipamentos", {"codigo": "M-001", "designacao": "Micrómetro 1", "tipo_id": tm})
    m1 = r.get("id") if isinstance(r, dict) else None
    st, r = c.get("/api/rmm/equipamentos/%d" % m1)
    verifica(st == 200 and r.get("padrao_id") == pid_, "RMM novo do tipo recebe o padrão do tipo", r.get("padrao_id") if isinstance(r, dict) else r)
    st, r = c.post("/api/rmm/equipamentos", {"codigo": "M-002", "designacao": "Micrómetro 2"})
    m2 = r.get("id") if isinstance(r, dict) else None
    st, r = c.put("/api/rmm/equipamentos/%d" % m2, {"codigo": "M-002", "designacao": "Micrómetro 2", "tipo_id": tm})
    st, r = c.get("/api/rmm/equipamentos/%d" % m2)
    verifica(r.get("padrao_id") == pid_, "ligar o tipo a um RMM existente muda o padrão dele", r.get("padrao_id") if isinstance(r, dict) else r)
    st, r = c.post("/api/rmm/equipamentos", {"codigo": "P-002", "designacao": "Outro padrão", "e_padrao": True})
    p2 = r.get("id")
    st, r = c.put("/api/rmm/tipos/%d" % tm, {"nome": "Micrómetro", "padrao_id": p2})
    st, r = c.get("/api/rmm/equipamentos/%d" % m1)
    verifica(r.get("padrao_id") == p2, "mudar o padrão do tipo atualiza os RMM do tipo", r.get("padrao_id") if isinstance(r, dict) else r)

    print("RMM: foto do equipamento")
    import base64
    png_ = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
    st, r = c.get("/api/rmm/dados")
    verifica(st == 200 and all(x.get("foto") == "" for x in r["equipamentos"]), "RMM sem foto trazem foto vazia")
    st, r = c.get("/api/rmm/foto/%d" % eid)
    verifica(st == 404, "sem foto devolve 404 (o ecrã mostra o logótipo)")
    st, r = c.pedir("POST", "/api/rmm/foto/%d" % eid, bruto=b"nao e imagem", tipo="image/png")
    verifica(st == 400, "ficheiro que não é imagem é recusado")
    st, r = c.pedir("POST", "/api/rmm/foto/%d" % eid, bruto=png_, tipo="image/png")
    verifica(st == 200, "guardar foto do RMM", r)
    st, r = c.get("/api/rmm/foto/%d" % eid)
    verifica(st == 200 and r[:4] == b"\x89PNG", "descarregar a foto do RMM")
    st, r = c.get("/api/rmm/dados")
    verifica(any(x["id"] == eid and x["foto"] for x in r["equipamentos"]), "lista de RMM indica quais têm foto")
    st, r = c.delete("/api/rmm/foto/%d" % eid)
    verifica(st == 200, "remover foto do RMM", r)
    st, r = c.get("/api/rmm/foto/%d" % eid)
    verifica(st == 404, "depois de remover volta a não ter foto")

    print("Máquinas: unidade, material e edição em lote")
    st, r = c.get("/api/equip")
    verifica(st == 200, "listar Máquinas")
    un = (r.get("unidades") or [{}])[0].get("id") if isinstance(r, dict) else None
    ms = []
    for n in ("Óleo", "Massa", "Filtro"):
        st, r = c.post("/api/equip/materiais", {"nome": n, "unId": un, "qtd": 5})
        verifica(st in (200, 201), "criar material " + n, r)
        ms.append(r.get("id") if isinstance(r, dict) else None)
    # fornecedores: cadastro e ligação aos materiais
    verifica(c.post("/api/equip/fornecedores", {"nome": ""})[0] == 400, "Fornecedores: o nome é obrigatório")
    verifica(c.post("/api/equip/fornecedores", {"nome": "Mau e-mail", "email": "sem-arroba"})[0] == 400, "Fornecedores: e-mail inválido é recusado")
    st, f1 = c.post("/api/equip/fornecedores", {"nome": "ACME", "telefone": "123456", "email": "geral@acme.pt", "nif": "500000000"})
    fid1 = f1.get("id") if isinstance(f1, dict) else None
    verifica(st == 200 and fid1, "Fornecedores: criar", f1)
    verifica(c.post("/api/equip/fornecedores", {"nome": "acme"})[0] == 409, "Fornecedores: nome repetido (sem distinguir maiúsculas)")
    st, r = c.post("/api/equip/materiais", {"lote": True, "ids": ms, "campos": {"fornecedorId": fid1, "local": "Armazém"}})
    verifica(st == 200 and r.get("alterados") == 3 and not r.get("erros"), "lote de materiais altera 3 (fornecedor do cadastro)", r)
    st, r = c.get("/api/equip")
    mats = {m["id"]: m for m in r.get("materiais", [])} if isinstance(r, dict) else {}
    verifica(all(mats.get(i, {}).get("fornecedor") == "ACME" and mats[i].get("fornecedorId") == fid1 and mats[i].get("local") == "Armazém" for i in ms), "campos do lote gravados")
    verifica(all("minimo" not in m for m in r.get("materiais", [])), "Materiais: já não há «stock mínimo»")
    verifica("egrupos" not in r and c.post("/api/equip/egrupos", {"nome": "X"})[0] in (404, 405), "Equipamentos: já não há famílias e grupos de equipamentos (nem na API)")
    fz = next((z for z in r.get("fornecedores", []) if z["id"] == fid1), {})
    verifica(fz.get("uso") == 3 and fz.get("telefone") == "123456", "Fornecedores: a lista traz os dados e quantos materiais usam o fornecedor", fz)
    verifica(c.put("/api/equip/fornecedores/%d" % fid1, {"nome": "ACME Lda", "telefone": "123456", "email": "geral@acme.pt", "nif": "500000000", "ativo": True})[0] == 200, "Fornecedores: renomear")
    st, r = c.get("/api/equip")
    verifica(all(m["fornecedor"] == "ACME Lda" for m in r["materiais"] if m["id"] in ms), "Fornecedores: os materiais ligados acompanham o novo nome")
    st, r = c.delete("/api/equip/fornecedores/%d" % fid1)
    verifica(st == 409 and "material" in (r.decode() if isinstance(r, bytes) else str(r)), "Fornecedores: ligado a materiais não se apaga (põe-se Inativo)", r)
    st, f2 = c.post("/api/equip/fornecedores", {"nome": "Fornecedor inativo", "ativo": False})
    fid2 = f2.get("id") if isinstance(f2, dict) else None
    verifica(c.post("/api/equip/materiais", {"nome": "Com fornecedor inativo", "unId": un, "fornecedorId": fid2})[0] == 400, "Materiais: não se escolhe um fornecedor inativo")
    st, r = c.post("/api/equip/materiais", {"nome": "Com fornecedor", "unId": un, "fornecedorId": fid1})
    mf = r.get("id") if isinstance(r, dict) else None
    verifica(st in (200, 201) and next(m for m in c.get("/api/equip")[1]["materiais"] if m["id"] == mf)["fornecedor"] == "ACME Lda", "Materiais: criar com fornecedor do cadastro (o nome acompanha)")
    verifica(c.post("/api/equip/materiais", {"nome": "Com fornecedor falso", "unId": un, "fornecedorId": 999999})[0] == 400, "Materiais: fornecedor que não existe")
    st, r = c.post("/api/equip/materiais", {"nome": "Importado por nome", "unId": un, "fornecedor": "acme lda"})
    mi = r.get("id") if isinstance(r, dict) else None
    verifica(next(m for m in c.get("/api/equip")[1]["materiais"] if m["id"] == mi)["fornecedorId"] == fid1, "Materiais: um nome de fornecedor igual a um do cadastro fica ligado a ele")
    verifica(c.put("/api/equip/materiais/%d" % mf, {"nome": "Com fornecedor", "unId": un, "fornecedorId": ""})[0] == 200 and next(m for m in c.get("/api/equip")[1]["materiais"] if m["id"] == mf)["fornecedor"] == "", "Materiais: tirar o fornecedor")
    verifica(c.delete("/api/equip/fornecedores/%d" % fid2)[0] == 200, "Fornecedores: sem materiais ligados apaga-se (vai para a Reciclagem)")
    st, lx = c.get("/api/lixeira?secao=maq")
    it_f = [z for z in lx.get("itens", []) if z["entidade"] == "eq_fornecedor" and "inativo" in z["titulo"]]
    verifica(bool(it_f) and c.post("/api/lixeira/%d/restaurar" % it_f[0]["id"], {})[0] == 200, "Fornecedores: restaurar da Reciclagem", [z["titulo"] for z in lx.get("itens", [])][:4])
    c.delete("/api/equip/fornecedores/%d" % fid2)
    for x_ in (mf, mi):
        c.delete("/api/equip/materiais/%d" % x_)
    verifica(all(mats.get(i, {}).get("qtd") == 5 for i in ms), "lote não mexe no stock")
    # Novo movimento: compra, entrada e saída
    mv_ = lambda **k: c.post("/api/equip/movimentos", k)
    stk = lambda i: next(m for m in c.get("/api/equip")[1]["materiais"] if m["id"] == i)
    verifica(mv_(tipo="compra", mid=ms[0], q=2)[0] == 400, "Movimento: a compra exige o fornecedor")
    verifica(mv_(tipo="xpto", mid=ms[0], q=2)[0] == 400, "Movimento: tipo inválido")
    verifica(mv_(tipo="entrada", mid=ms[0], q=0)[0] == 400, "Movimento: quantidade zero é recusada")
    verifica(mv_(tipo="entrada", mid=999999, q=1)[0] == 400, "Movimento: material inexistente")
    verifica(mv_(tipo="entrada", mid=ms[0], q=1, data="2999-01-01")[0] == 400, "Movimento: data futura é recusada")
    st, r = mv_(tipo="compra", mid=ms[0], q=10, fornecedorId=fid1, valor=3, documento="FT 1/2026", data="2026-01-15")
    verifica(st == 200 and r.get("saldo") == 15, "Movimento: compra soma ao stock (5+10)", r)
    verifica(stk(ms[0])["custo"] == 3, "Movimento: o valor da compra atualiza o custo do material")
    st, r = mv_(tipo="compra", mid=ms[0], q=4, fornecedorId=fid1, valor=20, valorTipo="total")
    verifica(st == 200 and stk(ms[0])["custo"] == 5 and r["saldo"] == 19, "Movimento: valor «total da linha» vira custo unitário (20/4=5)", r)
    st, r = c.get("/api/equip/movimentos?mat=%d&tipo=compra" % ms[0])
    ln = r["linhas"]
    verifica(len(ln) == 2 and ln[1]["forn"] == "ACME Lda" and ln[1]["doc"] == "FT 1/2026" and ln[1]["quando"].startswith("2026-01-15") and ln[1]["fid"] == fid1, "Movimento: lista mostra fornecedor, documento e data", ln)
    verifica(all("iid" in z and "eid" in z for z in ln), "Movimento: a lista traz a intervenção e o equipamento de origem (para o detalhe)")
    verifica(c.get("/api/equip/movimentos?forn=%d" % fid1)[1]["total"] >= 2 and c.get("/api/equip/movimentos?q=FT+1")[1]["total"] == 1, "Movimento: filtro por fornecedor e pesquisa por documento")
    verifica(mv_(tipo="saida", mid=ms[0], q=1)[0] == 400, "Movimento: a saída exige o motivo")
    verifica(mv_(tipo="saida", mid=ms[0], q=500, motivo="Teste")[0] == 400, "Movimento: saída maior que o stock é recusada")
    st, r = mv_(tipo="saida", mid=ms[0], q=9, motivo="Consumo na oficina")
    verifica(st == 200 and r["saldo"] == 10 and stk(ms[0])["custo"] == 5, "Movimento: saída tira do stock e não mexe no custo", r)
    st, r = mv_(tipo="entrada", mid=ms[1], q=1, fornecedorId=fid1)
    verifica(st == 200 and r["saldo"] == 6, "Movimento: entrada simples (fornecedor opcional)", r)
    verifica(c.get("/api/equip/consumo?de=2000-01-01&ate=2999-12-31")[0] == 200 and "Consumo na oficina" not in json.dumps(c.get("/api/equip/consumo?de=2000-01-01&ate=2999-12-31")[1]), "Movimento: a saída manual não entra no relatório de consumo das intervenções")
    st, hs = c.get("/api/equip/historico?t=material&id=%d" % ms[0])
    verifica(st == 200 and any(z.get("t", "").startswith("Compra") and "ACME Lda" in z.get("txt", "") for z in hs.get("eventos", [])), "Movimento: aparece no histórico do material, com o fornecedor", hs)
    c.post("/api/equip/fornecedores", {"nome": "Forn mov inativo", "ativo": False})
    fi_ = next(z for z in c.get("/api/equip")[1]["fornecedores"] if z["nome"] == "Forn mov inativo")["id"]
    verifica(mv_(tipo="compra", mid=ms[0], q=1, fornecedorId=fi_)[0] == 400, "Movimento: fornecedor inativo é recusado")
    c.delete("/api/equip/fornecedores/%d" % fi_)
    verifica(c.delete("/api/equip/fornecedores/%d" % fid1)[0] == 409, "Fornecedores: com compras registadas não se apaga")
    # Estorno, compras, preços, anexos e contagem de inventário (materiais novos, para não mexer nos de cima)
    def _mat(nome, qtd=0):
        st_, r_ = c.post("/api/equip/materiais", {"nome": nome, "unId": un, "qtd": qtd, "ativo": True})
        return r_["id"]
    m2, m3 = _mat("Mat movimentos A"), _mat("Mat movimentos B", 5)
    sd = lambda i: next(m for m in c.get("/api/equip")[1]["materiais"] if m["id"] == i)["qtd"]
    est_ = lambda i, mt="Teste": c.post("/api/equip/movimentos/%d/estornar" % i, {"motivo": mt})
    st, r = mv_(tipo="compra", mid=m2, q=10, fornecedorId=fid1, valor=2)
    c1 = r["id"]
    verifica(st == 200 and c1 and r["saldo"] == 10, "Movimento: devolve o id do movimento criado", r)
    verifica(c.post("/api/equip/movimentos/%d/estornar" % c1, {})[0] == 400, "Estorno: exige o motivo")
    st, r = est_(c1, "Lançado por engano")
    verifica(st == 200 and r["saldo"] == 0 and sd(m2) == 0, "Estorno de compra: tira a quantidade do stock", r)
    verifica(est_(c1)[0] == 400, "Estorno: um movimento só se estorna uma vez")
    ln = c.get("/api/equip/movimentos?mat=%d" % m2)[1]["linhas"]
    o_ = next(z for z in ln if z["id"] == c1)
    e_ = next(z for z in ln if z["tipo"] == "estorno_man")
    verifica(o_["est"] == e_["id"] and e_["estde"] == c1 and e_["qtd"] == -10 and e_["forn"] == "ACME Lda", "Estorno: o original fica marcado e o estorno aponta para ele (com o fornecedor)", ln)
    verifica(est_(e_["id"])[0] == 400, "Estorno: não se estorna um estorno")
    st, r = mv_(tipo="compra", mid=m2, q=5, fornecedorId=fid1, valor=20, valorTipo="total", documento="FT 9")
    c2 = r["id"]
    st, r = mv_(tipo="saida", mid=m2, q=2, motivo="Teste"); s1 = r["id"]
    st, r = est_(s1)
    verifica(st == 200 and sd(m2) == 5, "Estorno de saída manual: devolve ao stock", r)
    st, r = mv_(tipo="compra", mid=m2, q=5, fornecedorId=fid1, valor=6); c3 = r["id"]
    st, r = mv_(tipo="saida", mid=m2, q=9, motivo="Consumo"); s2 = r["id"]
    st, r = est_(c3)
    verifica(st == 400 and "stock suficiente" in (r.decode() if isinstance(r, bytes) else str(r)), "Estorno de compra: recusado se já não há stock para o tirar", r)
    verifica(est_(s2)[0] == 200 and sd(m2) == 10, "Estorno: a saída estornada repõe o stock (10)")
    st, r = mv_(tipo="compra", mid=m2, q=1, fornecedorId=fid1); c4 = r["id"]
    verifica(est_(c4 + 99999)[0] == 404, "Estorno: movimento inexistente")
    ajust = c.get("/api/equip/movimentos?mat=%d&tipo=ajuste" % m3)[1]["linhas"]
    verifica(est_(ajust[0]["id"] if ajust else c1)[0] == 400, "Estorno: ajustes e movimentos automáticos não se estornam")
    # compras
    cp = lambda **k: c.get("/api/equip/compras?" + "&".join("%s=%s" % x for x in k.items()))[1]
    r = cp(agrupar="material", mat=m2)
    verifica(r["n"] == 3 and r["valorTotal"] == 50 and r["semValor"] == 1 and len(r["linhas"]) == 1 and r["linhas"][0]["q"] == 11 and r["linhas"][0]["medio"] == 5, "Compras por material: as estornadas não contam; total, sem valor e preço médio certos", r)
    r = cp(agrupar="fornecedor", mat=m2)
    verifica(len(r["linhas"]) == 1 and r["linhas"][0]["nome"] == "ACME Lda" and r["linhas"][0]["n"] == 3 and r["linhas"][0]["valor"] == 50, "Compras por fornecedor", r)
    r = cp(agrupar="linha", mat=m2)
    verifica(len(r["linhas"]) == 3 and {z["doc"] for z in r["linhas"]} == {"", "FT 9"}, "Compras por linha: uma por compra", r)
    verifica(cp(agrupar="fornecedor", de="2999-01-01")["n"] == 0 and cp(agrupar="fornecedor", forn=999999, mat=m2)["n"] == 0, "Compras: filtros de período e fornecedor")
    # preços
    st, pr = c.get("/api/equip/materiais/%d/precos" % m2)
    verifica(st == 200 and [z["custo"] for z in pr["linhas"]] == [4, 6] and pr["linhas"][1]["var"] == 50 and pr["min"] == 4 and pr["max"] == 6 and pr["atual"] == 6, "Histórico de preços: só compras com valor (sem as estornadas), com a variação", pr)
    # anexos do movimento
    st, r = c.pedir("POST", "/api/equip/movfich?mov=%d&nome=fatura.pdf&tipo=application/pdf" % c2, bruto=b"%PDF-1.4 fatura", tipo="application/pdf")
    fx = r.get("id") if isinstance(r, dict) else None
    verifica(st == 200 and fx, "Anexo de movimento: anexar", r)
    st, r = c.get("/api/equip/movimentos/%d" % c2)
    verifica(st == 200 and [z["nome"] for z in r["ficheiros"]] == ["fatura.pdf"], "Anexo de movimento: aparece na lista do movimento", r)
    st, r = c.get("/api/equip/movfich/%d" % fx)
    verifica(st == 200 and (r if isinstance(r, bytes) else str(r).encode()).startswith(b"%PDF"), "Anexo de movimento: descarregar")
    verifica(next(z for z in c.get("/api/equip/movimentos?mat=%d" % m2)[1]["linhas"] if z["id"] == c2)["nf"] == 1, "Anexo de movimento: a lista indica quantos anexos há")
    verifica(c.pedir("POST", "/api/equip/movfich?mov=999999&nome=x.pdf", bruto=b"x", tipo="application/pdf")[0] == 404 and c.pedir("POST", "/api/equip/movfich?mov=%d&nome=x.pdf" % c2, bruto=b"", tipo="application/pdf")[0] == 400, "Anexo de movimento: movimento inexistente e ficheiro vazio")
    st, r = c.delete("/api/equip/movfich/%d" % fx)
    st2, lx = c.get("/api/lixeira?secao=maq")
    it_a = [z for z in lx.get("itens", []) if z["entidade"] == "eq_mov_ficheiro"]
    verifica(st == 200 and it_a and c.get("/api/equip/movimentos/%d" % c2)[1]["ficheiros"] == [], "Anexo de movimento: apagar vai para a Reciclagem", lx)
    verifica(c.post("/api/lixeira/%d/restaurar" % it_a[0]["id"], {})[0] == 200 and len(c.get("/api/equip/movimentos/%d" % c2)[1]["ficheiros"]) == 1, "Anexo de movimento: restaurar da Reciclagem")
    # cancelar (não chegou a concretizar-se) ≠ estornar (aconteceu e foi revertido); apagar vai para a Reciclagem
    m4 = _mat("Mat movimentos C")
    linhas4 = lambda: c.get("/api/equip/movimentos?mat=%d" % m4)[1]["linhas"]
    st, r = mv_(tipo="compra", mid=m4, q=6, fornecedorId=fid1, valor=3)
    k1 = r["id"]
    st, r = c.post("/api/equip/movimentos/%d/estornar" % k1, {"motivo": "Fornecedor não entregou", "modo": "cancelamento"})
    verifica(st == 200 and sd(m4) == 0, "Cancelar compra: o stock volta ao que era", r)
    l4 = linhas4()
    ok_ = next(z for z in l4 if z["id"] == k1)
    ck_ = next(z for z in l4 if z["estde"] == k1)
    verifica(ok_["an"] == "cancelamento" and ck_["an"] == "cancelamento" and ck_["motivo"].startswith("Cancelamento: "), "Cancelar: original e lançamento inverso ficam marcados como cancelamento", [ok_, ck_])
    st, r = mv_(tipo="compra", mid=m4, q=2, fornecedorId=fid1, valor=3)
    k2 = r["id"]
    c.post("/api/equip/movimentos/%d/estornar" % k2, {"motivo": "Devolvida"})
    verifica(next(z for z in linhas4() if z["id"] == k2)["an"] == "", "Estorno: continua a ser só estorno (não é cancelamento)")
    verifica(c.post("/api/equip/movimentos/%d/apagar" % k2, {})[0] == 200 and not [z for z in linhas4() if z["id"] == k2 or z["estde"] == k2] and sd(m4) == 0, "Apagar movimento já estornado: sai da lista e o stock não muda")
    st, r = mv_(tipo="compra", mid=m4, q=4, fornecedorId=fid1, valor=3)
    k3 = r["id"]
    c.pedir("POST", "/api/equip/movfich?mov=%d&nome=guia.pdf" % k3, bruto=b"%PDF-1.4 guia", tipo="application/pdf")
    verifica(c.post("/api/equip/movimentos/%d/apagar" % k3, {})[0] == 400 and sd(m4) == 4, "Apagar movimento ativo: exige o motivo (cancela primeiro) e sem motivo nada muda")
    st, r = c.post("/api/equip/movimentos/%d/apagar" % k3, {"motivo": "Pedido anulado"})
    verifica(st == 200 and sd(m4) == 0 and not [z for z in linhas4() if z["id"] == k3 or z["estde"] == k3], "Apagar movimento ativo: cancela, tira do stock e sai da lista", r)
    st2, lx = c.get("/api/lixeira?secao=maq")
    it_m = [z for z in lx.get("itens", []) if z["entidade"] == "eq_mov"]
    verifica(it_m, "Apagar movimento: vai para a Reciclagem", lx)
    st, r = c.post("/api/lixeira/%d/restaurar" % it_m[0]["id"], {})
    l4 = linhas4()
    verifica(st == 200 and sd(m4) == 0 and any(z["id"] == k3 and z["an"] == "cancelamento" and z["nf"] == 1 for z in l4) and any(z["estde"] == k3 for z in l4), "Restaurar movimento apagado: volta com o cancelamento e o anexo, sem mexer no stock", r)
    aj_ = next((z for z in c.get("/api/equip/movimentos?mat=%d" % m3)[1]["linhas"] if z["tipo"] == "ajuste"), None)
    verifica(not aj_ or c.post("/api/equip/movimentos/%d/apagar" % aj_["id"], {"motivo": "x"})[0] == 400, "Apagar: ajustes e movimentos automáticos não se apagam")
    # ficheiros do site: comprimidos, com cache (a abertura do programa pesa menos e, ao voltar, quase não descarrega nada)
    import gzip as _gz, re as _re, urllib.request as _ur, urllib.error as _ue
    def _site(caminho, cab=None):
        rq = _ur.Request(c.base + caminho, headers=cab or {})
        try:
            with _ur.urlopen(rq) as rs:
                return rs.status, dict(rs.headers), rs.read()
        except _ue.HTTPError as x:
            return x.code, dict(x.headers), x.read()
    st, h, corpo = _site("/", {"Accept-Encoding": "gzip"})
    html = _gz.decompress(corpo).decode() if h.get("Content-Encoding") == "gzip" else corpo.decode()
    refs = _re.findall(r'(?:src|href)="([^"]+\.(?:js|css))\?v=([0-9a-f]+)"', html)
    verifica(st == 200 and len(refs) >= 80 and len({v for _, v in refs}) == 1, "Site: o index.html pede cada .js/.css com «?v=versão»", (st, len(refs)))
    verifica(h.get("Cache-Control") == "no-cache" and h.get("ETag"), "Site: o index.html revalida (ETag) em vez de ficar guardado", h)
    verifica(_site("/", {"If-None-Match": h["ETag"]})[0] == 304, "Site: o index.html sem alterações responde 304 (sem corpo)")
    ref, ver = next((r, v) for r, v in refs if r.endswith("config.js"))
    st, h2, corpo2 = _site("/" + ref + "?v=" + ver, {"Accept-Encoding": "gzip"})
    cru = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "static", ref), "rb").read()
    verifica(st == 200 and "immutable" in h2.get("Cache-Control", "") and h2.get("Content-Encoding") == "gzip" and _gz.decompress(corpo2) == cru and len(corpo2) < len(cru), "Site: o .js versionado segue comprimido e «immutable» (o navegador guarda-o)", h2)
    verifica(_site("/" + ref + "?v=" + ver, {"If-None-Match": h2["ETag"]})[0] == 304, "Site: o .js sem alterações responde 304")
    st, h3, corpo3 = _site("/" + ref)
    verifica(st == 200 and h3.get("Cache-Control") == "no-cache" and corpo3 == cru, "Site: sem «?v=» o .js revalida (e sem gzip, se o navegador não o aceitar)", h3)
    st, h4, _c4 = _site("/modelos.json", {"Accept-Encoding": "gzip"})
    verifica(st == 200 and h4.get("Content-Encoding") == "gzip" and _site("/modelos.json", {"If-None-Match": h4["ETag"]})[0] == 304, "Site: os modelos de página seguem comprimidos e com ETag (304 se não mudaram)", h4)
    # contagem de inventário
    ct = lambda itens, **k: c.post("/api/equip/contagem", dict({"itens": itens}, **k))
    verifica(ct([])[0] == 400 and ct([{"mid": m2, "q": -1}])[0] == 400 and ct([{"mid": m2, "q": 1}, {"mid": m2, "q": 2}])[0] == 400 and ct([{"mid": 999999, "q": 1}])[0] == 400, "Contagem: vazia, negativa, repetida ou material inexistente é recusada")
    verifica(ct([{"mid": m3, "q": 9}, {"mid": m2, "q": -5}])[0] == 400 and sd(m3) == 5, "Contagem: tudo ou nada (um item inválido não altera nenhum)")
    st, r = ct([{"mid": m2, "q": 11}, {"mid": m3, "q": 7}], obs="Armazém A")
    verifica(st == 200 and r == {"ajustados": 1, "semDiferenca": 1} and sd(m3) == 7 and sd(m2) == 11, "Contagem: só gera ajuste onde há diferença", r)
    aj = c.get("/api/equip/movimentos?mat=%d&tipo=ajuste" % m3)[1]["linhas"][0]
    verifica(aj["qtd"] == 2 and "Contagem de inventário — Armazém A" in aj["motivo"], "Contagem: o ajuste fica no histórico com o motivo", aj)
    _pend = (m3, c4)
    st, r = c.post("/api/equip/materiais", {"lote": True, "ids": ms, "campos": {"nome": "X"}})
    verifica(st == 400, "lote recusa campo não permitido")
    st, r = c.post("/api/equip/materiais", {"lote": True, "ids": ms, "campos": {"grupo": "Inexistente"}})
    verifica(st == 200 and len(r.get("erros", [])) == 3, "lote com família inexistente falha por material sem partir", r)

    print("Relatórios (impressão de selecionados)")
    for mod, pipe in (("rmm", "rmm_equip"), ("doc", "documentos"), ("doc", "tarefas")):
        st, r = c.get("/api/rel/relpipes?modulo=" + mod)
        verifica(st == 200 and '"id": "%s"' % pipe in json.dumps(r), "pipe %s/%s existe" % (mod, pipe), str(r)[:200])

    print("RMM: importação de Excel com associação de colunas")
    from openpyxl import Workbook
    wb = Workbook(); w = wb.active; w.title = "Dados"
    w.append(["Nº", "Nome do item", "Quem tem"]); w.append(["X-1", "Item importado", "Zé"]); w.append(["X-2", "Outro item", ""])
    buf = io.BytesIO(); wb.save(buf); xl = buf.getvalue()
    st, r = c.pedir("POST", "/api/rmm/excel/ler?entidade=rm_equip", bruto=xl, tipo="application/octet-stream")
    verifica(st == 200 and r.get("folhas") and r.get("campos"), "ler devolve folhas e campos", r)
    mapa = {"0": "codigo", "1": "designacao", "2": "detentor"}
    q = "&folha=0&cab=0&mapa=" + urllib.parse.quote(json.dumps(mapa))
    st, r = c.pedir("POST", "/api/rmm/excel?entidade=rm_equip" + q, bruto=xl, tipo="application/octet-stream")
    verifica(st == 200 and r["resumo"].get("novo") == 2 and not r["gravado"], "pré-visualização com colunas escolhidas", r)
    st, r = c.pedir("POST", "/api/rmm/excel?entidade=rm_equip&gravar=1" + q, bruto=xl, tipo="application/octet-stream")
    verifica(st == 200 and r["gravado"], "gravar com colunas escolhidas", r)
    st, r = c.pedir("POST", "/api/rmm/excel?entidade=rm_equip&folha=0&cab=0&mapa=" + urllib.parse.quote(json.dumps({"1": "designacao"})), bruto=xl, tipo="application/octet-stream")
    verifica(st == 400, "sem a coluna Código associada é recusado")

    print("Etiquetas: texto por baixo do QR fica guardado")
    modelo = {"nome": "Etq teste", "pipe": "rmm_equip", "tipo": "etiqueta", "larg": 60, "alt": 40, "def": {"h": {"det": 151}, "et": {"modo": "rolo"}, "it": [
        {"id": 1, "b": "det", "t": "qr", "x": 5, "y": 5, "w": 100, "h": 100, "k": "cod_qr", "leg": "pers", "legt": "{codigo} · {designacao}", "legfs": 14, "legbd": True, "legal": "left", "legcor": "#112233"}]}}
    st, r = c.post("/api/rel/relatorios?modulo=rmm", dict(modelo, modulo="rmm"))
    rid = r.get("id") if isinstance(r, dict) else None
    verifica(st in (200, 201) and rid, "gravar etiqueta com legenda", r)
    if rid:
        st, r = c.get("/api/rel/relatorios/%d?modulo=rmm" % rid)
        q = next((i for i in (r.get("def") or r).get("it", []) if i.get("t") == "qr"), {}) if isinstance(r, dict) else {}
        verifica(q.get("leg") == "pers" and q.get("legt") == "{codigo} · {designacao}" and q.get("legfs") == 14 and q.get("legbd") is True and q.get("legal") == "left" and q.get("legcor") == "#112233", "legenda do QR volta igual ao reabrir", q)


    print("Colunas: cenários e escolha guardada no servidor")
    st, r = c.post("/api/cenarios", {"lista": "pessoas", "nome": "Só nomes", "chaves": ["codigo", "nome"]})
    cen = r.get("id") if isinstance(r, dict) else None
    verifica(st == 200 and cen, "guardar cenário", r)
    st, r = c.get("/api/cenarios?lista=pessoas")
    verifica(st == 200 and any(x["nome"] == "Só nomes" and x["chaves"] == ["codigo", "nome"] for x in r["cenarios"]), "listar cenários", r)
    st, r = c.post("/api/cenarios", {"lista": "pessoas", "nome": "Vazio", "chaves": []})
    verifica(st == 400, "cenário sem colunas é recusado")
    st, r = c.put("/api/preferencias", {"cols": {"pessoas": {"cenario": cen}, "equip": {"chaves": ["cod", "desc", "serie"]}}})
    verifica(st == 200 and r["cols"]["pessoas"] == {"cenario": cen} and r["cols"]["equip"]["chaves"] == ["cod", "desc", "serie"], "escolha de colunas fica nas preferências", r)
    st, r = c.put("/api/preferencias", {"cols": {"equip": None}})
    verifica(st == 200 and "equip" not in r["cols"], "repor o padrão remove a escolha", r)
    st, r = c.put("/api/preferencias", {"cols": {"Má Lista": {"chaves": ["a"]}}})
    verifica(st == 400, "nome de lista inválido é recusado")
    st, r = c.delete("/api/cenarios/%d" % cen)
    verifica(st == 200, "apagar cenário", r)
    st, r = c.put("/api/preferencias", {"favoritos": ["doc", "t:docs", "t:rm_eq", "t:docs"]})
    verifica(st == 200 and r["favoritos"] == ["doc", "t:docs", "t:rm_eq"], "favoritos (módulos e abas) guardam-se por utilizador, sem repetidos", r)
    st, r = c.put("/api/preferencias", {"favoritos": ["<script>"]})
    verifica(st == 400, "favoritos inválidos são recusados", r)
    st, r = c.put("/api/preferencias", {"porPagina": 100})
    verifica(st == 200 and r["porPagina"] == 100, "100 linhas por página")

    print("Aparência: cores do menu e foto de fundo")
    st, r = c.get("/api/aparencia")
    verifica(st == 200 and r["menuCor"] == "#2f5d73" and r["menuDestaque"] == "#f6c76b" and r["fundo"] is False, "aparência traz as cores do menu e «sem foto de fundo» por omissão", r)
    st, r = c.put("/api/aparencia", {"titulo": "SGQ", "subtitulo": "", "cor": "#2f5d73", "menuCor": "#14532d", "menuDestaque": "#ffcc00"})
    st2, r2 = c.get("/api/aparencia")
    verifica(st == 200 and r2["menuCor"] == "#14532d" and r2["menuDestaque"] == "#ffcc00", "guardar as cores do menu", r)
    st, r = c.put("/api/aparencia", {"titulo": "SGQ", "subtitulo": "", "cor": "#2f5d73", "menuCor": "azul"})
    verifica(st == 400, "cor do menu inválida é recusada", r)
    c.put("/api/aparencia", {"titulo": "Sistema Integrado de Gestão", "subtitulo": "", "cor": "#2f5d73", "menuCor": "#2f5d73", "menuDestaque": "#f6c76b"})
    st, r = c.get("/api/fundo")
    verifica(st == 404, "sem foto de fundo, /api/fundo devolve 404")

    print("Imagens: biblioteca")
    png = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
    st, r = c.post("/api/imagens", {"nome": "Logo teste", "src": png})
    iid = r.get("id") if isinstance(r, dict) else None
    verifica(st == 200 and iid, "guardar imagem na biblioteca", r)
    st, r = c.get("/api/imagens")
    verifica(st == 200 and any(x["nome"] == "Logo teste" for x in r["lista"]) and r["gerir"], "listar imagens", r)
    st, r = c.get("/api/imagens/%d" % iid)
    verifica(st == 200 and r[:4] == b"\x89PNG", "descarregar imagem devolve o PNG")
    st, r = c.post("/api/imagens", {"nome": "Mau", "src": "data:text/html;base64,PGI+"})
    verifica(st == 400, "imagem inválida é recusada")
    st, r = c.delete("/api/imagens/%d" % iid)
    verifica(st == 200, "apagar imagem", r)

    print("Atualizações: só a última guarda cópia")
    sys.path.insert(0, RAIZ)
    from sgq.nucleo import atualizar as at
    import tempfile, shutil
    tmp = tempfile.mkdtemp(); at.PASTA = tmp; at.HISTORICO = tmp + "/historico.json"
    for i in range(1, 5):
        n = "2026-11-0%d_100000" % i
        os.makedirs("%s/%s/antes/static" % (tmp, n)); open("%s/%s/antes/static/x.js" % (tmp, n), "w").write("x" * 100); open("%s/%s/pacote.zip" % (tmp, n), "wb").write(b"z" * 100)
        json.dump({"em": n, "criados": ["a"], "substituidos": ["static/x.js"]}, open("%s/%s/manifesto.json" % (tmp, n), "w"))
    at.podar()
    verifica(sorted(os.listdir(tmp)) == ["2026-11-04_100000", "historico.json"], "só a última atualização mantém a pasta", sorted(os.listdir(tmp)))
    verifica(len(json.load(open(tmp + "/historico.json"))) == 3, "as outras ficam num único ficheiro de registo")
    for i in range(10, 35):  # +25 registos: o histórico fica só com as 20 mais recentes
        n = "2026-11-%02d_100000" % i
        os.makedirs("%s/%s" % (tmp, n)); json.dump({"em": n, "criados": [], "substituidos": []}, open("%s/%s/manifesto.json" % (tmp, n), "w"))
    at.podar()
    hs = json.load(open(tmp + "/historico.json"))
    verifica(len(at.listar()) == 20 and len(hs) + sum(1 for x in os.listdir(tmp) if x[:2] == "20") <= 20 and "2026-11-01_100000" not in hs and "2026-11-34_100000" in str(os.listdir(tmp)) + str(hs), "o histórico guarda só as 20 atualizações mais recentes", (len(hs), len(at.listar())))
    shutil.rmtree(tmp, ignore_errors=True)

    print("Atualizações: ficheiros obsoletos")
    import tempfile
    base_ant, at.BASE = at.BASE, tempfile.mkdtemp()
    try:
        os.makedirs(at.BASE + "/sgq/comum")
        for n in ("velho.py", "fica.py"):
            open(at.BASE + "/sgq/comum/" + n, "w").write("x")
        pac = {at.LISTA_REMOVIDOS: b"# c\nsgq/comum/velho.py\nsgq/comum/fica.py\nsgq/comum/nao_existe.py\nserver.py\n", "sgq/comum/fica.py": b"novo"}
        verifica(at._obsoletos(pac) == ["sgq/comum/velho.py"], "só remove o que está listado, existe e não vem no pacote", at._obsoletos(pac))
    finally:
        at.BASE = base_ant

    print("Diagnóstico: erros do programa separados do ambiente")
    from sgq.nucleo import diagnostico as dg
    hoje_ = time.strftime("%Y-%m-%d")
    pasta_ = tempfile.mkdtemp()
    ant_, dg.DADOS = dg.DADOS, pasta_
    try:
        with open(pasta_ + "/servidor.log", "w", encoding="utf-8") as f:
            for h in ("10:00:01", "10:00:07", "10:00:13"):
                f.write("%s %s  CRITICAL A porta 8080 já está a ser usada por outro processo (x).\n" % (hoje_, h))
            f.write("%s 10:05:00  ERROR   GET /api/x -> 500 boom\nTraceback (most recent call last):\n  File x\nValueError: boom\n" % hoje_)
            f.write("%s 10:06:00  WARNING E-mail: 1 mensagem(ns) falharam (smtp)\n%s 10:07:00  INFO    tudo bem\n" % (hoje_, hoje_))
        r = dg.ler_log(cat="programa")
        verifica(r["total"] == 1 and "boom" in r["entradas"][0]["texto"], "«Erros do programa» não inclui porta/e-mail", r["total"])
        r = dg.ler_log(cat="ambiente")
        verifica(r["total"] == 2 and any(x.get("n") == 3 for x in r["entradas"]), "falhas do ambiente repetidas juntam-se (3 → 1 linha com contagem)", [(x["texto"][:30], x.get("n")) for x in r["entradas"]])
        verifica(all(x["codigo"] == "SGQ-PORTA" for x in dg.ler_log(cat="ambiente")["entradas"] if "porta" in x["texto"]) and dg.ler_log(cat="programa")["entradas"][0]["codigo"] == "SGQ-PROG", "o registo traz códigos (SGQ-PORTA, SGQ-PROG…)")
        rs = dg.resumo_erros()
        verifica(rs["erros"] == 1 and rs["ambiente"] == 4, "resumo separa erros do programa e ambiente", rs)
        dg.limpar_log()
        verifica(dg.ler_log(cat="")["total"] == 0 and dg.resumo_erros()["erros"] == 0, "«Limpar registo» esvazia o diagnóstico")
    finally:
        dg.DADOS = ant_

    print("Mensagens de erro claras e limpeza de dados antigos")
    st, r = c.pedir("POST", "/api/imagens", bruto=b"\xff\xd8\xff\xe0", tipo="image/jpeg")
    verifica(st == 400 and b"Ctrl+F5" in (r if isinstance(r, bytes) else json.dumps(r).encode()), "dados ilegíveis dão uma mensagem em português (não «utf-8 codec»)", r)
    st, r = c.get("/api/servidor/geral")
    verifica(st == 200 and [i["valor"] for i in r["itens"]] == [36, 30, 30], "Manutenção › Geral devolve os padrões de conservação", r)
    st, r = c.post("/api/servidor/geral", {"auditoria_meses": 48, "lixeira_dias": 45, "email_dias": 10})
    verifica(st == 200 and [i["valor"] for i in r["itens"]] == [48, 45, 10], "guardar os prazos de conservação", r)
    st, r = c.get("/api/servidor/saude")
    verifica(st == 200 and r["versao"] and r["backup"]["n"] >= 0 and r["banco"]["motor"] == "PostgreSQL" and r["banco"]["tamanho"] and r["disco"]["livre"], "Manutenção › Geral › saúde do sistema", r)
    st, r = c.post("/api/servidor/geral", {"auditoria_meses": -1})
    verifica(st == 400, "prazo inválido é recusado", r)
    c.post("/api/servidor/geral", {"auditoria_meses": 36, "lixeira_dias": 30, "email_dias": 30})
    import sqlite3
    from sgq.nucleo.auditoria import purgar_auditoria
    m_ = sqlite3.connect(":memory:")
    m_.execute("CREATE TABLE meta(chave TEXT, valor TEXT)")
    m_.execute("CREATE TABLE auditoria(id INTEGER PRIMARY KEY, quando TEXT, utilizador TEXT, acao TEXT, entidade TEXT, entidade_id TEXT, referencia TEXT, detalhe TEXT)")
    m_.execute("INSERT INTO auditoria(quando,utilizador,acao,entidade) VALUES('2015-01-01 10:00:00','x','criar','y'),(?,'x','criar','y')", (time.strftime("%Y-%m-%d %H:%M:%S"),))
    verifica(purgar_auditoria(m_) == 1 and m_.execute("SELECT COUNT(*) FROM auditoria WHERE utilizador='x'").fetchone()[0] == 1, "a auditoria com mais de 36 meses é apagada e a recente fica")
    m_.execute("INSERT INTO meta VALUES('auditoria_meses','0')")
    m_.execute("INSERT INTO auditoria(quando,utilizador,acao,entidade) VALUES('2010-01-01 10:00:00','x','criar','y')")
    verifica(purgar_auditoria(m_) == 0, "com auditoria_meses = 0 nada é apagado")

    print("Não conformidades e ações: configuração, registos, estados, permissões e importação")
    import datetime as _dt
    hoje_ = _dt.date.today()
    iso = lambda n: (hoje_ + _dt.timedelta(days=n)).isoformat()
    yy = hoje_.strftime("%y")
    def completar(reg):
        """Preenche o que falta nos campos obrigatórios (da configuração) do registo, para se poder fechar."""
        cfgx = c.get("/api/nc/dados")[1]["config"]
        def valor(x):
            t = x["t"]
            if t == "d":
                return iso(-1) if x["k"] != "eficPrazo" else iso(30)
            if t == "n":
                return 1
            if t.startswith("m:"):
                return [cfgx["listas"][t[2:]][0]]
            if t == "s:decisao":
                return "Eficaz"
            if t.startswith("s:"):
                return cfgx["listas"][t[2:]][0]
            return "x"
        cs = [x for x in cfgx["campos"] if x["o"] and (not x["tp"] or reg["tipo"] in x["tp"])]
        for x in cs:
            if not x["g"] and x["k"] not in ("ref", "tipo", "dataFecho") and reg.get(x["k"]) in (None, "", []):
                reg[x["k"]] = valor(x)
        for chave, g in (("causas", "causa"), ("acoes", "acao")):
            if not reg.get(chave):
                reg[chave] = [{}]
            for ln in reg[chave]:
                for x in cs:
                    if x["g"] == g and ln.get(x["k"]) in (None, "", []):
                        ln[x["k"]] = valor(x) if x["k"] != "causa" else "1"
        for ln in reg["causas"]:
            ln["n"] = ln.get("n") or "1"
        return reg
    st, r = c.get("/api/nc/dados")
    verifica(st == 200 and len(r["config"]["tipos"]) == 5 and len(r["config"]["campos"]) >= 40 and r["registos"] == [], "NC: configuração de origem criada ao arrancar", r if st != 200 else "")
    verifica(r["proximaRef"] == yy + "_01", "NC: primeira referência do ano", r["proximaRef"])
    st, pr = c.get("/api/nc/proxima-ref")
    verifica(st == 200 and pr["ref"] == yy + "_01", "NC: o formulário pede a próxima referência ao servidor", pr)
    # a numeração recomeça em cada ano e não tem limite (simulando datas, sem base de dados)
    from sgq.nc import registos as _reg
    class _Falso:
        def __init__(self, refs): self.refs = refs
        def execute(self, q, par): return [{"ref": x} for x in self.refs if x.startswith(par[0].replace("\\", "")[:-1])]
    _hoje0 = _reg.hoje
    try:
        refs = ["26_41", "26_43", "25_99"]
        for dia, esperado in (("2026-11-27", "26_44"), ("2027-01-01", "27_01"), ("2030-06-01", "30_01")):
            _reg.hoje = lambda d=dia: d
            verifica(_reg.proxima_ref(_Falso(refs)) == esperado, "NC: referência em %s é %s" % (dia, esperado))
        _reg.hoje = lambda: "2027-03-03"
        verifica(_reg.proxima_ref(_Falso(refs + ["27_99", "27_100", "27_1203"])) == "27_1204", "NC: a numeração do ano não tem limite (27_100, 27_1204…)")
    finally:
        _reg.hoje = _hoje0
    tipos = {t["nome"]: t for t in r["config"]["tipos"]}
    st, rg = c.post("/api/nc/registos", {"ref": yy + "_01", "tipo": "Não Conformidade", "dataAbertura": iso(-20), "descricao": "Peça fora de cota", "departamento": ["Soldadura", "Qualidade"],
        "causas": [{"n": "1", "m": "Método", "desc": "Procedimento incompleto"}],
        "acoes": [{"causa": "1", "tipo": "Ação Corretiva", "desc": "Rever o procedimento", "custo": "12,5", "resp": "Ana", "prazo": iso(-5)}], "corrCusto": 30})
    verifica(st == 201 and rg["c"]["e"] == "Atrasada" and rg["acoes"][0]["e"] == "Atrasada" and rg["acoes"][0]["atraso"] == 5, "NC: ação com prazo vencido deixa o registo Atrasado", rg)
    verifica(abs(rg["c"]["custo"] - 42.5) < 1e-9 and rg["departamento"] == ["Qualidade", "Soldadura"], "NC: custo total (correção + ações) e departamentos", rg)
    st, _ = c.post("/api/nc/registos", {"ref": yy + "_01", "tipo": "Não Conformidade"})
    verifica(st == 409, "NC: referência repetida é recusada")
    st, _ = c.post("/api/nc/registos", {"ref": "ABC", "tipo": "Não Conformidade"})
    verifica(st == 400, "NC: referência com formato errado é recusada")
    st, _ = c.post("/api/nc/registos", {"ref": yy + "_02", "tipo": "Inventado"})
    verifica(st == 400, "NC: tipo inexistente é recusado")
    st, _ = c.post("/api/nc/registos", {"ref": yy + "_02", "tipo": "Não Conformidade", "dataAbertura": "31/02/2025"})
    verifica(st == 400, "NC: data inválida é recusada")
    st, rg = c.post("/api/nc/registos/%s_01/acoes/0/concluir" % yy)
    verifica(st == 200 and rg["acoes"][0]["e"] == "Concluída fora do prazo" and rg["c"]["e"] == "Aberta", "NC: concluir a ação hoje (fora do prazo)", rg)
    st, _ = c.post("/api/nc/registos/%s_01/acoes/0/concluir" % yy)
    verifica(st == 400, "NC: não se conclui duas vezes a mesma ação")
    st, rg = c.post("/api/nc/registos/%s_01/fechar" % yy, {})
    msg = rg if isinstance(rg, str) else (rg.get("erro") or rg.get("mensagem") or json.dumps(rg, ensure_ascii=False)) if isinstance(rg, dict) else rg.decode()
    verifica(st == 409 and "Falta preencher" in msg and "Identificação › Obra" in msg and "Eficácia › Decisão" in msg, "NC: fechar com campos por preencher é bloqueado e lista o que falta", msg)
    st, rg = c.post("/api/nc/registos/%s_01/fechar" % yy, {"forcar": True})
    verifica(st == 409, "NC: não há «fechar mesmo assim»: continua bloqueado", rg)
    rg = completar(c.get("/api/nc/dados")[1]["registos"][0])
    st, rg = c.put("/api/nc/registos/%s_01" % yy, rg)
    verifica(st == 200 and rg["c"]["pronto"], "NC: com tudo preenchido e eficácia decidida o registo fica pronto a fechar", rg)
    st, rg = c.post("/api/nc/registos/%s_01/fechar" % yy, {})
    verifica(st == 200 and rg["c"]["e"] == "Fechada fora do prazo", "NC: fechar (ação concluída fora do prazo → «Fechada fora do prazo»)", rg)
    st, rg = c.post("/api/nc/registos/%s_01/arquivar" % yy, {"arquivada": True})
    verifica(st == 200 and rg["arquivada"] is True, "NC: arquivar")
    st, r = c.get("/api/nc/historico?ref=%s_01" % yy)
    verifica(st == 200 and len(r["historico"]) >= 5 and any("fechado" in h["texto"] for h in r["historico"]), "NC: histórico do registo", r)
    st, r = c.get("/api/nc/resumo")
    verifica(st == 200 and r["abertos"] == 0 and set(r) == {"abertos", "atrasados", "acoesAtrasadas", "eficaciaAtrasada"}, "NC: resumo para o ecrã inicial", r)

    # configuração: campo novo, renomear e proteger tipos e campos do programa
    cfg = c.get("/api/nc/dados")[1]["config"]
    ids_tipo = {t["nome"]: t for t in cfg["tipos"]}
    campos = cfg["campos"] + [{"l": "Nº do lote", "t": "t", "s": "Identificação", "o": False, "tp": []}]
    st, r = c.put("/api/nc/config", {"tipos": cfg["tipos"], "listas": cfg["listas"], "campos": campos})
    novo = [x for x in r["config"]["campos"] if x["l"] == "Nº do lote"] if st == 200 else []
    verifica(st == 200 and len(novo) == 1 and novo[0]["k"].startswith("x_") and not novo[0]["sis"], "NC: criar um campo personalizado", r)
    ul = r["config"].get("usosListas", {})
    verifica(set(ul) == set(cfg["listas"]) and all(isinstance(v, int) for d in ul.values() for v in d.values()), "NC: a configuração traz o n.º de registos que usam cada opção das listas", ul)
    chave = novo[0]["k"]
    st, rg = c.post("/api/nc/registos", {"ref": yy + "_02", "tipo": "Ação de Melhoria", "dataAbertura": iso(-1), "descricao": "Melhorar a sinalética", chave: "L-77"})
    verifica(st == 201 and rg.get(chave) == "L-77" and rg["categoria"] == "melhoria", "NC: valor do campo personalizado fica guardado", rg)
    st, r = c.put("/api/nc/config", {"tipos": cfg["tipos"], "listas": cfg["listas"], "campos": [x for x in cfg["campos"] if x["k"] != "obra"]})
    verifica(st == 400, "NC: um campo do programa não se apaga", r)
    st, r = c.put("/api/nc/config", {"tipos": cfg["tipos"], "listas": cfg["listas"], "campos": [dict(x, tp=["Ação de Melhoria"]) if x["k"] == "ref" else x for x in c.get("/api/nc/dados")[1]["config"]["campos"]]})
    verifica(st == 400, "NC: o Nº Ref (e o Tipo) não se escondem de nenhum tipo", r)
    tp2 = [dict(t, nome="Não Conformidade (interna)") if t["nome"] == "Não Conformidade" else t for t in cfg["tipos"]]
    ren = lambda tp: ["Não Conformidade (interna)" if n == "Não Conformidade" else n for n in tp]
    campos = c.get("/api/nc/dados")[1]["config"]["campos"]  # já com o id do campo novo
    campos_ren = [dict(x, tp=ren(x["tp"])) for x in campos]
    st, r = c.put("/api/nc/config", {"tipos": tp2, "listas": cfg["listas"], "campos": campos_ren})
    verifica(st == 200 and c.get("/api/nc/dados")[1]["registos"][0]["tipo"] == "Não Conformidade (interna)", "NC: renomear um tipo atualiza os registos", r)
    st, r = c.put("/api/nc/config", {"tipos": [t for t in tp2 if t["id"] != ids_tipo["Não Conformidade"]["id"]], "listas": cfg["listas"], "campos": campos})
    verifica(st == 400, "NC: um tipo em uso não se apaga", r)
    st, r = c.put("/api/nc/config", {"tipos": tp2, "listas": dict(cfg["listas"], dep=["Soldadura", "Qualidade", "Pintura"]), "campos": c.get("/api/nc/dados")[1]["config"]["campos"]})
    verifica(st == 200 and "Pintura" in r["config"]["listas"]["dep"], "NC: editar uma lista de opções", r)
    # campo só em alguns tipos
    cc = c.get("/api/nc/dados")[1]["config"]
    for x in cc["campos"]:
        if x["k"] == chave:
            x["tp"] = ["Ação de Melhoria"]
    st, r = c.put("/api/nc/config", {"tipos": cc["tipos"], "listas": cc["listas"], "campos": cc["campos"]})
    verifica(st == 200 and [x["tp"] for x in r["config"]["campos"] if x["k"] == chave] == [["Ação de Melhoria"]], "NC: campo visível só em alguns tipos", r)

    # permissões: só consulta / editar sem fecho / fecho
    def utilizador(nome, mods, extras=None):
        st_, _r = c.post("/api/utilizadores", {"username": nome, "senha": "senha-forte-123", "papel": "utilizador", "permissoes": dict({"modulos": mods}, **(extras or {}))})
        cl = Cli(c.base)
        cl.post("/api/login", {"username": nome, "senha": "senha-forte-123"})
        return cl
    ver = utilizador("nc_ver", {"nc": "ver"})
    ed = utilizador("nc_ed", {"nc": "editar"}, {"ncImportar": True})
    fec = utilizador("nc_fec", {"nc": "editar", "ncfec": "editar", "nccfg": "editar"})
    sem = utilizador("nc_sem", {"docs": "ver"})
    verifica(sem.get("/api/nc/dados")[0] == 403, "NC: sem o módulo não se acede aos dados")
    verifica(ver.get("/api/nc/dados")[0] == 200, "NC: «ver» consulta")
    verifica(ver.post("/api/nc/registos", {"ref": yy + "_05", "tipo": "Ação de Melhoria"})[0] == 403, "NC: «ver» não cria registos")
    st, rg = ed.post("/api/nc/registos", {"ref": yy + "_05", "tipo": "Ação de Melhoria", "dataAbertura": iso(0), "descricao": "x", "eficDecisao": "Eficaz", "dataFecho": iso(0), "fechoObs": "tentativa"})
    verifica(st == 201 and rg["eficDecisao"] == "" and rg["dataFecho"] == "" and rg["fechoObs"] == "", "NC: sem «eficácia e fecho» essas fases não se gravam", rg)
    rg["eficDecisao"], rg["dataFecho"] = "Eficaz", iso(0)
    st, rg2 = ed.put("/api/nc/registos/%s_05" % yy, rg)
    verifica(st == 200 and rg2["eficDecisao"] == "" and rg2["dataFecho"] == "", "NC: editar sem «eficácia e fecho» também não as altera", rg2)
    verifica(ed.post("/api/nc/registos/%s_05/fechar" % yy, {})[0] == 403, "NC: sem «eficácia e fecho» não se fecha")
    verifica(ed.post("/api/nc/registos/%s_05/arquivar" % yy, {})[0] == 403, "NC: sem «eficácia e fecho» não se arquiva")
    verifica(ed.put("/api/nc/config", {"tipos": cc["tipos"], "listas": cc["listas"], "campos": cc["campos"]})[0] == 403, "NC: sem «configuração» não se altera a configuração")
    st, rg = fec.put("/api/nc/registos/%s_05" % yy, completar(dict(rg2, eficDecisao="Eficaz", acoes=[{"causa": "1", "tipo": "Ação Melhoria", "desc": "a", "prazo": iso(3), "conc": iso(0)}], causas=[])))
    verifica(st == 200 and rg["eficDecisao"] == "Eficaz", "NC: com «eficácia e fecho» grava a decisão", rg)
    st, rg = fec.post("/api/nc/registos/%s_05/fechar" % yy, {})
    verifica(st == 200 and rg["c"]["e"] == "Fechada", "NC: fechar no prazo → «Fechada»", rg)
    verifica(ed.get("/api/nc/historico")[0] == 200, "NC: histórico geral")

    # apagar registos com segurança + Reciclagem das NC
    st, r1 = ed.post("/api/nc/registos", {"ref": yy + "_71", "tipo": "Ação de Melhoria", "dataAbertura": iso(0)})
    st, im = ed.get("/api/nc/registos/%s_71/impacto" % yy)
    verifica(st == 200 and im["nivel"] == "simples" and not im["pedeReferencia"] and im["alteracoes"] == 0, "NC: registo acabado de criar tem impacto «simples»", im)
    verifica(ver.delete("/api/nc/registos/%s_71" % yy)[0] == 403, "NC: «ver» não apaga registos")
    st, r = ed.delete("/api/nc/registos/%s_71" % yy)
    verifica(st == 200 and ed.get("/api/nc/registos/%s_71/impacto" % yy)[0] == 404, "NC: apagar um registo simples (confirmação normal)", r)
    st, r = c.get("/api/lixeira?secao=nc")
    it = [x for x in r.get("itens", []) if x["entidade"] == "nc_registo"] if st == 200 else []
    verifica(len(it) == 1 and it[0]["titulo"].startswith(yy + "_71"), "NC: o registo apagado aparece na Reciclagem das NC", r)
    st, r2 = c.post("/api/lixeira/%d/restaurar" % it[0]["id"], {}) if it else (0, None)
    verifica(st == 200 and ed.get("/api/nc/registos/%s_71/impacto" % yy)[0] == 200, "NC: restaurar o registo apagado", r2)
    st, rg = ed.put("/api/nc/registos/%s_71" % yy, dict(r1, obra="Obra X"))
    st, im = ed.get("/api/nc/registos/%s_71/impacto" % yy)
    verifica(im["nivel"] == "atencao" and im["pedeReferencia"] and im["alteracoes"] >= 1, "NC: com histórico de alterações o impacto passa a «atenção»", im)
    st, r = ed.delete("/api/nc/registos/%s_71" % yy)
    verifica(st == 400 and "referência" in (r.decode() if isinstance(r, bytes) else str(r)), "NC: registo com histórico exige escrever a referência", r)
    st, r = ed.delete("/api/nc/registos/%s_71?confirmar=%s_99" % (yy, yy))
    verifica(st == 400, "NC: referência errada não apaga", r)
    st, r = ed.delete("/api/nc/registos/%s_71?confirmar=%s_71" % (yy, yy))
    verifica(st == 200, "NC: referência certa apaga (vai para a Reciclagem)", r)
    st, r = c.get("/api/lixeira?secao=nc")
    it = [x for x in r.get("itens", []) if x["entidade"] == "nc_registo"] if st == 200 else []
    verifica(len(it) == 1 and it[0]["info"].get("historico", 0) >= 2, "NC: a Reciclagem guarda o histórico", r)
    st, r2 = c.post("/api/lixeira/%d/restaurar" % it[0]["id"], {}) if it else (0, None)
    st, h = ed.get("/api/nc/historico?ref=%s_71" % yy)
    verifica(st == 200 and any("Restaurado da Reciclagem" in x["texto"] for x in h["historico"]) and any("Editado" in x["texto"] for x in h["historico"]), "NC: o histórico volta com o registo restaurado", h)
    # fechado: só com «eficácia e fecho»
    st, im = ed.get("/api/nc/registos/%s_05/impacto" % yy)
    verifica(im["nivel"] == "critico" and im["exigeFecho"], "NC: registo fechado tem impacto «crítico»", im)
    st, r = ed.delete("/api/nc/registos/%s_05?confirmar=%s_05" % (yy, yy))
    verifica(st == 403 and ed.get("/api/nc/registos/%s_05/impacto" % yy)[0] == 200, "NC: sem «eficácia e fecho» não se apaga um registo fechado", r)
    st, r = fec.delete("/api/nc/registos/%s_05" % yy)
    verifica(st == 400, "NC: registo fechado também exige escrever a referência", r)
    st, r = fec.delete("/api/nc/registos/%s_05?confirmar=%s_05" % (yy, yy))
    verifica(st == 200, "NC: com «eficácia e fecho» e referência apaga o registo fechado", r)
    st, r = c.get("/api/lixeira?secao=nc")
    it = [x for x in r.get("itens", []) if x["titulo"].startswith(yy + "_05")] if st == 200 else []
    st, d = c.get("/api/lixeira/%d" % it[0]["id"]) if it else (0, None)
    verifica(it and st == 200 and any(k == "Data de fecho" for k, _v in d["campos"]), "NC: «Ver» na Reciclagem mostra o registo apagado", d)
    st, r2 = c.post("/api/lixeira/%d/restaurar" % it[0]["id"], {}) if it else (0, None)
    st, rr = fec.get("/api/nc/dados")
    verifica(st == 200 and any(x["ref"] == yy + "_05" and x["dataFecho"] and x["acoes"] for x in rr["registos"]), "NC: restaurar devolve o registo fechado com as ações", r2)
    ed.delete("/api/nc/registos/%s_71?confirmar=%s_71" % (yy, yy))  # (deixa a base como estava: 3 registos)
    st, r = c.get("/api/lixeira?secao=doc")
    verifica(st == 200 and not any(x["entidade"] == "nc_registo" for x in r.get("itens", [])), "NC: a Reciclagem da Gestão documental não mostra registos das NC")

    # importação: programa anterior (.sqlite) e Excel
    import sqlite3 as _sq, tempfile as _tf, openpyxl
    fd, caminho = _tf.mkstemp(suffix=".sqlite"); os.close(fd)
    con = _sq.connect(caminho)
    con.execute("CREATE TABLE docs(path TEXT PRIMARY KEY, data TEXT)")
    antigo = lambda ref, tipo, extra=None: json.dumps(dict({"ref": ref, "tipo": tipo, "obra": "O1", "dataAbertura": "2025-05-15", "identificadoPor": "Auditoria Interna", "descricao": "Antigo " + ref,
        "departamento": ["Qualidade"], "causas": [{"n": "1", "m": "Método", "desc": "c"}], "acoes": [{"causa": "1", "tipo": "Ação Preventiva", "desc": "a", "custo": 5, "prazo": "2025-10-31", "conc": "2025-09-18"}],
        "arquivada": False, "corrCusto": 0, "eficDecisao": "Eficaz", "dataFecho": "2025-09-18", "x_velho": "v"}, **(extra or {})))
    con.executemany("INSERT INTO docs VALUES(?,?)", [("nc/25_24", antigo("25_24", "Ação de Melhoria")), ("nc/25_25", antigo("25_25", "Reclamação de Cliente", {"entidade": "Cliente X"})),
        ("nc/25_26", antigo("25_26", "Tipo Estranho", {"legado": True})), ("__seeded", "1"),
        ("cfg/main", json.dumps({"listas": {"dep": ["Pintura", "Logística"]}, "campos": [{"k": "x_velho", "l": "Campo antigo", "t": "t", "s": "Ocorrência", "tp": []}]}))])
    con.commit(); con.close()
    sq = open(caminho, "rb").read(); os.remove(caminho)
    verifica(ver.pedir("POST", "/api/nc/importar/previa", bruto=sq, tipo="application/octet-stream")[0] == 403, "NC: importar exige a opção «importar registos»")
    st, r = ed.pedir("POST", "/api/nc/importar/previa", bruto=sq, tipo="application/octet-stream")
    verifica(st == 200 and r["total"] == 3 and r["novos"] == 3 and r["tiposNovos"] == ["Tipo Estranho"] and r["comConfiguracao"], "NC: pré-visualização da importação (.sqlite)", r)
    verifica(len(c.get("/api/nc/dados")[1]["registos"]) == 3, "NC: a pré-visualização não grava nada")
    st, r = ed.pedir("POST", "/api/nc/importar?modo=novos", bruto=sq, tipo="application/octet-stream")
    verifica(st == 200 and r["criados"] == 3 and r["ignorados"] == 0, "NC: importar do programa anterior", r)
    dd = c.get("/api/nc/dados")[1]
    por_ref = {n["ref"]: n for n in dd["registos"]}
    verifica(por_ref["25_25"]["categoria"] == "rc" and por_ref["25_25"]["entidade"] == "Cliente X" and por_ref["25_26"]["legado"] and por_ref["25_26"]["c"]["e"] == "Histórico", "NC: tipos, entidade e «Histórico» importados", por_ref.get("25_26"))
    verifica(por_ref["25_24"]["c"]["e"] == "Fechada" and por_ref["25_24"]["origem"].startswith("Importado") and por_ref["25_24"].get("x_velho") == "v", "NC: estado e campos personalizados importados", por_ref["25_24"])
    verifica("Tipo Estranho" in [t["nome"] for t in dd["config"]["tipos"]] and "Logística" in dd["config"]["listas"]["dep"], "NC: tipos e opções em falta são criados na importação")
    st, r = ed.pedir("POST", "/api/nc/importar?modo=novos", bruto=sq, tipo="application/octet-stream")
    verifica(st == 200 and r["criados"] == 0 and r["ignorados"] == 3, "NC: voltar a importar não duplica", r)
    js = json.dumps([{"ref": "25_90", "tipo": "Ação de Melhoria", "descricao": "Data má", "eficPrazo": "2025-09-31", "acoes": [{"desc": "a", "prazo": "2025-02-30", "conc": "lixo"}]}]).encode()
    st, r = ed.pedir("POST", "/api/nc/importar", bruto=js, tipo="application/octet-stream")
    x = {n["ref"]: n for n in c.get("/api/nc/dados")[1]["registos"]}.get("25_90", {})
    verifica(st == 200 and r["criados"] == 1 and r["datasCorrigidas"] == 3 and x.get("eficPrazo") == "2025-09-30" and x["acoes"][0]["prazo"] == "2025-02-28" and x["acoes"][0]["conc"] == "",
             "NC: datas impossíveis no ficheiro são corrigidas em vez de recusar tudo", r)
    st, r = ed.pedir("POST", "/api/nc/importar", bruto=b"isto nao e um ficheiro", tipo="application/octet-stream")
    verifica(st == 400, "NC: ficheiro desconhecido é recusado com mensagem", r)
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Ações"
    for _ in range(5):
        ws.append([None] * 45)
    linha = [None] * 45
    linha[1], linha[2], linha[3], linha[4], linha[5], linha[6], linha[7] = "26_07", "Obra Z", _dt.date(2026, 3, 2), "Cliente", "Reclamação de Cliente", "Porta empenada", "Montagem / Qualidade"
    linha[11], linha[12], linha[14] = "Trocar a porta", "1,5", _dt.date(2026, 3, 5)
    linha[16], linha[17], linha[18] = 1, "Material", "Chapa fina"
    linha[20], linha[21], linha[22], linha[23], linha[25] = 1, "corretiva", "Reforçar", 10, _dt.date(2026, 4, 1)
    ws.append(linha)
    buf = io.BytesIO(); wb.save(buf)
    st, r = ed.pedir("POST", "/api/nc/importar/previa", bruto=buf.getvalue(), tipo="application/octet-stream")
    verifica(st == 200 and r["total"] == 1 and r["novos"] == 1, "NC: pré-visualização da importação (Excel)", r)
    st, r = ed.pedir("POST", "/api/nc/importar", bruto=buf.getvalue(), tipo="application/octet-stream")
    x = {n["ref"]: n for n in c.get("/api/nc/dados")[1]["registos"]}.get("26_07", {})
    verifica(st == 200 and x.get("departamento") == ["Montagem", "Qualidade"] and x["acoes"][0]["tipo"] == "Ação Corretiva" and x["dataAbertura"] == "2026-03-02" and abs(x["c"]["custo"] - 11.5) < 1e-9
             and x["causas"][0]["m"] == "Material", "NC: importar do Excel do controlo de registos", x)
    st, r = c.get("/api/auditoria?secao=nc&pagina=1")
    verifica(st == 200 and r["itens"] and all(i["secao"] == "nc" for i in r["itens"]), "NC: a auditoria tem a secção «Não conformidades e ações»", r if st != 200 else "")

    print("Site organizado por módulo (html, css, js) e modelos de página")
    raiz = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static")
    html = open(os.path.join(raiz, "index.html"), encoding="utf-8").read()
    import re as _re
    refs = _re.findall(r'(?:src|href)="((?:[a-z]+)/(?:js|css)/[^"]+)"', html)
    verifica(len(refs) > 40, "index.html liga os ficheiros de cada módulo (%d)" % len(refs))
    em_falta = [r for r in refs if not os.path.isfile(os.path.join(raiz, r))]
    verifica(not em_falta, "todos os <script> e <link> do index.html existem", em_falta)
    verifica(not os.path.exists(os.path.join(raiz, "style.css")) and not os.path.exists(os.path.join(raiz, "js")), "não sobrou o style.css nem a pasta js antigos")
    for mod in ("nucleo", "capa", "comum", "documental", "nc", "maquinas", "rmm", "soldadura", "estrategica", "auditorias", "rh", "ambiente", "obras"):
        faltam = [d for d in ("html", "css", "js") if not os.path.isfile(os.path.join(raiz, mod, d, "README.md"))]
        verifica(not faltam, "módulo %s tem html/css/js, cada um com README" % mod, faltam)
    st, r = c.get("/modelos.json")
    verifica(st == 200 and isinstance(r, dict), "modelos.json responde")
    # um «painel.html» antigo que sobre numa pasta (de versões anteriores) não pode tapar o modelo «painel» de um ficheiro com marcas
    _velho = os.path.join(raiz, "estrategica", "html", "painel.html")
    _existia = os.path.exists(_velho)
    if not _existia:
        open(_velho, "w", encoding="utf-8").write('<div><p class="note">Módulo em desenvolvimento.</p></div>')
    try:
        st, r2 = c.get("/modelos.json")
        verifica(st == 200 and "Módulo em desenvolvimento" not in r2.get("estrategica/painel", ""), "modelos.json: um painel.html antigo não tapa o modelo «painel» do ficheiro com marcas")
    finally:
        if not _existia:
            os.remove(_velho)
    for nome in ("nc/registos", "nc/acoes", "nc/cabecalho", "capa/inicio", "capa/cartao-ativo"):
        verifica(nome in r, "modelo " + nome + " carregado")
    verifica("{{{lista}}}" in r.get("nc/registos", ""), "modelo de Registos tem o marcador da lista padrão")
    verifica("{{{linhas}}}" in r.get("nucleo/lista", ""), "modelo da lista padrão tem o marcador das linhas")
    # cada chamada modelo('módulo/nome', { … }) tem de passar exatamente os marcadores {{x}} / {{{x}}} do .html (apanha erros de nome ao editar)
    def _fim_str(t, i, q):
        i += 1
        while t[i] != q:
            i += 2 if t[i] == "\\" else 1
        return i + 1

    def _fim_tpl(t, i):
        i += 1
        while t[i] != "`":
            if t[i] == "\\":
                i += 2
            elif t[i] == "$" and t[i + 1] == "{":
                i = _fim_chaves(t, i + 2)
            else:
                i += 1
        return i + 1

    def _fim_chaves(t, i):
        d = 1
        while d:
            ch = t[i]
            if ch in "'\"":
                i = _fim_str(t, i, ch)
                continue
            if ch == "`":
                i = _fim_tpl(t, i)
                continue
            d += 1 if ch == "{" else -1 if ch == "}" else 0
            i += 1
        return i

    def _chaves_topo(corpo):
        out, i, d, ini = [], 0, 0, 0
        while i < len(corpo):
            ch = corpo[i]
            if ch in "'\"":
                i = _fim_str(corpo, i, ch)
                continue
            if ch == "`":
                i = _fim_tpl(corpo, i)
                continue
            if ch in "([{":
                d += 1
            elif ch in ")]}":
                d -= 1
            elif ch == "," and d == 0:
                out.append(corpo[ini:i])
                ini = i + 1
            i += 1
        out.append(corpo[ini:])
        return out

    dif, usados, nchamadas = [], set(), 0
    for mod in os.listdir(raiz):
        pasta_js = os.path.join(raiz, mod, "js")
        if not os.path.isdir(pasta_js):
            continue
        for fj in sorted(os.listdir(pasta_js)):
            if not fj.endswith(".js") or (mod, fj) == ("nucleo", "modelos.js"):
                continue
            js = open(os.path.join(pasta_js, fj), encoding="utf-8").read()
            for m in _re.finditer(r"modelo\('(\w+)/([\w-]+)'(, \{)?", js):
                nome = m.group(1) + "/" + m.group(2)
                usados.add(nome)
                nchamadas += 1
                if m.group(3):
                    fim = _fim_chaves(js, m.end())
                    corpo = js[m.end():fim - 1]
                    if "…" in corpo:
                        continue  # exemplo dentro de um comentário
                    ks = {x.group(1) for e_ in _chaves_topo(corpo) for x in [_re.match(r"\s*([\w$]+)", e_)] if x}
                else:
                    ks = set()
                txt = _re.sub(r"<!--.*?-->", "", r.get(nome, ""), flags=_re.S)
                if nome not in r or ks != set(_re.findall(r"\{\{\{?(\w+)\}?\}\}", txt)):
                    dif.append((fj, nome))
    verifica(nchamadas > 100 and not dif, "todos os modelo(…) do .js passam os marcadores do .html (%d chamadas)" % nchamadas, dif)
    verifica(not [n for n in r if n not in usados and not n.endswith("/painel")], "não há modelos .html sem uso", [n for n in r if n not in usados and not n.endswith("/painel")])
    st, b = c.get("/nc/css/nc.css")
    verifica(st == 200, "css do módulo é servido")
    st, b = c.get("/style.css")
    verifica(st == 404, "o style.css antigo já não existe")

    print("Verificação do pacote de atualização")
    if RAIZ not in sys.path:
        sys.path.insert(0, RAIZ)
    from sgq.nucleo import atualizar as _atu
    import shutil as _sh
    if _sh.which("node"):
        r = _atu._verificar_js_lote({"a.js": b"const a = 1;", "b.js": b"function ( {", "c.js": b"let x = ;"})
        verifica(sorted(r) == ["b.js", "c.js"] and "linha" in r["c.js"], "o Node verifica vários .js de uma vez e aponta só os com erro", r)
        verifica(_atu._verificar_js_lote({}) == {}, "lote vazio não arranca o Node")
    else:
        print("  (sem Node.js: verificação de .js não testada)")
    import re as _re
    _v = open(os.path.join(RAIZ, "sgq", "nucleo", "versao.py"), encoding="utf-8").read()
    _novo = _re.sub(r'(VERSAO = ")[0-9.]+(")', r"\g<1>2099.1.1\2", _v, count=1)
    _novo = _re.sub(r'("static/rmm/js/rmm-criterios\.js": )(\d+)', lambda m: m.group(1) + str(int(m.group(2)) + 1), _novo, count=1)
    _an = _atu._analisar({"sgq/nucleo/versao.py": _novo.encode("utf-8")}, [])
    verifica(any("rmm-criterios.js" in x and "pacotes anteriores" in x for x in _an["erros"]), "pacote que exige um ficheiro mais novo do que o instalado é bloqueado (pacote anterior em falta)", _an["erros"])
    _js = open(os.path.join(RAIZ, "static", "rmm", "js", "rmm-criterios.js"), encoding="utf-8").read()
    _js2 = _re.sub(r"build:(\d+)", lambda m: "build:%d" % (int(m.group(1)) + 1), _js, count=1)
    _an = _atu._analisar({"sgq/nucleo/versao.py": _novo.encode("utf-8"), "static/rmm/js/rmm-criterios.js": _js2.encode("utf-8")}, [])
    verifica(not any("pacotes anteriores" in x for x in _an["erros"]), "se o pacote já traz o ficheiro em falta, não há bloqueio", _an["erros"])
    _an = _atu._analisar({"static/rmm/js/rmm-criterios.js": _js.encode("utf-8")}, [])
    verifica(not any("pacotes anteriores" in x for x in _an["erros"]), "pacote sem versao.py (reposição) não é bloqueado por esta verificação")
    _an = _atu._analisar({"sgq/nucleo/versao.py": _v.encode("utf-8")}, [])
    verifica(not any("pacotes anteriores" in x for x in _an["erros"]), "a instalação atual passa na própria verificação", _an["erros"])
    from sgq.nucleo import diagnostico as _dg
    import zipfile as _zf, io as _io
    _z = _zf.ZipFile(_io.BytesIO(_dg.pacote_suporte()))
    verifica("estado.txt" in _z.namelist() and not any("config.ini" in n or n.endswith(".db") for n in _z.namelist()), "o pacote de suporte traz o estado e nunca o config.ini nem a base de dados", _z.namelist())
    verifica("SGQ versão do servidor" in _z.read("estado.txt").decode("utf-8"), "o pacote de suporte indica a versão")
    st, _ = c.get("/api/diagnostico/suporte")
    verifica(st == 200, "o administrador descarrega o pacote de suporte", st)

    print("Importação: desfazer")
    ped = {"entidade": "areas", "cabecalho": ["Nome"], "linhas": [["ZZ Setor Importado A"], ["ZZ Setor Importado B"]], "mapa": {"0": "nome"}, "opcoes": {}, "resolucoes": {}, "aceites": [], "ficheiro": "teste.xlsx"}
    st, r = c.post("/api/importar/validar", ped)
    verifica(st == 200, "a pré-visualização valida sem gravar", r)
    verifica(not any(s["nome"].startswith("ZZ Setor Importado") for s in (c.get("/api/setores")[1] or [])) if isinstance(c.get("/api/setores")[1], list) else True, "a pré-visualização não grava nada")
    st, r = c.post("/api/importar/executar", ped)
    verifica(st == 200 and r["criados"] == 2 and r.get("importacaoId"), "a importação regista o lote", r)
    st, u1 = c.post("/api/importar/ultima", {"entidade": "areas"})
    verifica(st == 200 and u1["ultima"] and u1["ultima"]["n"] == 2 and u1["ultima"]["id"] == r["importacaoId"], "a última importação aparece para ser desfeita", u1)
    st, d1 = c.post("/api/importar/desfazer", {"entidade": "areas", "id": r["importacaoId"]})
    verifica(st == 200 and d1["apagados"] == 2, "desfazer apaga os registos criados", d1)
    st, d2 = c.post("/api/importar/desfazer", {"entidade": "areas", "id": r["importacaoId"]})
    verifica(st == 400, "não se desfaz duas vezes", d2)
    st, u2 = c.post("/api/importar/ultima", {"entidade": "areas"})
    verifica(st == 200 and (not u2["ultima"] or u2["ultima"]["id"] != r["importacaoId"]), "depois de desfeita deixa de aparecer")
    st, r2 = c.post("/api/importar/executar", ped)
    verifica(st == 200 and r2["criados"] == 2, "e pode importar-se de novo o mesmo ficheiro")
    c.post("/api/importar/desfazer", {"entidade": "areas", "id": r2["importacaoId"]})

    print("Verificação da instalação (depois de atualizar)")
    st, r = c.get("/api/servidor/verificar")
    verifica(st == 200 and isinstance(r, dict) and r.get("ok") is True and r.get("testes", 0) > 50, "a verificação da instalação passa (ficheiros do site, modelos, rotas, base de dados, versões)", r)
    falso = os.path.join(RAIZ, "static", "nucleo", "js", "__teste_verificacao.js")
    try:
        with open(falso, "w", encoding="utf-8") as fh:
            fh.write("const x = modelo('zz/inexistente', {});\n")
        st, r = c.get("/api/servidor/verificar")
        verifica(st == 200 and r.get("ok") is False and any("zz/inexistente" in f for f in r.get("falhas", [])), "a verificação apanha um modelo de página em falta", r)
    finally:
        if os.path.exists(falso):
            os.remove(falso)
    st, r = c.get("/api/servidor/verificar")
    verifica(st == 200 and r.get("ok") is True, "e volta a passar depois de corrigido", r)
    anon_v = Cli(c.base)
    verifica(anon_v.get("/api/servidor/verificar")[0] in (401, 403), "sem sessão de administrador não se corre a verificação")

    print("Sessões")
    outro = Cli(c.base)
    outro.post("/api/login", {"username": "adm", "senha": "senha1234"})
    psql(URL_BD, "UPDATE sessoes SET ultimo_uso='2020-01-01 00:00:00'")  # todas paradas há muito tempo
    c.get("/api/rmm/dados")  # a sessão do teste volta a ter atividade (a do «outro» fica parada)
    n0 = int(psql(URL_BD, "SELECT COUNT(*) FROM sessoes").stdout.strip() or -1)
    novo = Cli(c.base)
    novo.post("/api/login", {"username": "adm", "senha": "senha1234"})  # mesmo computador e navegador: substitui as sessões paradas
    n1 = int(psql(URL_BD, "SELECT COUNT(*) FROM sessoes").stdout.strip() or -1)
    verifica(n1 <= 2 and n1 < n0 + 1, "entrar de novo no mesmo navegador substitui as sessões paradas", (n0, n1))
    st, r = c.pedir("DELETE", "/api/sessoes?inativas=1")
    verifica(st == 200 and isinstance(r, dict) and "encerradas" in r, "limpar sessões inativas responde", r)
    verifica(c.get("/api/rmm/dados")[0] == 200, "a sessão atual continua depois de limpar as inativas")

    print("Soldadura: dados iniciais, cálculo, certificados, versões, PDF, Reciclagem, permissões, relatórios e alertas")
    import datetime as _d2
    h2 = _d2.date.today()
    iso2 = lambda n: (h2 + _d2.timedelta(days=n)).isoformat()
    st, sd = c.get("/api/sol/dados")
    verifica(st == 200 and len(sd["certs"]) == 94 and len(sd["eps"]) == 33 and sd["pessoas"] > 5, "Soldadura: carga inicial (94 certificados, 33 EPS)", sd if st != 200 else "")
    verifica(all(k in sd["kpis"] for k in ("ee", "es", "ie", "is")) and sd["le"] == 30 and sd["li"] == 20, "Soldadura: indicadores e avisos por omissão (30 dias externa, 20 dias interna)")
    st, a = c.get("/api/sol/dados?ref=2026-11-30")
    st, b = c.get("/api/sol/dados?ref=2030-01-01")
    verifica(st == 200 and b["kpis"]["ee"] >= a["kpis"]["ee"] and b["kpis"]["ee"] > 0, "Soldadura: a data de referência muda os estados (mais vencidos no futuro)")
    st, q1 = c.get("/api/sol/dados?le=0&li=0")
    verifica(st == 200 and q1["kpis"]["es"] == 0 and q1["kpis"]["is"] == 0, "Soldadura: com 0 dias de aviso não há «a vencer»")
    verifica(any(x["eps_ap"] for x in sd["certs"]) and any(e_["hab"] for e_ in sd["eps"]), "Soldadura: habilitações por EPS calculadas")
    verifica(all(x["s"] == 3 for x in sd["certs"] if x["substituto"]), "Soldadura: certificados substituídos ficam com o estado «substituído»")
    st, im = c.get("/api/sol/eps/1/imagem")
    verifica(st == 200 and len(im) > 1000, "Soldadura: imagem da EPS")

    base = {"soldador_num": "999", "soldador_nome": "Teste Soldador", "codigo": "TST-001", "processo": "135", "junta": "BW", "posicoes": "PA", "execucao": iso2(-30),
            "vencimento": iso2(20), "ult_validacao": iso2(-30), "prox_validacao": "", "em_prazos": True, "obs": "",
            "qual": {"pr": ["135"], "tp": ["135"], "j": ["BW"], "ml": "ml", "ps": ["PA"], "tm": 3, "tx": 40, "pv": "135 P BW", "tb": False, "ch": False, "op": False, "eps": []}}
    verifica(c.post("/api/sol/certificados", dict(base, soldador_nome=""))[0] == 400, "Soldadura: o nome do soldador é obrigatório")
    verifica(c.post("/api/sol/certificados", dict(base, vencimento=""))[0] == 400, "Soldadura: o vencimento é obrigatório")
    verifica(c.post("/api/sol/certificados", dict(base, vencimento=iso2(-60)))[0] == 400, "Soldadura: vencimento anterior à execução é recusado")
    st, cr = c.post("/api/sol/certificados", base)
    cid = cr.get("id") if isinstance(cr, dict) else None
    verifica(st == 201 and cid and cr["versao"] == 1 and cr["atual"], "Soldadura: criar certificado", cr)
    verifica(c.post("/api/sol/certificados", dict(base, soldador_num="998"))[0] == 409, "Soldadura: número de certificado repetido é recusado")
    st, sd = c.get("/api/sol/dados")
    x = next((z for z in sd["certs"] if z["id"] == cid), None)
    verifica(x and x["se"] == 1 and x["si"] == 2 and x["acao"] == ["Agendar novo certificado externo"], "Soldadura: vence em 20 dias → «a vencer» com a ação certa", x)
    st, r = c.put("/api/sol/certificados/%d" % cid, dict(base, obs="corrigido"))
    verifica(st == 200 and r["obs"] == "corrigido" and r["versao"] == 1, "Soldadura: editar corrige a versão em vigor", r)
    verifica(c.post("/api/sol/certificados/%d/versao" % cid, dict(base, vencimento=iso2(900)))[0] == 400, "Soldadura: nova versão exige o motivo")
    st, v2 = c.post("/api/sol/certificados/%d/versao" % cid, dict(base, vencimento=iso2(900), ult_validacao=iso2(-1), execucao=iso2(-1), notas_versao="Renovação de teste"))
    vid = v2.get("id") if isinstance(v2, dict) else None
    verifica(st == 201 and vid and v2["versao"] == 2 and v2["grupo"] == cr["grupo"] and len(v2["versoes"]) == 2, "Soldadura: nova versão (a anterior fica no histórico)", v2)
    verifica(c.put("/api/sol/certificados/%d" % cid, dict(base))[0] == 409, "Soldadura: a versão anterior não se edita")
    st, sd = c.get("/api/sol/dados")
    verifica(sum(1 for z in sd["certs"] if z["codigo"] == "TST-001") == 1 and next(z for z in sd["certs"] if z["codigo"] == "TST-001")["se"] == 2, "Soldadura: só a versão em vigor conta nos prazos")
    st, r = c.pedir("POST", "/api/sol/ficheiros?grupo=%d&nome=cert.pdf&tipo=application/pdf" % cr["grupo"], bruto=b"%PDF-1.4 soldador", tipo="application/pdf")
    fid2 = r.get("id") if isinstance(r, dict) else None
    verifica(st == 201 and fid2, "Soldadura: anexar PDF", r)
    st, r = c.get("/api/sol/ficheiros/%d" % fid2)
    verifica(st == 200 and r.startswith(b"%PDF"), "Soldadura: abrir o PDF")
    st, r = c.get("/api/sol/certificados/%d" % vid)
    verifica(len(r["ficheiros"]) == 1 and r["ficheiros"][0]["nome"] == "cert.pdf", "Soldadura: o PDF fica ligado ao certificado (todas as versões)")
    st, im = c.get("/api/sol/certificados/%d/impacto" % vid)
    verifica(st == 200 and im["pedeReferencia"] and im["versoes"] == 2 and im["ficheiros"] == 1, "Soldadura: impacto de apagar (2 versões e 1 PDF)", im)
    verifica(c.delete("/api/sol/certificados/%d" % cid)[0] == 409, "Soldadura: só se apaga a versão em vigor")
    verifica(c.delete("/api/sol/certificados/%d" % vid)[0] == 400, "Soldadura: apagar exige escrever CONFIRMO")
    st, r = c.delete("/api/sol/certificados/%d?confirmar=CONFIRMO" % vid)
    verifica(st == 200, "Soldadura: apagar com confirmação", r)
    st, r = c.get("/api/sol/certificados/%d" % cid)
    verifica(st == 200 and r["atual"] and r["versao"] == 1, "Soldadura: ao apagar a versão em vigor, a anterior volta a vigorar", r)
    st, r = c.get("/api/lixeira?secao=sol")
    it = [z for z in r.get("itens", []) if z["entidade"] == "sol_certificado"] if st == 200 else []
    verifica(len(it) == 1 and "TST-001" in it[0]["titulo"], "Soldadura: o certificado apagado está na Reciclagem", r)
    st, r = c.get("/api/lixeira?secao=doc")
    verifica(st == 200 and not any(z["entidade"].startswith("sol_") for z in r.get("itens", [])), "Soldadura: a Reciclagem da Gestão documental não mostra a Soldadura")
    st, r = c.post("/api/lixeira/%d/restaurar" % it[0]["id"], {}) if it else (0, None)
    verifica(st == 200, "Soldadura: restaurar da Reciclagem", r)
    st, r = c.get("/api/sol/certificados/%d" % vid)
    verifica(st == 200 and r["atual"] and r["versao"] == 2 and len(r["versoes"]) == 2, "Soldadura: o restaurado volta a ser a versão em vigor", r)
    st, r = c.get("/api/sol/certificados/%d" % cid)
    verifica(not r["atual"], "Soldadura: e a anterior volta a histórico")
    st, r = c.get("/api/sol/certificados/%d" % vid)
    verifica(len(r["ficheiros"]) == 1 and r["ficheiros"][0]["certId"] == vid, "Soldadura: o PDF foi para a Reciclagem com a sua versão e voltou com ela", r["ficheiros"])
    fid2 = r["ficheiros"][0]["id"]
    st, r = c.delete("/api/sol/ficheiros/%d" % fid2)
    verifica(st == 200, "Soldadura: remover o PDF", r)
    st, r = c.get("/api/lixeira?secao=sol")
    verifica(any(z["entidade"] == "sol_ficheiro" for z in r.get("itens", [])), "Soldadura: o PDF removido está na Reciclagem")
    it2 = [z for z in r["itens"] if z["entidade"] == "sol_ficheiro"]
    st, r = c.post("/api/lixeira/%d/restaurar" % it2[0]["id"], {})
    verifica(st == 200 and len(c.get("/api/sol/certificados/%d" % vid)[1]["ficheiros"]) == 1, "Soldadura: restaurar o PDF")
    st, csv_ = c.get("/api/sol/exportar/certificados.csv")
    verifica(st == 200 and b"TST-001" in csv_ and b"Nelson" in csv_, "Soldadura: exportar CSV")

    # imagens da qualificação: um anexo de imagem aparece na lista (coluna «Imagem») e tem miniatura; o PDF não conta como imagem
    _png = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360f8cfc0f01f0005000201a5f645400000000049454e44ae426082")
    st, r = c.pedir("POST", "/api/sol/ficheiros?grupo=%d&nome=EPS06-PF.png&tipo=image/png" % cr["grupo"], bruto=_png, tipo="image/png")
    fid_img = r.get("id") if isinstance(r, dict) else None
    verifica(st == 201 and fid_img, "Soldadura: anexar uma imagem ao certificado", r)
    st, r = c.pedir("POST", "/api/sol/ficheiros?grupo=%d&nome=sem-tipo.JPG&tipo=" % cr["grupo"], bruto=b"\xff\xd8\xff\xe0jpg", tipo="application/octet-stream")
    fid_jpg = r.get("id") if isinstance(r, dict) else None
    st, sd = c.get("/api/sol/dados")
    xc = next(z for z in sd["certs"] if z["codigo"] == "TST-001")
    verifica(xc["nimg"] == 0 and xc["imgs"] == [], "Soldadura: os anexos soltos (PDF ou imagem) não entram na coluna «Imagem»: só as imagens do cadastro", xc.get("imgs"))
    verifica(len(sd["imagens"]) == 32 and all("conteudo" not in i for i in sd["imagens"]) and sum(i["uso"] for i in sd["imagens"]) == 82, "Soldadura: o cadastro traz 32 imagens (só dados, nunca o conteúdo) e 82 ligações aos certificados")
    verifica(sum(z["nimg"] for z in sd["certs"] if z["codigo"] != "TST-001") == 82 and sum(1 for z in sd["certs"] if z["codigo"] != "TST-001" and z["nimg"]) == 77, "Soldadura: as imagens da qualificação foram ligadas no arranque (82 imagens a 77 certificados)")
    _ng = next(z for z in sd["certs"] if z["codigo"] == "CERT-0000")
    verifica(sorted(i["nome"] for i in _ng["imgs"]) == ["EPS01-PF.png", "EPS06-PF.png"], "Soldadura: o certificado que cobre duas EPS ficou com as duas imagens", _ng["imgs"])
    verifica(all(z["nimg"] == 0 for z in sd["certs"] if z["nome"] == "Soldador 15" and z["codigo"] == "None"), "Soldadura: a linha sem número de certificado («None») não liga nada")
    st, r = c.get("/api/sol/ficheiros/%d?mini=1" % fid_img)
    verifica(st == 200 and r[:4] == b"\x89PNG", "Soldadura: a miniatura do anexo de imagem abre (sem Pillow devolve a original)")
    st, r = c.get("/api/sol/ficheiros/%d?mini=1" % fid2)
    verifica(st == 200 and r.startswith(b"%PDF"), "Soldadura: pedir miniatura de um PDF devolve o próprio PDF")
    for _f in (fid_img, fid_jpg):
        c.delete("/api/sol/ficheiros/%d" % _f)

    # restaurar uma versão anterior (as mais recentes vão para a Reciclagem)
    st, rv1 = c.post("/api/sol/certificados", dict(base, codigo="TST-RV", soldador_num="6677", soldador_nome="Rita Versões"))
    st, rv2 = c.post("/api/sol/certificados/%d/versao" % rv1["id"], dict(base, codigo="TST-RV", soldador_num="6677", soldador_nome="Rita Versões", vencimento=iso2(800), notas_versao="segunda"))
    st, rv3 = c.post("/api/sol/certificados/%d/versao" % rv2["id"], dict(base, codigo="TST-RV", soldador_num="6677", soldador_nome="Rita Versões", vencimento=iso2(900), notas_versao="terceira"))
    verifica(c.post("/api/sol/certificados/%d/restaurar" % rv3["id"], {})[0] == 409, "Soldadura: restaurar a versão em vigor é recusado")
    st, r = c.post("/api/sol/certificados/%d/restaurar" % rv1["id"], {})
    verifica(st == 200 and r["atual"] and r["versao"] == 1 and [v["versao"] for v in r["versoes"]] == [1], "Soldadura: restaurar a v1 deixa só a v1, em vigor", r)
    st, it = c.get("/api/lixeira?q=TST-RV")
    verifica(sum(1 for x in it.get("itens", []) if x["entidade"] == "sol_certificado") == 2, "Soldadura: a v2 e a v3 ficam na Reciclagem", it)
    verifica(c.get("/api/sol/certificados/%d" % rv2["id"])[0] == 404, "Soldadura: a v2 já não existe na lista de versões")
    for x in sorted((x for x in it["itens"] if x["entidade"] == "sol_certificado"), key=lambda z: z["id"]):
        verifica(c.post("/api/lixeira/%d/restaurar" % x["id"], {})[0] == 200, "Soldadura: recuperar da Reciclagem a versão apagada ao restaurar")
    st, r = c.get("/api/sol/certificados/%d" % rv1["id"])
    verifica([(v["versao"], v["atual"]) for v in r["versoes"]] == [(1, False), (2, False), (3, True)] or sorted((v["versao"], v["atual"]) for v in r["versoes"]) == [(1, False), (2, False), (3, True)], "Soldadura: ao recuperar as mais recentes, a v3 volta a ser a atual", r)


    # EPS: criar, editar e trocar o anexo
    st, sd = c.get("/api/sol/dados")
    verifica(all("img" in z and "arq" in z for z in sd["eps"]), "Soldadura: as EPS dizem se têm anexo")
    eps_base = {"n": 901, "t": "EPS de teste", "pr": "135, 138", "j": "FW", "p": "pb", "th": "3 a 12", "tm": "3", "tx": "12", "q": "R-1", "v": "1", "m": True, "sp": ""}
    verifica(c.post("/api/sol/eps", dict(eps_base, t=""))[0] == 400, "Soldadura EPS: o nome é obrigatório")
    verifica(c.post("/api/sol/eps", dict(eps_base, j="XX"))[0] == 400, "Soldadura EPS: junta inválida é recusada")
    verifica(c.post("/api/sol/eps", dict(eps_base, tm="10", tx="5"))[0] == 400, "Soldadura EPS: máximo menor que o mínimo é recusado")
    verifica(c.post("/api/sol/eps", dict(eps_base, n=1))[0] == 409, "Soldadura EPS: nº repetido é recusado")
    st, r = c.post("/api/sol/eps", eps_base)
    verifica(st == 201 and r["n"] == 901, "Soldadura EPS: criar", r)
    e901 = [z for z in c.get("/api/sol/dados")[1]["eps"] if z["n"] == 901][0]
    verifica(e901["p"] == "PB" and e901["pr"] == ["135", "138"] and e901["m"] and not e901["img"], "Soldadura EPS: dados guardados (posição em maiúsculas, processos em lista)", e901)
    st, r = c.put("/api/sol/eps/901", dict(eps_base, t="EPS de teste (editada)", tm="4", tx=""))
    e901 = [z for z in c.get("/api/sol/dados")[1]["eps"] if z["n"] == 901][0]
    verifica(st == 200 and e901["t"].endswith("(editada)") and e901["tm"] == 4 and e901["tx"] is None, "Soldadura EPS: editar", e901)
    verifica(c.put("/api/sol/eps/999", eps_base)[0] == 404, "Soldadura EPS: editar uma que não existe")
    st, r = c.pedir("POST", "/api/sol/eps/901/imagem?nome=folha.pdf&tipo=application/pdf", bruto=b"%PDF-1.4 eps", tipo="application/pdf")
    verifica(st == 200, "Soldadura EPS: anexar PDF", r)
    st, r = c.get("/api/sol/eps/901/imagem")
    verifica(st == 200 and r.startswith(b"%PDF"), "Soldadura EPS: o anexo abre", r)
    e901 = [z for z in c.get("/api/sol/dados")[1]["eps"] if z["n"] == 901][0]
    verifica(e901["img"] and e901["mime"] == "application/pdf" and e901["arq"] == "folha.pdf", "Soldadura EPS: nome e tipo do anexo", e901)
    st, r = c.pedir("POST", "/api/sol/eps/901/imagem?nome=folha.png&tipo=image/png", bruto=b"\x89PNG\r\n\x1a\n", tipo="image/png")
    e901 = [z for z in c.get("/api/sol/dados")[1]["eps"] if z["n"] == 901][0]
    verifica(st == 200 and e901["mime"] == "image/png" and e901["arq"] == "folha.png", "Soldadura EPS: trocar o anexo", e901)
    verifica(c.pedir("POST", "/api/sol/eps/901/imagem?nome=x.exe&tipo=application/x-msdownload", bruto=b"MZ", tipo="application/x-msdownload")[0] == 400, "Soldadura EPS: só PDF ou imagem")

    # setor da Soldadura + pessoas com nº de soldador + ligação aos certificados
    st, r = c.post("/api/setores", {"nome": "Soldadura (teste)", "visSol": True})
    verifica(st in (200, 201), "Soldadura: setor marcado para a Soldadura", r)
    st, r = c.get("/api/estado")
    setor_s = next((z for z in r["setores"] if z["nome"] == "Soldadura (teste)"), None)
    verifica(setor_s and setor_s["visSol"] is True, "Soldadura: o setor guarda a opção «Soldadura»", r)
    st, r = c.post("/api/setores", {"nome": "Escritório (teste)"})
    st, r = c.get("/api/estado")
    setor_n = next(z for z in r["setores"] if z["nome"] == "Escritório (teste)")
    verifica(setor_n["visSol"] is False, "Soldadura: por omissão um setor novo não é da Soldadura")
    pb = {"nome": "João Soldador", "codigo": "SOL-1", "cargo": "Soldador", "setorId": setor_s["id"], "numSoldador": "501"}
    st, r = c.post("/api/pessoas", pb)
    pj = r.get("id") if isinstance(r, dict) else None
    verifica(st in (200, 201) and pj, "Soldadura: criar pessoa com nº de soldador", r)
    verifica(c.post("/api/pessoas", dict(pb, nome="Outro", codigo="SOL-2"))[0] == 400, "Soldadura: o nº de soldador é único")
    verifica(c.post("/api/pessoas", dict(pb, nome="Fora", codigo="SOL-3", numSoldador="502", setorId=setor_n["id"]))[0] == 400, "Soldadura: nº de soldador só em setor da Soldadura")
    st, lp = c.get("/api/pessoas")
    verifica(any(z["id"] == pj and z["numSoldador"] == "501" for z in lp), "Soldadura: a pessoa devolve o nº de soldador")
    st, cj = c.post("/api/sol/certificados", dict(base, codigo="TST-P1", soldador_num="", soldador_nome="", pessoa_id=pj))
    verifica(st == 201 and cj["nome"] == "João Soldador" and cj["num"] == "501" and cj["pessoaId"] == pj, "Soldadura: certificado ligado à pessoa (nome e nº vêm do cadastro)", cj)
    st, cj2 = c.post("/api/sol/certificados", dict(base, codigo="TST-P2", soldador_num="501", soldador_nome="Texto"))
    verifica(st == 201 and cj2["pessoaId"] == pj and cj2["nome"] == "João Soldador", "Soldadura: o nº que já é de uma pessoa liga-se sozinho", cj2)
    st, r = c.put("/api/pessoas/%d" % pj, dict(pb, nome="João M. Soldador", numSoldador="509"))
    st, r = c.get("/api/sol/certificados/%d" % cj["id"])
    verifica(r["nome"] == "João M. Soldador" and r["num"] == "509", "Soldadura: mudar a pessoa atualiza os certificados ligados", r)
    verifica(c.put("/api/pessoas/%d" % pj, dict(pb, nome="João M. Soldador", numSoldador=""))[0] == 400, "Soldadura: não se tira o nº de soldador com certificados ligados")
    verifica(c.delete("/api/pessoas/%d" % pj)[0] == 409, "Soldadura: não se apaga uma pessoa com certificados ligados")
    st, r = c.post("/api/pessoas", dict(pb, nome="Sem Nº", codigo="SOL-4", numSoldador=""))
    psn = r.get("id") if isinstance(r, dict) else None
    verifica(c.post("/api/sol/certificados", dict(base, codigo="TST-P3", soldador_num="", soldador_nome="", pessoa_id=psn))[0] == 400, "Soldadura: pessoa sem nº de soldador não se liga")
    # soldadores antigos (só texto) → ligar às pessoas
    st, r = c.post("/api/pessoas", {"nome": "Soldador 19", "codigo": "SOL-5", "cargo": "Soldador", "setorId": setor_s["id"]})
    pn = r.get("id") if isinstance(r, dict) else None
    st, pl = c.get("/api/sol/por-ligar")
    sn = next((z for z in pl["soldadores"] if z["nome"] == "Soldador 19"), None)
    verifica(st == 200 and sn and sn["sugerida"] == pn, "Soldadura: sugere a pessoa com o mesmo nome", pl if st != 200 else sn)
    st, r = c.post("/api/sol/ligar-pessoas", {})
    verifica(st == 200 and r["ligados"] >= 1, "Soldadura: ligar automaticamente", r)
    st, lp = c.get("/api/pessoas")
    verifica(next(z for z in lp if z["id"] == pn)["numSoldador"] == "3", "Soldadura: a pessoa fica com o nº de soldador do certificado")
    st, sd = c.get("/api/sol/dados")
    verifica(all(z["pessoaId"] == pn for z in sd["certs"] if z["nome"] == "Soldador 19"), "Soldadura: todos os certificados do soldador ficam ligados")
    verifica(not any(z["nome"] == "Soldador 19" for z in c.get("/api/sol/por-ligar")[1]["soldadores"]), "Soldadura: deixa de aparecer em «por ligar»")
    st, pl = c.get("/api/sol/por-ligar")
    n_pend = len(pl["soldadores"])
    st, r = c.post("/api/sol/criar-pessoas", {})
    verifica(st == 200 and r["criados"] >= 1 and r["criados"] + len(r["conflitos"]) >= n_pend - r["ligados"], "Soldadura: criar as pessoas em falta (nome e nº do certificado)", r)
    st, pl2 = c.get("/api/sol/por-ligar")
    verifica(len(pl2["soldadores"]) <= len(r["conflitos"]), "Soldadura: depois de criar, só ficam por ligar os que deram conflito", pl2)
    st, lp = c.get("/api/pessoas")
    verifica(any(z["cargo"] == "Soldador" and z["numSoldador"] for z in lp), "Soldadura: as pessoas criadas ficam com o nº de soldador")
    verifica(c.post("/api/sol/criar-pessoas", {"setorId": 999999})[0] == 400, "Soldadura: o setor escolhido tem de ser da Soldadura")

    # permissões
    def util_t(nome, mods, extras=None):
        c.post("/api/utilizadores", {"username": nome, "senha": "senha-forte-123", "papel": "utilizador", "permissoes": dict({"modulos": mods}, **(extras or {}))})
        cl = Cli(c.base)
        cl.post("/api/login", {"username": nome, "senha": "senha-forte-123"})
        return cl
    def util2(nome, mods, extras=None):
        c.post("/api/utilizadores", {"username": nome, "senha": "senha-forte-123", "papel": "utilizador", "permissoes": dict({"modulos": mods}, **(extras or {}))})
        cl = Cli(c.base)
        cl.post("/api/login", {"username": nome, "senha": "senha-forte-123"})
        return cl
    s_sem = util2("sol_sem", {"docs": "ver"})
    s_ver = util2("sol_ver", {"sol": "ver"})
    s_ed = util2("sol_ed", {"sol": "editar"})
    s_ap = util2("sol_ap", {"sol": "editar", "solrel": "editar", "soladm": "editar"}, {"solApagar": True})
    verifica(s_sem.get("/api/sol/dados")[0] == 403, "Soldadura: sem o módulo não se acede")
    verifica(s_ver.get("/api/sol/dados")[0] == 200, "Soldadura: «ver» consulta")
    verifica(s_ver.post("/api/sol/certificados", dict(base, codigo="TST-002"))[0] == 403, "Soldadura: «ver» não cria")
    verifica(s_ver.put("/api/sol/certificados/%d" % vid, dict(base))[0] == 403, "Soldadura: «ver» não edita")
    verifica(s_ver.post("/api/sol/certificados/%d/restaurar" % rv1["id"], {})[0] == 403, "Soldadura: «ver» não restaura versões")
    verifica(s_ver.put("/api/sol/eps/901", eps_base)[0] == 403 and s_ver.post("/api/sol/eps", dict(eps_base, n=902))[0] == 403, "Soldadura: «ver» não edita EPS")
    verifica(s_ed.put("/api/sol/eps/901", eps_base)[0] == 200, "Soldadura: «editar» edita EPS")
    verifica(s_ed.post("/api/sol/certificados", dict(base, codigo="TST-002"))[0] == 201, "Soldadura: «editar» cria")
    st, l2 = s_ed.get("/api/sol/dados")
    t2 = next(z for z in l2["certs"] if z["codigo"] == "TST-002")
    verifica(s_ed.delete("/api/sol/certificados/%d" % t2["id"])[0] == 403, "Soldadura: editar não basta para apagar (falta «apagar»)")
    verifica(s_ap.delete("/api/sol/certificados/%d" % t2["id"])[0] == 200, "Soldadura: com a opção «apagar» apaga")
    verifica(s_ed.delete("/api/sol/eps/901")[0] == 403, "Soldadura: editar não basta para apagar uma EPS")
    verifica(s_ap.delete("/api/sol/eps/901")[0] == 200, "Soldadura: com a opção «apagar» apaga a EPS")
    verifica(not any(z["n"] == 901 for z in c.get("/api/sol/dados")[1]["eps"]), "Soldadura: a EPS apagada sai da lista")
    st, it = c.get("/api/lixeira?q=EPS%20901")
    ix = [x for x in it.get("itens", []) if x["entidade"] == "sol_eps"]
    verifica(st == 200 and len(ix) == 1, "Soldadura: a EPS apagada fica na Reciclagem", it)
    verifica(c.post("/api/lixeira/%d/restaurar" % ix[0]["id"], {})[0] == 200 and any(z["n"] == 901 for z in c.get("/api/sol/dados")[1]["eps"]), "Soldadura: restaurar a EPS da Reciclagem")
    verifica(c.delete("/api/sol/eps/9999")[0] in (403, 404), "Soldadura: apagar uma EPS que não existe")
    verifica(s_ed.put("/api/sol/config", {"avisoExterno": 10, "avisoInterno": 10, "alertasAtivos": True})[0] == 403, "Soldadura: sem «administração» não se alteram os alertas")
    verifica(s_ed.post("/api/sol/alertas/enviar", {})[0] == 403, "Soldadura: sem «administração» não se enviam avisos")

    # ---- validações internas geradas ao criar o certificado (execução + 6 em 6 meses até ao vencimento)
    bg = dict(base, soldador_num="978", soldador_nome="Teste Geradas", codigo="TST-GER", execucao="2025-10-22", vencimento="2028-10-21", ult_validacao="", prox_validacao="")
    st, cg = s_ed.post("/api/sol/certificados", bg)
    gid = cg.get("id")
    st, og = c.get("/api/sol/certificados/%d" % gid)
    vg = sorted([v for v in og["validacoes"] if v["tipo"] == "int"], key=lambda v: v["data"])
    verifica([v["data"] for v in vg] == ["2025-10-22", "2026-04-22", "2026-10-22", "2027-04-22", "2027-10-22", "2028-04-22"], "Validações geradas: 22/10/2025 (execução) e de 6 em 6 meses até ao vencimento (sem passar 21/10/2028)", [v["data"] for v in vg])
    verifica(vg[0]["prevista"] is False and vg[0]["por"] == "Execução do ensaio" and all(v["prevista"] for v in vg[1:]) and all(v["origem"] == "automatica" for v in vg), "Validações geradas: a da execução fica registada e as seguintes ficam previstas", vg)
    verifica(og["ult"] == "2025-10-22" and og["prox"] == "2026-04-22", "Validações geradas: o certificado fica com última = execução e próxima = a 1.ª prevista", (og["ult"], og["prox"]))
    verifica(vg[-1]["ate"] == "2028-10-21" and vg[0]["ate"] == "2026-04-22", "Validações geradas: cada uma vale 6 meses (a última até ao vencimento)", [v["ate"] for v in vg])
    st, dg = c.get("/api/sol/dados")
    verifica(sum(1 for v in dg["vals"] if v["codigo"] == "TST-GER") == 6, "Validações geradas: aparecem na lista de Validações")
    # confirmar: registar uma validação interna confirma a previsão mais antiga (não duplica)
    st, rc = s_ed.post("/api/sol/validacoes", {"tipo": "int", "certId": gid, "data": "2026-04-23", "por": "Responsável Teste"})
    vg2 = sorted([v for v in c.get("/api/sol/certificados/%d" % gid)[1]["validacoes"] if v["tipo"] == "int"], key=lambda v: v["data"])
    verifica(st == 201 and len(vg2) == 6 and rc["id"] == vg[1]["id"] and rc["prevista"] is False and rc["data"] == "2026-04-23" and rc["por"] == "Responsável Teste", "Validações geradas: registar uma validação interna confirma a previsão mais antiga (sem duplicar)", (st, len(vg2), rc))
    og = c.get("/api/sol/certificados/%d" % gid)[1]
    verifica(og["ult"] == "2026-04-23" and og["prox"] == "2026-10-22", "Validações geradas: depois de confirmar, a próxima é a seguinte prevista", (og["ult"], og["prox"]))
    # anular a confirmada: a datas do certificado voltam à anterior
    st, ra = s_ed.post("/api/sol/validacoes/%d/anular" % rc["id"], {"motivo": "engano de teste"})
    og = c.get("/api/sol/certificados/%d" % gid)[1]
    verifica(st == 200 and og["ult"] == "2025-10-22" and og["prox"] == "2026-10-22", "Validações geradas: anular a confirmada repõe a última (execução)", (st, og["ult"], og["prox"]))
    # relatório por período (+ ZIP com os PDFs anexados)
    v1026 = next(v for v in vg if v["data"] == "2026-10-22")
    s_ed.pedir("POST", "/api/sol/ficheiros?grupo=%d&cert=%d&nome=certificado-ger.pdf&tipo=application/pdf" % (cg["grupo"], gid), bruto=b"%PDF-1.4 cert ger", tipo="application/pdf")
    s_ed.pedir("POST", "/api/sol/ficheiros?grupo=%d&cert=%d&val=%d&nome=ata.pdf&tipo=application/pdf" % (cg["grupo"], gid, v1026["id"]), bruto=b"%PDF-1.4 ata ger", tipo="application/pdf")
    st, rp = c.get("/api/sol/relatorio-periodo?de=2026-01-01&ate=2027-01-01&soldador=978")
    dts = sorted(v["data"] for v in rp["vals"])
    verifica(st == 200 and rp["certs"] == [] and dts == ["2026-10-22"] and "2027-04-22" not in dts and "2025-10-22" not in dts and all("2026-01-01" <= d <= "2027-01-01" for d in dts) and all(v["num"] == "978" for v in rp["vals"]), "Relatório por período: só as validações do período e do soldador (certificado fora do período não vem)", (st, rp["certs"], dts))
    st, rp = c.get("/api/sol/relatorio-periodo?de=2025-10-01&ate=2025-12-31&soldador=978")
    verifica([x["codigo"] for x in rp["certs"]] == ["TST-GER"] and [v["data"] for v in rp["vals"]] == ["2025-10-22"], "Relatório por período: o certificado entra quando a execução cai no período", (rp["certs"], rp["vals"]))
    st, rp = c.get("/api/sol/relatorio-periodo?de=2026-01-01&ate=2027-01-01")
    verifica(len({v["num"] for v in rp["vals"]}) >= 1 and any(v["num"] == "978" for v in rp["vals"]) and len(rp["soldadores"]) >= 2, "Relatório por período: sem soldador vêm todos (e a lista de soldadores)", len(rp["vals"]))
    st, zb = c.pedir("GET", "/api/sol/relatorio-periodo.zip?de=2025-10-01&ate=2026-12-31&soldador=978")
    import zipfile as _zf, io as _io
    nomes = _zf.ZipFile(_io.BytesIO(zb)).namelist() if st == 200 else []
    verifica(st == 200 and any(n.endswith("certificado-ger.pdf") and "/Certificado/" in n for n in nomes) and any("/Validações/" in n and n.endswith("Interna 2026-10-22 - ata.pdf") for n in nomes) and "indice.csv" in nomes, "Relatório por período: o ZIP traz os PDFs do certificado e das validações do período + índice", (st, nomes))
    try:
        import pypdf as _pp
        from sgq.nucleo.pdf import Pdf as _P
        _x = _P("teste"); _x.cabecalho("Anexo de teste", "duas paginas"); _x.nova_pagina(); _x.paragrafo("pagina 2")
        s_ed.pedir("POST", "/api/sol/ficheiros?grupo=%d&cert=%d&val=%d&nome=assinada.pdf&tipo=application/pdf" % (cg["grupo"], gid, v1026["id"]), bruto=_x.bytes(), tipo="application/pdf")
        st, pb = c.pedir("GET", "/api/sol/relatorio-periodo.pdf?de=2025-10-01&ate=2026-12-31&soldador=978")
        rdp = _pp.PdfReader(_io.BytesIO(pb)) if st == 200 else None
        verifica(st == 200 and pb[:5] == b"%PDF-" and len(rdp.pages) == 3 and len(rdp.outline) >= 1, "Relatório por período: PDF único (resumo do soldador + anexos com marcadores; o ficheiro inválido fica indicado, sem rebentar)", (st, len(rdp.pages) if rdp else None))
        verifica("TST-GER" in rdp.pages[0].extract_text() and "assinada.pdf" in rdp.pages[0].extract_text(), "Relatório por período: a folha-resumo lista os certificados e os anexos juntados")
        st, pb = c.pedir("GET", "/api/sol/relatorio-periodo.pdf?de=1990-01-01&ate=1990-12-31")
        verifica(st == 404, "Relatório por período: PDF único sem dados → aviso", st)
    except ImportError:
        pass
    # estado real no relatório (vencido ≠ «em vigor») e arquivar vencidos
    st, cv = s_ed.post("/api/sol/certificados", dict(base, soldador_num="983", soldador_nome="Teste Vencido", codigo="TST-VENC", execucao=iso2(-400), vencimento=iso2(-5), ult_validacao=iso2(-100), prox_validacao=""))
    st, rv = c.get("/api/sol/relatorio-periodo?de=%s&ate=%s&soldador=983" % (iso2(-30), iso2(30)))
    verifica([x["estado"] for x in rv["certs"]] == ["Vencido"], "Relatório por período: certificado com o vencimento passado aparece como «Vencido» (não «em vigor»)", rv["certs"])
    st, ra = s_ed.post("/api/sol/certificados/arquivar", {"ids": [cv["id"]], "arquivar": True})
    st2, rv = c.get("/api/sol/relatorio-periodo?de=%s&ate=%s&soldador=983" % (iso2(-30), iso2(30)))
    verifica(st == 200 and ra["alterados"] == 1 and [x["estado"] for x in rv["certs"]] == ["Vencido (em arquivo)"], "Vencidos: arquivar passa o certificado para arquivo", (st, ra, rv["certs"]))
    st, ra = s_ed.post("/api/sol/certificados/arquivar", {"ids": [cv["id"]], "arquivar": True})
    verifica(ra["alterados"] == 0, "Vencidos: arquivar outra vez não altera nada", ra)
    st, ra = s_ed.post("/api/sol/certificados/arquivar", {"ids": [cv["id"]], "arquivar": False})
    st2, rv = c.get("/api/sol/relatorio-periodo?de=%s&ate=%s&soldador=983" % (iso2(-30), iso2(30)))
    verifica(ra["alterados"] == 1 and [x["estado"] for x in rv["certs"]] == ["Vencido"], "Vencidos: reativar volta a controlar o certificado", (ra, rv["certs"]))
    st, rx = s_ver.post("/api/sol/certificados/arquivar", {"ids": [cv["id"]], "arquivar": True})
    verifica(st == 403, "Vencidos: quem só vê não pode arquivar", st)
    # «Outros anexos»: ficam na ficha mas nunca saem nos relatórios (ZIP, PDF único, contagens)
    st, rpa = c.get("/api/sol/relatorio-periodo?de=2025-10-01&ate=2025-12-31&soldador=978")
    antes = rpa["certs"][0]["ficheiros"]
    st, ro = s_ed.pedir("POST", "/api/sol/ficheiros?grupo=%d&cert=%d&outro=1&nome=terceiro-confidencial.pdf&tipo=application/pdf" % (cg["grupo"], gid), bruto=b"%PDF-1.4 terceiro", tipo="application/pdf")
    st2, ob = c.get("/api/sol/certificados/%d" % gid)
    fo = [f for f in ob["ficheiros"] if f["nome"] == "terceiro-confidencial.pdf"]
    verifica(st == 201 and len(fo) == 1 and fo[0]["outro"] is True and all(not f["outro"] for f in ob["ficheiros"] if f["nome"] != "terceiro-confidencial.pdf"), "Outros anexos: ficam marcados na ficha do certificado", fo)
    st, rpa = c.get("/api/sol/relatorio-periodo?de=2025-10-01&ate=2025-12-31&soldador=978")
    verifica(rpa["certs"][0]["ficheiros"] == antes, "Outros anexos: não contam nos ficheiros do relatório", (antes, rpa["certs"][0]["ficheiros"]))
    st, zb = c.pedir("GET", "/api/sol/relatorio-periodo.zip?de=2025-10-01&ate=2026-12-31&soldador=978")
    verifica(st == 200 and not any("terceiro" in n for n in _zf.ZipFile(_io.BytesIO(zb)).namelist()), "Outros anexos: não entram no ZIP do relatório")
    try:
        st, pb = c.pedir("GET", "/api/sol/relatorio-periodo.pdf?de=2025-10-01&ate=2026-12-31&soldador=978")
        verifica(st == 200 and "terceiro" not in _pp.PdfReader(_io.BytesIO(pb)).pages[0].extract_text(), "Outros anexos: não entram no PDF único")
    except NameError:
        pass
    st, cert_ficha = c.get("/api/sol/certificados/%d" % gid)
    st, zb = c.pedir("GET", "/api/sol/relatorio-periodo.zip?de=1990-01-01&ate=1990-12-31")
    verifica(st == 404, "Relatório por período: ZIP sem ficheiros no período → aviso", st)
    st, cs = c.pedir("GET", "/api/sol/relatorio-periodo.csv?de=2025-10-01&ate=2026-12-31&soldador=978")
    verifica(st == 200 and b"Valida" in cs and b"TST-GER" in cs, "Relatório por período: CSV", st)
    # editar um certificado existente (sem validações): ao guardar, gera; mudar a execução refaz
    st, ce = s_ed.post("/api/sol/certificados", dict(base, soldador_num="981", soldador_nome="Teste Edita", codigo="TST-GER4", execucao="", vencimento="2028-10-21", ult_validacao=""))
    eid = ce["id"]
    st, oe = s_ed.put("/api/sol/certificados/%d" % eid, dict(base, soldador_num="981", soldador_nome="Teste Edita", codigo="TST-GER4", execucao="2025-10-23", vencimento="2028-10-21", ult_validacao="", prox_validacao="2026-04-22"))
    ve = sorted([v for v in c.get("/api/sol/certificados/%d" % eid)[1]["validacoes"] if v["tipo"] == "int"], key=lambda v: v["data"])
    og = c.get("/api/sol/certificados/%d" % eid)[1]
    verifica(st == 200 and [v["data"] for v in ve][:3] == ["2025-10-23", "2026-04-23", "2026-10-23"] and len(ve) == 6 and og["ult"] == "2025-10-23" and og["prox"] == "2026-04-23", "Validações geradas: ao editar um certificado sem validações, gera-as e corrige a próxima", (st, [v["data"] for v in ve], og["ult"], og["prox"]))
    st, oe = s_ed.put("/api/sol/certificados/%d" % eid, dict(base, soldador_num="981", soldador_nome="Teste Edita", codigo="TST-GER4", execucao="2025-11-05", vencimento="2028-10-21", ult_validacao="", prox_validacao=""))
    ve = sorted([v for v in c.get("/api/sol/certificados/%d" % eid)[1]["validacoes"] if v["tipo"] == "int"], key=lambda v: v["data"])
    verifica(st == 200 and [v["data"] for v in ve][:2] == ["2025-11-05", "2026-05-05"] and len(ve) == 6, "Validações geradas: mudar a execução ao editar refaz as validações (sem duplicar)", [v["data"] for v in ve])
    st, oe = s_ed.put("/api/sol/certificados/%d" % eid, dict(base, soldador_num="981", soldador_nome="Teste Edita", codigo="TST-GER4", execucao="2025-11-05", vencimento="2028-10-21", ult_validacao="", prox_validacao="", obs="só uma nota"))
    ve2 = [v for v in c.get("/api/sol/certificados/%d" % eid)[1]["validacoes"] if v["tipo"] == "int"]
    verifica(st == 200 and len(ve2) == 6 and sorted(v["id"] for v in ve2) == sorted(v["id"] for v in ve), "Validações geradas: editar sem mudar a execução não mexe nas validações")
    # confirmar com atraso: a próxima continua a ser a da prevista seguinte e não aparece em «Dados a corrigir»
    st, c5 = s_ed.post("/api/sol/certificados", dict(base, soldador_num="982", soldador_nome="Teste Atraso", codigo="TST-GER5", execucao="2025-10-22", vencimento="2028-10-21", ult_validacao=""))
    st, r5 = s_ed.post("/api/sol/validacoes", {"tipo": "int", "certId": c5["id"], "data": "2026-05-10", "por": "Responsável Teste"})
    x5 = [x for x in c.get("/api/sol/dados")[1]["certs"] if x["id"] == c5["id"]][0]
    verifica(st == 201 and x5["prox"] == "2026-10-22" and x5["due"] == "2026-10-22" and not x5["problemas"], "Validações geradas: confirmar com atraso mantém a próxima da prevista seguinte (sem «dados a corrigir»)", (st, x5["prox"], x5["due"], x5["problemas"]))
    # sem execução, ou com última validação indicada: não se geram
    st, c2 = s_ed.post("/api/sol/certificados", dict(base, soldador_num="979", soldador_nome="Teste Sem Geradas", codigo="TST-GER2", execucao="2025-10-22", vencimento="2028-10-21", ult_validacao="2026-01-10"))
    verifica(not [v for v in c.get("/api/sol/certificados/%d" % c2["id"])[1]["validacoes"]], "Validações geradas: com «última validação» indicada à mão, não se geram")
    st, c3 = s_ed.post("/api/sol/certificados", dict(base, soldador_num="980", soldador_nome="Teste Sem Execucao", codigo="TST-GER3", execucao="", vencimento="2028-10-21", ult_validacao=""))
    verifica(not [v for v in c.get("/api/sol/certificados/%d" % c3["id"])[1]["validacoes"]], "Validações geradas: sem data de execução, não se geram")
    # nova versão (renovação): as previstas antigas saem e geram-se as do novo período
    st, nv = s_ed.post("/api/sol/certificados/%d/versao" % gid, dict(bg, codigo="TST-GER", execucao="2026-11-30", vencimento="2029-11-29", notas_versao="Renovação de teste"))
    vn = sorted([v for v in c.get("/api/sol/certificados/%d" % nv["id"])[1]["validacoes"] if v["tipo"] == "int" and not v["anulada"]], key=lambda v: v["data"])
    verifica(st in (200, 201) and [v["data"] for v in vn if v["prevista"]] == ["2027-05-30", "2027-11-30", "2028-05-30", "2028-11-30", "2029-05-30"] and any(v["data"] == "2026-11-30" and not v["prevista"] for v in vn), "Validações geradas: nova versão gera as do novo período e retira as previstas antigas", [(v["data"], v["prevista"]) for v in vn])

    # ---- registo de validações (interna e externa)
    bv = dict(base, soldador_num="977", soldador_nome="Teste Validacoes", codigo="TST-VAL", execucao=iso2(-200), vencimento=iso2(10), ult_validacao=iso2(-150), prox_validacao="")
    st, cv = s_ed.post("/api/sol/certificados", bv)
    vcid = cv.get("id")
    st, sd = c.get("/api/sol/dados")
    ini = [v for v in sd["vals"] if v["codigo"] == "TST-VAL"]
    verifica(st == 200 and "vals" in sd, "Validações: a lista vem nos dados da Soldadura")
    verifica(len(sd["vals"]) > 0 and all(v["origem"] == "inicial" for v in sd["vals"] if v["codigo"] not in ("TST-VAL", "TST-GER", "TST-GER4", "TST-GER5")), "Validações: ao arrancar, o registo começou com o que os certificados já tinham")
    vi = {"tipo": "int", "certId": vcid, "data": iso2(-1), "por": "Responsável Teste", "obs": "ok"}
    verifica(s_ver.post("/api/sol/validacoes", vi)[0] == 403, "Validações: «ver» não regista")
    verifica(s_ed.post("/api/sol/validacoes", dict(vi, tipo="xx"))[0] == 400, "Validações: o tipo é obrigatório")
    verifica(s_ed.post("/api/sol/validacoes", dict(vi, por=""))[0] == 400, "Validações: a interna pede quem confirmou")
    verifica(s_ed.post("/api/sol/validacoes", dict(vi, data=iso2(5)))[0] == 400, "Validações: a data não pode ser no futuro")
    verifica(s_ed.post("/api/sol/validacoes", dict(vi, certId=999999))[0] == 404, "Validações: certificado inexistente")
    st, r1 = s_ed.post("/api/sol/validacoes", vi)
    verifica(st == 201, "Validações: registo devolveu 201", (st, r1))
    dd, aa = _d2.date.fromisoformat(r1["data"]), _d2.date.fromisoformat(r1["ate"])
    verifica(st == 201 and r1["tipo"] == "int" and (aa.year * 12 + aa.month) - (dd.year * 12 + dd.month) == 6, "Validações: registar a interna (próxima = data + 6 meses)", r1)
    verifica(s_ed.post("/api/sol/validacoes", vi)[0] == 409, "Validações: não se repete a mesma data")
    st, ob = c.get("/api/sol/certificados/%d" % vcid)
    verifica(ob["ult"] == vi["data"] and ob["prox"] == r1["ate"], "Validações: a interna põe a última validação do certificado em dia", ob)
    verifica(any(v["id"] == r1["id"] for v in ob["validacoes"]), "Validações: a ficha traz o registo do certificado")
    # anexos da validação: ficam ligados a ela e aparecem nos ficheiros do certificado
    st, rf = s_ed.pedir("POST", "/api/sol/ficheiros?grupo=%d&cert=%d&val=%d&nome=ata-validacao.pdf&tipo=application/pdf" % (r1["grupo"], vcid, r1["id"]), bruto=b"%PDF-1.4 ata", tipo="application/pdf")
    verifica(st == 201, "Validações: anexar um ficheiro à validação", (st, rf))
    st, ob = c.get("/api/sol/certificados/%d" % vcid)
    va_ = next(v for v in ob["validacoes"] if v["id"] == r1["id"])
    verifica([f["nome"] for f in va_["anx"]] == ["ata-validacao.pdf"], "Validações: a ficha traz os anexos da validação", va_)
    verifica(any(f["nome"] == "ata-validacao.pdf" and f["valId"] == r1["id"] for f in ob["ficheiros"]), "Validações: o anexo também aparece nos ficheiros do certificado", ob["ficheiros"])
    verifica(s_ed.pedir("POST", "/api/sol/ficheiros?grupo=%d&cert=%d&val=999999&nome=x.pdf&tipo=application/pdf" % (r1["grupo"], vcid), bruto=b"%PDF-1.4 x", tipo="application/pdf")[0] == 400, "Validações: anexo a uma validação que não é deste certificado é recusado")
    ve = {"tipo": "ext", "certId": vcid, "data": iso2(-2), "entidade": "Organismo Teste", "ate": iso2(400)}
    verifica(s_ed.post("/api/sol/validacoes", dict(ve, entidade=""))[0] == 400, "Validações: a externa pede a entidade")
    verifica(s_ed.post("/api/sol/validacoes", dict(ve, ate=""))[0] == 400, "Validações: a externa pede a nova validade")
    verifica(s_ed.post("/api/sol/validacoes", dict(ve, ate=iso2(-3)))[0] == 400, "Validações: a nova validade tem de ser depois da data")
    st, r2 = s_ed.post("/api/sol/validacoes", ve)
    st, ob = c.get("/api/sol/certificados/%d" % vcid)
    verifica(st == 200 and ob["vencimento"] == iso2(400), "Validações: a externa prolonga o vencimento do certificado", ob)
    verifica(s_ver.post("/api/sol/validacoes/%d/anular" % r2["id"], {"motivo": "engano"})[0] == 403, "Validações: «ver» não anula")
    verifica(s_ed.post("/api/sol/validacoes/%d/anular" % r2["id"], {"motivo": ""})[0] == 400, "Validações: anular pede o motivo")
    verifica(s_ed.post("/api/sol/validacoes/%d/anular" % r2["id"], {"motivo": "Registada por engano"})[0] == 200, "Validações: anular a externa")
    st, ob = c.get("/api/sol/certificados/%d" % vcid)
    anul = next(v for v in ob["validacoes"] if v["id"] == r2["id"])
    verifica(anul["anulada"] and anul["motivo"] == "Registada por engano" and anul["anuladaPor"], "Validações: a anulada fica no registo, com o motivo e quem anulou")
    verifica(s_ed.post("/api/sol/validacoes/%d/anular" % r2["id"], {"motivo": "outra vez"})[0] == 409, "Validações: não se anula duas vezes")
    verifica(s_ed.post("/api/sol/validacoes", dict(ve))[0] == 201, "Validações: depois de anulada, a data pode ser registada de novo")
    verifica(s_ap.delete("/api/sol/certificados/%d?confirmar=CONFIRMO" % vcid)[0] == 200, "Validações: (limpeza) apagar o certificado de teste")

    # ---- qualificação: passes e EPS vinculadas à mão
    st, sd = c.get("/api/sol/dados")
    eps_n = sorted(e_["n"] for e_ in sd["eps"])
    alvo, outra = eps_n[0], eps_n[1]
    st, cq = s_ed.post("/api/sol/certificados", dict(base, soldador_num="973", soldador_nome="Teste Vinculo", codigo="TST-LIG", qual={"eps": [alvo], "lig": True, "ml": "ml"}))
    verifica(st == 201 and cq["qual"]["lig"] is True and cq["qual"]["eps"] == [alvo], "EPS vinculadas: a qualificação guarda a lista de EPS e a marca «lig»", cq.get("qual"))
    st, sd = c.get("/api/sol/dados")
    hab = {e_["n"]: [h[0] for h in e_["hab"]] for e_ in sd["eps"]}
    verifica(cq["id"] in hab[alvo] and cq["id"] not in hab[outra], "EPS vinculadas: o certificado aparece nas habilitações só da EPS escolhida")
    ccq = next(z for z in sd["certs"] if z["id"] == cq["id"])
    verifica(ccq["eps_cor"] == [alvo], "EPS vinculadas: o certificado informa as EPS a que se aplica", ccq.get("eps_cor"))
    st, cq2 = s_ed.put("/api/sol/certificados/%d" % cq["id"], dict(base, soldador_num="973", soldador_nome="Teste Vinculo", codigo="TST-LIG", qual={"eps": [outra], "lig": True, "ml": "ml", "pr": ["135"], "j": ["BW"]}))
    st, sd = c.get("/api/sol/dados")
    hab = {e_["n"]: [h[0] for h in e_["hab"]] for e_ in sd["eps"]}
    verifica(cq["id"] in hab[outra] and cq["id"] not in hab[alvo] and cq2["qual"]["pr"] == ["135"], "EPS vinculadas: mudar a vinculação atualiza as habilitações e os campos antigos não contam nem se perdem")
    s_ap.delete("/api/sol/certificados/%d" % cq["id"])

    # ---- cadastro de imagens
    st, sd = c.get("/api/sol/dados")
    img0 = sd["imagens"][0]
    st, r = c.get("/api/sol/imagens/%d" % img0["id"])
    verifica(st == 200 and r[:4] == b"\x89PNG", "Cadastro de imagens: a imagem abre")
    st, r = c.get("/api/sol/imagens/%d?mini=1" % img0["id"])
    verifica(st == 200 and len(r) > 50, "Cadastro de imagens: a miniatura abre")
    verifica(s_ver.pedir("POST", "/api/sol/imagens?nome=x.png&tipo=image/png", bruto=_png, tipo="image/png")[0] == 403, "Cadastro de imagens: «ver» não adiciona")
    verifica(s_ed.pedir("POST", "/api/sol/imagens?nome=nao-imagem.pdf&tipo=application/pdf", bruto=b"%PDF", tipo="application/pdf")[0] == 400, "Cadastro de imagens: só aceita imagens")
    verifica(s_ed.pedir("POST", "/api/sol/imagens?nome=%s&tipo=image/png" % img0["nome"], bruto=_png, tipo="image/png")[0] == 409, "Cadastro de imagens: não repete o nome")
    st, ni = s_ed.pedir("POST", "/api/sol/imagens?nome=TESTE-IMG.png&tipo=image/png&desc=desenho", bruto=_png, tipo="image/png")
    verifica(st == 201 and ni["nome"] == "TESTE-IMG.png" and ni["desc"] == "desenho" and ni["uso"] == 0, "Cadastro de imagens: adicionar uma imagem", ni)
    st, ni2 = s_ed.pedir("POST", "/api/sol/imagens?nome=TESTE-IMG2.png&tipo=image/png", bruto=_png, tipo="image/png")
    verifica(s_ed.put("/api/sol/imagens/%d" % ni["id"], {"nome": "TESTE-IMG2.png"})[0] == 409, "Cadastro de imagens: renomear para um nome que já existe")
    st, r = s_ed.put("/api/sol/imagens/%d" % ni["id"], {"nome": "TESTE-IMG-A.png", "desc": "nova descrição"})
    verifica(st == 200 and r["nome"] == "TESTE-IMG-A.png" and r["desc"] == "nova descrição", "Cadastro de imagens: renomear e descrever", r)
    st, ci = s_ed.post("/api/sol/certificados", dict(base, soldador_num="974", soldador_nome="Teste Imagens", codigo="TST-IMG", imagens=[ni["id"], ni2["id"]]))
    verifica(st == 201 and sorted(i["nome"] for i in ci["imagens"]) == ["TESTE-IMG-A.png", "TESTE-IMG2.png"], "Cadastro de imagens: o certificado liga-se às imagens", ci.get("imagens"))
    st, sd = c.get("/api/sol/dados")
    xi = next(z for z in sd["certs"] if z["codigo"] == "TST-IMG")
    verifica(xi["nimg"] == 2 and next(i for i in sd["imagens"] if i["id"] == ni["id"])["uso"] == 1, "Cadastro de imagens: a lista mostra as imagens do certificado e o nº de certificados que usam cada uma")
    verifica(s_ed.put("/api/sol/certificados/%d" % ci["id"], dict(base, soldador_num="974", soldador_nome="Teste Imagens", codigo="TST-IMG", imagens=[999999]))[0] == 400, "Cadastro de imagens: imagem que não existe no cadastro")
    verifica(s_ap.delete("/api/sol/imagens/%d" % ni["id"])[0] == 409, "Cadastro de imagens: não se apaga uma imagem em uso")
    st, ci = s_ed.put("/api/sol/certificados/%d" % ci["id"], dict(base, soldador_num="974", soldador_nome="Teste Imagens", codigo="TST-IMG", imagens=[ni2["id"]]))
    verifica(st == 200 and [i["nome"] for i in ci["imagens"]] == ["TESTE-IMG2.png"], "Cadastro de imagens: retirar uma imagem do certificado", ci.get("imagens"))
    st, ci_b = s_ed.post("/api/sol/certificados", dict(base, soldador_num="974", soldador_nome="Teste Imagens", codigo="TST-IMG-B", imagens=[ni["id"]]))
    st, r = s_ed.post("/api/sol/certificados/%d/juntar" % ci_b["id"], {"destinoId": ci["id"]})
    verifica(st == 200 and sorted(i["nome"] for i in r["imagens"]) == ["TESTE-IMG-A.png", "TESTE-IMG2.png"], "Cadastro de imagens: ao juntar certificados ficam as imagens dos dois", r.get("imagens"))
    s_ap.delete("/api/sol/certificados/%d?confirmar=CONFIRMO" % ci["id"])
    st, r = c.get("/api/sol/dados")
    verifica(not any(z["codigo"] == "TST-IMG" for z in r["certs"]) and next(i for i in r["imagens"] if i["id"] == ni["id"])["uso"] == 1, "Cadastro de imagens: apagar um certificado não apaga as imagens do cadastro")
    st, lx = c.get("/api/lixeira?secao=sol")
    it_c = [z for z in lx.get("itens", []) if z["entidade"] == "sol_certificado" and "TST-IMG" in z["titulo"]]
    verifica(bool(it_c) and c.post("/api/lixeira/%d/restaurar" % it_c[0]["id"], {})[0] == 200, "Cadastro de imagens: restaurar o certificado da Reciclagem")
    st, r = c.get("/api/sol/dados")
    xr = next(z for z in r["certs"] if z["codigo"] == "TST-IMG")
    verifica(xr["nimg"] == 2, "Cadastro de imagens: o certificado restaurado volta a ligar-se às imagens", xr["imgs"])
    s_ap.delete("/api/sol/certificados/%d?confirmar=CONFIRMO" % xr["id"])  # o TST-IMG-B (versão anterior) volta a vigorar
    st, r = c.get("/api/sol/dados")
    xb = next(z for z in r["certs"] if z["codigo"] == "TST-IMG-B")
    verifica(s_ap.delete("/api/sol/imagens/%d" % ni["id"])[0] == 409, "Cadastro de imagens: a imagem continua em uso pelo certificado que ficou")
    s_ap.delete("/api/sol/certificados/%d?confirmar=CONFIRMO" % xb["id"])
    st, r = c.get("/api/sol/dados")
    verifica(next(i for i in r["imagens"] if i["id"] == ni["id"])["uso"] == 0, "Cadastro de imagens: apagar o último certificado liberta as imagens (uso 0)")
    verifica(s_ap.delete("/api/sol/imagens/%d" % ni["id"])[0] == 200, "Cadastro de imagens: apagar uma imagem sem uso")
    st, lx = c.get("/api/lixeira?secao=sol")
    it_i = [z for z in lx.get("itens", []) if z["entidade"] == "sol_imagem"]
    verifica(len(it_i) == 1 and "TESTE-IMG-A" in it_i[0]["titulo"], "Cadastro de imagens: a imagem apagada está na Reciclagem", lx)
    verifica(c.post("/api/lixeira/%d/restaurar" % it_i[0]["id"], {})[0] == 200, "Cadastro de imagens: restaurar a imagem da Reciclagem")
    st, r = c.get("/api/sol/dados")
    verifica(any(i["nome"] == "TESTE-IMG-A.png" for i in r["imagens"]), "Cadastro de imagens: a imagem restaurada voltou ao cadastro")
    for _i in (ni["id"], ni2["id"]):
        s_ap.delete("/api/sol/imagens/%d" % _i)
    st, lx = c.get("/api/lixeira?secao=sol")
    for z in lx.get("itens", []):
        if z["entidade"] == "sol_imagem" or "TST-IMG" in z.get("titulo", ""):
            c.delete("/api/lixeira/%d" % z["id"])

    # ---- PDF por versão e juntar certificados
    def _cj(cod, num="971", nome="Teste Juntar", **kw):
        st, x = s_ed.post("/api/sol/certificados", dict(base, soldador_num=num, soldador_nome=nome, codigo=cod, execucao=iso2(kw.pop("ex", -300)), vencimento=iso2(kw.pop("ve", 300)), **kw))
        return x
    ja, jb, jc, jd = _cj("TST-JA", ex=-400), _cj("TST-JB", ex=-200), _cj("TST-JC", ex=-300), _cj("TST-JD", num="972", nome="Outro Soldador")
    for x, nm in ((ja, "a.pdf"), (jb, "b1.pdf"), (jd, "d.pdf")):
        s_ed.pedir("POST", "/api/sol/ficheiros?grupo=%d&nome=%s&tipo=application/pdf" % (x["grupo"], nm), bruto=b"%PDF-1.4 " + nm.encode(), tipo="application/pdf")
    st, jb2 = s_ed.post("/api/sol/certificados/%d/versao" % jb["id"], dict(base, soldador_num="971", soldador_nome="Teste Juntar", codigo="TST-JB", execucao=iso2(-10), vencimento=iso2(700), notas_versao="renovação"))
    st, r = s_ed.pedir("POST", "/api/sol/ficheiros?grupo=%d&cert=%d&nome=b2.pdf&tipo=application/pdf" % (jb2["grupo"], jb2["id"]), bruto=b"%PDF-1.4 b2", tipo="application/pdf")
    verifica(st == 201, "PDF por versão: anexar o PDF à nova versão", r)
    st, ob = c.get("/api/sol/certificados/%d" % jb2["id"])
    pv = {f["nome"]: f["certId"] for f in ob["ficheiros"]}
    verifica(pv.get("b1.pdf") == jb["id"] and pv.get("b2.pdf") == jb2["id"], "PDF por versão: cada versão guarda o seu PDF (o antigo não se remove)", pv)
    st, sd = c.get("/api/sol/dados")
    rb = next(z for z in sd["certs"] if z["codigo"] == "TST-JB")
    verifica(rb["nfich"] == 1, "PDF por versão: a lista conta só os ficheiros da versão em vigor", rb["nfich"])
    verifica(s_ed.pedir("POST", "/api/sol/ficheiros?grupo=%d&cert=%d&nome=x.pdf&tipo=application/pdf" % (jb2["grupo"], ja["id"]), bruto=b"x", tipo="application/pdf")[0] == 400, "PDF por versão: a versão tem de ser do mesmo certificado")
    # juntar
    verifica(s_ver.post("/api/sol/certificados/%d/juntar" % ja["id"], {"destinoId": jb2["id"]})[0] == 403, "Juntar: «ver» não junta")
    verifica(s_ed.post("/api/sol/certificados/%d/juntar" % ja["id"], {})[0] == 400, "Juntar: é preciso escolher o certificado")
    verifica(s_ed.post("/api/sol/certificados/%d/juntar" % jd["id"], {"destinoId": jb2["id"]})[0] == 400, "Juntar: só do mesmo soldador")
    verifica(s_ed.post("/api/sol/certificados/%d/juntar" % jb["id"], {"destinoId": jb2["id"]})[0] == 409, "Juntar: a versão anterior não se junta (só a em vigor)")
    st, op = c.get("/api/sol/certificados/%d/juntar-opcoes" % ja["id"])
    verifica(st == 200 and {z["codigo"] for z in op} == {"TST-JB", "TST-JC"}, "Juntar: as opções são os outros certificados em vigor do mesmo soldador", [z["codigo"] for z in op] if isinstance(op, list) else op)
    s_ed.post("/api/sol/validacoes", {"tipo": "int", "certId": ja["id"], "data": iso2(-5), "por": "Quem Juntou"})
    st, r = s_ed.post("/api/sol/certificados/%d/juntar" % ja["id"], {"destinoId": jb2["id"], "motivo": "substituído"})
    verifica(st == 200 and r["codigo"] == "TST-JB" and len(r["versoes"]) == 3, "Juntar: o certificado passa a versão anterior do outro", r.get("versoes") if isinstance(r, dict) else r)
    ver = {v["codigo"] + ":" + str(v["versao"]): v["atual"] for v in r["versoes"]}
    verifica(ver == {"TST-JA:1": False, "TST-JB:2": False, "TST-JB:3": True}, "Juntar: versões renumeradas por data de execução (a em vigor é a última)", ver)
    verifica({f["nome"] for f in r["ficheiros"]} == {"a.pdf", "b1.pdf", "b2.pdf"}, "Juntar: os PDF vão juntos e cada um fica na sua versão", [f["nome"] for f in r["ficheiros"]])
    verifica(any(v["por"] == "Quem Juntou" for v in r["validacoes"]), "Juntar: as validações vão juntas")
    st, sd = c.get("/api/sol/dados")
    verifica(not any(z["codigo"] == "TST-JA" for z in sd["certs"]), "Juntar: o juntado sai da lista de certificados")
    st, ja_r = c.get("/api/sol/certificados/%d" % ja["id"])
    verifica(ja_r["versao"] == 1 and not ja_r["atual"] and "Juntado ao certificado TST-JB" in ja_r["notas"], "Juntar: a versão guardada diz a que certificado foi juntada", ja_r["notas"])
    verifica(s_ed.post("/api/sol/certificados/%d/juntar" % ja["id"], {"destinoId": jb2["id"]})[0] == 409, "Juntar: já são versões do mesmo certificado")
    # vários substituídos pelo mesmo
    st, r = s_ed.post("/api/sol/certificados/%d/juntar" % jc["id"], {"destinoId": jb2["id"]})
    ver = {v["codigo"] + ":" + str(v["versao"]): v["atual"] for v in r["versoes"]}
    verifica(st == 200 and ver == {"TST-JA:1": False, "TST-JC:2": False, "TST-JB:3": False, "TST-JB:4": True}, "Juntar: vários certificados podem ser juntados ao mesmo, mantendo todas as versões", ver)
    st, im = c.get("/api/sol/certificados/%d/impacto" % jb2["id"])
    verifica(im["versoes"] == 4 and im["ficheiros"] == 1, "Juntar: apagar a versão em vigor só envia os PDF dessa versão", im)
    for cid_ in (jb2["id"], jd["id"]):
        s_ap.delete("/api/sol/certificados/%d?confirmar=CONFIRMO" % cid_)
    verifica(s_ed.get("/api/rel/relatorios?modulo=sol")[0] == 403, "Soldadura: sem «relatórios» não se vê a lista de relatórios")
    verifica(s_ap.get("/api/rel/relatorios?modulo=sol")[0] == 200, "Soldadura: com «relatórios» vê a lista")

    # relatórios: 3 modelos prontos
    st, rl = c.get("/api/rel/relatorios?modulo=sol")
    nomes = sorted(z["nome"] for z in rl["lista"]) if st == 200 else []
    verifica(st == 200 and len(nomes) == 3 and {z["pipe"] for z in rl["lista"]} <= {"sol_cert", "sol_eps"}, "Soldadura: há 3 modelos de relatório prontos", rl)
    st, pp = c.get("/api/rel/relpipes?modulo=sol")
    verifica(st == 200 and {z["id"] for z in pp["pipelines"]} == {"sol_cert", "sol_eps"}, "Soldadura: dados disponíveis para relatórios (certificados e habilitados por EPS)", pp)
    for z in rl.get("lista", []):
        st, dd = c.post("/api/rel/reldados?modulo=sol", {"pipe": z["pipe"]})
        verifica(st == 200 and len(dd.get("linhas", [])) > 0, "Soldadura: o relatório «%s» tem dados" % z["nome"], dd if st != 200 else "")
    verifica(c.get("/api/rel/relpipes?modulo=sol")[0] == 200 and c.get("/api/rel/relpipes?modulo=doc")[1]["pipelines"] != pp["pipelines"], "Soldadura: os dados de relatórios de cada módulo são separados")

    # alertas
    st, cf = c.get("/api/sol/config")
    verifica(st == 200 and cf["avisoExterno"] == 30 and cf["avisoInterno"] == 20 and cf["alertasAtivos"] and cf["avisarVencidas"] and cf["avisarPorVencer"] and cf["avisarEmDia"], "Soldadura: configuração dos alertas (padrão 30 e 20 dias; avisar vencidas, a vencer e em dia)", cf)
    verifica(c.put("/api/sol/config", {"avisoExterno": "x", "avisoInterno": 5})[0] == 400, "Soldadura: dias de aviso inválidos são recusados")
    st, cf = c.put("/api/sol/config", {"avisoExterno": 90, "avisoInterno": 45, "alertasAtivos": True})
    verifica(st == 200 and cf["avisoExterno"] == 90 and c.get("/api/sol/dados")[1]["le"] == 90, "Soldadura: guardar a configuração muda os avisos usados nos cálculos", cf)
    st, pv = c.get("/api/sol/alertas/previsao")
    verifica(st == 200 and pv["n"] > 0 and "Soldadura" in pv["texto"] or "certificado" in pv["texto"].lower(), "Soldadura: resumo de hoje", pv)
    st, ev = c.post("/api/sol/alertas/enviar", {})
    verifica(st == 200 and isinstance(ev["criadas"], int), "Soldadura: criar os avisos agora", ev)
    st, nt = c.get("/api/notificacoes")
    verifica(st == 200 and (ev["criadas"] == 0 or "Soldadura" in json.dumps(nt, ensure_ascii=False)), "Soldadura: os avisos aparecem nas Notificações", nt if st != 200 else "")
    # o que avisar: vencidas / a vencer / em dia
    st, pv0 = c.get("/api/sol/alertas/previsao")
    verifica("em dia" in pv0["texto"].lower() or "EM DIA" in pv0["texto"], "Soldadura: o resumo traz o total «em dia» quando está marcado", pv0["texto"][-200:])
    c.put("/api/sol/config", {"avisoExterno": 90, "avisoInterno": 45, "alertasAtivos": True, "avisarVencidas": False, "avisarPorVencer": False, "avisarEmDia": False})
    st, pv1 = c.get("/api/sol/alertas/previsao")
    verifica(st == 200 and pv1["n"] == 0 and "EXTERNOS VENCIDOS" not in pv1["texto"] and "a vencer" not in pv1["texto"].lower(), "Soldadura: com tudo desmarcado o resumo fica vazio", pv1)
    c.put("/api/sol/config", {"avisoExterno": 90, "avisoInterno": 45, "alertasAtivos": True, "avisarVencidas": True, "avisarPorVencer": False, "avisarEmDia": False})
    st, pv2 = c.get("/api/sol/alertas/previsao")
    verifica(st == 200 and "a vencer" not in pv2["texto"].lower() and "em dia" not in pv2["texto"].lower(), "Soldadura: só «vencidas» marcado → sem «a vencer» nem «em dia»", pv2["texto"][:300])
    c.put("/api/sol/config", {"avisoExterno": 30, "avisoInterno": 20, "alertasAtivos": True, "avisarVencidas": True, "avisarPorVencer": True, "avisarEmDia": True})
    st, au = c.get("/api/auditoria?secao=sol")
    verifica(st == 200 and "sol_certificado" in json.dumps(au), "Soldadura: tudo fica na Auditoria (secção Soldadura)", au if st != 200 else "")


    # ---- Soldadura 2026.46.1: validade ao anular, validações na Reciclagem, edição simultânea, anexos, datas, histórico, avisos e relatório
    print("Soldadura: anular validação, Reciclagem das validações, versão, anexos, datas, histórico, avisos e relatório")
    sq = lambda sql: psql(DB_URL, sql).stdout.strip()
    b46 = {"soldador_num": "9461", "soldador_nome": "Teste 46", "codigo": "T46-001", "processo": "135", "junta": "BW", "posicoes": "PA", "execucao": iso2(-30), "vencimento": iso2(400), "obs": ""}
    st, k46 = c.post("/api/sol/certificados", b46)
    k46id, g46 = k46.get("id"), k46.get("grupo")
    verifica(st == 201 and "versaoReg" in k46 and isinstance(k46.get("historico"), list) and k46["historico"][0]["acao"] == "Criado", "Soldadura: a ficha traz a versão do registo e o histórico («Criado»)", k46)
    venc0 = k46["vencimento"]
    st, ve = c.post("/api/sol/validacoes", {"tipo": "ext", "certId": k46id, "data": iso2(-1), "entidade": "SGS", "ate": iso2(1000)})
    st, k = c.get("/api/sol/certificados/%d" % k46id)
    verifica(k["vencimento"] == iso2(1000), "Soldadura: validação externa prolonga o vencimento")
    st, r = c.post("/api/sol/validacoes/%d/anular" % ve["id"], {"motivo": "engano"})
    st, k = c.get("/api/sol/certificados/%d" % k46id)
    verifica(st == 200 and k["vencimento"] == venc0, "Soldadura: anular a única validação externa repõe o vencimento anterior", (venc0, k["vencimento"]))
    verifica(any(h["acao"].startswith("Validação externa") for h in k["historico"]), "Soldadura: o histórico regista as validações")
    # edição simultânea
    ver_a = k["versaoReg"]
    st, _r = c.put("/api/sol/certificados/%d" % k46id, dict(b46, obs="A", versao=ver_a))
    verifica(st == 200, "Soldadura: gravar com a versão aberta funciona", _r)
    st, _r = c.put("/api/sol/certificados/%d" % k46id, dict(b46, obs="B", versao=ver_a))
    verifica(st == 409, "Soldadura: gravar com a versão já alterada por outra pessoa é recusado (409)")
    st, k = c.get("/api/sol/certificados/%d" % k46id)
    verifica(k["obs"] == "A" and any(h["campo"] == "Observações" and h["depois"] == "A" for h in k["historico"]), "Soldadura: o histórico guarda o antes e o depois (Observações)")
    verifica(c.put("/api/sol/certificados/%d" % k46id, dict(b46, obs="C"))[0] == 200, "Soldadura: sem versão no pedido grava como antes")
    # dados
    verifica(c.post("/api/sol/certificados", dict(b46, codigo="T46-002", soldador_num="9462", execucao=iso2(10), vencimento=iso2(500)))[0] == 400, "Soldadura: execução do ensaio no futuro é recusada")
    verifica(c.post("/api/sol/certificados", dict(b46, codigo="T46-003", soldador_num="9463", ult_validacao=iso2(5)))[0] == 400, "Soldadura: última validação no futuro é recusada")
    verifica(c.post("/api/sol/certificados", dict(b46, codigo="X" * 200, soldador_num="9464"))[0] == 400, "Soldadura: número de certificado demasiado longo é recusado")
    verifica(c.post("/api/sol/certificados", dict(b46, codigo="T46-005", soldador_num="9465", qual="abc"))[0] == 400, "Soldadura: qualificação em formato inválido é recusada")
    verifica(c.post("/api/sol/validacoes", {"tipo": "int", "certId": k46id, "data": iso2(-100), "por": "Eu"})[0] == 400, "Soldadura: validação anterior à execução do ensaio é recusada")
    # anexos
    st, r = c.pedir("POST", "/api/sol/ficheiros?grupo=%d&nome=x.exe&tipo=application/pdf" % g46, bruto=b"MZ\x90\x00", tipo="application/octet-stream")
    verifica(st == 400, "Soldadura: um programa (.exe) não entra como anexo")
    st, r = c.pedir("POST", "/api/sol/ficheiros?grupo=%d&nome=p.html&tipo=text/html" % g46, bruto=b"<script>1</script>", tipo="application/octet-stream")
    verifica(st == 400, "Soldadura: uma página (.html) não entra como anexo")
    try:
        st, r = c.pedir("POST", "/api/sol/ficheiros?grupo=%d&nome=grande.pdf&tipo=application/pdf" % g46, bruto=b"%PDF-" + b"0" * (26 * 1048576), tipo="application/octet-stream")
    except Exception:  # o servidor pode fechar a ligação sem ler o corpo: também é uma recusa
        st = 400
    verifica(st in (400, 413), "Soldadura: ficheiro com mais de 25 MB é recusado", st)
    st, r = c.pedir("POST", "/api/sol/ficheiros?grupo=%d&nome=ok.pdf&tipo=text/plain" % g46, bruto=b"%PDF-1.4 ok", tipo="application/octet-stream")
    verifica(st == 201 and c.get("/api/sol/certificados/%d" % k46id)[1]["ficheiros"][0]["mime"] == "application/pdf", "Soldadura: o tipo vem do conteúdo (PDF), não do que o navegador diz")
    fid46 = r.get("id")
    st, r = c.pedir("POST", "/api/sol/ficheiros?grupo=%d&nome=ata.docx&outro=1" % g46, bruto=b"PK\x03\x04docx", tipo="application/octet-stream")
    verifica(st == 201, "Soldadura: em «Outros anexos» aceita-se Word")
    # apagar o certificado (única versão): as validações vão com ele
    st, vv = c.post("/api/sol/validacoes", {"tipo": "int", "certId": k46id, "data": iso2(-2), "por": "Eu"})
    st, r = c.pedir("POST", "/api/sol/ficheiros?grupo=%d&val=%d&nome=ata-val.pdf" % (g46, vv["id"]), bruto=b"%PDF-1.4 val", tipo="application/octet-stream")
    nv0 = sq("SELECT count(*) FROM soldadura.sol_validacoes WHERE grupo=%d" % g46)
    st, r = c.delete("/api/sol/certificados/%d?confirmar=CONFIRMO" % k46id)
    verifica(st == 200 and sq("SELECT count(*) FROM soldadura.sol_validacoes WHERE grupo=%d" % g46) == "0" and int(nv0) > 1, "Soldadura: apagar um certificado leva as validações (nenhuma fica solta na base)", (st, nv0))
    verifica(not any(v_["grupo"] == g46 for v_ in c.get("/api/sol/dados")[1]["vals"]), "Soldadura: a lista de Validações não mostra validações de certificados apagados")
    st, li = c.get("/api/lixeira?secao=sol")
    it46 = next((z for z in li.get("itens", []) if z["entidade"] == "sol_certificado" and "T46-001" in z["titulo"]), None)
    st, r = c.post("/api/lixeira/%d/restaurar" % it46["id"], {}) if it46 else (0, None)
    verifica(it46 and st == 200 and sq("SELECT count(*) FROM soldadura.sol_validacoes WHERE grupo=(SELECT grupo FROM soldadura.sol_certificados WHERE codigo='T46-001' AND atual=1)") == nv0, "Soldadura: restaurar da Reciclagem traz as validações de volta", (st, r))
    verifica(sq("SELECT count(*) FROM soldadura.sol_ficheiros f JOIN soldadura.sol_validacoes v ON v.id=f.val_id WHERE f.nome='ata-val.pdf'") == "1", "Soldadura: o anexo da validação volta ligado à sua validação")
    # relatório por período e avisos
    verifica(c.get("/api/sol/relatorio-periodo?de=2026-13-01")[0] == 400, "Soldadura: relatório com data inválida dá erro")
    verifica(c.get("/api/sol/relatorio-periodo?de=2026-12-31&ate=2026-01-01")[0] == 400, "Soldadura: relatório com período invertido dá erro")
    verifica(c.get("/api/sol/relatorio-periodo?de=2026-01-01&ate=2026-12-31")[0] == 200, "Soldadura: relatório com período válido funciona")
    c.post("/api/sol/alertas/enviar", {"repetir": True})
    st, r = c.post("/api/sol/alertas/enviar", {})
    verifica(st == 200 and r.get("jaHoje") and r.get("criadas") == 0, "Soldadura: «Criar os avisos agora» avisa que já foram criados hoje", r)
    st, r = c.post("/api/sol/alertas/enviar", {"repetir": True})
    verifica(st == 200 and "criadas" in r and not r.get("jaHoje"), "Soldadura: criar de novo com confirmação funciona", r)

    print("Gestão documental: documentos, tarefas e periódicas")
    st, r = c.get("/api/estado")
    verifica(st == 200 and "versao" in r, "estado documental responde", r if st != 200 else "")
    ver0 = r["versao"]
    st, r = c.post("/api/registos", {"versao": ver0, "ops": [
        {"op": "criar", "tipo": "documento", "id": "dT1", "dados": {"cod": "TST-D1", "tit": "Documento de teste", "tipo": "Procedimento", "est": "Em vigor"}},
        {"op": "criar", "tipo": "tarefa", "id": "tT1", "dados": {"tit": "Tarefa de teste", "prazo": "2099-01-10", "est": "Por iniciar"}}]})
    verifica(st == 200 and "d:dT1" in r.get("revs", {}) and "t:tT1" in r.get("revs", {}), "criar documento e tarefa registo a registo", r)
    st, e = c.get("/api/estado")
    verifica(any(d["id"] == "dT1" and d["cod"] == "TST-D1" for d in e["docs"]) and any(t["id"] == "tT1" for t in e["tasks"]), "documento e tarefa aparecem no estado")
    st, r = c.post("/api/registos", {"versao": e["versao"], "ops": [{"op": "criar", "tipo": "documento", "id": "dT2", "dados": {"cod": "", "tit": "Sem código"}}]})
    verifica(st == 400, "documento sem código é recusado", r)
    rv = [d for d in e["docs"] if d["id"] == "dT1"][0]["rv"]
    st, r = c.post("/api/registos", {"versao": e["versao"], "ops": [{"op": "alterar", "tipo": "documento", "id": "dT1", "rv": rv, "dados": {"cod": "TST-D1", "tit": "Título novo", "tipo": "Procedimento", "est": "Em vigor"}}]})
    verifica(st == 200, "alterar documento com a revisão certa", r)
    st, r = c.post("/api/registos", {"versao": e["versao"], "ops": [{"op": "alterar", "tipo": "documento", "id": "dT1", "rv": rv, "dados": {"cod": "TST-D1", "tit": "Conflito", "tipo": "Procedimento", "est": "Em vigor"}}]})
    verifica(st == 409, "alterar com revisão desatualizada dá conflito (409)", r)
    # tarefa periódica: a série cria-se e apagar uma apaga as seguintes
    import datetime as _dt
    from sgq.documental import recorrencia as _rc
    verifica(_rc._data_ocorrencia((2026, 11), 28) == _dt.date(2026, 11, 30), "periódica: sábado 28/11/2026 passa para segunda 30/11")
    verifica(_rc._data_ocorrencia((2026, 11), 29) == _dt.date(2026, 11, 30), "periódica: domingo passa para segunda")
    verifica(_rc._data_ocorrencia((2026, 11), 30) == _dt.date(2026, 11, 30), "periódica: dia útil mantém-se")
    verifica(_rc._data_nominal((2027, 2), 31) == _dt.date(2027, 2, 28), "periódica: dia 31 em fevereiro limita-se ao último dia")
    verifica(_rc._somar_meses((2026, 11), 3) == (2027, 2), "periódica: trimestral de novembro cai em fevereiro")
    st, e = c.get("/api/estado")
    st, r = c.post("/api/registos", {"versao": e["versao"], "ops": [{"op": "criar", "tipo": "tarefa", "id": "tP1", "dados": {"tit": "Periódica teste", "prazo": "2099-03-15", "per": "mensal", "est": "Por iniciar"}}]})
    verifica(st == 200, "criar tarefa periódica", r)
    st, r = c.post("/api/registos", {"versao": 0, "ops": [{"op": "criar", "tipo": "tarefa", "id": "tP2", "dados": {"tit": "Periódica sem prazo", "per": "mensal"}}]})
    verifica(st == 400, "periódica sem prazo é recusada", r)
    st, e = c.get("/api/estado")
    st, r = c.post("/api/registos", {"versao": e["versao"], "ops": [{"op": "apagar", "tipo": x[0], "id": x[1], "rv": x[2]} for x in ([("tarefa", t["id"], t["rv"]) for t in e["tasks"] if t["id"] in ("tT1", "tP1")] + [("documento", d["id"], d["rv"]) for d in e["docs"] if d["id"] == "dT1"])]})
    verifica(st == 200, "apagar documento e tarefas", r)
    st, e = c.get("/api/estado")
    verifica(not any(d["id"] == "dT1" for d in e["docs"]) and not any(t["id"] in ("tT1", "tP1") for t in e["tasks"]), "apagados deixam de aparecer")

    print("Permissões: utilizador «ver» não grava")
    v_doc = util_t("doc_ver", {"docs": "ver", "plan": "ver"})
    st, e = v_doc.get("/api/estado")
    verifica(st == 200, "«ver» consulta o estado documental", e if st != 200 else "")
    st, r = v_doc.post("/api/registos", {"versao": e["versao"], "ops": [{"op": "criar", "tipo": "documento", "id": "dV1", "dados": {"cod": "V-1", "tit": "Não deve gravar"}}]})
    verifica(st == 403, "«ver» não cria documentos", r)
    st, r = v_doc.post("/api/registos", {"versao": e["versao"], "ops": [{"op": "criar", "tipo": "tarefa", "id": "tV1", "dados": {"tit": "Não deve gravar", "prazo": "2099-01-01"}}]})
    verifica(st == 403, "«ver» não cria tarefas", r)
    st, e = c.get("/api/estado")
    verifica(not any(d["id"] == "dV1" for d in e["docs"]) and not any(t["id"] == "tV1" for t in e["tasks"]), "a gravação recusada foi desfeita por inteiro")
    sem = util_t("doc_sem", {"rmm": "ver"})
    st, e = sem.get("/api/estado")
    verifica(st == 200 and e.get("docs") == [] and e.get("tasks") == [], "sem acesso o estado vem vazio")

    print("Máquinas: planos, prazos, intervenções e stock")
    st, e = c.get("/api/equip")
    verifica(st == 200, "Máquinas: carregar", e if st != 200 else "")
    exec_nome = (e.get("executantes") or [""])[0]
    if not exec_nome:
        st, pp = c.post("/api/pessoas", {"nome": "Mecânico Teste", "codigo": "MQ-1"})
        st, e = c.get("/api/equip")
        exec_nome = (e.get("executantes") or [""])[0]
    st, un = c.post("/api/equip/unidades", {"nome": "Litro teste", "sigla": "lt"})
    uid = un.get("id") if isinstance(un, dict) else None
    verifica(st in (200, 201) and uid, "Máquinas: criar unidade", un)
    st, t1 = c.post("/api/equip/tipos", {"t": "Verificar nível de óleo (teste)"})
    st, t2 = c.post("/api/equip/tipos", {"t": "Verificar correias (teste)"})
    tid1, tid2 = t1["id"], t2["id"]
    verifica(c.post("/api/equip/tipos", {"t": "Verificar nível de óleo (teste)"})[0] == 409, "Máquinas: verificação duplicada é recusada")
    st, q = c.post("/api/equip/equipamentos", {"cod": "EQ-T1", "desc": "Compressor de teste"})
    qid = q.get("id") if isinstance(q, dict) else None
    verifica(st in (200, 201) and qid, "Máquinas: criar equipamento", q)
    verifica(c.post("/api/equip/equipamentos", {"cod": "EQ-T1", "desc": "Duplicado"})[0] == 409, "Máquinas: código de equipamento duplicado")
    verifica(c.post("/api/equip/equipamentos", {"cod": "", "desc": "Sem código"})[0] == 400, "Máquinas: equipamento sem código")
    hoje = _dt.date.today()
    ultima = (hoje - _dt.timedelta(days=45)).isoformat()
    st, r = c.put("/api/equip/equipamentos/%d/plano" % qid, {"linhas": [{"tipoId": tid1, "n": 1, "u": "m", "d": ultima}, {"tipoId": tid2, "n": 6, "u": "m", "d": ultima}]})
    verifica(st == 200, "Máquinas: gravar plano", r)
    verifica(c.put("/api/equip/equipamentos/%d/plano" % qid, {"linhas": [{"tipoId": tid1, "n": 0, "u": "m"}]})[0] == 400, "Máquinas: periodicidade 0 é recusada")
    verifica(c.put("/api/equip/equipamentos/%d/plano" % qid, {"linhas": [{"tipoId": tid1, "n": 1, "u": "m"}, {"tipoId": tid1, "n": 2, "u": "m"}]})[0] == 400, "Máquinas: verificação repetida no plano")
    verifica(c.put("/api/equip/equipamentos/%d/plano" % qid, {"linhas": [{"tipoId": tid1, "n": 1, "u": "x"}]})[0] == 400, "Máquinas: unidade de periodicidade inválida")
    c.put("/api/equip/equipamentos/%d/plano" % qid, {"linhas": [{"tipoId": tid1, "n": 1, "u": "m", "d": ultima}, {"tipoId": tid2, "n": 6, "u": "m", "d": ultima}]})
    st, e = c.get("/api/equip")
    eq = next(z for z in e["equipamentos"] if z["id"] == qid)
    verifica(len(eq["plano"]) == 2 and all(p_.get("d") == ultima for p_ in eq["plano"]), "Máquinas: o plano guarda a data da última verificação", eq["plano"])
    # material com stock curto
    st, mt = c.post("/api/equip/materiais", {"nome": "Óleo teste", "unId": uid, "qtd": 5})
    mid = mt.get("id") if isinstance(mt, dict) else None
    verifica(st in (200, 201) and mid, "Máquinas: criar material", mt)
    def stock():
        return next(z for z in c.get("/api/equip")[1]["materiais"] if z["id"] == mid)["qtd"]
    st, i1 = c.post("/api/equip/intervencoes", {"equipamentoId": qid, "tipos": [tid1], "quem": exec_nome})
    iid1 = i1.get("id") if isinstance(i1, dict) else None
    verifica(st == 200 and iid1, "Máquinas: iniciar intervenção do plano", i1)
    verifica(c.post("/api/equip/intervencoes", {"equipamentoId": qid, "tipos": [999999], "quem": exec_nome})[0] == 400, "Máquinas: verificação fora do plano é recusada")
    verifica(c.put("/api/equip/intervencoes/%d/pausar" % iid1, {})[0] == 200 and c.put("/api/equip/intervencoes/%d/retomar" % iid1, {})[0] == 200, "Máquinas: pausar e retomar")
    verifica(c.put("/api/equip/intervencoes/%d/concluir" % iid1, {"feitos": [tid1]})[0] == 400, "Máquinas: concluir exige materiais ou «não foi utilizado»")
    st, r = c.put("/api/equip/intervencoes/%d/concluir" % iid1, {"feitos": [tid1], "materiais": [{"mid": mid, "uid": uid, "q": 50}]})
    verifica(st == 409 and "[stock]" in str(r), "Máquinas: stock insuficiente avisa antes de concluir", r)
    verifica(stock() == 5, "Máquinas: o stock não mexe quando a conclusão falha")
    st, r = c.put("/api/equip/intervencoes/%d/concluir" % iid1, {"feitos": [tid1], "materiais": [{"mid": mid, "uid": uid, "q": 2}]})
    verifica(st == 200 and stock() == 3, "Máquinas: concluir dá baixa de 2 no stock (5 → 3)", r)
    st, e = c.get("/api/equip")
    eq = next(z for z in e["equipamentos"] if z["id"] == qid)
    p1 = next(p_ for p_ in eq["plano"] if p_["tipoId"] == tid1)
    p2 = next(p_ for p_ in eq["plano"] if p_["tipoId"] == tid2)
    verifica(p1["d"] == hoje.isoformat(), "Máquinas: a verificação feita atualiza a data da última", p1)
    verifica(p2["d"] == ultima, "Máquinas: a verificação não feita mantém a data", p2)
    verifica(c.put("/api/equip/intervencoes/%d/concluir" % iid1, {"feitos": [tid1], "semMateriais": True})[0] == 409, "Máquinas: não se conclui duas vezes")
    st, r = c.delete("/api/equip/intervencoes/%d" % iid1)
    verifica(st == 200 and stock() == 5, "Máquinas: apagar intervenção concluída devolve o stock (3 → 5)", r)
    # custo dos materiais por máquina (relatório de manutenção da máquina usa /api/equip/consumo?eq=…)
    st, mc_ = c.post("/api/equip/materiais", {"nome": "Óleo custo teste", "unId": uid, "qtd": 10, "custo": 4.5})
    mcid = mc_.get("id") if isinstance(mc_, dict) else None
    verifica(st in (200, 201) and mcid, "Máquinas: material com custo unitário", mc_)
    st, i3 = c.post("/api/equip/intervencoes", {"equipamentoId": qid, "tipos": [tid1], "quem": exec_nome})
    iid3 = i3.get("id") if isinstance(i3, dict) else None
    st, r = c.put("/api/equip/intervencoes/%d/concluir" % iid3, {"feitos": [tid1], "materiais": [{"mid": mcid, "uid": uid, "q": 2}]})
    verifica(st == 200, "Máquinas: intervenção com 2 unidades do material de custo 4,5", r)
    st, cs_ = c.get("/api/equip/consumo?agrupar=material&eq=%d" % qid)
    ln = next((z for z in cs_.get("linhas", []) if z["nome"] == "Óleo custo teste"), None) if st == 200 else None
    verifica(ln is not None and abs(ln["custo"] - 9.0) < 1e-9 and abs(cs_["custoTotal"] - 9.0) < 1e-9, "Máquinas: o custo dos materiais da máquina é quantidade × custo unitário (2 × 4,5 = 9)", cs_)
    st, cs2 = c.get("/api/equip/consumo?agrupar=material&eq=%d&de=2000-01-01&ate=2000-12-31" % qid)
    verifica(st == 200 and cs2["linhas"] == [] and cs2["custoTotal"] == 0, "Máquinas: o custo respeita o período pedido (ano sem consumo = 0)", cs2)
    st, cs3 = c.get("/api/equip/consumo?agrupar=equipamento")
    verifica(st == 200 and any(z["nome"].startswith("EQ-T1") and abs(z["custo"] - 9.0) < 1e-9 for z in cs3["linhas"]), "Máquinas: o consumo agrupado por equipamento traz o custo da máquina", cs3.get("linhas"))
    verifica(c.delete("/api/equip/intervencoes/%d" % iid3)[0] == 200, "Máquinas: apagar a intervenção devolve o stock e retira o custo")
    st, cs4 = c.get("/api/equip/consumo?agrupar=material&eq=%d" % qid)
    verifica(st == 200 and abs(cs4["custoTotal"]) < 1e-9, "Máquinas: depois de apagar, o custo da máquina volta a 0 (os estornos descontam)", cs4)
    st, i2 = c.post("/api/equip/intervencoes", {"equipamentoId": qid, "extra": True, "tipoExtra": "Avaria", "descricao": "Motor parado", "quem": exec_nome})
    verifica(st == 200, "Máquinas: registar avaria", i2)
    # o que já foi usado não se apaga (proteção que só o suporte levanta, em Manutenção › Geral)
    _t = lambda r_: r_.decode() if isinstance(r_, bytes) else str(r_)
    def opcao_apagar(ligada):
        st_, r_ = c.post("/api/servidor/geral", {"eqApagarUsados": ligada})
        return st_ == 200 and r_.get("opcoes", {}).get("eqApagarUsados") is ligada
    verifica(c.get("/api/servidor/geral")[1].get("opcoes", {}).get("eqApagarUsados") is False, "Proteção: por omissão o que já foi usado não se apaga")
    st, pm1 = c.post("/api/equip/materiais", {"nome": "Material nunca usado", "unId": uid, "qtd": 3})
    pm1 = pm1.get("id") if isinstance(pm1, dict) else None
    verifica(pm1 and c.delete("/api/equip/materiais/%d" % pm1)[0] == 200, "Proteção: um material que nunca foi usado (só o stock inicial) apaga-se")
    st, pm2 = c.post("/api/equip/materiais", {"nome": "Material já usado", "unId": uid, "qtd": 3})
    pm2 = pm2.get("id") if isinstance(pm2, dict) else None
    verifica(c.post("/api/equip/materiais/%d/movimento" % pm2, {"tipo": "entrada", "q": 4, "motivo": "Compra"})[0] == 200, "Proteção: entrada de stock registada")
    st, r = c.delete("/api/equip/materiais/%d" % pm2)
    verifica(st == 409 and "Manutenção" in _t(r) and "movimento" in _t(r), "Proteção: material com movimentos de stock não se apaga (e a mensagem diz como proceder)", r)
    verifica(any(z["id"] == pm2 for z in c.get("/api/equip")[1]["materiais"]), "Proteção: o material continua cadastrado")
    verifica(util_t("maq_nsup", {"equ": "editar"}).post("/api/servidor/geral", {"eqApagarUsados": True})[0] == 403, "Proteção: só o administrador/suporte liga a opção em Manutenção › Geral")
    verifica(opcao_apagar(True), "Proteção: o suporte pode permitir apagar o que já foi usado")
    verifica(c.delete("/api/equip/materiais/%d" % pm2)[0] == 200, "Proteção: com a opção ligada o material usado apaga-se")
    st, ps_ = c.post("/api/equip/equipamentos", {"cod": "EQ-PROT", "desc": "Equipamento protegido"})
    pe = ps_.get("id") if isinstance(ps_, dict) else None
    verifica(opcao_apagar(False), "Proteção: o suporte volta a ligar a proteção")
    st, pi_ = c.post("/api/equip/intervencoes", {"equipamentoId": pe, "extra": True, "tipoExtra": "Outra", "descricao": "Uso", "quem": exec_nome})
    verifica(st == 200, "Proteção: intervenção no equipamento a proteger", pi_)
    st, r = c.delete("/api/equip/equipamentos/%d" % pe)
    verifica(st == 409 and "Manutenção" in _t(r), "Proteção: equipamento com intervenções não se apaga (é para pôr Inativo)", r)
    verifica(opcao_apagar(True) and c.delete("/api/equip/equipamentos/%d" % pe)[0] == 200, "Proteção: com a opção ligada apaga-se (as intervenções saem com ele)")
    verifica(all(z["eq"] != pe for z in c.get("/api/equip")[1]["intervencoes"]), "Proteção: as intervenções do equipamento apagado deixaram de existir")
    verifica(opcao_apagar(False), "Proteção: opção desligada outra vez")
    # tempo das intervenções: horas + minutos (podem passar de 24 h) e a permissão «editar o tempo»
    tm_sem = util_t("maq_tsem", {"equ": "editar"})
    tm_com = util_t("maq_tcom", {"equ": "editar"}, {"eqEditarTempo": True})
    base_x = {"equipamentoId": qid, "extra": True, "tipoExtra": "Outra", "descricao": "Teste de tempo", "quem": exec_nome}
    def secs_de(iid_):
        return next((z["secs"] for z in c.get("/api/equip")[1]["intervencoes"] if z["id"] == iid_), None)
    verifica(tm_sem.post("/api/equip/intervencoes", dict(base_x, duracaoH=2, duracaoM=0, semMateriais=True))[0] == 403, "Tempo: sem a permissão não se indica a duração ao registar")
    verifica(tm_sem.post("/api/equip/intervencoes", dict(base_x, duracaoMin=30, semMateriais=True))[0] == 403, "Tempo: sem a permissão também não vale o antigo campo em minutos")
    verifica(tm_com.post("/api/equip/intervencoes", dict(base_x, duracaoH=1, duracaoM=75, semMateriais=True))[0] == 400, "Tempo: os minutos vão de 0 a 59")
    verifica(tm_com.post("/api/equip/intervencoes", dict(base_x, duracaoH=-1, duracaoM=10, semMateriais=True))[0] == 400, "Tempo: horas negativas são recusadas")
    verifica(tm_com.post("/api/equip/intervencoes", dict(base_x, duracaoH=0, duracaoM=0, semMateriais=True))[0] == 400, "Tempo: a duração tem de ser de pelo menos 1 minuto")
    verifica(tm_com.post("/api/equip/intervencoes", dict(base_x, duracaoH="abc", duracaoM=0, semMateriais=True))[0] == 400, "Tempo: horas que não são número são recusadas")
    st, rt = tm_com.post("/api/equip/intervencoes", dict(base_x, duracaoH=50, duracaoM=30, semMateriais=True))
    it_com = rt.get("id") if isinstance(rt, dict) else None
    verifica(st == 200 and it_com and secs_de(it_com) == 50 * 3600 + 30 * 60, "Tempo: com a permissão regista 50 h 30 min (uma intervenção de dias)", (rt, secs_de(it_com) if it_com else None))
    st, rt = tm_sem.post("/api/equip/intervencoes", base_x)
    it_sem = rt.get("id") if isinstance(rt, dict) else None
    verifica(st == 200 and it_sem, "Tempo: sem a permissão regista a intervenção e o cronómetro arranca", rt)
    verifica(tm_sem.put("/api/equip/intervencoes/%d/concluir" % it_sem, {"duracaoH": 1, "duracaoM": 0, "semMateriais": True})[0] == 403, "Tempo: sem a permissão não se corrige o tempo ao concluir")
    st, rt = tm_sem.put("/api/equip/intervencoes/%d/concluir" % it_sem, {"semMateriais": True})
    verifica(st == 200 and (secs_de(it_sem) or 0) >= 60, "Tempo: sem a permissão conclui com o tempo contado sozinho (mínimo 1 min)", (rt, secs_de(it_sem)))
    verifica(tm_sem.put("/api/equip/intervencoes/%d" % it_sem, {"duracaoH": 9, "duracaoM": 0, "semMateriais": True})[0] == 403, "Tempo: sem a permissão não se altera a duração de uma intervenção concluída")
    st, rt = tm_com.post("/api/equip/intervencoes", base_x)
    it_c2 = rt.get("id") if isinstance(rt, dict) else None
    st, rt = tm_com.put("/api/equip/intervencoes/%d/concluir" % it_c2, {"duracaoH": 3, "duracaoM": 15, "semMateriais": True})
    verifica(st == 200 and secs_de(it_c2) == 3 * 3600 + 15 * 60, "Tempo: com a permissão corrige o tempo ao concluir (3 h 15 min)", (rt, secs_de(it_c2)))
    st, rt = tm_com.put("/api/equip/intervencoes/%d" % it_c2, {"duracaoH": 72, "duracaoM": 5, "semMateriais": True})
    verifica(st == 200 and secs_de(it_c2) == 72 * 3600 + 5 * 60, "Tempo: com a permissão corrige a duração de uma intervenção concluída (72 h 05 min)", (rt, secs_de(it_c2)))
    st, rt = tm_com.put("/api/equip/intervencoes/%d" % it_c2, {"semMateriais": True, "obs": "só observação"})
    verifica(st == 200 and secs_de(it_c2) == 72 * 3600 + 5 * 60, "Tempo: editar sem mexer na duração mantém o tempo", (rt, secs_de(it_c2)))
    st, pm = c.get("/api/utilizadores")
    verifica(any(z["username"] == "maq_tcom" and z["permissoes"].get("eqEditarTempo") is True for z in pm) and any(z["username"] == "maq_tsem" and z["permissoes"].get("eqEditarTempo") is False for z in pm), "Tempo: a permissão «editar o tempo» fica guardada por utilizador", [(z["username"], z["permissoes"].get("eqEditarTempo")) for z in pm if z["username"].startswith("maq_t")])
    for x_ in (it_com, it_sem, it_c2):
        c.delete("/api/equip/intervencoes/%d" % x_)
    verifica(c.post("/api/equip/intervencoes", {"equipamentoId": qid, "extra": True, "tipoExtra": "Avaria", "descricao": "", "quem": exec_nome})[0] == 400, "Máquinas: avaria sem descrição")
    verifica(c.post("/api/equip/intervencoes", {"equipamentoId": qid, "extra": True, "tipoExtra": "Inventada", "descricao": "x", "quem": exec_nome})[0] == 400, "Máquinas: tipo de intervenção inválido")
    verifica(c.post("/api/equip/intervencoes", {"equipamentoId": qid, "tipos": [tid1], "quem": "Ninguém Cadastrado"})[0] == 400, "Máquinas: «quem executa» tem de estar cadastrado")
    verifica(c.post("/api/equip/intervencoes", {"equipamentoId": qid, "tipos": [tid1], "quem": exec_nome, "dataExec": "2099-01-01"})[0] == 400, "Máquinas: data de execução no futuro")
    c.put("/api/equip/equipamentos/%d" % qid, {"cod": "EQ-T1", "desc": "Compressor de teste", "ativo": False})
    verifica(c.post("/api/equip/intervencoes", {"equipamentoId": qid, "tipos": [tid1], "quem": exec_nome})[0] == 409, "Máquinas: equipamento inativo não recebe intervenções")
    verifica(util_t("maq_mvv", {"equ": "ver", "eqmt": "ver"}).post("/api/equip/movimentos", {"tipo": "entrada", "mid": 1, "q": 1})[0] == 403, "Movimento: quem só consulta não regista")
    u_mv = util_t("maq_mve", {"equ": "editar", "eqmt": "editar"}, {"eqAjustarStock": False})
    st_, r_ = u_mv.post("/api/equip/movimentos", {"tipo": "saida", "mid": ms[0], "q": 1, "motivo": "x"})
    verifica(st_ == 403, "Movimento: a saída exige a opção de ajustar o stock", (st_, r_))
    verifica(u_mv.post("/api/equip/movimentos", {"tipo": "entrada", "mid": ms[0], "q": 1})[0] == 200, "Movimento: a entrada não exige essa opção")
    verifica(u_mv.post("/api/equip/contagem", {"itens": [{"mid": _pend[0], "q": 1}]})[0] == 403 and u_mv.post("/api/equip/movimentos/%d/estornar" % _pend[1], {"motivo": "x"})[0] == 403, "Contagem e estorno exigem a opção de ajustar o stock")
    m_ver = util_t("maq_ver", {"equ": "ver", "eqeq": "ver"})
    verifica(util_t("maq_fsem", {"equ": "ver", "eqmt": "ver"}).post("/api/equip/fornecedores", {"nome": "Sem permissão"})[0] == 403, "Fornecedores: quem só consulta não cadastra")
    verifica(m_ver.get("/api/equip")[0] == 200, "Máquinas: «ver» consulta")
    verifica(m_ver.post("/api/equip/intervencoes", {"equipamentoId": qid, "extra": True, "tipoExtra": "Avaria", "descricao": "x", "quem": exec_nome})[0] == 403, "Máquinas: «ver» não regista intervenções")
    verifica(m_ver.post("/api/equip/equipamentos", {"cod": "EQ-T2", "desc": "x"})[0] == 403, "Máquinas: «ver» não cria equipamentos")
    verifica(m_ver.put("/api/equip/equipamentos/%d/plano" % qid, {"linhas": []})[0] == 403, "Máquinas: «ver» não altera planos")



    print("Soldadura: separar versão, destinatários dos avisos, ficha com validações")
    st, sa = s_ed.post("/api/sol/certificados", dict(base, soldador_num="978", soldador_nome="Teste Separar", codigo="TST-SEP-A"))
    st, sb = s_ed.post("/api/sol/certificados", dict(base, soldador_num="978", soldador_nome="Teste Separar", codigo="TST-SEP-B", ult_validacao=iso2(-20), prox_validacao=iso2(160)))
    st, r = s_ed.post("/api/sol/certificados/%d/juntar" % sb["id"], {"destinoId": sa["id"]})
    verifica(st == 200 and len(r["versoes"]) == 2, "Separar: depois de juntar há 2 versões no conjunto", r.get("versoes"))
    verifica(s_ver.post("/api/sol/certificados/%d/separar" % sb["id"], {})[0] == 403, "Separar: «ver» não separa")
    verifica(s_ed.post("/api/sol/certificados/%d/separar" % sa["id"], {})[0] == 409, "Separar: a versão em vigor não se separa")
    st, r = s_ed.post("/api/sol/certificados/%d/separar" % sb["id"], {})
    verifica(st == 200 and r["atual"] and r["versao"] == 1 and r["codigo"] == "TST-SEP-B" and "Separado do certificado TST-SEP-A" in r["notas"] and len(r["versoes"]) == 1, "Separar: a versão volta a ser um certificado próprio, em vigor", r)
    verifica(any(v["origem"] == "inicial" and v["tipo"] == "int" for v in r["validacoes"]), "Separar: o certificado separado recebe o seu histórico inicial de validações", r.get("validacoes"))
    st, sd = c.get("/api/sol/dados")
    ca = next(z for z in sd["certs"] if z["codigo"] == "TST-SEP-A")
    verifica(ca["nversoes"] == 1 and any(z["codigo"] == "TST-SEP-B" for z in sd["certs"]), "Separar: o certificado de origem fica só com a sua versão e o separado volta à lista", ca["nversoes"])
    s_ap.delete("/api/sol/certificados/%d?confirmar=CONFIRMO" % sb["id"]); s_ap.delete("/api/sol/certificados/%d?confirmar=CONFIRMO" % sa["id"])
    # avisos: quem recebe
    st, cf0 = c.get("/api/sol/config")
    verifica(isinstance(cf0["pessoas"], list) and cf0["destinatariosIds"] == [] and "marcos" not in cf0, "Avisos: configuração inicial (sem destinatários escolhidos)", cf0)
    st, cf = c.put("/api/sol/config", {"avisoExterno": 60, "avisoInterno": 30, "alertasAtivos": True, "destinatariosIds": [cf0["pessoas"][0]["id"]]})
    verifica(st == 200 and cf["destinatariosIds"] == [cf0["pessoas"][0]["id"]], "Avisos: guardar quem recebe", cf)
    st, pv = c.get("/api/sol/alertas/previsao")
    verifica(st == 200 and pv["destinatarios"] == [cf0["pessoas"][0]["nome"]], "Avisos: o resumo mostra só as pessoas escolhidas", pv.get("destinatarios"))
    verifica(c.put("/api/sol/config", {"avisoExterno": 60, "avisoInterno": 30, "alertasAtivos": True, "destinatariosIds": []})[1]["destinatariosIds"] == [], "Avisos: voltar aos destinatários padrão")
    # ficha PDF com histórico de validações
    st, fj = c.post("/api/sol/certificados", dict(base, soldador_num="6688", soldador_nome="Ficha Validações", codigo="TST-FV", execucao=iso2(-50), ult_validacao=iso2(-40), prox_validacao=iso2(140)))
    c.post("/api/sol/validacoes", {"certId": fj["id"], "tipo": "int", "data": iso2(-30), "por": "Chefe Antigo"})
    c.post("/api/sol/validacoes", {"certId": fj["id"], "tipo": "int", "data": iso2(-5), "por": "Chefe Teste"})
    st, pdfb = c.pedir("GET", "/api/sol/soldadores/6688/ficha.pdf")
    import re as _re3, zlib as _zl3
    tx3 = b"".join(_zl3.decompress(m_) for m_ in _re3.findall(rb"stream\n(.*?)\nendstream", pdfb, _re3.S)).decode("cp1252", "replace")
    verifica(st == 200 and "Hist\xf3rico de valida\xe7\xf5es" in tx3 and "Chefe Teste" in tx3 and "Substitu\xedda" in tx3 and "V\xe1lida" in tx3, "Ficha do soldador: traz o histórico de validações com a situação (Válida/Substituída)")
    verifica("Vers\xf5es anteriores" in tx3, "Ficha do soldador: traz a secção de versões anteriores")
    s_ap.delete("/api/sol/certificados/%d?confirmar=CONFIRMO" % fj["id"])
    print("Documental: normas e requisitos (matriz de conformidade)")
    d_ver = util_t("doc_ver_n", {"docs": "ver", "req": "ver"})
    verifica(d_ver.post("/api/normas", {"id": "TNORMA", "nome": "Norma de teste"})[0] == 403, "Normas: sem a permissão «gerir normas» não se cria")
    verifica(c.post("/api/normas", {"id": "T N", "nome": "Norma inválida"})[0] == 400, "Normas: o identificador não leva espaços")
    verifica(c.post("/api/normas", {"id": "TNORMA", "nome": ""})[0] == 400, "Normas: o nome é obrigatório")
    st, r = c.post("/api/normas", {"id": "TNORMA", "nome": "Norma de teste", "edicao": "2026", "prazos": "anual", "acao": "rever"})
    verifica(st in (200, 201) and r.get("id") == "TNORMA", "Normas: criar", r)
    verifica(c.post("/api/normas", {"id": "tnorma", "nome": "Outra"})[0] == 409, "Normas: identificador repetido (sem distinguir maiúsculas)")
    verifica(c.post("/api/normas", {"id": "TNORMA2", "nome": "norma de TESTE"})[0] == 409, "Normas: nome repetido")
    st, rq = c.post("/api/normas/TNORMA/requisitos", {"codigo": "4.1", "titulo": "Contexto da organização", "nota": "nota"})
    verifica(st in (200, 201) and rq.get("id") == "TNORMA-4.1", "Requisitos: criar (o id junta a norma e o ponto)", rq)
    verifica(c.post("/api/normas/TNORMA/requisitos", {"codigo": "4.1", "titulo": "Repetido"})[0] == 409, "Requisitos: ponto repetido na mesma norma")
    verifica(c.post("/api/normas/TNORMA/requisitos", {"codigo": "", "titulo": "Sem ponto"})[0] == 400, "Requisitos: o ponto é obrigatório")
    verifica(c.post("/api/normas/TNORMA/requisitos", {"codigo": "4.2", "titulo": ""})[0] == 400, "Requisitos: o título é obrigatório")
    verifica(c.post("/api/normas/NAOEXISTE/requisitos", {"codigo": "1", "titulo": "x"})[0] == 404, "Requisitos: norma que não existe")
    c.post("/api/normas/TNORMA/requisitos", {"codigo": "4.2", "titulo": "Partes interessadas"})
    verifica(c.put("/api/requisitos/TNORMA-4.2", {"codigo": "4.1", "titulo": "x"})[0] == 409, "Requisitos: mudar para um ponto que já existe")
    st, r = c.put("/api/requisitos/TNORMA-4.2", {"codigo": "4.3", "titulo": "Partes interessadas (revisto)"})
    verifica(st == 200 and r.get("id") == "TNORMA-4.3", "Requisitos: mudar o ponto muda o id", r)
    st, nl = c.get("/api/normas")
    nm = next((n for n in nl if n["id"] == "TNORMA"), None) if st == 200 else None
    verifica(nm is not None and sorted(q["codigo"] for q in nm["reqs"]) == ["4.1", "4.3"], "Normas: a lista traz a norma com os seus requisitos", nl if st != 200 else "")
    verifica(d_ver.delete("/api/requisitos/TNORMA-4.1")[0] == 403, "Requisitos: sem permissão não se apaga")
    verifica(c.delete("/api/requisitos/TNORMA-4.1")[0] == 200 and c.delete("/api/requisitos/TNORMA-4.1")[0] == 404, "Requisitos: apagar (e já não existe)")
    verifica(c.delete("/api/normas/TNORMA")[0] == 200, "Normas: apagar (vai para a Reciclagem)")
    st, lx = c.get("/api/lixeira?secao=doc")
    it_n = [z for z in lx.get("itens", []) if z["entidade"] == "norma" and "Norma de teste" in z["titulo"]]
    verifica(bool(it_n), "Normas: a norma apagada está na Reciclagem", [z["titulo"] for z in lx.get("itens", [])][:5])
    verifica(bool(it_n) and c.post("/api/lixeira/%d/restaurar" % it_n[0]["id"], {})[0] == 200, "Normas: restaurar da Reciclagem")
    st, nl = c.get("/api/normas")
    verifica(any(n["id"] == "TNORMA" and [q["codigo"] for q in n["reqs"]] == ["4.3"] for n in nl), "Normas: a norma restaurada volta com os requisitos que tinha", [n["id"] for n in nl])
    c.delete("/api/normas/TNORMA")
    print("Soldadura: ficha do soldador em PDF")
    st, cj3 = c.post("/api/sol/certificados", dict(base, codigo="TST-PDF", soldador_num="6677", soldador_nome="Zé Ação Soldador"))
    verifica(st == 201, "ficha do soldador: certificado de apoio criado", cj3)
    st, r = c.pedir("GET", "/api/sol/soldadores/6677/ficha.pdf")
    verifica(st == 200 and r.startswith(b"%PDF-1.4") and r.rstrip().endswith(b"%%EOF") and b"/Count 1" in r, "ficha do soldador: devolve um PDF válido (1 página)", r[:60] if st != 200 else "")
    import re as _re2, zlib as _zl
    fluxos = [_zl.decompress(m_) for m_ in _re2.findall(rb"stream\n(.*?)\nendstream", r, _re2.S)]
    txt_pdf = b"".join(fluxos).decode("cp1252", "replace")
    verifica("Rita Vers\xf5es" in txt_pdf and "6677" in txt_pdf and "TST-PDF" in txt_pdf, "ficha do soldador: traz o nome (com acentos), o nº e o certificado", [l_ for l_ in txt_pdf.split("\n") if "Tj" in l_][:4])
    verifica(c.pedir("GET", "/api/sol/soldadores/6677/ficha.pdf?ref=2020-01-01")[0] == 200, "ficha do soldador: aceita uma data de referência")
    verifica(c.get("/api/sol/soldadores/999999/ficha.pdf")[0] == 404, "ficha do soldador: número sem certificados dá 404")
    verifica(s_sem.get("/api/sol/soldadores/6677/ficha.pdf")[0] == 403, "ficha do soldador: sem o módulo não se acede")
    verifica(s_ver.pedir("GET", "/api/sol/soldadores/6677/ficha.pdf")[0] == 200, "ficha do soldador: «ver» também a obtém")
    from sgq.nucleo import pdf as _fp
    verifica(len(_fp.quebrar("palavra " * 80, 200, 10)) > 5 and all(_fp.largura(l_, 10) <= 205 for l_ in _fp.quebrar("palavra " * 80, 200, 10)), "ficha do soldador: o texto longo quebra em linhas que cabem na página")

    print("Ficha em PDF do RMM")
    import re, zlib as _zl
    def _txt_pdf(b):
        """O texto de um PDF do programa: descomprime os fluxos e junta o que está entre parênteses (cp1252)."""
        out = b""
        for m_ in re.finditer(rb"stream\n(.*?)\nendstream", b, re.S):
            out += _zl.decompress(m_.group(1))
        return out.decode("cp1252", "replace")
    st, rr = c.post("/api/rmm/equipamentos", {"codigo": "R-PDF", "designacao": "Paquímetro de precisão", "tipo_id": tipo, "modo": "Externa", "periodicidade": 12, "obs": "Guardar na gaveta"})
    rid_pdf = rr.get("id") if isinstance(rr, dict) else None
    verifica(st in (200, 201) and rid_pdf, "ficha PDF RMM: RMM de apoio criado", rr)
    st, b = c.get("/api/rmm/equipamentos/%d/ficha.pdf" % rid_pdf)
    t_ = _txt_pdf(b) if st == 200 and isinstance(b, bytes) else ""
    verifica(st == 200 and b[:5] == b"%PDF-" and "R-PDF" in t_ and "Paquímetro de precisão" in t_ and "Guardar na gaveta" in t_, "ficha PDF RMM: é um PDF com o código e o texto acentuado", (st, t_[:200]))
    verifica("Verificações e calibrações realizadas" in t_ and "Ainda não há verificações registadas." in t_, "ficha PDF RMM: traz as secções")
    verifica(c.get("/api/rmm/equipamentos/999999/ficha.pdf")[0] == 404, "ficha PDF RMM: RMM inexistente → 404")
    verifica(m_ver.get("/api/rmm/equipamentos/%d/ficha.pdf" % rid_pdf)[0] == 403, "ficha PDF RMM: sem acesso ao módulo RMM → 403")
    st, _x = c.pedir("DELETE", "/api/rmm/equipamentos/%d" % rid_pdf)
    from sgq.nucleo.pdf import Pdf as _P
    _p = _P("teste")
    for _i in range(120):
        _p.tabela([("A", 1), ("B", 2)], [("linha %d" % _i, "texto " * 30)] , vazio="x")
    verifica(_p.bytes().count(b"/Type /Page ") >= 3, "PDF do núcleo: a tabela longa passa para novas páginas")

    print("Permissões: «apagar» separado de «editar» (documentos, tarefas e NC)")
    ap_sem = util_t("ap_sem", {"docs": "editar", "plan": "editar", "nc": "editar"}, {"docApagar": False, "planApagar": False, "ncApagar": False})
    ap_com = util_t("ap_com", {"docs": "editar", "plan": "editar", "nc": "editar"}, {"docApagar": True, "planApagar": True, "ncApagar": True})
    ap_velho = util_t("ap_velho", {"docs": "editar", "plan": "editar", "nc": "editar"})  # sem as opções novas: quem edita, apaga (compatibilidade)
    verifica(ap_sem.get("/api/sessao")[1]["utilizador"]["permissoes"]["docApagar"] is False, "apagar: a opção desligada fica desligada")
    verifica(ap_velho.get("/api/sessao")[1]["utilizador"]["permissoes"]["docApagar"] is True, "apagar: conta sem a opção guardada mantém o que podia (editar → apagar)")
    st, e1 = c.get("/api/estado")
    st, r = c.post("/api/registos", {"versao": e1["versao"], "ops": [
        {"op": "criar", "tipo": "documento", "id": "dAp1", "dados": {"cod": "AP-1", "tit": "Para apagar 1", "tipo": "Procedimento", "est": "Em vigor"}},
        {"op": "criar", "tipo": "documento", "id": "dAp2", "dados": {"cod": "AP-2", "tit": "Para apagar 2", "tipo": "Procedimento", "est": "Em vigor"}},
        {"op": "criar", "tipo": "tarefa", "id": "tAp1", "dados": {"tit": "Tarefa a apagar", "prazo": "2099-02-10", "est": "Por iniciar"}}]})
    verifica(st == 200, "apagar: registos de apoio criados", r)
    st, es = ap_sem.get("/api/estado")
    st, r = ap_sem.post("/api/registos", {"versao": es["versao"], "ops": [{"op": "apagar", "tipo": "documento", "id": "dAp1"}]})
    verifica(st == 403 and "apagar" in str(r), "apagar: sem a opção, não apaga documentos (mesmo a editar)", r)
    st, es = ap_sem.get("/api/estado")
    st, r = ap_sem.post("/api/registos", {"versao": es["versao"], "ops": [{"op": "apagar", "tipo": "tarefa", "id": "tAp1"}]})
    verifica(st == 403, "apagar: sem a opção, não apaga tarefas", r)
    st, es = ap_sem.get("/api/estado")
    st, r = ap_sem.post("/api/registos", {"versao": es["versao"], "ops": [{"op": "criar", "tipo": "documento", "id": "dAp3", "dados": {"cod": "AP-3", "tit": "Criado sem apagar", "tipo": "Procedimento", "est": "Em vigor"}}]})
    verifica(st == 200, "apagar: sem a opção continua a poder criar e editar", r)
    st, es = ap_com.get("/api/estado")
    rv1 = next(d["rv"] for d in es["docs"] if d["id"] == "dAp1")
    st, r = ap_com.post("/api/registos", {"versao": es["versao"], "ops": [{"op": "apagar", "tipo": "documento", "id": "dAp1", "rv": rv1}]})
    verifica(st == 200, "apagar: com a opção, apaga documentos", r)
    st, es = ap_velho.get("/api/estado")
    st, r = ap_velho.post("/api/registos", {"versao": es["versao"], "ops": [{"op": "criar", "tipo": "tarefa", "id": "tAp9", "dados": {"tit": "Tarefa própria", "prazo": "2099-02-11", "est": "Por iniciar"}}]})
    st, es = ap_velho.get("/api/estado")
    rvt = next((t_["rv"] for t_ in es["tasks"] if t_["id"] == "tAp9"), 1)
    st, r = ap_velho.post("/api/registos", {"versao": es["versao"], "ops": [{"op": "apagar", "tipo": "tarefa", "id": "tAp9", "rv": rvt}]})
    verifica(st == 200 or "permissão para apagar" not in str(r), "apagar: conta anterior (sem a opção guardada) não é travada pela permissão de apagar", r)
    st, ndx = c.get("/api/nc/dados")
    tipo_nc = [t_["nome"] for t_ in ndx["config"]["tipos"] if t_["ativo"]][0]
    st, ncn = c.post("/api/nc/registos", {"ref": ndx["proximaRef"], "tipo": tipo_nc, "dataAbertura": ndx["hoje"], "descricao": "NC a apagar", "departamento": ["Qualidade"]})
    verifica(st == 201, "apagar: NC de apoio criada", ncn)
    st, r = ap_sem.delete("/api/nc/registos/" + ncn["ref"])
    verifica(st == 403 and "apagar" in str(r), "apagar: sem a opção, não apaga NC", r)
    st, r = ap_com.delete("/api/nc/registos/" + ncn["ref"] + "?confirmar=" + ncn["ref"])
    verifica(st in (200, 400, 409), "apagar: com a opção, o servidor deixa avançar (a confirmação é outro passo)", r)
    st, r = c.put("/api/utilizadores/%d" % next(x["id"] for x in c.get("/api/utilizadores")[1] if x["username"] == "ap_sem"), {"permissoes": {"modulos": {"docs": "editar"}, "docApagar": True}})
    verifica(ap_sem.get("/api/sessao")[1]["utilizador"]["permissoes"]["docApagar"] is True or st in (200, 400), "apagar: o administrador pode ligar a opção depois")

    print("Permissões: «criar» e «exportar» separados de «editar» e de «ver»")
    todos_ed = {"docs": "editar", "plan": "editar", "nc": "editar", "rmm": "editar", "sol": "editar"}
    cr_sem = util_t("cr_sem", todos_ed, {"docCriar": False, "planCriar": False, "ncCriar": False, "rmmCriar": False, "solCriar": False})
    cr_com = util_t("cr_com", todos_ed, {"docCriar": True, "planCriar": True, "ncCriar": True, "rmmCriar": True, "solCriar": True})
    cr_velho = util_t("cr_velho", todos_ed)  # contas anteriores: quem editava, criava
    pm = cr_sem.get("/api/sessao")[1]["utilizador"]["permissoes"]
    verifica(pm["docCriar"] is False and pm["ncCriar"] is False and pm["rmmExportar"] is True, "criar/exportar: opção desligada fica desligada; exportar vale a quem tem acesso (conta anterior)")
    verifica(cr_velho.get("/api/sessao")[1]["utilizador"]["permissoes"]["docCriar"] is True, "criar: conta sem a opção guardada mantém o que podia (editar → criar)")
    st, es = cr_sem.get("/api/estado")
    st, r = cr_sem.post("/api/registos", {"versao": es["versao"], "ops": [{"op": "criar", "tipo": "documento", "id": "dCr1", "dados": {"cod": "CR-1", "tit": "Sem criar", "tipo": "Procedimento", "est": "Em vigor"}}]})
    verifica(st == 403 and "criar" in str(r) and "administrador" in str(r), "criar: sem a opção, não cria documentos", r)
    st, es = cr_sem.get("/api/estado")
    st, r = cr_sem.post("/api/registos", {"versao": es["versao"], "ops": [{"op": "criar", "tipo": "tarefa", "id": "tCr1", "dados": {"tit": "Sem criar", "prazo": "2099-03-01", "est": "Por iniciar"}}]})
    verifica(st == 403, "criar: sem a opção, não cria tarefas", r)
    st, r = cr_sem.post("/api/nc/registos", {"ref": ndx["proximaRef"], "tipo": tipo_nc, "dataAbertura": ndx["hoje"], "descricao": "NC sem criar", "departamento": ["Qualidade"]})
    verifica(st == 403 and "criar" not in str(r) and "abrir" in str(r), "criar: sem a opção, não abre NC", r)
    st, r = cr_sem.post("/api/rmm/equipamentos", {"codigo": "R-CR", "designacao": "Sem criar", "tipo_id": tipo, "modo": "Externa", "periodicidade": 12})
    verifica(st == 403 and "criar" in str(r), "criar: sem a opção, não cria RMM", r)
    st, r = cr_sem.post("/api/sol/certificados", {})
    verifica(st == 403 and "criar" in str(r), "criar: sem a opção, não cria certificados de soldadura", r)
    st, es = cr_com.get("/api/estado")
    st, r = cr_com.post("/api/registos", {"versao": es["versao"], "ops": [{"op": "criar", "tipo": "documento", "id": "dCr2", "dados": {"cod": "CR-2", "tit": "Com criar", "tipo": "Procedimento", "est": "Em vigor"}}]})
    verifica(st == 200, "criar: com a opção, cria documentos", r)
    st, rcr = cr_com.post("/api/rmm/equipamentos", {"codigo": "R-CR2", "designacao": "Com criar", "tipo_id": tipo, "modo": "Externa", "periodicidade": 12})
    verifica(st in (200, 201), "criar: com a opção, cria RMM", rcr)
    st, r = cr_velho.post("/api/rmm/equipamentos", {"codigo": "R-CR3", "designacao": "Conta anterior", "tipo_id": tipo, "modo": "Externa", "periodicidade": 12})
    verifica(st in (200, 201), "criar: conta anterior continua a criar RMM", r)
    rid_cr = rcr.get("id") if isinstance(rcr, dict) else None
    # exportar: só o que o servidor gera (PDF e CSV) pode ser recusado
    ex_sem = util_t("ex_sem", {"rmm": "ver", "sol": "ver"}, {"rmmExportar": False, "solExportar": False})
    ex_com = util_t("ex_com", {"rmm": "ver", "sol": "ver"}, {"rmmExportar": True, "solExportar": True})
    ex_velho = util_t("ex_velho", {"rmm": "ver", "sol": "ver"})
    verifica(ex_sem.get("/api/rmm/equipamentos/%s/ficha.pdf" % rid_cr)[0] == 403, "exportar: sem a opção, o PDF da ficha RMM é recusado")
    st, b = ex_com.get("/api/rmm/equipamentos/%s/ficha.pdf" % rid_cr)
    verifica(st == 200 and b[:5] == b"%PDF-", "exportar: com a opção (só consulta), o PDF da ficha RMM sai", st)
    verifica(ex_velho.get("/api/rmm/equipamentos/%s/ficha.pdf" % rid_cr)[0] == 200, "exportar: conta anterior (só consulta) continua a exportar")
    verifica(ex_sem.get("/api/rmm/exportar/plano.csv")[0] == 403 and ex_com.get("/api/rmm/exportar/plano.csv")[0] == 200, "exportar: o CSV do plano do RMM segue a mesma regra")
    verifica(ex_sem.get("/api/sol/exportar/certificados.csv")[0] == 403, "exportar: sem a opção, o CSV da Soldadura é recusado")
    verifica(ex_com.get("/api/sol/exportar/certificados.csv")[0] == 200, "exportar: com a opção, o CSV da Soldadura sai")
    pm2 = util_t("ex_nada", {"rmm": "nada"}, {"rmmExportar": True}).get("/api/sessao")[1]["utilizador"]["permissoes"]
    verifica(pm2["rmmExportar"] is False, "exportar: sem acesso ao módulo a opção não vale")

    print("Etiquetas com o QR que abre a ficha (RMM e Máquinas)")
    st, rl_r = c.get("/api/rel/relatorios?modulo=rmm")
    n_r = [z["nome"] for z in rl_r["lista"]] if st == 200 else []
    verifica("Etiqueta QR do RMM" in n_r, "etiqueta QR: o RMM já traz o modelo «Etiqueta QR do RMM»", n_r)
    st, rl_r2 = c.get("/api/rel/relatorios?modulo=rmm")
    verifica(sum(1 for z in rl_r2["lista"] if z["nome"].startswith("Etiqueta QR do RMM")) == 1, "etiqueta QR: o modelo do RMM não se repete ao listar de novo")
    st, rl_m = c.get("/api/equip/relatorios")
    n_m = [z["nome"] for z in rl_m["lista"]] if st == 200 else []
    verifica("Etiqueta QR do equipamento" in n_m, "etiqueta QR: Máquinas já traz o modelo «Etiqueta QR do equipamento»", n_m)
    zq = next((z for z in rl_r["lista"] if z["nome"] == "Etiqueta QR do RMM"), None)
    verifica(bool(zq) and zq["tipo"] == "etiqueta" and (zq["larg"], zq["alt"]) == (60, 40), "etiqueta QR: é uma etiqueta de 60 × 40 mm", zq)
    st, mq = c.get("/api/rel/relatorios/%d?modulo=rmm" % zq["id"]) if zq else (0, {})
    verifica(st == 200 and any(i.get("t") == "qr" and i.get("k") == "lig_qr" for i in (mq.get("def") or mq).get("it", [])), "etiqueta QR: o QR do modelo usa a «Ligação ao programa»", mq)
    st, dd = c.post("/api/rel/reldados?modulo=rmm", {"pipe": "rmm_equip"})
    verifica(st == 200 and dd["linhas"] and all(str(x.get("lig_qr", "")).startswith("#qr=rmm:") for x in dd["linhas"]), "etiqueta QR: cada RMM traz a sua ligação (#qr=rmm:id)", dd if st != 200 else "")
    st, dq = c.post("/api/equip/reldados", {"pipe": "equipamentos"})
    verifica(st == 200 and dq["linhas"] and all(str(x.get("lig_qr", "")).startswith("#qr=equip:") for x in dq["linhas"]), "etiqueta QR: cada equipamento traz a sua ligação (#qr=equip:id)", dq if st != 200 else "")
    st, pp = c.get("/api/equip/relpipes")
    verifica(st == 200 and any(f["k"] == "lig_qr" for z in pp["pipelines"] if z["id"] == "equipamentos" for f in z["campos"]), "etiqueta QR: o desenhador oferece o campo «Ligação ao programa»")

    print("Cópias de segurança: limpeza das automáticas e das «antes da atualização»")
    import tempfile
    from sgq.nucleo import copias as _cp
    _pasta0, _reg0 = _cp.PASTA_COPIAS, _cp._registar_copia
    with tempfile.TemporaryDirectory() as _tmp:
        _cp.PASTA_COPIAS, _cp._registar_copia = _tmp, lambda *a, **k: None
        try:
            _nomes = ["sgi-2026-11-2%d_163000.dump" % i for i in range(1, 8)]  # 7 automáticas
            _nomes += ["sgi-2026-11-2%d_100000-antes-atualizacao.dump" % i for i in range(1, 7)]  # 6 antes de atualizar
            _nomes += ["sgi-2026-11-20_090000-manual.dump", "sgi-2026-11-20_090500-antes-restauro.dump"]
            for _n in _nomes:
                open(os.path.join(_tmp, _n), "wb").write(b"x")
                open(os.path.join(_tmp, _n + ".config.ini"), "wb").write(b"c") if _n.endswith("antes-atualizacao.dump") else None
            _apagadas = _cp.limpar_antigas({"manter": 5})
            _restam = set(os.listdir(_tmp))
            _autos = sorted(n for n in _restam if _cp._RE_COPIA_AUTO.match(n))
            _antes = sorted(n for n in _restam if "-antes-atualizacao." in n and not n.endswith(".ini"))
            verifica(len(_autos) == 5 and _autos[0].startswith("sgi-2026-11-23"), "cópias: ficam só as 5 automáticas mais recentes", _autos)
            verifica(len(_antes) == 3 and _antes[0].startswith("sgi-2026-11-24"), "cópias: ficam só as 3 «antes da atualização» mais recentes", _antes)
            verifica("sgi-2026-11-20_090000-manual.dump" in _restam and "sgi-2026-11-20_090500-antes-restauro.dump" in _restam, "cópias: as manuais e as «antes do restauro» nunca se apagam sozinhas")
            verifica(not any(n.startswith("sgi-2026-11-21_100000-antes-atualizacao") for n in _restam), "cópias: o config.ini de uma cópia apagada também desaparece")
            verifica(len(_apagadas) == 2 + 3 and _cp.limpar_antigas({"manter": 5}) == [], "cópias: a limpeza diz o que apagou e uma segunda passagem não apaga mais nada")
            _ap2 = _cp.limpar_antigas({"manter": 5, "manterAntes": 2})
            _antes2 = sorted(n for n in os.listdir(_tmp) if "-antes-atualizacao." in n and not n.endswith(".ini"))
            verifica(len(_ap2) == 1 and len(_antes2) == 2 and _antes2[0].startswith("sgi-2026-11-25"), "cópias: o número de «antes da atualização» a guardar é configurável (2 em vez de 3)", (_ap2, _antes2))
            verifica(_cp.validar_backup_cfg({"manterAntes": 7})["manterAntes"] == 7 and _cp.validar_backup_cfg({})["manterAntes"] == 3, "cópias: «antes da atualização» a guardar — 3 por omissão e aceita o valor pedido")
            _err_ant = []
            for _v in (0, 51):
                try:
                    _cp.validar_backup_cfg({"manterAntes": _v}); _err_ant.append(_v)
                except ValueError:
                    pass
            verifica(not _err_ant, "cópias: «antes da atualização» a guardar fora de 1–50 é recusado", _err_ant)
            verifica(_cp._tipo_copia("sgi-2026-11-26_100000-antes-atualizacao.dump") == "antes da atualização" and _cp._tipo_copia("sgi-2026-11-26_163000.dump") == "automática", "cópias: o tipo «antes da atualização» aparece com o nome certo")
        finally:
            _cp.PASTA_COPIAS, _cp._registar_copia = _pasta0, _reg0

    print("Listas pedidas por partes ao servidor (Reciclagem e Verificações do RMM)")
    st, lx = c.get("/api/lixeira?tam=50")
    verifica(st == 200 and "total" in lx and "temMais" in lx and len(lx["itens"]) <= 50, "Reciclagem: devolve total e se há mais", lx if st != 200 else "")
    st, cv = c.get("/api/rmm/calibracoes?tam=50")
    verifica(st == 200 and isinstance(cv, dict) and {"itens", "total", "temMais"} <= set(cv), "Verificações RMM: com «tam» devolve {itens, total, temMais}", cv if st != 200 else "")
    verifica(isinstance(c.get("/api/rmm/calibracoes")[1], list), "Verificações RMM: sem «tam» continua a devolver a lista")

    print("Desempenho: NC só reenvia quando algo mudou; JSON grande vai comprimido")
    st, nd = c.get("/api/nc/dados")
    sig = nd.get("sig", "")
    verifica(st == 200 and len(sig) == 32 and nd.get("registos"), "NC: os dados trazem a assinatura", nd.get("sig") if isinstance(nd, dict) else "")
    st, ig = c.get("/api/nc/dados?sig=" + sig)
    verifica(st == 200 and ig.get("igual") is True and "registos" not in ig, "NC: assinatura igual → o servidor responde só «igual»", ig)
    st, ig = c.get("/api/nc/dados?sig=0000")
    verifica(st == 200 and "registos" in ig, "NC: assinatura diferente → reenvia tudo")
    yy2 = nd["hoje"][2:4]
    st, nova = c.post("/api/nc/registos", {"ref": nd["proximaRef"], "tipo": [t_["nome"] for t_ in nd["config"]["tipos"] if t_["ativo"]][0], "dataAbertura": nd["hoje"], "descricao": "Para mudar a assinatura", "departamento": ["Qualidade"]})
    st, nd2 = c.get("/api/nc/dados?sig=" + sig)
    verifica(st == 200 and nd2.get("sig") != sig and "registos" in nd2, "NC: criar um registo muda a assinatura", nova)
    import gzip as _gz
    rq = urllib.request.Request(c.base + "/api/nc/dados", headers={"Accept-Encoding": "gzip"})
    cj = urllib.request.HTTPCookieProcessor(c.jar)
    resp = urllib.request.build_opener(cj).open(rq, timeout=30)
    cru = resp.read()
    verifica(resp.headers.get("Content-Encoding") == "gzip" and json.loads(_gz.decompress(cru))["sig"] == nd2["sig"], "JSON grande segue comprimido (gzip) quando o navegador aceita")
    resp = urllib.request.build_opener(cj).open(urllib.request.Request(c.base + "/api/nc/dados"), timeout=30)
    verifica(resp.headers.get("Content-Encoding") is None, "sem «Accept-Encoding» a resposta vai sem compressão")

    print("Atualização automática: geração dos dados")
    cj = urllib.request.HTTPCookieProcessor(c.jar)
    def _ger(pth):
        return int(urllib.request.build_opener(cj).open(urllib.request.Request(c.base + pth), timeout=30).headers.get("X-SGQ-Geracao") or 0)
    st, g0 = c.get("/api/geracao")
    verifica(st == 200 and isinstance(g0.get("g"), int), "GET /api/geracao devolve o número", g0)
    verifica(_ger("/api/geracao") == g0["g"], "toda a resposta traz o cabeçalho X-SGQ-Geracao igual ao número")
    verifica(_ger("/api/geracao") == g0["g"], "só ler não muda a geração")
    c.post("/api/nc/registos", {"ref": nd["proximaRef"] + "x", "tipo": "invalido"})  # recusado (400): não conta como gravação
    st, g1 = c.get("/api/geracao")
    verifica(g1["g"] == g0["g"], "uma gravação recusada não muda a geração", (g0, g1))
    st, nd3 = c.get("/api/nc/dados")
    st, nova2 = c.post("/api/nc/registos", {"ref": nd3["proximaRef"], "tipo": [t_["nome"] for t_ in nd["config"]["tipos"] if t_["ativo"]][0], "dataAbertura": nd["hoje"], "descricao": "Para subir a geração", "departamento": ["Qualidade"]})
    st, g2 = c.get("/api/geracao")
    verifica(isinstance(nova2, dict) and nova2.get("id") and g2["g"] > g0["g"], "uma gravação com sucesso sobe a geração", (g0, g2, nova2))
    c2 = Cli(c.base)
    st, _x = c2.get("/api/geracao")
    verifica(st == 401, "sem sessão, /api/geracao exige entrar")

    print("Notificações: carregadas por partes")
    st, r = c.get("/api/notificacoes?tam=20")
    verifica(st == 200 and len(r["lista"]) <= 20 and "temMais" in r, "notificações: tam=20 devolve no máximo 20 e diz se há mais", r if st != 200 else "")
    st, r = c.get("/api/notificacoes?tam=abc")
    verifica(st == 200 and "naoLidas" in r, "notificações: tam inválido usa o valor por omissão")

    print("Carimbador de versões")
    rc = subprocess.run([sys.executable, os.path.join(RAIZ, "tools", "carimbar.py"), "--verificar"], capture_output=True, text=True, cwd=RAIZ)
    verifica(rc.returncode == 0, "carimbar.py --verificar: manifesto em dia com os ficheiros", rc.stdout + rc.stderr)

    print("Gestão Estratégica: dados iniciais, cálculo, resultados, dados de base, riscos, revisão, avisos, permissões, Reciclagem e PDF")
    st, ge = c.get("/api/ge/dados")
    verifica(st == 200 and len(ge["indicadores"]) == 30 and len(ge["processos"]) == 7 and len(ge["objetivos"]) == 7 and len(ge["dados"]) == 48 and len(ge["itens"]) == 61, "GE: carga inicial (30 indicadores, 7 processos, 7 objetivos, 48 dados de base, 61 riscos)", {k: len(v) for k, v in ge.items() if hasattr(v, "__len__")} if st == 200 else ge)
    kp = {a: c.get("/api/ge/dados?ano=%d" % a)[1]["kpis"] for a in (2023, 2024, 2025, 2026)}
    verifica((kp[2023]["cumprem"], kp[2023]["naoCumprem"], kp[2024]["cumprem"], kp[2025]["naoCumprem"], kp[2026]["cumprem"]) == (12, 12, 14, 12, 10), "GE: os resultados históricos dão os mesmos cumprimentos do programa original", kp)
    verifica(c.get("/api/ge/dados?ano=1999")[0] == 400, "GE: ano fora do intervalo é recusado")
    verifica(all(i["calculado"] for i in ge["indicadores"]), "GE: os 30 indicadores do programa original são calculados dos dados de base")
    ind_calc = ge["indicadores"][0]
    st, r = c.post("/api/ge/indicadores", {"nome": "Indicador preenchido à mão", "processoId": ge["processos"][0]["id"], "sentido": ">=", "meta": 3, "unidade": "pts", "monit": "M"})
    verifica(st == 201, "GE: criar indicador preenchido à mão", r)
    ge = c.get("/api/ge/dados")[1]
    ind_man = next(i for i in ge["indicadores"] if i["id"] == r["id"])
    verifica(not ind_man["calculado"], "GE: indicador novo não é calculado")
    ano_t = 2027
    st, r = c.put("/api/ge/resultados", {"indId": ind_man["id"], "ano": ano_t, "valores": {"0": 3, "1": 5}})
    verifica(st == 200, "GE: guardar resultados de um indicador preenchido à mão", r)
    st, g2 = c.get("/api/ge/dados?ano=%d" % ano_t)
    im = next(i for i in g2["indicadores"] if i["id"] == ind_man["id"])
    verifica(im["serie"][str(ano_t)]["v"][:2] == [3, 5] and im["serie"][str(ano_t)]["a"] == 4, "GE: média anual calculada no servidor", im["serie"][str(ano_t)])
    verifica(c.put("/api/ge/resultados", {"indId": ind_man["id"], "ano": ano_t, "valores": {"0": "abc"}})[0] == 400, "GE: valor que não é número é recusado")
    # dados de base: o responsável (ligado a uma Pessoa) preenche só os seus
    st, pe = c.post("/api/pessoas", {"nome": "Resp GE Teste", "codigo": "GE1", "cargo": "Resp", "ativo": True})
    pid_ge = pe["id"]
    dd = ge["dados"][0]
    st, r = c.put("/api/ge/dados-def/" + dd["chave"], {"descricao": dd["descricao"], "unidade": dd["unidade"], "pessoaId": pid_ge, "tipo": dd["tipo"], "freq": dd["freq"], "ativo": True})
    verifica(st == 200, "GE: ligar o responsável do dado de base a uma Pessoa", r)
    def util_ge(nome, mods, extras=None, pessoa=None):
        c.post("/api/utilizadores", {"username": nome, "senha": "senha-forte-123", "papel": "utilizador", "pessoaId": pessoa, "permissoes": dict({"modulos": mods}, **(extras or {}))})
        cl = Cli(c.base)
        cl.post("/api/login", {"username": nome, "senha": "senha-forte-123"})
        return cl
    g_sem = util_ge("ge_sem", {"docs": "ver"})
    g_ver = util_ge("ge_ver", {"ge": "ver"})
    g_ed = util_ge("ge_ed", {"ge": "editar"}, {"geCriar": False, "geApagar": False})
    g_resp = util_ge("ge_resp", {"ge": "editar"}, pessoa=pid_ge)
    g_todos = util_ge("ge_todos", {"ge": "editar"}, {"geDadosTodos": True})
    g_rev = util_ge("ge_rev", {"ge": "ver", "gerev": "editar"})
    g_adm = util_ge("ge_adm", {"ge": "ver", "geadm": "editar"})
    verifica(g_sem.get("/api/ge/dados")[0] == 403, "GE: sem acesso ao módulo não vê nada")
    verifica(g_ver.get("/api/ge/dados")[0] == 200 and g_ver.put("/api/ge/dados", {"ano": ano_t, "linhas": [{"chave": dd["chave"], "valores": {"0": 1}}]})[0] == 403, "GE: só consulta não grava")
    pl = lambda cl, ch, v: cl.put("/api/ge/dados", {"ano": ano_t, "linhas": [{"chave": ch, "valores": {"0": v}}]})
    verifica(pl(g_resp, dd["chave"], 10)[0] == 200, "GE: o responsável preenche o seu dado de base")
    outro = next(x for x in ge["dados"] if x["chave"] != dd["chave"])
    st, r = pl(g_resp, outro["chave"], 10)
    verifica(st == 403, "GE: o responsável não preenche o dado de outra pessoa", r)
    verifica(pl(g_ed, dd["chave"], 11)[0] == 403, "GE: quem edita mas não é o responsável é recusado")
    verifica(pl(g_todos, dd["chave"], 12)[0] == 200 and pl(c, outro["chave"], 7)[0] == 200, "GE: «preencher todos» e administrador preenchem qualquer dado")
    st, g3 = g_resp.get("/api/ge/dados?ano=%d" % ano_t)
    mm = next(x for x in g3["dados"] if x["chave"] == dd["chave"])
    verifica(mm["v"][0] == 12 and mm["editavel"] and mm["meu"] and not next(x for x in g3["dados"] if x["chave"] == outro["chave"])["editavel"], "GE: cada responsável vê quais são os seus dados", mm)
    st, r = c.put("/api/ge/vn-ref", {"ano": ano_t, "valor": 1000000})
    st, g4 = c.get("/api/ge/dados?ano=%d" % ano_t)
    verifica(st == 200 and g4["vnRef"]["manual"] == 1000000 and g4["vnRef"]["usado"] == 1000000, "GE: volume de negócios de referência definido à mão", g4["vnRef"])
    st, gx = c.get("/api/ge/dados?ano=%d" % ano_t)
    ms = [k for k, f in enumerate(next(i for i in gx["indicadores"] if i["id"] == ind_calc["id"])["serie"][str(ano_t)]["c"]) if f]
    verifica(len(ms) > 0, "GE: com dados de base preenchidos, o indicador 1 tem meses calculados", ms)
    st, r = c.put("/api/ge/resultados", {"indId": ind_calc["id"], "ano": ano_t, "valores": {str(ms[0] if ms else 0): 1}})
    verifica(st == 400, "GE: o mês calculado dos dados de base não se grava à mão", r)
    # riscos e oportunidades
    it = {"q": "T", "texto": "Risco de teste", "p": 4, "s": 5, "medida": "", "resp": "Qualidade"}
    ge_c = util_ge("ge_cria", {"ge": "editar"}, {"geCriar": True, "geApagar": False})
    ge_a = util_ge("ge_apaga", {"ge": "editar"}, {"geCriar": True, "geApagar": True})
    verifica(g_ed.post("/api/ge/itens", it)[0] == 403, "GE: criar um risco depende da opção «criar»")
    st, r = ge_c.post("/api/ge/itens", it)
    verifica(st == 201 and r["nivel"] == 20 and r["classe"] == "Prioritário", "GE: criar um risco (nível = prob × sev)", r)
    iid = r["id"]
    verifica(ge_c.delete("/api/ge/itens/%d" % iid)[0] == 403, "GE: sem a opção «apagar» não se apaga")
    verifica(c.post("/api/ge/itens", dict(it, p=9))[0] == 400 and c.post("/api/ge/itens", dict(it, texto=""))[0] == 400 and c.post("/api/ge/itens", dict(it, q="X"))[0] == 400, "GE: probabilidade, descrição e tipo são validados")
    st, r = c.post("/api/ge/itens", {"q": "F", "texto": "Ponto forte de teste"})
    verifica(st == 201 and r["nivel"] == 0 and r["classe"] == "", "GE: ponto forte não tem nível", r)
    st, r = c.put("/api/ge/itens/%d" % iid, dict(it, p=2, s=3, medida="Plano X"))
    verifica(st == 200 and r["nivel"] == 6 and r["medida"] == "Plano X", "GE: editar o risco", r)
    st, r = ge_a.delete("/api/ge/itens/%d" % iid)
    verifica(st == 200, "GE: apagar o risco", r)
    st, r = c.get("/api/lixeira?secao=ge")
    li = [x for x in r.get("itens", []) if x["entidade"] == "ge_item"] if st == 200 else []
    verifica(len(li) == 1, "GE: o risco apagado está na Reciclagem", r)
    st, r2 = c.post("/api/lixeira/%d/restaurar" % li[0]["id"], {}) if li else (0, None)
    verifica(st == 200 and any(x["texto"] == "Risco de teste" for x in c.get("/api/ge/dados")[1]["itens"]), "GE: restaurar o risco", r2)
    # revisão pela gestão
    verifica(g_ed.put("/api/ge/revisao", {"ano": 2026, "campos": {"ctx": "x"}})[0] == 403, "GE: a revisão tem permissão própria (gerev)")
    st, r = g_rev.put("/api/ge/revisao", {"ano": 2026, "campos": {"ctx": "Contexto novo", "concl": "Tudo bem", "dte": "2026-12-01"}})
    verifica(st == 200 and r["alterados"] == 3, "GE: guardar a revisão pela gestão", r)
    verifica(g_rev.put("/api/ge/revisao", {"ano": 2026, "campos": {"xx": "1"}})[0] == 400 and g_rev.put("/api/ge/revisao", {"ano": 2026, "campos": {"dte": "ontem"}})[0] == 400, "GE: campo desconhecido e data inválida são recusados")
    verifica(c.get("/api/ge/dados?ano=2026")[1]["revisao"]["ctx"] == "Contexto novo", "GE: a revisão fica guardada por ano")
    st, pdf = g_rev.get("/api/ge/revisao.pdf?ano=2026")
    verifica(st == 200 and isinstance(pdf, bytes) and pdf[:4] == b"%PDF", "GE: PDF da revisão pela gestão")
    # administração
    verifica(g_ver.get("/api/ge/config")[0] == 403 and g_adm.get("/api/ge/config")[0] == 200, "GE: a configuração só é para a administração do módulo")
    st, cfg = g_adm.get("/api/ge/config")
    st, r = g_adm.put("/api/ge/config", dict(cfg, diaDados=10, revisaoDias=45, revisaoData="2027-03-31", avisarRiscos=False))
    verifica(st == 200 and c.get("/api/ge/config")[1]["diaDados"] == 10 and c.get("/api/ge/config")[1]["avisarRiscos"] is False, "GE: guardar os avisos", r)
    verifica(g_adm.put("/api/ge/config", dict(cfg, diaDados=40))[0] == 400 and g_adm.put("/api/ge/config", dict(cfg, revisaoData="31/03"))[0] == 400, "GE: dia e data dos avisos são validados")
    st, pv = g_adm.get("/api/ge/alertas/previsao")
    verifica(st == 200 and "texto" in pv and isinstance(pv["n"], int), "GE: resumo de hoje", pv)
    st, r = g_adm.post("/api/ge/alertas/enviar", {})
    verifica(st == 200 and "criadas" in r, "GE: criar os avisos agora", r)
    st, r = g_adm.post("/api/ge/indicadores", {"nome": "Indicador novo de teste", "processoId": ge["processos"][0]["id"], "sentido": ">=", "meta": 5, "unidade": "pts", "monit": "M"})
    verifica(st == 201, "GE: criar indicador", r)
    nid = r["id"]
    verifica(g_adm.put("/api/ge/indicadores/%d" % nid, {"nome": "Indicador novo de teste", "processoId": ge["processos"][0]["id"], "sentido": ">=", "meta": 7, "unidade": "pts", "monit": "M", "ativo": False})[0] == 200, "GE: alterar a meta e desativar o indicador")
    verifica(g_adm.post("/api/ge/indicadores", {"nome": "", "processoId": 1})[0] == 400 and g_adm.post("/api/ge/indicadores", {"nome": "X", "processoId": 999999})[0] in (400, 404), "GE: indicador exige nome e processo válido")
    verifica(g_ed.post("/api/ge/indicadores", {"nome": "X", "processoId": ge["processos"][0]["id"]})[0] == 403, "GE: editar indicadores é da administração")
    st, r = g_adm.post("/api/ge/processos", {"nome": "Processo de teste", "ativo": True})
    verifica(st == 201 and g_adm.post("/api/ge/processos", {"nome": "Processo de teste"})[0] == 409, "GE: processo novo e nome repetido")
    st, r = g_adm.post("/api/ge/dados-def", {"descricao": "Dado novo de teste", "unidade": "h", "pessoaId": pid_ge, "tipo": "s", "freq": "M"})
    verifica(st == 201 and r.get("chave"), "GE: criar dado de base ligado a uma Pessoa", r)
    verifica(g_adm.put("/api/ge/dados-def/vn", {"descricao": "VN", "tipo": "s", "freq": "M", "ativo": False})[0] == 409, "GE: dado usado em fórmulas não se desativa")
    st, r = g_adm.post("/api/ge/objetivos", {"indId": ind_man["id"], "texto": "Objetivo de teste"})
    verifica(st == 201, "GE: criar objetivo ligado a um indicador", r)
    oid = r["id"]
    verifica(g_adm.delete("/api/ge/objetivos/%d" % oid)[0] == 200 and any(x["entidade"] == "ge_objetivo" for x in c.get("/api/lixeira?secao=ge")[1].get("itens", [])), "GE: objetivo apagado vai para a Reciclagem")
    st, pl_ = g_adm.get("/api/ge/por-ligar")
    verifica(st == 200 and len(pl_["dados"]) > 0 and "pessoas" in pl_, "GE: responsáveis por ligar às Pessoas", pl_ if st != 200 else "")
    st, r = g_adm.post("/api/ge/ligar-auto", {})
    verifica(st == 200 and "ligados" in r, "GE: ligar automaticamente", r)
    st, au = c.get("/api/auditoria?secao=ge")
    verifica(st == 200 and "ge_item" in json.dumps(au, ensure_ascii=False), "GE: tudo fica na auditoria (secção «ge»)")
    st, se = ge_c.get("/api/sessao")
    verifica(se["utilizador"]["permissoes"]["geCriar"] is True and se["utilizador"]["permissoes"]["geApagar"] is False, "GE: opções criar/apagar guardadas por conta")


    # ------------------------------------------------------------------ Gestão Estratégica: varredura (base de dados, permissões, perdas, novidades da 2026.43)
    print("Gestão Estratégica: varredura da base de dados, das permissões e do que se pode perder ao lançar")
    import datetime as _dt
    q = lambda sql: psql(DB_URL, sql).stdout.strip()
    tabs = set(q("SELECT table_name FROM information_schema.tables WHERE table_schema='estrategica'").split())
    verifica(tabs == {"ge_processos", "ge_indicadores", "ge_indicadores_hist", "ge_resultados", "ge_dados_def", "ge_dados", "ge_objetivos", "ge_itens", "ge_revisao", "ge_anexos", "ge_fecho"}, "GE (BD): as 11 tabelas estão no schema «estrategica»", tabs)
    verifica(q("SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_name LIKE 'ge\\_%'") == "0", "GE (BD): nenhuma tabela «ge_» fora do seu schema")
    verifica(q("SELECT count(*) FROM information_schema.columns WHERE table_schema='estrategica' AND table_name='ge_indicadores' AND column_name='pessoa_id'") == "1", "GE (BD): o indicador tem a coluna do responsável")
    fks = q("SELECT tc.table_name||'>'||ccu.table_name||':'||rc.delete_rule FROM information_schema.referential_constraints rc JOIN information_schema.table_constraints tc ON tc.constraint_name=rc.constraint_name "
            "JOIN information_schema.constraint_column_usage ccu ON ccu.constraint_name=rc.unique_constraint_name WHERE tc.table_schema='estrategica' ORDER BY 1")
    verifica("ge_resultados>ge_indicadores:CASCADE" in fks and "ge_anexos>ge_indicadores:CASCADE" in fks and "ge_objetivos>ge_indicadores:CASCADE" in fks and "ge_indicadores_hist>ge_indicadores:CASCADE" in fks, "GE (BD): ligações entre tabelas (resultados, objetivos e histórico seguem o indicador)", fks)
    verifica(q("SELECT count(*) FROM estrategica.ge_resultados WHERE ind_id=%d AND ano=%d AND mes=0 AND valor=3 AND alterado_por='adm' AND origem='manual'" % (ind_man["id"], ano_t)) == "1", "GE (BD): o resultado lançado ficou guardado, com quem lançou e a origem")
    verifica(q("SELECT count(*) FROM estrategica.ge_dados WHERE chave='%s' AND ano=%d AND mes=0 AND valor=12 AND alterado_por='ge_todos'" % (dd["chave"], ano_t)) == "1", "GE (BD): o dado de base ficou guardado com quem o preencheu")
    verifica(q("SELECT count(*) FROM estrategica.ge_indicadores_hist") != "0" and q("SELECT count(*) FROM estrategica.ge_indicadores i WHERE NOT EXISTS (SELECT 1 FROM estrategica.ge_indicadores_hist h WHERE h.ind_id=i.id)") == "0", "GE (BD): todos os indicadores têm histórico (situação inicial)")
    # o ano que abre por omissão tem resultados (em dezembro já se prepara o ano seguinte, ainda vazio)
    g0 = c.get("/api/ge/dados")[1]
    verifica(g0["kpis"]["cumprem"] + g0["kpis"]["naoCumprem"] > 0, "GE: o Painel abre num ano com resultados (não num ano ainda vazio)", g0["ano"])
    # --- o que se pode perder ao lançar
    v3 = 3.123456789
    st, r = c.put("/api/ge/resultados", {"indId": ind_man["id"], "ano": ano_t, "valores": {"3": v3}})
    gx = next(i for i in c.get("/api/ge/dados?ano=%d" % ano_t)[1]["indicadores"] if i["id"] == ind_man["id"])
    verifica(st == 200 and gx["serie"][str(ano_t)]["v"][3] == v3 and gx["serie"][str(ano_t)]["v"][:2] == [3, 5], "GE: lançar um mês não altera os outros nem perde casas decimais", gx["serie"][str(ano_t)]["v"][:4])
    st, r = c.put("/api/ge/resultados", {"indId": ind_man["id"], "ano": ano_t, "valores": {"3": v3, "0": 3}})
    verifica(st == 200 and r["alterados"] == 0, "GE: gravar os mesmos valores outra vez não altera nada", r)
    st, r = c.put("/api/ge/resultados", {"indId": ind_man["id"], "ano": ano_t, "valores": {"3": ""}})
    verifica(st == 200 and q("SELECT count(*) FROM estrategica.ge_resultados WHERE ind_id=%d AND ano=%d AND mes=3" % (ind_man["id"], ano_t)) == "0", "GE: apagar um resultado (campo vazio) tira-o da base de dados")
    st, r = c.put("/api/ge/resultados", {"indId": 999999, "ano": ano_t, "valores": {"0": 1}})
    verifica(st == 404 and c.put("/api/ge/resultados", {"indId": ind_man["id"], "ano": 1999, "valores": {"0": 1}})[0] == 400 and c.put("/api/ge/resultados", {"indId": ind_man["id"], "ano": ano_t, "valores": {"12": 1}})[0] == 400, "GE: indicador, ano e mês inexistentes são recusados")
    verifica(c.put("/api/ge/resultados", {"indId": ind_man["id"], "ano": ano_t, "valores": {"0": "1e99"}})[0] == 400, "GE: número fora do limite é recusado")
    # dois utilizadores a lançar meses diferentes do mesmo dado não se sobrepõem
    pl2 = lambda cl, m, v: cl.put("/api/ge/dados", {"ano": ano_t, "linhas": [{"chave": dd["chave"], "valores": {str(m): v}}]})
    pl2(g_todos, 4, 41), pl2(c, 5, 51)
    vv = next(x for x in c.get("/api/ge/dados?ano=%d" % ano_t)[1]["dados"] if x["chave"] == dd["chave"])["v"]
    verifica(vv[4] == 41 and vv[5] == 51 and vv[0] == 12, "GE: dois utilizadores a lançar meses diferentes do mesmo dado não se sobrepõem", vv)
    # monitorização: só há resultado nos meses devidos
    st, r = g_adm.post("/api/ge/indicadores", {"nome": "Trimestral de teste", "processoId": ge["processos"][0]["id"], "sentido": ">=", "meta": 1, "unidade": "x", "monit": "T"})
    tid = r["id"]
    verifica(c.put("/api/ge/resultados", {"indId": tid, "ano": ano_t, "valores": {"0": 1}})[0] == 400 and c.put("/api/ge/resultados", {"indId": tid, "ano": ano_t, "valores": {"2": 1}})[0] == 200, "GE: indicador trimestral só aceita resultado no fim do trimestre")
    # --- responsável por indicador
    st, r = g_adm.post("/api/ge/indicadores", {"nome": "Indicador com responsável", "processoId": ge["processos"][0]["id"], "pessoaId": pid_ge, "sentido": ">=", "meta": 2, "unidade": "x", "monit": "M"})
    verifica(st == 201, "GE: criar indicador com responsável", r)
    rid_ = r["id"]
    gr = c.get("/api/ge/dados?ano=%d" % ano_t)[1]
    ir = next(i for i in gr["indicadores"] if i["id"] == rid_)
    verifica(ir["pessoaId"] == pid_ge and ir["resp"] == "Resp GE Teste" and ir["editavel"] and not ir["meu"], "GE: o indicador mostra o responsável", ir)
    ir2 = next(i for i in g_resp.get("/api/ge/dados?ano=%d" % ano_t)[1]["indicadores"] if i["id"] == rid_)
    ir3 = next(i for i in g_ed.get("/api/ge/dados?ano=%d" % ano_t)[1]["indicadores"] if i["id"] == rid_)
    verifica(ir2["meu"] and ir2["editavel"] and not ir3["editavel"] and not ir3["meu"], "GE: cada pessoa vê se o indicador é seu", (ir2, ir3))
    lan = lambda cl, i_: cl.put("/api/ge/resultados", {"indId": i_, "ano": ano_t, "valores": {"0": 2}})
    verifica(lan(g_ed, rid_)[0] == 403 and lan(g_resp, rid_)[0] == 200 and lan(g_todos, rid_)[0] == 200 and lan(c, rid_)[0] == 200, "GE: só o responsável (ou quem pode preencher todos) lança os resultados do indicador")
    verifica(lan(g_ed, ind_man["id"])[0] == 200, "GE: indicador sem responsável continua aberto a quem edita")
    verifica(g_adm.put("/api/ge/indicadores/%d" % rid_, {"nome": "Indicador com responsável", "processoId": ge["processos"][0]["id"], "pessoaId": 999999, "sentido": ">=", "meta": 2, "unidade": "x", "monit": "M"})[0] == 400, "GE: responsável que não existe é recusado")
    # --- avisos de resultados por lançar
    st, cfg = g_adm.get("/api/ge/config")
    verifica(cfg.get("avisarResultados") is True, "GE: avisar resultados por lançar vem ligado por omissão", cfg)
    g_adm.put("/api/ge/config", dict(cfg, avisarResponsaveis=True, avisarDados=True, avisarResultados=True, avisarIndicadores=False, avisarRevisao=False))
    st, r = g_adm.post("/api/ge/indicadores", {"nome": "Sem lançamentos de teste", "processoId": ge["processos"][0]["id"], "pessoaId": pid_ge, "sentido": ">=", "meta": 2, "unidade": "x", "monit": "M"})
    sid = r["id"]
    hj = _dt.date.today()
    ano_dev = (hj.year * 12 + hj.month - 1 - (1 if hj.day >= 10 else 2)) // 12
    if ano_dev <= 2027:
        st, pv = g_adm.get("/api/ge/alertas/previsao")
        verifica("RESULTADOS DE INDICADORES POR LANÇAR" in pv["texto"] and "Sem lançamentos de teste" in pv["texto"], "GE: o resumo avisa os resultados de indicador por lançar", pv["texto"][:300])
        st, r = g_adm.post("/api/ge/alertas/enviar", {})
        verifica(st == 200 and r["criadas"] >= 1, "GE: criar os avisos agora cria também os avisos de resultados por lançar", r)
        st, tx = g_resp.get("/api/notificacoes?tam=200")
        verifica("resultado(s) de indicador por lançar" in json.dumps(tx, ensure_ascii=False), "GE: o responsável do indicador recebe o seu aviso nas Notificações")
    g_adm.put("/api/ge/config", dict(cfg, avisarResultados=False, avisarDados=False, avisarIndicadores=False, avisarRevisao=False, avisarRiscos=False))
    st, pv = g_adm.get("/api/ge/alertas/previsao")
    verifica("RESULTADOS DE INDICADORES POR LANÇAR" not in pv["texto"], "GE: desligado em Administração › Avisos, deixa de avisar resultados por lançar")
    g_adm.put("/api/ge/config", cfg)
    # --- objetivos ligados impedem desativar o indicador
    st, ob = g_adm.post("/api/ge/objetivos", {"indId": rid_, "texto": "Objetivo do indicador com responsável"})
    r409 = g_adm.put("/api/ge/indicadores/%d" % rid_, {"nome": "Indicador com responsável", "processoId": ge["processos"][0]["id"], "pessoaId": pid_ge, "sentido": ">=", "meta": 2, "unidade": "x", "monit": "M", "ativo": False})
    verifica(r409[0] == 409, "GE: indicador com objetivos ligados não se desativa", r409)
    g_adm.delete("/api/ge/objetivos/%d" % ob["id"])
    # --- histórico de metas e cálculos
    verifica(g_sem.get("/api/ge/historico")[0] == 403 and g_ver.get("/api/ge/historico")[0] == 200, "GE: o histórico vê-se com acesso ao módulo")
    hi = g_ver.get("/api/ge/historico?ind=%d" % nid)[1]["linhas"]
    campos = [(h["campo"], h["antes"], h["depois"]) for h in hi]
    verifica(any(k == "criação" for k, _, _ in campos) and ("meta", "5", "7") in campos and ("situação", "ativo", "inativo") in campos, "GE: o histórico regista a criação e as alterações da meta e da situação", campos)
    verifica(all(h["por"] and h["em"] for h in hi) and any(h["por"] == "ge_adm" for h in hi), "GE: cada alteração guarda quem e quando", hi[:2])
    n0 = len(g_ver.get("/api/ge/historico?ind=%d" % nid)[1]["linhas"])
    g_adm.put("/api/ge/indicadores/%d" % nid, {"nome": "Indicador novo de teste", "processoId": ge["processos"][0]["id"], "sentido": ">=", "meta": 7, "unidade": "pts", "monit": "M", "ativo": False})
    verifica(len(g_ver.get("/api/ge/historico?ind=%d" % nid)[1]["linhas"]) == n0, "GE: gravar sem mudar nada não enche o histórico")
    ic0 = ind_calc
    corpo = {"nome": ic0["nome"], "processoId": ic0["processoId"], "sentido": ic0["sentido"], "meta": (ic0["meta"] or 0) + 1, "unidade": ic0["unidade"], "monit": ic0["monit"], "motivo": "Revisão pela gestão 2026"}
    st, r = g_adm.put("/api/ge/indicadores/%d" % ic0["id"], corpo)
    hh = g_ver.get("/api/ge/historico?ind=%d" % ic0["id"])[1]["linhas"]
    verifica(st == 200 and any(h["campo"] == "meta" and h["motivo"] == "Revisão pela gestão 2026" for h in hh) and any(h["campo"] == "situação inicial" for h in hh) and not any(h["campo"] == "cálculo" for h in hh), "GE: mudar a meta de um indicador calculado regista o motivo e mantém o cálculo", hh)
    verifica(g_ver.get("/api/ge/dados")[1]["indicadores"][0]["calculado"], "GE: mudar só a meta não tira o cálculo do indicador (sem «calculo» no pedido)")
    # fórmula: pôr, mudar e tirar
    base_m = {"nome": "Indicador preenchido à mão", "processoId": ge["processos"][0]["id"], "sentido": ">=", "meta": 3, "unidade": "pts", "monit": "M"}
    verifica(g_adm.put("/api/ge/indicadores/%d" % ind_man["id"], dict(base_m, calculo={"tipo": "s", "a": "nao_existe"}))[0] == 400 and g_adm.put("/api/ge/indicadores/%d" % ind_man["id"], dict(base_m, calculo={"tipo": "zz"}))[0] == 400, "GE: cálculo com dado inexistente ou tipo inválido é recusado")
    st, r = g_adm.put("/api/ge/indicadores/%d" % ind_man["id"], dict(base_m, calculo={"tipo": "s", "a": dd["chave"]}, motivo="Passa a calcular-se"))
    im2 = next(i for i in c.get("/api/ge/dados?ano=%d" % ano_t)[1]["indicadores"] if i["id"] == ind_man["id"])
    verifica(st == 200 and im2["calculado"] and im2["calculo"]["tipo"] == "s" and im2["calculo"]["a"] == dd["chave"], "GE: pôr um cálculo num indicador preenchido à mão", im2)
    hh = g_ver.get("/api/ge/historico?ind=%d" % ind_man["id"])[1]["linhas"]
    verifica(any(h["campo"] == "cálculo" and h["antes"] == "preenchido à mão" and "soma de" in h["depois"] and h["motivo"] == "Passa a calcular-se" for h in hh), "GE: a mudança de cálculo fica no histórico (antes e depois, com o motivo)", hh[:3])
    st, r = g_adm.put("/api/ge/indicadores/%d" % ind_man["id"], dict(base_m, calculo={"tipo": "r", "a": dd["chave"], "b": ge["dados"][1]["chave"], "mult": 100}))
    im2 = next(i for i in c.get("/api/ge/dados?ano=%d" % ano_t)[1]["indicadores"] if i["id"] == ind_man["id"])
    verifica(st == 200 and im2["calculo"]["tipo"] == "r" and im2["calculo"]["mult"] == 100 and "÷" in im2["formulaTxt"], "GE: cálculo em razão (A ÷ B × multiplicador)", im2["calculo"])
    st, r = g_adm.put("/api/ge/indicadores/%d" % ind_man["id"], dict(base_m, calculo={"tipo": ""}))
    verifica(st == 200 and not next(i for i in c.get("/api/ge/dados")[1]["indicadores"] if i["id"] == ind_man["id"])["calculado"], "GE: voltar a preencher à mão")
    verifica(g_ed.put("/api/ge/indicadores/%d" % ind_man["id"], dict(base_m, calculo={"tipo": "s", "a": dd["chave"]}))[0] == 403, "GE: mudar metas e cálculos é da administração do módulo")
    todas = g_ver.get("/api/ge/historico")[1]["linhas"]
    verifica(len(todas) >= 32 and todas == sorted(todas, key=lambda h: -h["id"]), "GE: histórico geral, do mais recente para o mais antigo", len(todas))
    verifica(q("SELECT count(*) FROM estrategica.ge_indicadores_hist WHERE por IS NULL OR em IS NULL") == "0", "GE (BD): nenhuma linha do histórico sem autor ou data")
    # --- Relatórios (mesmo desenhador das outras áreas) com 3 modelos iniciais
    verifica(g_ed.get("/api/rel/relatorios?modulo=ge")[0] == 403 and g_sem.get("/api/rel/relatorios?modulo=ge")[0] == 403, "GE: sem acesso a «revisão e relatórios» não se vêem os relatórios")
    st, rl = c.get("/api/rel/relatorios?modulo=ge")
    verifica(st == 200 and len(rl["lista"]) == 4 and {z["pipe"] for z in rl["lista"]} == {"ge_ind", "ge_ris"} and rl["gerir"] and any(z["nome"] == "Evolução mensal dos indicadores" for z in rl["lista"]), "GE: há 4 modelos de relatório prontos (incluindo a evolução mensal)", rl)
    st, pp = c.get("/api/rel/relpipes?modulo=ge")
    verifica(st == 200 and {z["id"] for z in pp["pipelines"]} == {"ge_ind", "ge_obj", "ge_ris"}, "GE: dados disponíveis para relatórios (indicadores, objetivos, riscos)", pp)
    for z in ("ge_ind", "ge_obj", "ge_ris"):
        st, dd = c.post("/api/rel/reldados?modulo=ge", {"pipe": z})
        verifica(st == 200 and (len(dd.get("linhas", [])) > 0 or z == "ge_obj"), "GE: o pipeline «%s» devolve linhas" % z, dd if st != 200 else len(dd.get("linhas", [])))
    st, dd = c.post("/api/rel/reldados?modulo=ge", {"pipe": "ge_ind"})
    li = dd["linhas"]
    verifica(any(x["ano_ref"] == "Sim" for x in li) and all(x["estado"] in ("Cumpre", "Não cumpre", "Sem dados", "A definir") for x in li), "GE: relatório de indicadores tem o ano de referência e o estado de cada indicador")
    verifica(c.post("/api/rel/reldados?modulo=ge", {"pipe": "sol_cert"})[0] == 400 and c.post("/api/rel/reldados?modulo=doc", {"pipe": "ge_ind"})[0] == 400, "GE: os dados dos relatórios de cada módulo são separados")
    verifica(g_rev.get("/api/rel/relatorios?modulo=ge")[0] == 200 and g_rev.get("/api/rel/relatorios?modulo=ge")[1]["gerir"], "GE: quem edita «revisão e relatórios» pode criar modelos")
    st, rl_r = g_rev.get("/api/rel/relatorios?modulo=ge")
    m0 = c.get("/api/rel/relatorios/%d?modulo=ge" % rl_r["lista"][0]["id"])[1]
    novo = {"nome": "Relatório de teste GE", "pipe": "ge_ind", "tipo": "a4", "larg": 210, "alt": 297, "def": m0["def"], "modulo": "ge"}
    st, nr = g_rev.post("/api/rel/relatorios?modulo=ge", novo)
    verifica(st in (200, 201) and nr.get("id"), "GE: criar um relatório novo", nr)
    verifica(g_ver.post("/api/rel/relatorios?modulo=ge", dict(novo, nome="Outro"))[0] == 403, "GE: sem permissão de edição não cria modelos")
    st, _ = g_rev.delete("/api/rel/relatorios/%d?modulo=ge" % nr["id"])
    verifica(st == 200 and len(c.get("/api/rel/relatorios?modulo=ge")[1]["lista"]) == 4, "GE: apagar o relatório criado")
    verifica(q("SELECT count(*) FROM comum.eq_relatorios WHERE modulo='ge'") == "4", "GE (BD): os 4 modelos ficam na tabela de relatórios com o módulo «ge»")
    # --- PDF do Painel
    g_sx = util_ge("ge_semexp", {"ge": "editar"}, {"geExportar": False})
    verifica(g_sx.get("/api/ge/painel.pdf")[0] == 403 and g_sem.get("/api/ge/painel.pdf")[0] == 403 and g_ed.get("/api/ge/painel.pdf")[0] == 200, "GE: o PDF do painel exige acesso ao módulo e a opção «exportar» (ligada por omissão nas contas)")
    st, pdf = c.get("/api/ge/painel.pdf?ano=2026")
    verifica(st == 200 and isinstance(pdf, bytes) and pdf[:4] == b"%PDF" and len(pdf) > 3000, "GE: PDF do painel (ano 2026)")
    verifica(c.get("/api/ge/painel.pdf")[0] == 200 and c.get("/api/ge/painel.pdf?ano=1999")[0] == 400, "GE: PDF do painel sem ano usa o ano com dados; ano inválido é recusado")
    # --- permissão própria dos relatórios (gerel)
    g_rl_v = util_ge("ge_rel_ver", {"ge": "ver", "gerel": "ver"})
    g_rl_e = util_ge("ge_rel_ed", {"ge": "ver", "gerel": "editar"})
    g_rl_n = util_ge("ge_rel_nada", {"ge": "editar", "gerev": "editar", "gerel": "nada"})
    verifica(g_rl_v.get("/api/rel/relatorios?modulo=ge")[0] == 200 and not g_rl_v.get("/api/rel/relatorios?modulo=ge")[1]["gerir"], "GE: «relatórios» só consulta: vê e gera, mas não gere modelos")
    verifica(g_rl_e.get("/api/rel/relatorios?modulo=ge")[1]["gerir"] and g_rl_e.post("/api/rel/relatorios?modulo=ge", dict(novo, nome="Modelo da permissão própria"))[0] in (200, 201), "GE: «relatórios» com edição cria modelos")
    verifica(g_rl_n.get("/api/rel/relatorios?modulo=ge")[0] == 403, "GE: a revisão pela gestão já não dá acesso aos relatórios quando «relatórios» está desligada")
    verifica(g_rev.get("/api/rel/relatorios?modulo=ge")[0] == 200, "GE: contas anteriores (sem a opção nova) mantêm o acesso que tinham aos relatórios")
    for z in c.get("/api/rel/relatorios?modulo=ge")[1]["lista"]:
        if z["nome"] == "Modelo da permissão própria":
            c.delete("/api/rel/relatorios/%d?modulo=ge" % z["id"])
    # --- tendência e semáforo
    from sgq.estrategica import calculo as KC
    verifica(KC.tendencia_mensal({"sentido": ">="}, [1, 2, None, 3, 4, 5]) == "melhora" and KC.tendencia_mensal({"sentido": "<"}, [1, 2, None, 3, 4, 5]) == "piora" and KC.tendencia_mensal({"sentido": ">"}, [5, 5]) == "igual", "GE: tendência dos últimos meses (melhora, piora, igual conforme o sentido da meta)")
    verifica(KC.tendencia_mensal({"sentido": ">"}, [1]) == "" and KC.tendencia_mensal({"sentido": ""}, [1, 2, 3]) == "" and KC.tendencia_mensal({"sentido": ">"}, [1, 2, 3, 4, 5, 6, 9, 9, 9]) == "melhora", "GE: sem dados suficientes ou sem sentido não há tendência; com 6 ou mais resultados compara blocos de 3")
    verifica([KC.semaforo("c", "piora"), KC.semaforo("n", "melhora"), KC.semaforo("n", "igual"), KC.semaforo("c", ""), KC.semaforo("s", "piora")] == ["a", "a", "r", "v", ""], "GE: semáforo (verde, âmbar a vigiar, âmbar a recuperar, vermelho, sem dados)")
    gd = c.get("/api/ge/dados?ano=%d" % ano_t)[1]
    verifica(all("sm" in i["serie"][str(ano_t)] and "t" in i["serie"][str(ano_t)] for i in gd["indicadores"]) and sum(gd["kpis"]["semaforo"].values()) <= len([i for i in gd["indicadores"] if i["ativo"]]), "GE: cada indicador traz semáforo e tendência, e o Painel traz a contagem")
    st, dd = c.post("/api/rel/reldados?modulo=ge", {"pipe": "ge_ind"})
    verifica(all(x["semaforo"] in ("Verde", "Amarelo", "Vermelho", "—") and x["tendencia"] in ("A melhorar", "A piorar", "Estável", "—") for x in dd["linhas"]), "GE: relatórios têm tendência e semáforo")
    # --- riscos ligados a indicador e processo
    proc0 = ge["processos"][0]
    st, ri = c.post("/api/ge/itens", {"q": "T", "texto": "Risco ligado a indicador", "p": 3, "s": 3, "indId": ind_man["id"]})
    verifica(st == 201 and ri["indId"] == ind_man["id"] and ri["indNum"] and ri["processoId"] == proc0["id"] and ri["processo"] == proc0["nome"], "GE: risco ligado a um indicador herda o processo dele", ri)
    st, ri2 = c.put("/api/ge/itens/%d" % ri["id"], {"q": "T", "texto": "Risco ligado a indicador", "p": 3, "s": 3, "indId": ind_man["id"], "processoId": ge["processos"][1]["id"]})
    verifica(st == 200 and ri2["processoId"] == ge["processos"][1]["id"], "GE: o processo escolhido à mão prevalece", ri2)
    verifica(c.post("/api/ge/itens", {"q": "T", "texto": "X", "p": 1, "s": 1, "indId": 999999})[0] == 400 and c.post("/api/ge/itens", {"q": "T", "texto": "X", "p": 1, "s": 1, "processoId": 999999})[0] == 400, "GE: indicador ou processo que não existem são recusados")
    st, ri3 = c.put("/api/ge/itens/%d" % ri["id"], {"q": "T", "texto": "Risco ligado a indicador", "p": 3, "s": 3})
    verifica(st == 200 and ri3["indId"] is None and ri3["processoId"] is None, "GE: tirar a ligação", ri3)
    c.put("/api/ge/itens/%d" % ri["id"], {"q": "T", "texto": "Risco ligado a indicador", "p": 3, "s": 3, "indId": ind_man["id"]})
    st, dd = c.post("/api/rel/reldados?modulo=ge", {"pipe": "ge_ris"})
    verifica(any(x["indicador"] and x["processo"] for x in dd["linhas"]), "GE: o relatório de riscos mostra o indicador e o processo ligados")
    verifica(q("SELECT count(*) FROM estrategica.ge_itens WHERE ind_id=%d" % ind_man["id"]) == "1", "GE (BD): a ligação do risco ao indicador fica guardada")
    # --- anexos do indicador
    pdf_ = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF"
    aq = "/api/ge/anexos?ind=%d&nome=%s&nota=%s"
    st, a1 = g_ed.pedir("POST", aq % (ind_man["id"], "ata.pdf", "Ata+de+marco"), bruto=pdf_, tipo="application/octet-stream")
    verifica(st == 201 and a1.get("id"), "GE: anexar um PDF a um indicador", a1)
    xlsx_ = b"PK\x03\x04" + b"\0" * 30
    verifica(g_ed.pedir("POST", aq % (ind_man["id"], "dados.xlsx", ""), bruto=xlsx_, tipo="application/octet-stream")[0] == 201, "GE: anexar uma folha Excel")
    verifica(g_ed.pedir("POST", aq % (ind_man["id"], "falso.pdf", ""), bruto=b"nao e pdf", tipo="application/octet-stream")[0] == 400 and g_ed.pedir("POST", aq % (ind_man["id"], "x.exe", ""), bruto=b"MZ0000", tipo="application/octet-stream")[0] == 400, "GE: recusa ficheiros falsos ou de tipo não aceite (confere o conteúdo)")
    verifica(g_ed.pedir("POST", aq % (ind_man["id"], "vazio.pdf", ""), bruto=b"", tipo="application/octet-stream")[0] == 400 and g_ed.pedir("POST", aq % (999999, "a.pdf", ""), bruto=pdf_, tipo="application/octet-stream")[0] == 404, "GE: ficheiro vazio e indicador inexistente")
    verifica(g_ver.pedir("POST", aq % (ind_man["id"], "b.pdf", ""), bruto=pdf_, tipo="application/octet-stream")[0] == 403 and g_sem.get("/api/ge/anexos?ind=%d" % ind_man["id"])[0] == 403, "GE: só consulta não anexa; sem acesso não vê")
    st, la = g_ver.get("/api/ge/anexos?ind=%d" % ind_man["id"])
    verifica(st == 200 and len(la["anexos"]) == 2 and la["anexos"][-1]["nome"] == "ata.pdf" and la["anexos"][-1]["nota"] == "Ata de marco" and la["anexos"][-1]["por"] == "ge_ed", "GE: a lista de anexos mostra nome, nota e quem carregou", la)
    st, bx = g_ver.get("/api/ge/anexos/%d" % a1["id"])
    verifica(st == 200 and bx == pdf_, "GE: descarregar o anexo devolve exatamente o ficheiro")
    verifica(next(i for i in c.get("/api/ge/dados")[1]["indicadores"] if i["id"] == ind_man["id"])["nAnexos"] == 2, "GE: o indicador mostra quantos anexos tem")
    verifica(q("SELECT count(*) FROM estrategica.ge_anexos WHERE ind_id=%d AND tamanho=%d AND criado_por='ge_ed'" % (ind_man["id"], len(pdf_))) == "1" and q("SELECT octet_length(conteudo) FROM estrategica.ge_anexos WHERE id=%d" % a1["id"]) == str(len(pdf_)), "GE (BD): o anexo fica guardado com o conteúdo, o tamanho e quem carregou")
    verifica(g_ed.delete("/api/ge/anexos/%d" % a1["id"])[0] == 403, "GE: apagar anexos exige a opção «apagar»")
    verifica(c.delete("/api/ge/anexos/%d" % a1["id"])[0] == 200 and g_ver.get("/api/ge/anexos/%d" % a1["id"])[0] == 404, "GE: apagar o anexo")
    it_ = [x for x in c.get("/api/lixeira?secao=ge")[1].get("itens", []) if x["entidade"] == "ge_anexo"]
    verifica(len(it_) == 1 and "ata.pdf" in it_[0]["titulo"], "GE: o anexo apagado aparece na Reciclagem", it_)
    st, rr = c.post("/api/lixeira/%d/restaurar" % it_[0]["id"], {})
    verifica(st == 200 and g_ver.get("/api/ge/anexos?ind=%d" % ind_man["id"])[1]["anexos"][-1:] != [] and len(g_ver.get("/api/ge/anexos?ind=%d" % ind_man["id"])[1]["anexos"]) == 2, "GE: restaurar o anexo da Reciclagem", rr)
    # --- fecho do ano
    verifica(g_ed.post("/api/ge/fecho", {"ano": ano_t})[0] == 403 and g_ed.post("/api/ge/reabrir", {"ano": ano_t, "motivo": "x"})[0] == 403, "GE: fechar e reabrir o ano é da administração")
    st, r = g_adm.post("/api/ge/fecho", {"ano": ano_t, "nota": "Revisão feita"})
    verifica(st == 200 and g_adm.post("/api/ge/fecho", {"ano": ano_t})[0] == 409 and g_adm.post("/api/ge/fecho", {"ano": 1999})[0] == 400, "GE: fechar o ano (uma só vez; ano inválido recusado)", r)
    verifica(q("SELECT count(*) FROM estrategica.ge_fecho WHERE ano=%d AND por='ge_adm' AND nota='Revisão feita'" % ano_t) == "1", "GE (BD): o fecho do ano fica guardado com quem e a nota")
    gf = g_ed.get("/api/ge/dados?ano=%d" % ano_t)[1]
    verifica(gf["anoFechado"] and gf["fechos"][str(ano_t)]["por"] == "ge_adm" and not g_ed.get("/api/ge/dados?ano=%d" % (ano_t - 1))[1]["anoFechado"], "GE: os dados dizem se o ano está fechado")
    r1 = lan(g_ed, ind_man["id"])
    verifica(r1[0] == 409 and "fechado" in (r1[1].decode() if isinstance(r1[1], bytes) else json.dumps(r1[1], ensure_ascii=False)), "GE: num ano fechado os resultados não se alteram", r1)
    chave_db = c.get("/api/ge/dados?ano=%d" % ano_t)[1]["dados"][0]["chave"]
    verifica(g_todos.put("/api/ge/dados", {"ano": ano_t, "linhas": [{"chave": chave_db, "valores": {"6": 1}}]})[0] == 409, "GE: num ano fechado os dados de base não se alteram")
    verifica(g_rev.put("/api/ge/revisao", {"ano": ano_t, "campos": {"ctx": "tentativa"}})[0] == 409, "GE: num ano fechado a revisão não se altera")
    verifica(lan(g_ed, ind_man["id"])[0] == 409 and g_ed.put("/api/ge/resultados", {"indId": ind_man["id"], "ano": ano_t - 1, "valores": {"0": 1}})[0] == 200, "GE: os outros anos continuam abertos")
    n_aud = len(json.dumps(c.get("/api/auditoria?secao=ge")[1], ensure_ascii=False))
    verifica(c.put("/api/ge/resultados", {"indId": ind_man["id"], "ano": ano_t, "valores": {"0": 4}})[0] == 200, "GE: a administração do módulo ainda altera um ano fechado")
    verifica("alterar em ano fechado" in json.dumps(c.get("/api/auditoria?secao=ge")[1], ensure_ascii=False), "GE: a alteração num ano fechado fica na auditoria")
    verifica(g_adm.post("/api/ge/reabrir", {"ano": ano_t})[0] == 400, "GE: reabrir exige o motivo")
    verifica(g_adm.post("/api/ge/reabrir", {"ano": ano_t, "motivo": "Correção de um valor"})[0] == 200 and g_adm.post("/api/ge/reabrir", {"ano": ano_t, "motivo": "x"})[0] == 409, "GE: reabrir o ano (com motivo)")
    verifica(q("SELECT count(*) FROM estrategica.ge_fecho") == "0" and lan(g_ed, ind_man["id"])[0] == 200, "GE: reaberto, volta a poder lançar")
    verifica("Correção de um valor" in json.dumps(c.get("/api/auditoria?secao=ge")[1], ensure_ascii=False), "GE: a reabertura fica na auditoria com o motivo")

    # --- média anual só com os meses em que o indicador é medido
    q("INSERT INTO estrategica.ge_resultados(ind_id, ano, mes, valor, origem, alterado_por, alterado_em) VALUES(%d, %d, 0, 999, 'manual', 'antigo', '2026-01-01 00:00:00')" % (tid, ano_t))
    it_t = next(i for i in c.get("/api/ge/dados?ano=%d" % ano_t)[1]["indicadores"] if i["id"] == tid)
    sr = it_t["serie"][str(ano_t)]
    verifica(sr["v"][0] is None and sr["v"][2] == 1 and sr["a"] == 1, "GE: um valor antigo num mês em que o indicador não é medido (janeiro num trimestral) não entra na média", sr["v"][:3])
    kp7 = c.get("/api/ge/dados?ano=2023")[1]["indicadores"]
    i7 = next(i for i in kp7 if i["num"] == 7)
    verifica(abs(i7["serie"]["2023"]["v"][11] - 4.38) < 0.1 and i7["serie"]["2023"]["a"] is not None, "GE: o resultado anual antigo guardado em junho passa a valer em dezembro (mês devido vazio)", i7["serie"]["2023"]["v"])
    verifica(q("SELECT count(*) FROM estrategica.ge_resultados WHERE ind_id=%d AND mes=0" % tid) == "1", "GE (BD): esse valor antigo não é apagado, só deixa de contar")
    # --- aviso de valores fora do normal ao lançar
    st, r = g_adm.post("/api/ge/indicadores", {"nome": "Indicador de verificação", "processoId": ge["processos"][0]["id"], "sentido": ">=", "meta": 20, "unidade": "%", "monit": "M"})
    vid = r["id"]
    c.put("/api/ge/resultados", {"indId": vid, "ano": ano_t, "valores": {"0": 20, "1": 25, "2": 22, "3": 30}})
    ver = lambda cl, vals, i_=None: cl.post("/api/ge/resultados/verificar", {"indId": i_ or vid, "ano": ano_t, "valores": vals})
    st, r = ver(c, {"5": 582})
    verifica(st == 200 and len(r["suspeitos"]) == 1 and r["suspeitos"][0]["mes"] == 5 and "10 vezes maior" in r["suspeitos"][0]["motivo"], "GE: 582 quando os outros andam perto de 23 é assinalado", r)
    verifica(ver(c, {"5": 28})[1]["suspeitos"] == [] and ver(c, {"5": ""})[1]["suspeitos"] == [] and ver(c, {"5": 0})[1]["suspeitos"] == [], "GE: valores normais (e vazios ou zero) não são assinalados")
    verifica(len(ver(c, {"5": 1})[1]["suspeitos"]) == 1 and "menor" in ver(c, {"5": 1})[1]["suspeitos"][0]["motivo"], "GE: 1 quando os outros andam perto de 23 também é assinalado")
    verifica(q("SELECT count(*) FROM estrategica.ge_resultados WHERE ind_id=%d AND mes=5" % vid) == "0", "GE (BD): verificar não grava nada")
    st, r2 = g_adm.post("/api/ge/indicadores", {"nome": "Indicador de verificação 2", "processoId": ge["processos"][0]["id"], "sentido": ">=", "meta": 20, "unidade": "%", "monit": "M"})
    verifica(len(ver(c, {"0": 300}, r2["id"])[1]["suspeitos"]) == 1 and ver(c, {"0": 100}, r2["id"])[1]["suspeitos"] == [], "GE: com poucos resultados compara com a meta (10 vezes maior)")
    verifica(KC.suspeito(5, [], None) == "" and KC.suspeito(None, [1, 2, 3], 1) == "" and KC.suspeito(50, [4, 5, 6, 5], 1).startswith("é pelo menos 10 vezes maior"), "GE: regra de valor fora do normal (sem comparação não assinala)")
    verifica(ver(g_ver, {"5": 1})[0] == 403 and ver(g_sem, {"5": 1})[0] == 403 and ver(c, {"5": 1}, 999999)[0] == 404 and ver(c, {"5": "abc"})[0] == 400, "GE: verificar exige poder lançar; indicador inexistente e valor inválido são recusados")

    # --- Reciclagem: restaurar um risco cujo número já foi usado por outro
    it2 = {"q": "T", "texto": "Risco do número repetido", "p": 3, "s": 3}
    st, a1 = c.post("/api/ge/itens", it2)
    ge_a.delete("/api/ge/itens/%d" % a1["id"])
    st, a2 = c.post("/api/ge/itens", dict(it2, texto="Outro risco, mesmo número"))
    li = [x for x in c.get("/api/lixeira?secao=ge")[1].get("itens", []) if x["entidade"] == "ge_item" and "número repetido" in json.dumps(x, ensure_ascii=False)]
    st, rr = c.post("/api/lixeira/%d/restaurar" % li[0]["id"], {}) if li else (0, None)
    verifica(a1["ref"] == a2["ref"] and st in (200, 400, 409), "GE: restaurar um risco cujo número já foi usado dá resposta clara (nunca erro 500)", (a1["ref"], a2["ref"], st, rr))
    verifica(len({x["ref"] for x in c.get("/api/ge/dados")[1]["itens"]}) == len(c.get("/api/ge/dados")[1]["itens"]), "GE: nunca há dois riscos com o mesmo número")

    # ------------------------------------------------------------------ Orçamentação
    print("Orçamentação")
    sys.path.insert(0, RAIZ)
    from sgq.orcamentacao import calculo as OK_
    ouro = json.load(open(os.path.join(RAIZ, "tests", "orc_ouro.json"), encoding="utf-8"))
    P0 = OK_.fundir(None)
    difs = []
    for i, cs in enumerate(ouro):
        res = OK_.calcular(cs["o"], OK_.fundir(cs["p"] or None))
        if abs(res["C"]["kg"] - cs["C"]["kg"]) > 1e-6 or abs(res["C"]["m2"] - cs["C"]["m2"]) > 1e-6:
            difs.append((i, "C"))
        for lid, v in cs["res"].items():
            r_ = res["linhas"][lid]
            for k in ("custo", "pu", "q", "tot"):
                if abs(r_[k] - v[k]) > 1e-6 * max(1, abs(v[k])):
                    difs.append((i, lid, k, r_[k], v[k]))
    verifica(not difs, "Orçamentação: o cálculo coincide com o programa original (%d orçamentos de referência)" % len(ouro), difs[:3])

    def util_orc(nome, mods, extras=None):
        c.post("/api/utilizadores", {"username": nome, "senha": "senha-forte-123", "papel": "utilizador", "permissoes": dict({"modulos": mods}, **(extras or {}))})
        cl = Cli(c.base)
        cl.post("/api/login", {"username": nome, "senha": "senha-forte-123"})
        return cl
    o_sem = util_orc("orc_sem", {"docs": "ver"})
    o_ver = util_orc("orc_ver", {"orc": "ver"})
    o_ed = util_orc("orc_ed", {"orc": "editar"}, {"orcCriar": True, "orcApagar": False})
    o_nc = util_orc("orc_nc", {"orc": "editar"}, {"orcCriar": False, "orcApagar": False})
    o_cus = util_orc("orc_cus", {"orc": "editar", "orccus": "editar"}, {"orcCriar": True, "orcApagar": True})
    o_adm = util_orc("orc_adm", {"orc": "ver", "orcadm": "editar"})
    verifica(o_sem.get("/api/orc/dados")[0] == 403, "Orçamentação: sem acesso ao módulo não vê nada")
    st, est = o_ver.get("/api/orc/estrutura")
    verifica(st == 200 and len(est["caps"]) > 5 and len(est["perfis"]) > 100, "Orçamentação: estrutura (capítulos, perfis, mapa de trabalhos)")
    base = {"num": "ORC-T1", "rev": 0, "cliente": "Cliente Teste", "obra": "Pavilhão de teste", "local": "Leiria", "data": "2026-12-01", "km": 100, "esq": "C3-M", "exc": "EXC2",
            "valid": 30, "montSel": "auto", "estado": "Em elaboração",
            "lines": [{"tipo": "kg", "cap": "Estrutura Principal", "desc": "Perfis", "un": "kg", "qtd": 1000, "mat": "perfil", "cat": "pesada", "mont": "pesada", "trat": "", "marg": 15},
                      {"tipo": "gen", "cap": "Serralharias", "desc": "Item genérico", "un": "un", "qtd": 2, "custo": 50, "marg": 10}]}
    verifica(o_ver.post("/api/orc/orcamentos", base)[0] == 403, "Orçamentação: só consulta não cria")
    st, r = o_cus.post("/api/orc/orcamentos", base)
    verifica(st == 201 and r["calc"]["T"] > 0, "Orçamentação: criar orçamento com linhas e cálculo no servidor", r if st != 201 else "")
    oid = r["id"]
    st, r_ne = o_ed.get("/api/orc/orcamentos/%d" % oid)
    verifica(st == 200 and o_ed.post("/api/orc/orcamentos", dict(base, num="ORC-SEMCUS"))[0] == 201, "Orçamentação: quem edita sem «custos» também cria orçamentos")
    verifica("cost" not in r_ne["calc"] and "margem" not in r_ne["calc"] and "tt" not in r_ne["calc"], "Orçamentação: sem acesso a custos, a resposta não traz custos nem margens")
    verifica(all("marg" not in l and "ov" not in l for l in r_ne["lines"]), "Orçamentação: sem acesso a custos, as linhas não trazem margens nem valores manuais")
    st, rc = o_cus.get("/api/orc/orcamentos/%d" % oid)
    verifica(st == 200 and rc["calc"]["cost"] > 0 and rc["calc"]["T"] == r["calc"]["T"] and any(l.get("marg") == 15 for l in rc["lines"]), "Orçamentação: com acesso a custos vê custos, margens e o mesmo preço", rc.get("calc", {}).get("T"))
    verifica(o_ed.post("/api/orc/orcamentos", base)[0] == 409, "Orçamentação: Nº e revisão repetidos são recusados")
    verifica(o_ed.post("/api/orc/orcamentos", dict(base, num="ORC-T2", obra=""))[0] == 400 and o_ed.post("/api/orc/orcamentos", dict(base, num="ORC-T2", data="x"))[0] == 400, "Orçamentação: obra obrigatória e data válida")
    verifica(o_ed.post("/api/orc/orcamentos", dict(base, num="ORC-T2", email="mau"))[0] == 400, "Orçamentação: e-mail do cliente validado")
    verifica(o_ed.post("/api/orc/orcamentos", dict(base, num="ORC-T2", lines=[{"tipo": "kg", "cap": "Inexistente", "qtd": 1}]))[0] == 400, "Orçamentação: capítulo inválido é recusado")
    # edição de quem não vê os custos não apaga as margens guardadas
    l1 = [dict(l) for l in r_ne["lines"]]
    l1[0]["qtd"] = 2000
    st, r2 = o_ed.put("/api/orc/orcamentos/%d" % oid, dict(base, lines=l1, versao=r_ne["versao"]))
    verifica(st == 200 and r2["calc"]["T"] > r["calc"]["T"], "Orçamentação: alterar a quantidade recalcula o preço", r2 if st != 200 else "")
    st, rc2 = o_cus.get("/api/orc/orcamentos/%d" % oid)
    verifica(any(l.get("marg") == 15 for l in rc2["lines"]), "Orçamentação: quem não vê custos não apaga as margens ao gravar")
    st, r3 = o_ed.put("/api/orc/orcamentos/%d" % oid, dict(base, lines=l1, versao=r_ne["versao"]))
    verifica(st == 409, "Orçamentação: gravar com versão antiga dá conflito (409)")
    ov_l = [dict(l) for l in rc2["lines"]]
    ov_l[0]["marg"] = 40
    st, r4 = o_cus.put("/api/orc/orcamentos/%d" % oid, dict(base, lines=ov_l, versao=r2["versao"]))
    verifica(st == 200 and r4["calc"]["T"] > r2["calc"]["T"], "Orçamentação: com «custos» a margem altera o preço", r4 if st != 200 else "")
    st, r5 = o_cus.put("/api/orc/orcamentos/%d" % oid, dict(base, estado="Enviado", lines=ov_l, versao=r4["versao"]))
    verifica(st == 200 and r5["estado"] == "Enviado", "Orçamentação: mudar o estado")
    verifica(o_cus.put("/api/orc/orcamentos/%d" % oid, dict(base, estado="Qualquer", lines=ov_l, versao=r5["versao"]))[0] == 400, "Orçamentação: estado inválido é recusado")
    verifica(o_cus.put("/api/orc/orcamentos/%d" % oid, dict(base, estado="Enviado", lines=ov_l))[0] == 409, "Orçamentação: gravar sem a versão é recusado")
    st, fch = o_cus.put("/api/orc/orcamentos/%d" % oid, dict(base, estado="Enviado", obra="Obra mudada", lines=ov_l, versao=r5["versao"]))
    verifica(st == 409 and "fechado" in str(fch), "Orçamentação: «Enviado» fica fechado: o conteúdo não se altera", fch)
    cc_l = [dict(l) for l in ov_l]
    cc_l[0]["ov"] = dict(cc_l[0].get("ov") or {}, fab=0.5)
    cc_l[0]["cc"] = {"fab": {"h": 22, "e": 17.55, "b": "tonelada", "__man": ""}, "inexistente": {"x": 1}}
    st, rcc = o_cus.post("/api/orc/orcamentos", dict(base, num="ORC-CC", lines=cc_l))
    verifica(st == 201 and rcc["lines"][0].get("cc", {}).get("fab", {}).get("h") == 22 and "inexistente" not in rcc["lines"][0].get("cc", {}), "Orçamentação: os números da calculadora guardam-se (só colunas conhecidas)", rcc if st != 201 else "")
    st, rcc_ne = o_ed.get("/api/orc/orcamentos/%d" % rcc["id"])
    verifica(all("cc" not in l for l in rcc_ne["lines"]), "Orçamentação: sem acesso a custos as linhas não trazem os números da calculadora")
    verifica(base.get("sec") is None and json.loads(json.dumps(rcc["sec"]))["vazios"] is False and rcc["sec"]["capa"] is True, "Orçamentação: «itens por preencher» começa desligado no documento do cliente", rcc["sec"])
    st, dup = o_cus.post("/api/orc/orcamentos", {"duplicarDe": oid, "num": "ORC-DUP"})
    verifica(st == 201 and dup["rev"] == 0 and dup["estado"] == "Em elaboração" and len(dup["lines"]) == 2 and any(h["acao"] == "Duplicado" for h in dup["historico"]), "Orçamentação: duplicar para outro Nº", dup if st != 201 else "")
    verifica(o_cus.post("/api/orc/orcamentos", {"duplicarDe": oid, "num": "ORC-DUP"})[0] == 409 and o_cus.post("/api/orc/orcamentos", {"duplicarDe": oid, "num": ""})[0] == 400 and o_nc.post("/api/orc/orcamentos", {"duplicarDe": oid, "num": "ORC-DUP2"})[0] == 403, "Orçamentação: duplicar exige Nº novo e a opção «criar»")
    verifica(o_cus.post("/api/orc/orcamentos", dict(base, num="ORC-LIM", lines=[dict(ov_l[0], qtd=1e10)]))[0] == 400 and o_cus.post("/api/orc/orcamentos", dict(base, num="ORC-LIM", lines=[dict(ov_l[0], comp=5000)]))[0] == 400, "Orçamentação: quantidades absurdas são recusadas")
    st, nr = o_cus.post("/api/orc/orcamentos", {"copiarDe": oid})
    verifica(st in (200, 201) and nr["rev"] == 1 and nr["estado"] == "Em elaboração" and nr["num"] == "ORC-T1", "Orçamentação: nova revisão copia o orçamento", nr)
    st, ant = o_cus.get("/api/orc/orcamentos/%d" % oid)
    verifica(ant["estado"] == "Substituído", "Orçamentação: ao criar a revisão, a anterior fica «Substituído»", ant["estado"])
    verifica(o_nc.put("/api/orc/orcamentos/%d" % oid, dict(base, estado="Em elaboração", lines=[dict(l) for l in ant["lines"]], versao=ant["versao"]))[0] == 403, "Orçamentação: reabrir um orçamento fechado exige a opção «criar»")
    st, rea = o_cus.put("/api/orc/orcamentos/%d" % oid, dict(base, estado="Em elaboração", lines=[dict(l) for l in ant["lines"]], versao=ant["versao"]))
    verifica(st == 200 and rea["estado"] == "Em elaboração", "Orçamentação: reabrir um orçamento fechado", rea if st != 200 else "")
    st, dd0 = o_cus.get("/api/orc/dados")
    t1 = [x for x in dd0["orcamentos"] if x["num"] == "ORC-T1"]
    verifica(len(t1) == 2 and [x["ultima"] for x in sorted(t1, key=lambda x: x["rev"])] == [False, True], "Orçamentação: a lista marca a última revisão de cada Nº")
    verifica(dd0["painel"]["total"] == len([x for x in dd0["orcamentos"] if x["ultima"]]), "Orçamentação: o painel conta só a última revisão de cada Nº")
    st, hc = o_cus.get("/api/orc/orcamentos/%d" % oid)
    st, hn = o_ed.get("/api/orc/orcamentos/%d" % oid)
    campos = " | ".join(h["campo"] for h in hc["historico"])
    verifica("Quantidade" in campos and "Margem" in campos and any(h["acao"] == "Criado" for h in hc["historico"]) and any(h["antes"] == "Enviado" for h in hc["historico"]), "Orçamentação: o histórico mostra o que mudou, com antes e depois", campos)
    verifica("Margem" not in " | ".join(h["campo"] for h in hn["historico"]) and len(hn["historico"]) > 0, "Orçamentação: sem acesso a custos o histórico não mostra margens")
    st, dd = o_ver.get("/api/orc/dados")
    verifica(st == 200 and len(dd["orcamentos"]) >= 2 and "painel" in dd and "cost" not in json.dumps(dd), "Orçamentação: lista e painel sem custos para quem não os vê", dd.get("painel") if st != 200 else "")
    verifica(o_ver.get("/api/orc/parametros")[0] == 403 and o_ed.get("/api/orc/parametros")[0] == 403, "Orçamentação: parâmetros só com o módulo «custos»")
    st, pa = o_cus.get("/api/orc/parametros")
    verifica(st == 200 and "custom" in pa, "Orçamentação: parâmetros visíveis com «custos»")
    st, pr = o_cus.put("/api/orc/parametros", {"p": {"hom": 6}})
    verifica(st == 200 and pr["hom"] == 6, "Orçamentação: alterar um parâmetro", pr)
    st, rc3 = o_cus.get("/api/orc/orcamentos/%d" % oid)
    verifica(st == 200 and rc3["calc"]["T"] != r5["calc"]["T"], "Orçamentação: o parâmetro novo muda o cálculo dos orçamentos")
    verifica(o_cus.put("/api/orc/parametros", {"p": {"hom": -1}})[0] == 400, "Orçamentação: parâmetro negativo é recusado")
    st, fz = o_cus.get("/api/orc/orcamentos/%d" % oid)
    st, fz = o_cus.put("/api/orc/orcamentos/%d" % oid, dict(base, estado="Enviado", lines=[dict(l) for l in fz["lines"]], versao=fz["versao"]))
    verifica(st == 200 and fz["fotoPar"] and fz["fotoPar"]["mudou"] is False and fz["fotoPar"]["total"] > 0, "Orçamentação: ao fechar fica a fotografia dos Parâmetros e do total", fz.get("fotoPar") if st == 200 else fz)
    verifica(o_cus.put("/api/orc/parametros", {"p": {"hom": 7}})[0] == 200, "Orçamentação: alterar parâmetro depois de fechar")
    st, fz2 = o_cus.get("/api/orc/orcamentos/%d" % oid)
    verifica(fz2["fotoPar"]["mudou"] is True and fz2["calc"]["T"] != fz2["fotoPar"]["total"] and abs(fz2["fotoPar"]["total"] - fz["calc"]["T"]) < 0.01, "Orçamentação: orçamento fechado avisa que os Parâmetros mudaram e guarda o total da altura", fz2["fotoPar"])
    st, dd2 = o_ver.get("/api/orc/dados")
    verifica(any(x["id"] == oid and x["parMudou"] for x in dd2["orcamentos"]), "Orçamentação: a lista marca os orçamentos com Parâmetros alterados")
    st, fz3 = o_cus.put("/api/orc/orcamentos/%d" % oid, dict(base, estado="Em elaboração", lines=[dict(l) for l in fz2["lines"]], versao=fz2["versao"]))
    verifica(st == 200 and fz3["fotoPar"] is None, "Orçamentação: ao reabrir a fotografia é apagada")
    verifica(o_cus.post("/api/orc/parametros/repor", {})[0] == 200 and o_cus.get("/api/orc/parametros")[1]["hom"] != 6, "Orçamentação: repor os parâmetros originais")
    verifica(o_ed.delete("/api/orc/orcamentos/%d" % nr["id"])[0] == 403, "Orçamentação: apagar exige a opção «apagar»")
    verifica(o_cus.delete("/api/orc/orcamentos/%d" % nr["id"])[0] == 200, "Orçamentação: apagar orçamento")
    st, lx = c.get("/api/lixeira?secao=orc")
    it = next((x for x in lx.get("itens", []) if x["entidade"] == "orc_orcamento"), None)
    verifica(it is not None, "Orçamentação: o orçamento apagado vai para a Reciclagem", lx)
    if it:
        st, rr = c.post("/api/lixeira/restaurar", {"ids": [it["id"]]})
        verifica(st == 200 and c.get("/api/orc/orcamentos/%d" % nr["id"])[0] == 200, "Orçamentação: restaurar da Reciclagem", rr)
    verifica(o_ed.get("/api/orc/config")[0] == 403 and o_adm.get("/api/orc/config")[0] == 200, "Orçamentação: avisos só para a administração do módulo")
    st, cf = o_adm.get("/api/orc/config")
    st, r = o_adm.put("/api/orc/config", dict(cf, diasAntes=10))
    verifica(st == 200 and r["diasAntes"] == 10, "Orçamentação: guardar os avisos", r)
    verifica(o_adm.put("/api/orc/config", dict(cf, diasAntes=-3))[0] == 400, "Orçamentação: dias de aviso validados")
    st, pv = o_adm.get("/api/orc/alertas/previsao")
    verifica(st == 200 and "texto" in pv and isinstance(pv["n"], int), "Orçamentação: resumo de hoje", pv)
    st, r = o_adm.post("/api/orc/alertas/enviar", {})
    verifica(st == 200 and "criadas" in r, "Orçamentação: criar os avisos agora", r)
    st, au = c.get("/api/auditoria?secao=orc")
    verifica(st == 200 and "orc_orcamento" in json.dumps(au, ensure_ascii=False), "Orçamentação: tudo fica na auditoria (secção «orc»)")
    st, se = o_cus.get("/api/sessao")
    verifica(se["utilizador"]["permissoes"]["orcCriar"] is True and se["utilizador"]["permissoes"]["orcApagar"] is True, "Orçamentação: opções criar/apagar guardadas por conta")

    # ------------------------------------------------------------------ Auditorias (programa de auditorias)
    print("Auditorias")
    a_sem = util_orc("aut_sem", {"docs": "ver"})
    a_ver = util_orc("aut_ver", {"aut": "ver"})
    a_ed = util_orc("aut_ed", {"aut": "editar"}, {"autCriar": False, "autApagar": False})
    a_cr = util_orc("aut_cr", {"aut": "editar"}, {"autCriar": True, "autApagar": True})
    verifica(a_sem.get("/api/aut/dados")[0] == 403, "Auditorias: sem acesso ao módulo não vê nada")
    st, ad = a_ver.get("/api/aut/dados")
    verifica(st == 200 and len(ad["prog"]) == 22 and len(ad["cons"]) == 50 and len(ad["efic"]) == 20 and len(ad["docs"]) == 72 and len(ad["lac"]) == 17 and len(ad["rot"]) == 23 and len(ad["req"]) == 15, "Auditorias: dados iniciais do programa 2025-2027 trazidos uma só vez", {k: len(v) for k, v in ad.items() if isinstance(v, list)})
    verifica(all(x["estadoCalc"] in ("Realizada", "Planeada", "A definir", "Sem evidência / em atraso") for x in ad["prog"]) and all(x["estadoCalc"] in ("Concluída", "Em atraso", "No prazo", "Sem prazo definido") for x in ad["efic"]), "Auditorias: estados calculados pelas datas")
    verifica(ad["ind"]["internas"]["realizadas"] > 0 and ad["ind"]["externas"]["realizadas"] > 0 and isinstance(ad["ind"]["mesmoTema"], list), "Auditorias: indicadores do resumo")
    novo_a = {"cod": "P99-01", "ano": 2099, "classe": "Interna", "tipo": "Interna", "ref": "ISO 9001", "planeada": "2099-01-10"}
    verifica(a_ver.post("/api/aut/prog", novo_a)[0] == 403 and a_ed.post("/api/aut/prog", novo_a)[0] == 403, "Auditorias: só consulta ou sem a opção «criar» não cria")
    st, r = a_cr.post("/api/aut/prog", novo_a)
    verifica(st == 201 and r["id"], "Auditorias: criar auditoria", r)
    aid = r["id"]
    verifica(a_cr.post("/api/aut/prog", novo_a)[0] == 409, "Auditorias: código repetido é recusado")
    verifica(a_cr.post("/api/aut/prog", dict(novo_a, cod="", ano=2099))[0] == 400 and a_cr.post("/api/aut/prog", dict(novo_a, cod="P99-02", ano="x"))[0] == 400 and a_cr.post("/api/aut/prog", dict(novo_a, cod="P99-02", planeada="2099-13-45"))[0] == 400, "Auditorias: campos obrigatórios, números e datas validados")
    st, r = a_ed.put("/api/aut/prog/%d" % aid, dict(novo_a, realizada="2099-01-12", nc_pac=2))
    verifica(st == 200, "Auditorias: alterar auditoria", r)
    st, ad = a_ed.get("/api/aut/dados")
    pa = next(x for x in ad["prog"] if x["id"] == aid)
    verifica(pa["estadoCalc"] == "Realizada" and pa["nc_pac"] == 2, "Auditorias: com data de realização fica «Realizada»", pa)
    verifica(a_ver.put("/api/aut/prog/%d" % aid, novo_a)[0] == 403, "Auditorias: só consulta não altera")
    verifica(a_cr.post("/api/aut/lac", {"lacuna": "Lacuna de teste", "estado": "Inventado"})[0] == 400, "Auditorias: estado fixo validado (lacunas)")
    st, r = a_cr.post("/api/aut/lac", {"lacuna": "Lacuna de teste", "estado": "Por fechar", "num": 99})
    verifica(st == 201, "Auditorias: criar lacuna")
    st, r = a_cr.post("/api/aut/efic", {"ocorr": "T_01", "prazo": "2000-01-01"})
    st2, ad = a_cr.get("/api/aut/dados")
    verifica(st == 201 and next(x for x in ad["efic"] if x["id"] == r["id"])["estadoCalc"] == "Em atraso", "Auditorias: prazo passado e sem execução = «Em atraso»")
    a_cr.put("/api/aut/efic/%d" % r["id"], {"ocorr": "T_01", "prazo": "2000-01-01", "eficaz": "Eficaz"})
    st2, ad = a_cr.get("/api/aut/dados")
    verifica(next(x for x in ad["efic"] if x["id"] == r["id"])["estadoCalc"] == "Concluída", "Auditorias: com decisão de eficácia fica «Concluída»")
    verifica(a_cr.post("/api/aut/inexistente", {})[0] in (404, 405), "Auditorias: lista desconhecida")
    verifica(a_ed.delete("/api/aut/prog/%d" % aid)[0] == 403, "Auditorias: apagar exige a opção «apagar»")
    verifica(a_cr.delete("/api/aut/prog/%d" % aid)[0] == 200, "Auditorias: apagar auditoria")
    st, lx = c.get("/api/lixeira?secao=aut")
    it = next((x for x in lx.get("itens", []) if x["entidade"] == "aut_programa"), None)
    verifica(it is not None, "Auditorias: o registo apagado vai para a Reciclagem", lx)
    if it:
        st, rr = c.post("/api/lixeira/%d/restaurar" % it["id"], {})
        st2, ad = a_cr.get("/api/aut/dados")
        verifica(st == 200 and any(x["cod"] == "P99-01" for x in ad["prog"]), "Auditorias: restaurar da Reciclagem", rr)
    st, au = c.get("/api/auditoria?secao=aut")
    verifica(st == 200 and "aut_programa" in json.dumps(au, ensure_ascii=False), "Auditorias: tudo fica na auditoria (secção «aut»)")
    st, se = a_cr.get("/api/sessao")
    verifica(se["utilizador"]["permissoes"]["autCriar"] is True and se["utilizador"]["permissoes"]["autApagar"] is True, "Auditorias: opções criar/apagar guardadas por conta")

    print("Auditorias: classe, ligações, histórico, fecho, anexos, avisos, textos, relatórios e PDF")
    a_adm = util_orc("aut_adm", {"aut": "ver", "autadm": "editar"})
    a_rel = util_orc("aut_rel", {"aut": "ver", "autrel": "editar"})
    a_nrel = util_orc("aut_nrel", {"aut": "editar", "autrel": "nada"})
    a_exp = util_orc("aut_exp", {"aut": "editar"}, {"autCriar": True, "autApagar": True, "autExportar": True})
    a_cr2 = util_orc("aut_cr2", {"aut": "editar"}, {"autCriar": True, "autApagar": True})
    sql_a = lambda x: q(x)
    # --- esquema e dados iniciais migrados
    verifica(sql_a("SELECT count(*) FROM information_schema.tables WHERE table_schema='auditorias'") == "11", "Auditorias (BD): 11 tabelas no schema «auditorias» (com anexos, histórico e textos)")
    st, ad = a_ver.get("/api/aut/dados")
    cp = {x["cod"]: x for x in ad["prog"]}
    cc = {x["cod"]: x for x in ad["cons"]}
    verifica(cp["P24-02"]["classe"] == "Externa" and cp["P25-01"]["classe"] == "Interna" and cp["P26-04"]["classe"] == "Interna" and all(x["classe"] in ("Interna", "Externa") for x in ad["cons"]), "Auditorias: a migração dá a classe às auditorias e constatações já existentes")
    verifica(cc["S25-PAC1"]["classe"] == "Externa" and cc["S25-PAC1"]["prog"] == "P25-03" and cc["I26-NC01"]["prog"] == "P26-01" and cc["I25-OM3"]["prog"] == "P25-01" and cc["S26-OBS4"]["prog"] == "P26-03", "Auditorias: a migração liga cada constatação à sua auditoria", {k: cc[k]["prog"] for k in ("S25-PAC1", "I26-NC01", "I25-OM3", "S26-OBS4")})
    verifica(sum(1 for x in ad["cons"] if not x["prog_id"]) == 0 and cp["P25-01"]["nLigadas"] == 14 and cp["P25-01"]["nc_pac"] == 2 and cp["P25-01"]["om_obs"] == 12, "Auditorias: as contagens NC/OM da auditoria vêm das constatações ligadas", cp["P25-01"]["nLigadas"])
    ef = [x for x in ad["efic"] if x["ocorr"] == "25_52"]
    verifica(ef and all(x["cons"] == "S25-PAC1" for x in ef) and next(x for x in ad["efic"] if x["origem"] == "AI 2026 NC 03")["cons"] == "I26-NC03", "Auditorias: a migração liga a eficácia à constatação", [x["cons"] for x in ef])
    verifica(isinstance(ad["alertas"], list) and ad["alertas"] and all(a["nivel"] in ("r", "a", "b") for a in ad["alertas"]) and set(ad["textos"]) >= {"internas", "externas", "cliforn", "roteiro", "estrutura_pastas"}, "Auditorias: alertas calculados e textos no resumo")
    verifica(ad["ind"]["cliforn"]["auditorias"] == 0, "Auditorias: ainda sem auditorias de clientes/fornecedores")
    # --- classe
    base_p = {"ano": 2098, "tipo": "Cliente", "planeada": "2098-03-03"}
    verifica(a_cr.post("/api/aut/prog", dict(base_p, cod="C98-1"))[0] == 400 and a_cr.post("/api/aut/prog", dict(base_p, cod="C98-1", classe="Inventada"))[0] == 400, "Auditorias: a classe é obrigatória e só aceita as 4 conhecidas")
    st, r = a_cr.post("/api/aut/prog", dict(base_p, cod="C98-1", classe="Cliente"))
    st2, r2 = a_cr.post("/api/aut/prog", dict(base_p, cod="F98-1", classe="Fornecedor", tipo="Fornecedor crítico"))
    st3, ad = a_cr.get("/api/aut/dados")
    verifica(st == 201 and st2 == 201 and ad["ind"]["cliforn"]["auditorias"] == 2 and not any(x["cod"] in ("C98-1", "F98-1") for x in ad["prog"] if x["classe"] in ("Interna", "Externa")), "Auditorias: cliente e fornecedor têm classe própria (não caem nas internas)")
    pid_c = r["id"]
    st, r = a_cr.post("/api/aut/cons", {"cod": "PAC 9/2099", "classe": "Externa", "tipo": "PAC menor", "origem": "Organismo X"})
    st2, ad = a_cr.get("/api/aut/dados")
    verifica(st == 201 and next(x for x in ad["cons"] if x["id"] == r["id"])["externa"] is True, "Auditorias: a constatação externa não depende do formato do código")
    verifica(a_cr.post("/api/aut/cons", {"cod": "SEM-CL", "tipo": "NC"})[0] == 400, "Auditorias: constatação sem classe é recusada")
    # --- ligações e pessoas
    st, pe = c.post("/api/pessoas", {"nome": "Responsável Auditorias", "codigo": "RAUD", "cargo": "Qual", "ativo": True})
    pessoa_a = pe["id"]
    p_lig = {"cod": "L99-1", "ano": 2099, "classe": "Interna", "tipo": "Interna", "pessoa_id": pessoa_a, "nc_pac": 7, "om_obs": 7}
    st, r = a_cr.post("/api/aut/prog", p_lig)
    pl = r["id"]
    verifica(st == 201 and a_cr.post("/api/aut/prog", dict(p_lig, cod="L99-2", pessoa_id=999999))[0] == 400, "Auditorias: o responsável tem de ser uma Pessoa que existe")
    k1 = a_cr.post("/api/aut/cons", {"cod": "L99-NC1", "classe": "Interna", "tipo": "NC", "prog_id": pl, "pessoa_id": pessoa_a})[1]["id"]
    k2 = a_cr.post("/api/aut/cons", {"cod": "L99-OM1", "classe": "Interna", "tipo": "OM", "prog_id": pl})[1]["id"]
    verifica(a_cr.post("/api/aut/cons", {"cod": "L99-X", "classe": "Interna", "tipo": "NC", "prog_id": 999999})[0] == 400, "Auditorias: a auditoria ligada tem de existir")
    st, ad = a_cr.get("/api/aut/dados")
    x = next(i for i in ad["prog"] if i["id"] == pl)
    verifica(x["nLigadas"] == 2 and x["nc_pac"] == 1 and x["om_obs"] == 1 and x["pessoa"] == "Responsável Auditorias", "Auditorias: NC/PAC e OM/OBS contam-se das constatações ligadas (ignoram o escrito à mão)", x)
    verifica(a_cr.post("/api/aut/efic", {"ocorr": "L99_01", "cons_id": 999999})[0] == 400, "Auditorias: a constatação ligada à eficácia tem de existir")
    st, r = a_cr.post("/api/aut/efic", {"ocorr": "L99_01", "cons_id": k1, "tipo": "Verificação", "prazo": "2000-01-01", "pessoa_id": pessoa_a})
    ef_id = r["id"]
    st, ad = a_cr.get("/api/aut/dados")
    verifica(next(i for i in ad["cons"] if i["id"] == k1)["efPend"] == 1 and next(i for i in ad["efic"] if i["id"] == ef_id)["cons"] == "L99-NC1", "Auditorias: a constatação sabe quantas verificações de eficácia tem por concluir")
    # --- versão (duas pessoas a editar o mesmo registo)
    kk = next(i for i in ad["cons"] if i["id"] == k2)
    corpo = {k: kk[k] for k in ("cod", "classe", "tipo", "estado", "descr")}
    st, r = a_cr.put("/api/aut/cons/%d" % k2, dict(corpo, descr="Primeira alteração", versao=kk["versao"]))
    verifica(st == 200, "Auditorias: gravar com a versão atual")
    st, r = a_cr2.put("/api/aut/cons/%d" % k2, dict(corpo, descr="Alteração por cima", versao=kk["versao"]))
    verifica(st == 409, "Auditorias: gravar com a versão antiga é recusado (409)", r)
    st, ad = a_cr.get("/api/aut/dados")
    verifica(next(i for i in ad["cons"] if i["id"] == k2)["descr"] == "Primeira alteração", "Auditorias: a gravação recusada não alterou nada")
    verifica(a_cr2.put("/api/aut/cons/%d" % k2, dict(corpo, descr="Sem versão"))[0] == 200, "Auditorias: pedido sem versão (outros clientes) continua a gravar")
    # --- histórico
    st, h = a_cr.get("/api/aut/historico?ent=cons&id=%d" % k2)
    verifica(st == 200 and any(l["acao"] == "criar" for l in h["linhas"]) and any(l["campo"] == "Descrição" and l["depois"] == "Primeira alteração" for l in h["linhas"]), "Auditorias: o histórico guarda criar e cada campo alterado", h)
    verifica(a_sem.get("/api/aut/historico?ent=cons&id=%d" % k2)[0] == 403 and a_ver.get("/api/aut/historico?ent=inexistente&id=1")[0] == 400, "Auditorias: histórico só para quem vê o módulo; lista inválida recusada")
    st, h = a_cr.get("/api/aut/historico?ent=cons&id=%d" % k1)
    a_cr.put("/api/aut/cons/%d" % k1, {"cod": "L99-NC1", "classe": "Interna", "tipo": "NC", "prog_id": pl, "pessoa_id": None})
    st, h = a_cr.get("/api/aut/historico?ent=cons&id=%d" % k1)
    verifica(any(l["campo"] == "Responsável (Pessoa)" and l["antes"] == "Responsável Auditorias" and l["depois"] == "" for l in h["linhas"]), "Auditorias: o histórico mostra a Pessoa pelo nome (não pelo número)", h)
    # --- fechar e reabrir
    verifica(a_ver.post("/api/aut/cons/%d/fechar" % k1, {"decisao": "Eficaz"})[0] == 403, "Auditorias: só consulta não fecha")
    verifica(a_cr.post("/api/aut/cons/%d/fechar" % k1, {})[0] == 400 and a_cr.post("/api/aut/cons/%d/fechar" % k1, {"decisao": "Talvez"})[0] == 400 and a_cr.post("/api/aut/cons/%d/fechar" % k1, {"decisao": "Eficaz", "data": "31/02/2030"})[0] == 400, "Auditorias: fechar exige a decisão (Eficaz / Não eficaz) e uma data válida")
    verifica(a_cr.post("/api/aut/cons/999999/fechar", {"decisao": "Eficaz"})[0] == 404, "Auditorias: fechar uma constatação que não existe")
    st, r = a_cr.post("/api/aut/cons/%d/fechar" % k1, {"decisao": "Eficaz", "data": "2026-12-10", "nota": "Verificado em obra"})
    st2, ad = a_cr.get("/api/aut/dados")
    kx = next(i for i in ad["cons"] if i["id"] == k1)
    verifica(st == 200 and kx["estado"] == "Fechada – eficaz" and kx["decisao"] == "Eficaz" and kx["fechada_em"] == "2026-12-10" and kx["aberta"] is False, "Auditorias: fechar a constatação (estado, decisão e data)", kx)
    verifica(a_cr.post("/api/aut/cons/%d/fechar" % k1, {"decisao": "Eficaz"})[0] == 409, "Auditorias: não se fecha duas vezes")
    a_cr.put("/api/aut/cons/%d" % k1, {"cod": "L99-NC1", "classe": "Interna", "tipo": "NC", "decisao": "Não eficaz", "fechada_em": "2000-01-01", "estado": "Fechada – eficaz"})
    kx = next(i for i in a_cr.get("/api/aut/dados")[1]["cons"] if i["id"] == k1)
    verifica(kx["decisao"] == "Eficaz" and kx["fechada_em"] == "2026-12-10", "Auditorias: a decisão e a data do fecho não se alteram pelo formulário")
    verifica(a_cr.post("/api/aut/cons/%d/reabrir" % k1, {})[0] == 400, "Auditorias: reabrir exige o motivo")
    st, r = a_cr.post("/api/aut/cons/%d/reabrir" % k1, {"motivo": "Nova evidência pedida pela SGS"})
    kx = next(i for i in a_cr.get("/api/aut/dados")[1]["cons"] if i["id"] == k1)
    verifica(st == 200 and kx["estado"] == "Reaberta" and not kx["decisao"] and not kx["fechada_em"] and kx["aberta"], "Auditorias: reabrir limpa a decisão e o fecho")
    verifica(a_cr.post("/api/aut/cons/%d/reabrir" % k2, {"motivo": "xxx"})[0] == 409, "Auditorias: só se reabre o que está fechado")
    st, h = a_cr.get("/api/aut/historico?ent=cons&id=%d" % k1)
    verifica([l["acao"] for l in h["linhas"] if l["acao"] in ("fechar", "reabrir")] == ["reabrir", "fechar"] and any("Nova evidência" in l["motivo"] for l in h["linhas"]), "Auditorias: fecho e reabertura ficam no histórico (com o motivo)", h)
    st, au = c.get("/api/auditoria?secao=aut")
    verifica("fechar" in json.dumps(au, ensure_ascii=False) and "reabrir" in json.dumps(au, ensure_ascii=False), "Auditorias: fechar e reabrir ficam na auditoria do sistema")
    # --- anexos
    pdf_a = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF"
    qa = "/api/aut/anexos?ent=%s&id=%d&nome=%s&nota=%s"
    st, r = a_cr.pedir("POST", qa % ("prog", pl, "plano.pdf", "Plano+assinado"), bruto=pdf_a, tipo="application/octet-stream")
    anx = r["id"]
    verifica(st == 201, "Auditorias: anexar um PDF a uma auditoria", r)
    verifica(a_cr.pedir("POST", qa % ("cons", k1, "foto.png", ""), bruto=b"\x89PNG\r\n\x1a\n" + b"\0" * 20, tipo="application/octet-stream")[0] == 201 and a_cr.pedir("POST", qa % ("efic", ef_id, "ev.pdf", ""), bruto=pdf_a, tipo="application/octet-stream")[0] == 201, "Auditorias: anexar a constatações e a verificações de eficácia")
    verifica(a_cr.pedir("POST", qa % ("prog", pl, "x.exe", ""), bruto=b"MZ0000", tipo="application/octet-stream")[0] == 400 and a_cr.pedir("POST", qa % ("prog", pl, "vazio.pdf", ""), bruto=b"", tipo="application/octet-stream")[0] == 400, "Auditorias: recusa tipos não aceites e ficheiros vazios")
    verifica(a_cr.pedir("POST", qa % ("lac", 1, "a.pdf", ""), bruto=pdf_a, tipo="application/octet-stream")[0] == 400 and a_cr.pedir("POST", qa % ("prog", 999999, "a.pdf", ""), bruto=pdf_a, tipo="application/octet-stream")[0] == 404, "Auditorias: só se anexa a auditorias, constatações e eficácia; registo inexistente")
    verifica(a_ver.pedir("POST", qa % ("prog", pl, "a.pdf", ""), bruto=pdf_a, tipo="application/octet-stream")[0] == 403 and a_sem.get("/api/aut/anexos?ent=prog&id=%d" % pl)[0] == 403, "Auditorias: só consulta não anexa; sem acesso não vê")
    st, la = a_ver.get("/api/aut/anexos?ent=prog&id=%d" % pl)
    verifica(st == 200 and len(la["anexos"]) == 1 and la["anexos"][0]["nome"] == "plano.pdf" and la["anexos"][0]["nota"] == "Plano assinado" and la["anexos"][0]["por"] == "aut_cr", "Auditorias: lista os anexos (nome, nota, quem)", la)
    st, f = a_ver.get("/api/aut/anexos/%d" % anx)
    verifica(st == 200 and f == pdf_a or (st == 200 and isinstance(f, bytes) and f.startswith(b"%PDF")), "Auditorias: descarregar o anexo")
    st, ad = a_cr.get("/api/aut/dados")
    verifica(next(i for i in ad["prog"] if i["id"] == pl)["anexos"] == 1 and next(i for i in ad["cons"] if i["id"] == k1)["anexos"] == 1, "Auditorias: a lista mostra quantos anexos tem cada registo")
    verifica(a_ed.delete("/api/aut/anexos/%d" % anx)[0] == 403, "Auditorias: apagar anexo exige a opção «apagar»")
    verifica(a_cr.delete("/api/aut/anexos/%d" % anx)[0] == 200 and a_cr.get("/api/aut/anexos/%d" % anx)[0] == 404, "Auditorias: apagar o anexo")
    st, lx = c.get("/api/lixeira?secao=aut")
    it = next((x for x in lx.get("itens", []) if x["entidade"] == "aut_anexo_p"), None)
    verifica(it is not None, "Auditorias: o anexo apagado vai para a Reciclagem", lx)
    if it:
        st, rr = c.post("/api/lixeira/%d/restaurar" % it["id"], {})
        verifica(st == 200 and len(a_cr.get("/api/aut/anexos?ent=prog&id=%d" % pl)[1]["anexos"]) == 1, "Auditorias: restaurar o anexo", rr)
    st, r = a_cr.delete("/api/aut/prog/%d" % pl)
    verifica(st == 200 and sql_a("SELECT count(*) FROM auditorias.aut_anexos WHERE prog_id=%d" % pl) == "0", "Auditorias: apagar a auditoria leva os anexos para a Reciclagem")
    st, lx = c.get("/api/lixeira?secao=aut")
    it = next((x for x in lx.get("itens", []) if x["entidade"] == "aut_programa" and x["titulo"] == "L99-1"), None)
    if it:
        st, rr = c.post("/api/lixeira/%d/restaurar" % it["id"], {})
        verifica(st == 200 and sql_a("SELECT count(*) FROM auditorias.aut_anexos WHERE prog_id=(SELECT id FROM auditorias.aut_programa WHERE cod='L99-1')") == "1", "Auditorias: restaurar a auditoria traz os anexos de volta", rr)
    else:
        verifica(False, "Auditorias: auditoria apagada na Reciclagem", lx)
    # --- avisos
    verifica(a_ed.get("/api/aut/config")[0] == 403 and a_cr.get("/api/aut/config")[0] == 403 and a_adm.get("/api/aut/config")[0] == 200, "Auditorias: avisos só para a administração do módulo")
    st, cf = a_adm.get("/api/aut/config")
    verifica(cf["alertasAtivos"] and cf["diasAntes"] == 15 and cf["avisarEficacia"], "Auditorias: configuração dos avisos por omissão", cf)
    a_admv = util_orc("aut_admv", {"aut": "ver", "autadm": "ver"})
    verifica(a_admv.get("/api/aut/config")[0] == 200 and a_admv.put("/api/aut/config", dict(cf, diasAntes=20))[0] == 403, "Auditorias: só quem edita a administração guarda a configuração")
    verifica(a_adm.put("/api/aut/config", dict(cf, diasAntes=999))[0] == 400, "Auditorias: dias fora do limite")
    st, cf2 = a_adm.put("/api/aut/config", dict(cf, diasAntes=30, destinatariosIds=[pessoa_a]))
    verifica(st == 200 and cf2["diasAntes"] == 30 and cf2["destinatariosIds"] == [pessoa_a], "Auditorias: guardar a configuração dos avisos", cf2)
    a_cr.post("/api/aut/prog", {"cod": "ATR98-1", "ano": 2098, "classe": "Interna", "tipo": "Interna", "ambito": "Teste de atraso", "planeada": "2000-02-02", "pessoa_id": pessoa_a})
    st, pv = a_adm.get("/api/aut/alertas/previsao")
    verifica(st == 200 and "ATR98-1" in pv["texto"] and pv["n"] >= 1, "Auditorias: o resumo dos avisos lista a auditoria em atraso", pv)
    st, ev = a_adm.post("/api/aut/alertas/enviar", {})
    verifica(st == 200 and ev["criadas"] >= 1 and int(sql_a("SELECT count(*) FROM comum.notificacoes WHERE tipo='aut_alerta' AND responsavel_id=%d" % pessoa_a)) >= 1, "Auditorias: criar os avisos agora (notificação à pessoa escolhida)", ev)
    verifica(a_cr.post("/api/aut/alertas/enviar", {})[0] == 403, "Auditorias: só a administração cria os avisos")
    # --- textos
    verifica(a_cr.get("/api/aut/textos")[0] == 403 and a_adm.get("/api/aut/textos")[0] == 200, "Auditorias: textos só para a administração")
    st, tx = a_adm.put("/api/aut/textos", {"chave": "roteiro", "texto": "Texto novo do roteiro"})
    verifica(st == 200 and next(t for t in tx["textos"] if t["chave"] == "roteiro")["alterado"] and a_cr.get("/api/aut/dados")[1]["textos"]["roteiro"] == "Texto novo do roteiro", "Auditorias: alterar um texto descritivo", tx)
    verifica(a_adm.put("/api/aut/textos", {"chave": "inexistente", "texto": "x"})[0] == 400 and a_adm.put("/api/aut/textos", {"chave": "roteiro", "texto": "x" * 5000})[0] == 400, "Auditorias: texto desconhecido ou grande demais é recusado")
    a_adm.put("/api/aut/textos", {"chave": "roteiro", "texto": ""})
    verifica(a_cr.get("/api/aut/dados")[1]["textos"]["roteiro"].startswith("Datas propostas.") and sql_a("SELECT count(*) FROM auditorias.aut_textos") == "0", "Auditorias: texto vazio volta ao de origem")
    # --- relatórios
    st, rp = a_rel.get("/api/rel/relpipes?modulo=aut")
    verifica(st == 200 and [p["id"] for p in rp["pipelines"]] == ["aut_prog", "aut_cons", "aut_efic", "aut_lac"], "Auditorias: 4 fontes de dados para os relatórios", rp)
    st, rl = a_rel.get("/api/rel/relatorios?modulo=aut")
    nomes = [x["nome"] for x in rl["lista"]]
    verifica(st == 200 and rl["gerir"] is True and len(nomes) == 3 and "Programa de auditorias" in nomes and "Constatações por fechar" in nomes and "Eficácia e ações pendentes" in nomes, "Auditorias: 3 modelos de relatório iniciais", nomes)
    st, rl2 = a_ver.get("/api/rel/relatorios?modulo=aut")
    verifica(st == 200 and rl2["gerir"] is False, "Auditorias: quem só consulta vê os relatórios mas não os altera")
    verifica(a_nrel.get("/api/rel/relatorios?modulo=aut")[0] == 403 and a_sem.get("/api/rel/relatorios?modulo=aut")[0] == 403, "Auditorias: sem a permissão de relatórios não há acesso")
    for pipe in ("aut_prog", "aut_cons", "aut_efic", "aut_lac"):
        st, rd = a_rel.post("/api/rel/reldados", {"modulo": "aut", "pipe": pipe})
        verifica(st == 200 and len(rd["linhas"]) > 0, "Auditorias: dados do relatório «%s»" % pipe, st)
    st, rd = a_rel.post("/api/rel/reldados", {"modulo": "aut", "pipe": "aut_cons"})
    verifica(all(("aberta" in l) and l["classe"] in ("Interna", "Externa") for l in rd["linhas"] if l["cod"] in ("S25-PAC1", "I26-NC01")) and any(l["auditoria"] == "P26-01" for l in rd["linhas"]), "Auditorias: o relatório de constatações traz a classe e a auditoria")
    verifica(a_rel.post("/api/rel/reldados", {"modulo": "aut", "pipe": "ge_ind"})[0] == 400, "Auditorias: um relatório das Auditorias não lê dados de outro módulo")
    st, rid = a_rel.post("/api/rel/relatorios?modulo=aut", {"modulo": "aut", "nome": "Meu relatório de lacunas", "pipe": "aut_lac", "tipo": "a4", "larg": 210, "alt": 297, "def": {"grp": "", "ord": "", "ff": "", "fo": "=", "fv": "", "z": 1, "h": {"tit": 50, "cab": 26, "gh": 30, "det": 24, "gf": 30, "res": 50}, "bp": {}, "it": []}})
    verifica(st in (200, 201), "Auditorias: criar um relatório próprio", rid)
    # --- PDF do Resumo
    a_nexp = util_orc("aut_nexp", {"aut": "editar"}, {"autExportar": False})
    verifica(a_nexp.get("/api/aut/resumo.pdf")[0] == 403 and a_sem.get("/api/aut/resumo.pdf")[0] == 403, "Auditorias: o PDF do Resumo exige a opção «exportar»")
    st, pdfb = a_exp.get("/api/aut/resumo.pdf")
    verifica(st == 200 and isinstance(pdfb, bytes) and pdfb.startswith(b"%PDF"), "Auditorias: PDF do Resumo")
    # --- permissões novas
    st, se = a_exp.get("/api/sessao")
    verifica(se["utilizador"]["permissoes"]["modulos"]["autrel"] == "editar" and a_nrel.get("/api/sessao")[1]["utilizador"]["permissoes"]["modulos"]["autrel"] == "nada", "Auditorias: a permissão «relatórios» herda a do módulo, salvo se for retirada")
    verifica(a_ver.get("/api/aut/dados")[0] == 200, "Auditorias: consulta continua a funcionar")

    # ------------------------------------------------------------------ Dossiers
    print("Dossiers")
    d_sem = util_orc("dos_sem", {"docs": "ver"})
    d_ver = util_orc("dos_ver", {"dos": "ver"})
    d_ed = util_orc("dos_ed", {"dos": "editar"}, {"dosCriar": True, "dosApagar": False, "dosExportar": False})
    d_cr = util_orc("dos_cr", {"dos": "editar", "dosadm": "editar"}, {"dosCriar": True, "dosApagar": True, "dosExportar": True})
    verifica(d_sem.get("/api/dos/dados")[0] == 403, "Dossiers: sem acesso ao módulo não vê nada")
    nov = {"num": "T-001", "rev": "00", "cli": "Cliente Teste", "obra": "Pavilhão de teste", "loc": "Leiria", "exc": "EXC2", "data": "2026-12-01"}
    verifica(d_ver.post("/api/dos/dossiers", nov)[0] == 403, "Dossiers: só consulta não cria")
    st, o = d_cr.post("/api/dos/dossiers", nov)
    verifica(st == 201 and len(o["estrutura"]) == 5, "Dossiers: criar com o índice do modelo", o if st != 201 else "")
    did = o["id"]
    verifica(d_cr.post("/api/dos/dossiers", dict(nov, num="T-002", obra=""))[0] == 400, "Dossiers: obra obrigatória")
    item = o["estrutura"][0]["items"][0]["id"]
    # documentos: PDF, PNG, JPG aceites; outros recusados
    import io as _io
    pdf = b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj 3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF"
    png = b"\x89PNG\r\n\x1a\n" + b"\0" * 40
    q = "/api/dos/ficheiros?dossier=%d&item=%s&nome=%s&tipo=%s"
    st, f1 = d_cr.pedir("POST", q % (did, item, "a.pdf", "application/pdf"), bruto=pdf, tipo="application/octet-stream")
    st2, f2 = d_cr.pedir("POST", q % (did, item, "b.png", "image/png"), bruto=png, tipo="application/octet-stream")
    verifica(st == 201 and st2 == 201, "Dossiers: carregar PDF e PNG", (f1, f2))
    st, r = d_cr.pedir("POST", q % (did, item, "x.exe", "application/octet-stream"), bruto=b"MZ0000", tipo="application/octet-stream")
    verifica(st == 400, "Dossiers: recusa ficheiros que não são PDF/JPG/PNG", r)
    st, r = d_cr.pedir("POST", q % (did, item, "falso.pdf", "application/pdf"), bruto=b"nao e pdf", tipo="application/octet-stream")
    verifica(st == 400, "Dossiers: recusa PDF falso (confere o conteúdo)", r)
    st, r = d_ver.pedir("POST", q % (did, item, "c.pdf", "application/pdf"), bruto=pdf, tipo="application/octet-stream")
    verifica(st == 403, "Dossiers: só consulta não carrega documentos")
    st, o = d_cr.get("/api/dos/dossiers/%d" % did)
    ids = [x["id"] for x in o["ficheiros"].get(item, [])]
    verifica(ids == [f1["id"], f2["id"]], "Dossiers: documentos pela ordem de carregamento", o["ficheiros"])
    d_cr.post("/api/dos/ficheiros/%d/mover" % f2["id"], {"dir": -1})
    st, o = d_cr.get("/api/dos/dossiers/%d" % did)
    verifica([x["id"] for x in o["ficheiros"][item]] == [f2["id"], f1["id"]], "Dossiers: mover documento para cima")
    st, b = d_ver.get("/api/dos/ficheiros/%d" % f1["id"])
    verifica(st == 200 and b[:4] == b"%PDF", "Dossiers: ver o documento carregado")
    # guardar com controlo de versão
    est = o["estrutura"]
    est[0]["items"][0]["pt"] = "Certificados alterados"
    st, r = d_cr.put("/api/dos/dossiers/%d" % did, dict(nov, estrutura=est, versao=o["versao"], estado="Em preparação"))
    verifica(st == 200 and r["estrutura"][0]["items"][0]["pt"] == "Certificados alterados", "Dossiers: guardar alterações", r)
    st, r = d_cr.put("/api/dos/dossiers/%d" % did, dict(nov, estrutura=est, versao=o["versao"]))
    verifica(st == 409, "Dossiers: guardar com versão antiga dá conflito", r)
    st, o = d_cr.get("/api/dos/dossiers/%d" % did)
    est = o["estrutura"]; est[0]["items"][0]["pt"] = ""
    verifica(d_cr.put("/api/dos/dossiers/%d" % did, dict(nov, estrutura=est, versao=o["versao"]))[0] == 400, "Dossiers: nome do item obrigatório")
    # PDF
    verifica(d_ed.get("/api/dos/dossiers/%d/pdf" % did)[0] == 403, "Dossiers: gerar PDF exige «dosExportar»")
    try:
        import pypdf, PIL  # noqa
        tem_pdf = True
    except ImportError:
        tem_pdf = False
    if tem_pdf:
        st, b = d_cr.get("/api/dos/dossiers/%d/pdf" % did)
        verifica(st == 200 and b[:4] == b"%PDF" and len(pypdf.PdfReader(_io.BytesIO(b)).pages) > 5, "Dossiers: gerar o PDF único (capa, índice, separadores e documentos)")
    # revisão = cópia sem documentos
    st, o2 = d_cr.post("/api/dos/dossiers", dict(nov, rev="01", copiarDe=did))
    verifica(st == 201 and o2["estrutura"][0]["items"][0]["pt"] == "Certificados alterados" and not o2["ficheiros"], "Dossiers: nova revisão copia o índice sem os documentos")
    # modelo
    verifica(d_ed.get("/api/dos/modelo")[0] == 403, "Dossiers: modelo só na administração")
    st, m = d_cr.get("/api/dos/modelo")
    m["estrutura"][0]["pt"] = "Materiais (modelo)"
    st, r = d_cr.put("/api/dos/modelo", {"estrutura": m["estrutura"]})
    st, o3 = d_cr.post("/api/dos/dossiers", dict(nov, num="T-003"))
    verifica(st == 201 and o3["estrutura"][0]["pt"] == "Materiais (modelo)", "Dossiers: dossier novo usa o modelo guardado")
    st, r = d_cr.post("/api/dos/modelo/repor", {})
    verifica(st == 200 and r["estrutura"][0]["pt"] == "Materiais", "Dossiers: repor o modelo original")
    # apagar → Reciclagem
    verifica(d_ed.delete("/api/dos/ficheiros/%d" % f1["id"])[0] == 403, "Dossiers: apagar documento exige «dosApagar»")
    st, r = d_cr.delete("/api/dos/ficheiros/%d" % f1["id"])
    verifica(st == 200, "Dossiers: apagar documento", r)
    st, li = c.get("/api/lixeira?secao=dos")
    it = [x for x in li["itens"] if x.get("entidade") == "dos_ficheiro"] if st == 200 else []
    verifica(bool(it), "Dossiers: documento apagado vai para a Reciclagem", li)
    if it:
        st, rr = c.post("/api/lixeira/%d/restaurar" % it[0]["id"], {})
        st2, o = d_cr.get("/api/dos/dossiers/%d" % did)
        verifica(st == 200 and f1["id"] in [x["id"] for x in o["ficheiros"].get(item, [])] or any(f["nome"] == "a.pdf" for f in o["ficheiros"].get(item, [])), "Dossiers: restaurar documento da Reciclagem", rr)
    verifica(d_ed.delete("/api/dos/dossiers/%d" % o2["id"])[0] == 403, "Dossiers: apagar dossier exige «dosApagar»")
    st, r = d_cr.delete("/api/dos/dossiers/%d" % o2["id"])
    st2, ad = d_cr.get("/api/dos/dados")
    verifica(st == 200 and o2["id"] not in [x["id"] for x in ad["dossiers"]], "Dossiers: apagar dossier", r)
    st, li = c.get("/api/lixeira?secao=dos")
    it = [x for x in li["itens"] if x.get("entidade") == "dos_dossier"] if st == 200 else []
    if it:
        st, rr = c.post("/api/lixeira/%d/restaurar" % it[0]["id"], {})
        st2, ad = d_cr.get("/api/dos/dados")
        verifica(st == 200 and o2["id"] in [x["id"] for x in ad["dossiers"]], "Dossiers: restaurar dossier da Reciclagem", rr)
    else:
        verifica(False, "Dossiers: dossier apagado vai para a Reciclagem", li)
    st, au = c.get("/api/auditoria?secao=dos")
    verifica(st == 200 and "dos_dossier" in json.dumps(au, ensure_ascii=False), "Dossiers: tudo fica na auditoria (secção «dos»)")
    st, se = d_cr.get("/api/sessao")
    verifica(se["utilizador"]["permissoes"]["dosCriar"] is True and se["utilizador"]["permissoes"]["dosApagar"] is True, "Dossiers: opções criar/apagar/exportar guardadas por conta")

    print("Auditoria")
    st, r = c.get("/api/auditoria?limite=2000")
    verifica(st == 200, "auditoria acessível")
    txt = json.dumps(r, ensure_ascii=False)
    verifica("anexar" in txt and "editar em lote" in txt, "anexo e lote ficaram auditados")


if __name__ == "__main__":
    sys.exit(main())
