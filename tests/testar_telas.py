#!/usr/bin/env python3
"""Testes de tela (navegador de verdade) das listas do SGQ.

Uso (na pasta do programa):
    python tests/testar_telas.py                  # usa SGQ_TESTE_PG ou postgresql://postgres:pw@localhost/postgres
    python tests/testar_telas.py --pg postgresql://utilizador:senha@servidor/postgres

Cria uma base descartável, arranca o servidor, cria dados de exemplo pela API e abre cada lista num Chromium sem janela (Playwright).
Em cada lista confere o que as regras do programa exigem:
  • a página carrega sem erros de JavaScript nem pedidos falhados;
  • a lista usa o componente padrão (tem a tabela #lp-tb e o rodapé #lp-pg);
  • a PÁGINA não rola (só as linhas rolam) e o rodapé com a paginação fica visível dentro da janela;
  • a pesquisa filtra as linhas e o botão ⚙ Colunas abre;
  • janela pequena (1280×720) e grande (1920×1080): continua sem rolagem da página.
Requer o pacote «playwright» com o Chromium instalado (pip install playwright && playwright install chromium).
Se não existir, o teste avisa e termina com código 0 (não bloqueia a suíte normal, que é tests/testar.py).
"""
import re
import argparse, http.cookiejar, json, os, socket, subprocess, sys, time, urllib.request, urllib.error

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OK, FALHAS = 0, []


def verifica(cond, nome, extra=""):
    global OK
    if cond:
        OK += 1
        print("  ok   ", nome)
    else:
        FALHAS.append(nome)
        print("  FALHA", nome, extra)


class Api:
    def __init__(s, base):
        s.base = base
        s.jar = http.cookiejar.CookieJar()
        s.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(s.jar))

    def pedir(s, m, p, corpo=None):
        rq = urllib.request.Request(s.base + p, data=json.dumps(corpo if corpo is not None else {}).encode() if m != "GET" else None, method=m,
                                    headers={"Content-Type": "application/json"})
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

    def cookies(s):
        return [{"name": c.name, "value": c.value, "domain": "127.0.0.1", "path": "/"} for c in s.jar]


def psql(url, sql):
    return subprocess.run(["psql", url, "-qAtc", sql], capture_output=True, text=True)


# (secção, comando que leva à aba, id da lista, o que a página deve ter)
PAGINAS = [
    ("Documentos", "entrarSecao('doc',true);tab='docs';render()", "docs"),
    ("Planeamento", "entrarSecao('doc',true);tab='plan';render()", "plan"),
    ("Matriz de requisitos", "entrarSecao('doc',true);tab='req';render()", "mxr"),
    ("Normas e prazos", "entrarSecao('doc',true);tab='nor';render()", "nor"),
    ("Máquinas › Materiais", "entrarSecao('maq',true);tab='maq_mt';EQS.sub='mat';EQS.cms='lista';render()", "mat"),
    ("Máquinas › Consumo", "entrarSecao('maq',true);tab='maq_mt';EQS.sub='mat';EQS.cms='cons';render()", "cons"),
    ("RMM › Critérios de aceitação", "entrarSecao('rmm',true);tab='rm_cr';rmS.crSub='crit';render()", "rmm_crit"),
    ("RMM › Tipos de RMM", "entrarSecao('rmm',true);tab='rm_cr';rmS.crSub='tipos';render()", "rmm_tipos"),
    ("Máquinas › Intervenções", "entrarSecao('maq',true);tab='equ';EQS.sub='reg';render()", "eq_reg"),
    ("Máquinas › Tempo por equipamento", "entrarSecao('maq',true);tab='equ';EQS.sub='tmp';render()", "eq_tmp"),
    ("Máquinas › Relatórios (modelos)", "entrarSecao('maq',true);tab='equ';EQS.sub='rel';render()", "rpt_maq"),
    ("Soldadura › EPS e habilitados (lista)", "entrarSecao('sol',true);tab='sol_ep';solS.epsAberta=null;render()", "sol_epsl"),
    ("Soldadura › EPS aberta (soldadores habilitados)", "entrarSecao('sol',true);tab='sol_ep';solS.epsAberta=1;solS.eps=1;render()", "sol_eps"),
    ("Soldadura › Dados a corrigir", "entrarSecao('sol',true);tab='sol_co';render()", "sol_corr"),
    ("Soldadura › Cadastro de imagens", "entrarSecao('sol',true);tab='sol_ad';solS.adSub='imagens';render()", "sol_im"),
    ("Soldadura › Validações internas", "entrarSecao('sol',true);tab='sol_va';solS.vv='int';render()", "sol_vi"),
    ("Soldadura › Validações externas", "entrarSecao('sol',true);tab='sol_va';solS.vv='ext';render()", "sol_ve"),
    ("Gestão Estratégica › Indicadores", "entrarSecao('ge',true);tab='ge_in';render()", "ge_in"),
    ("Gestão Estratégica › Dados de base", "entrarSecao('ge',true);tab='ge_da';render()", "ge_da"),
    ("Gestão Estratégica › Quadro por ano", "entrarSecao('ge',true);tab='ge_ev';geS.evVista='quadro';render()", "ge_ev"),
    ("Gestão Estratégica › Riscos e oportunidades", "entrarSecao('ge',true);tab='ge_ri';geS.riVista='lista';render()", "ge_ri"),
    ("Gestão Estratégica › Administração › Indicadores", "entrarSecao('ge',true);tab='ge_ad';geS.adSub='indicadores';render()", "ge_ad_in"),
    ("Gestão Estratégica › Administração › Dados de base", "entrarSecao('ge',true);tab='ge_ad';geS.adSub='dados';render()", "ge_ad_da"),
    ("Gestão Estratégica › Administração › Processos", "entrarSecao('ge',true);tab='ge_ad';geS.adSub='processos';render()", "ge_ad_pr"),
    ("Gestão Estratégica › Administração › Objetivos", "entrarSecao('ge',true);tab='ge_ad';geS.adSub='objetivos';render()", "ge_ad_ob"),
    ("Máquinas › Unidades", "entrarSecao('maq',true);tab='cad';EQS.sub='un';render()", "un"),
    ("Máquinas › Fornecedores", "entrarSecao('maq',true);tab='cad';EQS.sub='for';render()", "for"),
    ("Máquinas › Tipos de verificação", "entrarSecao('maq',true);tab='cad';EQS.sub='tp';render()", "tp"),
    ("Máquinas › Equipamentos", "entrarSecao('maq',true);tab='cad';EQS.sub='eq';render()", "equip"),
    ("NC › Registos", "entrarSecao('nc',true);tab='nc_reg';render()", "nc_reg"),
    ("NC › Ações", "entrarSecao('nc',true);tab='nc_ac';render()", "nc_ac"),
    ("RMM › Lista", "entrarSecao('rmm',true);tab='rm_eq';render()", "rmm_eq"),
    ("RMM › Verificações", "entrarSecao('rmm',true);tab='rm_cal';render()", "rmm_cal"),
    # Configurações (Utilizadores, Perfis e Reciclagem pedem os dados ao abrir; a lista de Sessões fica em Manutenção, protegida pela palavra-passe do suporte, e a Auditoria tem paginação própria no servidor)
    ("Config › Pessoas", "abrirCfg();cfgSub='pes';acSec='pes';render()", "pessoas"),
    ("Config › Utilizadores", "abrirCfg();cfgSub='pes';acSec='usr';render()", "utilizadores"),
    ("Config › Perfis", "abrirCfg();cfgSub='pes';acSec='per';render()", "perfis"),
    ("Config › Setores", "abrirCfg();cfgSub='set';render()", "setores"),
    ("Config › Reciclagem", "abrirCfg();cfgSub='lix';render()", "lix"),
    ("Config › Auditoria", "abrirCfg();cfgSub='aud';render()", None),
    ("Orçamentação › Orçamentos", "entrarSecao('orc',true);tab='orc_lt';render()", "orc_lt"),
    ("Auditorias › Internas › Programa", "entrarSecao('aut',true);tab='aut_in';autS.sub.in='pr';render()", "aut_in_pr"),
    ("Auditorias › Internas › Constatações", "entrarSecao('aut',true);tab='aut_in';autS.sub.in='co';render()", "aut_in_co"),
    ("Auditorias › Externas › Programa", "entrarSecao('aut',true);tab='aut_ex';autS.sub.ex='pr';render()", "aut_ex_pr"),
    ("Auditorias › Externas › Constatações", "entrarSecao('aut',true);tab='aut_ex';autS.sub.ex='co';render()", "aut_ex_co"),
    ("Auditorias › Clientes e fornecedores › Programa", "entrarSecao('aut',true);tab='aut_cf';autS.sub.cf='pr';render()", "aut_cf_pr"),
    ("Auditorias › Clientes e fornecedores › Constatações", "entrarSecao('aut',true);tab='aut_cf';autS.sub.cf='co';render()", "aut_cf_co"),
    ("Auditorias › Relatórios (modelos)", "entrarSecao('aut',true);tab='aut_rl';render()", "rpt_aut"),
    ("Auditorias › Eficácia", "entrarSecao('aut',true);tab='aut_ef';render()", "aut_ef"),
    ("Auditorias › Documentos", "entrarSecao('aut',true);tab='aut_dc';render()", "aut_dc"),
    ("Auditorias › Lacunas", "entrarSecao('aut',true);tab='aut_lc';render()", "aut_lc"),
    ("Auditorias › Roteiro", "entrarSecao('aut',true);tab='aut_rt';render()", "aut_rt"),
    ("Auditorias › Requisitos", "entrarSecao('aut',true);tab='aut_rq';autS.sub.rq='rq';render()", "aut_rq"),
    ("Auditorias › Fontes", "entrarSecao('aut',true);tab='aut_rq';autS.sub.rq='fo';render()", "aut_fo"),
    ("Dossiers", "entrarSecao('dos',true);tab='dos_lt';render()", "dos_lt"),
]


def semear(api):
    """Dados de exemplo suficientes para haver linhas e mais de uma página nas listas principais."""
    st, r = api.pedir("POST", "/api/estado", {})
    ops = [{"op": "criar", "tipo": "documento", "id": "d%03d" % i, "dados": {"cod": "DOC-%03d" % i, "tit": "Documento de exemplo %d" % i, "tipo": "Procedimento", "est": "Em vigor"}} for i in range(70)]
    ops += [{"op": "criar", "tipo": "tarefa", "id": "t%03d" % i, "dados": {"tit": "Tarefa de exemplo %d" % i, "prazo": time.strftime("%Y-%m-") + "%02d" % (1 + i % 28), "est": "Por iniciar"}} for i in range(40)]
    st, e = api.pedir("GET", "/api/estado")
    api.pedir("POST", "/api/registos", {"versao": e.get("versao", 0), "ops": ops})
    api.pedir("POST", "/api/equip/semear", {})
    st, eq = api.pedir("GET", "/api/equip")
    for i in range(35):
        api.pedir("POST", "/api/equip/materiais", {"nome": "Material %02d" % i, "unId": eq["unidades"][0]["id"], "qtd": 5 + i})
    st, d = api.pedir("GET", "/api/nc/dados")
    tipo = next((t["nome"] for t in d["config"]["tipos"] if t["ativo"]), "Não Conformidade")
    hoje = d["hoje"]
    for i in range(30):
        api.pedir("POST", "/api/nc/registos", {"ref": "26_%02d" % (i + 1), "tipo": tipo, "dataAbertura": hoje, "descricao": "NC de exemplo %d" % i, "departamento": ["Qualidade"],
                                              "causas": [{"n": "1", "m": "Método", "desc": "Causa %d" % i}],
                                              "acoes": [{"causa": "1", "tipo": "Ação Corretiva", "desc": "Ação %d" % i, "resp": "Ana", "prazo": "2099-01-01"}]})
    st, g = api.pedir("GET", "/api/rmm/dados")
    tipo_id = None
    if st == 200 and g.get("tipos"):
        tipo_id = g["tipos"][0]["id"]
    for i in range(35):
        api.pedir("POST", "/api/pessoas", {"nome": "Pessoa de exemplo %02d" % i, "codigo": "9%03d" % i, "cargo": "Operador", "ativo": True})
        api.pedir("POST", "/api/setores", {"nome": "Setor de exemplo %02d" % i})
        api.pedir("POST", "/api/utilizadores", {"username": "util_ex%02d" % i, "senha": "senha-forte-123", "papel": "utilizador", "permissoes": {"modulos": {"rmm": "ver"}}})
        api.pedir("POST", "/api/rmm/equipamentos", {"codigo": "TE-%03d" % i, "designacao": "Instrumento %d" % i, "tipo_id": tipo_id, "modo": "Externa", "periodicidade": 12})


def mensagemComSolucao_igual(pg):
    t = pg.evaluate("()=>mensagemComSolucao(403,'Sem permissão')")
    return pg.evaluate("(t)=>mensagemComSolucao(403,t)", t).count("Como resolver") == 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pg", default=os.environ.get("SGQ_TESTE_PG", "postgresql://postgres:pw@localhost/postgres"))
    a = ap.parse_args()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright não está instalado: testes de tela ignorados (pip install playwright && playwright install chromium).")
        return 0
    nome = "sgq_telas_%d" % os.getpid()
    r = psql(a.pg, "CREATE DATABASE %s" % nome)
    if r.returncode:
        print("Não consegui criar a base de testes:", r.stderr)
        return 2
    url = a.pg.rsplit("/", 1)[0] + "/" + nome
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    porta = s.getsockname()[1]
    s.close()
    srv = subprocess.Popen([sys.executable, "server.py", "--porta", str(porta), "--sem-browser"], cwd=RAIZ,
                           env=dict(os.environ, SGI_DATABASE_URL=url, SGQ_UTILIZADOR_TESTE="1"), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    base = "http://127.0.0.1:%d" % porta
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(base + "/api/aparencia", timeout=2)
                break
            except Exception:
                time.sleep(0.5)
        api = Api(base)
        st, _r = api.pedir("POST", "/api/setup", {"nome": "Admin", "username": "adm", "senha": "senha-forte-123"})
        if st not in (200, 201):
            api.pedir("POST", "/api/login", {"username": "adm", "senha": "senha-forte-123"})
        semear(api)
        with sync_playwright() as p:
            nav = p.chromium.launch()
            for (w, h) in ((1366, 768), (1280, 720), (1920, 1080)):
                print("Janela %dx%d" % (w, h))
                ctx = nav.new_context(viewport={"width": w, "height": h})
                ctx.add_cookies(api.cookies())
                pg = ctx.new_page()
                erros = []
                pg.on("pageerror", lambda e: erros.append(str(e)))
                pg.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)
                pg.on("requestfailed", lambda rq: erros.append("pedido falhado: " + rq.url))
                pg.goto(base + "/")
                pg.wait_for_function("typeof entrarSecao==='function' && typeof U!=='undefined' && U", timeout=20000)
                for rot, cmd, lid in PAGINAS:
                    erros.clear()
                    pg.evaluate("()=>{" + cmd + "}")
                    pg.wait_for_timeout(1200)
                    verifica(not erros, "%s: sem erros no navegador" % rot, erros[:3])
                    tem = pg.locator("#lp-tb").count() > 0
                    if lid is None:
                        # Equipamentos: a lista vem dentro de uma sub-aba; só se confere que não há erros nem rolagem da página
                        pass
                    else:
                        verifica(tem, "%s: usa a lista padrão (#lp-tb)" % rot)
                    if lid == "plan":
                        de, ate = pg.evaluate("()=>LP.mes()")
                        vals = pg.evaluate("()=>[document.querySelector('[data-lpc=de]').value, document.querySelector('[data-lpc=ate]').value]")
                        verifica(vals == [de, ate] and de.endswith("-01"), "Planeamento: abre a filtrar o mês atual (%s a %s)" % (de, ate), vals)
                        verifica(pg.locator(".lp-per").count() == 1 and pg.evaluate("()=>document.querySelector('.lp-per').getBoundingClientRect().top > document.querySelector('.lp-f').getBoundingClientRect().bottom - 1"), "Planeamento: as datas ficam numa linha própria, por baixo dos filtros")
                        lerdatas = "()=>[document.querySelector('[data-lpc=de]').value, document.querySelector('[data-lpc=ate]').value]"
                        pg.click("[data-lp=mes][data-k='-1']")
                        pg.wait_for_timeout(300)
                        ant = pg.evaluate("()=>{const h=new Date();const a=new Date(h.getFullYear(),h.getMonth()-1,1),b=new Date(h.getFullYear(),h.getMonth(),0),p=n=>String(n).padStart(2,'0');return [`${a.getFullYear()}-${p(a.getMonth()+1)}-01`,`${b.getFullYear()}-${p(b.getMonth()+1)}-${p(b.getDate())}`]}")
                        verifica(pg.evaluate(lerdatas) == ant, "Planeamento: «◀ Mês anterior» vai para o mês anterior (%s a %s)" % tuple(ant), pg.evaluate(lerdatas))
                        pg.click("[data-lp=mes][data-k='1']")
                        pg.wait_for_timeout(300)
                        verifica(pg.evaluate(lerdatas) == [de, ate], "Planeamento: «Mês seguinte ▶» volta ao mês atual")
                        pg.click("[data-lp=mes][data-k='1']")
                        pg.wait_for_timeout(300)
                        seg = pg.evaluate(lerdatas)
                        verifica(seg[0] > ate and seg[0].endswith("-01"), "Planeamento: «Mês seguinte ▶» avança para o mês seguinte (%s)" % seg)
                        pg.click("[data-lp=mes][data-k='0']")
                        pg.wait_for_timeout(300)
                        verifica(pg.evaluate(lerdatas) == [de, ate], "Planeamento: «Mês atual» repõe o mês de hoje")
                        tot = pg.evaluate("()=>{const b=[...document.querySelectorAll('.lp-pilulas button')].find(x=>x.textContent.startsWith('Todas'));return +b.querySelector('small').textContent}")
                        verifica(tot == 40 - 0 and tot <= 40, "Planeamento: a contagem das abas segue o mês (todas as de prazo no mês: %s)" % tot)
                        pg.fill("[data-lpc=de]", "2000-01-01")
                        pg.dispatch_event("[data-lpc=de]", "change")
                        pg.wait_for_timeout(400)
                        pg.fill("[data-lpc=ate]", "2000-01-02")
                        pg.dispatch_event("[data-lpc=ate]", "change")
                        pg.wait_for_timeout(500)
                        pils = pg.evaluate("()=>Object.fromEntries([...document.querySelectorAll('.lp-pilulas button')].map(x=>[x.firstChild.textContent.trim(),+x.querySelector('small').textContent]))")
                        verifica(all(v == 0 for k, v in pils.items() if k != "Todas") and pils.get("Todas") == tot, "Planeamento: com datas sem tarefas, as abas zeram e «Todas» mantém o total", pils)
                        pg.click(".lp-pilulas button:has-text('Todas')")
                        pg.wait_for_timeout(400)
                        verifica(pg.locator("#lp-tb tr").count() > 0, "Planeamento: a aba «Todas» mostra as tarefas mesmo fora das datas")
                        verifica(pg.locator(".lp-aviso").count() == 1 and "Todas" in pg.inner_text(".lp-aviso"), "Planeamento: o aviso sobre as datas está visível")
                        pg.click("[data-lp=limpar]")
                        pg.wait_for_timeout(400)
                        verifica(pg.evaluate("()=>[document.querySelector('[data-lpc=de]').value, document.querySelector('[data-lpc=ate]').value]") == [de, ate], "Planeamento: «Limpar» volta ao mês atual")
                    if lid == "plan" and (w, h) == (1366, 768):
                        for inval in ("20266-03-05", "1700-03-05"):
                            pg.evaluate("(v)=>{const i=document.querySelector('[data-lpc=de]');i.value=v;i.dispatchEvent(new Event('change',{bubbles:true}))}", inval)
                            pg.wait_for_timeout(1100)
                            val = pg.evaluate("()=>[document.querySelector('[data-lpc=de]').value, document.querySelector('[data-lpc=de]').classList.contains('data-invalida')]")
                            verifica(val == ["", True], "Datas: ano fora do intervalo (%s) deixa a data vazia e o campo a vermelho" % inval, val)
                            verifica("ficou por preencher" in pg.inner_text("body"), "Datas: o aviso diz o dia e o mês que ficaram por preencher")
                        pg.evaluate("()=>{const i=document.querySelector('[data-lpc=de]');i.value='2026-03-05';i.dispatchEvent(new Event('change',{bubbles:true}))}")
                        pg.wait_for_timeout(300)
                        verifica(pg.evaluate("()=>document.querySelector('[data-lpc=de]').classList.contains('data-invalida')") is False, "Datas: ao escrever um ano válido o vermelho desaparece")
                        pg.click("[data-lp=limpar]")
                        pg.wait_for_timeout(300)
                    if lid == "lix" and (w, h) == (1366, 768):
                        ult = pg.evaluate("()=>{COLS._gravarLocal&&0;return [COLS.chaves('lix').slice(-1)[0], COLS.defs('lix').filter(d=>d.acao).map(d=>d.k)]}")
                        verifica(ult == ["acoes", ["acoes"]], "Reciclagem: a coluna de botões (Ver, Restaurar, Apagar) é sempre visível, no fim", ult)
                    if lid in ("mat", "un", "tp") and (w, h) == (1366, 768) and tem:
                        pg.click("#lp-tb tr >> nth=0 >> td >> nth=1")
                        pg.wait_for_timeout(500)
                        verifica(pg.locator("dialog[open]").count() > 0, "%s: clicar na linha abre a ficha" % rot)
                        pg.keyboard.press("Escape")
                        pg.evaluate("()=>{const d=document.querySelector('dialog[open]');if(d)d.close()}")
                        pg.wait_for_timeout(200)
                    # telas compostas: têm um bloco próprio (resumo do Consumo, ficha da EPS) por cima da lista; aí a página pode rolar
                    # telas compostas: têm um bloco próprio (resumo do Consumo, ficha da EPS) por cima da lista; aí a página pode rolar
                    if os.environ.get("DBG") and rot == os.environ["DBG"] and (w, h) == (1280, 720):
                        print("DBGT", pg.evaluate("()=>[tab,cfgSub,manSub,(document.querySelector('#app')||document.body).innerText.slice(0,300)]"))
                        print("DBG", pg.evaluate("()=>{const o=[];const f=(el,d)=>{for(const c of el.children){const r=c.getBoundingClientRect();if(r.height>0)o.push('  '.repeat(d)+c.tagName+'.'+c.className+'#'+c.id+' top='+Math.round(r.top)+' h='+Math.round(r.height));if(d<2&&r.height>0)f(c,d+1)}};f(document.querySelector('#app')||document.body,0);return o.join('\\n')}"))
                    composta = lid in ("cons", "sol_eps")
                    rol = pg.evaluate("()=>document.scrollingElement.scrollHeight - window.innerHeight")
                    if composta:
                        verifica(pg.locator("#lp-tb").count() == 1, "%s: a lista padrão está presente" % rot)
                        rol = 0
                    verifica(rol <= 1, "%s: a página não rola (excesso %spx)" % (rot, rol), pg.evaluate("()=>{const e=document.querySelector('.lp-sc');return e?[e.offsetHeight,e.style.maxHeight,Math.round(e.getBoundingClientRect().top)]:null}") if rol > 1 else "")
                    if tem:
                        pag = pg.locator("#lp-pg")
                        if pag.count() and not composta:
                            caixa = pag.bounding_box()
                            verifica(caixa is not None and caixa["y"] + caixa["height"] <= h + 1, "%s: a paginação fica visível por baixo" % rot, caixa)
                        if (w, h) == (1366, 768):
                            n0 = pg.locator("#lp-tb tr").count()
                            # a lista não pode encolher a cada tecla escrita na pesquisa (a altura é recalculada sem acumular)
                            pg.wait_for_timeout(700)  # deixa assentar o desenho (dados e ajuste de altura)
                            h0 = pg.evaluate("()=>document.querySelector('.lp-sc').offsetHeight")
                            pg.click("#lp-q")
                            pg.keyboard.type("a", delay=60)
                            pg.keyboard.press("Backspace")
                            pg.keyboard.type("e", delay=60)
                            pg.keyboard.press("Backspace")
                            pg.wait_for_timeout(300)
                            h1 = pg.evaluate("()=>document.querySelector('.lp-sc').offsetHeight")
                            ens = pg.locator("#lp-tb .lp-ens")
                            if ens.count():
                                ac = pg.inner_text("#lp-tb .lp-ens-acao") if pg.locator("#lp-tb .lp-ens-acao").count() else ""
                                verifica(pg.locator("#lp-tb .lp-ens b").count() == 1 and pg.locator("#lp-tb .lp-ens p").count() >= 1, "%s: o estado vazio explica para que serve" % rot)
                                verifica(pg.locator("#lp-tb .lp-ens button[data-lpens]").count() == 1 or "peça acesso" in ac or not pg.locator("#lp-tb .lp-ens-acao").count(), "%s: o estado vazio oferece a primeira ação (administrador vê o botão)" % rot, ac)
                            verifica(abs(h1 - h0) <= 1, "%s: escrever na pesquisa não muda a altura da lista" % rot, (h0, h1))
                            pg.fill("#lp-q", "zzzz-nada-assim")
                            pg.wait_for_timeout(500)
                            verifica(pg.locator("#lp-tb tr").count() <= 1, "%s: a pesquisa filtra as linhas" % rot, (n0, pg.locator("#lp-tb tr").count()))
                            pg.fill("#lp-q", "")
                            pg.wait_for_timeout(300)
                            verifica(pg.locator("#lp-tb tr").count() == n0, "%s: limpar a pesquisa repõe as linhas" % rot)
                            btn = pg.locator("[data-lp='cols'], [data-lpb='cols'], button:has-text('Colunas')").first
                            if btn.count():
                                btn.click()
                                pg.wait_for_timeout(700)
                                verifica(pg.locator("dialog[open], .lp-cols, .lp-menu").count() > 0, "%s: ⚙ Colunas abre" % rot)
                                vazios = pg.evaluate("()=>[...document.querySelectorAll('dialog[open] .rm-colit')].filter(x=>!x.innerText.trim()).length")
                                verifica(vazios == 0, "%s: ⚙ Colunas não lista a coluna de botões (ações são sempre visíveis)" % rot, vazios)
                                pg.keyboard.press("Escape")
                                pg.wait_for_timeout(200)
                if (w, h) == (1366, 768):
                    # ---- utilizador: janela larga, ações por módulo só com «Pode editar», busca, duplicar e relatório de acessos
                    erros.clear()
                    pg.evaluate("()=>{abrirCfg();cfgSub='pes';acSec='usr';render()}")
                    pg.wait_for_timeout(1200)
                    pg.click("#nu")
                    pg.wait_for_timeout(600)
                    larg = pg.evaluate("()=>document.getElementById('dlg').offsetWidth")
                    verifica(larg >= 1000, "Utilizador: a janela é larga (%dpx)" % larg)
                    # os painéis vêm recolhidos; abrir e fechar ao clicar no cabeçalho
                    verifica(pg.evaluate("()=>document.querySelector('.permsec[data-sbox=doc] .permsec-b').hidden"), "Permissões: os painéis das secções vêm recolhidos")
                    pg.click(".permsec[data-sbox=doc] .permsec-n")
                    verifica(not pg.evaluate("()=>document.querySelector('.permsec[data-sbox=doc] .permsec-b').hidden"), "Permissões: clicar no cabeçalho abre o painel")
                    ac = "()=>{const t=document.querySelector('tr.perm-ac[data-pa=docs]');return [!!t&&t.offsetHeight>0,t.classList.contains('perm-ac-off'),[...t.querySelectorAll('input')].every(i=>i.disabled)]}"
                    verifica(pg.evaluate(ac) == [True, False, False], "Permissões: com «Pode editar» as ações de Documentos estão visíveis e ativas", pg.evaluate(ac))
                    pg.click("input[name='pm-modulos-docs'][value='nada']")
                    verifica(pg.evaluate(ac) == [True, True, True], "Permissões: sem acesso ao módulo as ações continuam visíveis, mas acinzentadas e bloqueadas", pg.evaluate(ac))
                    pg.click("input[name='pm-modulos-docs'][value='editar']")
                    verifica(pg.evaluate(ac) == [True, False, False], "Permissões: voltando a «Pode editar» as ações voltam a poder marcar-se")
                    pg.click(".permsec[data-sbox=doc] .permsec-n")
                    verifica(pg.evaluate("()=>document.querySelector('.permsec[data-sbox=doc] .permsec-b').hidden"), "Permissões: clicar outra vez recolhe o painel")
                    pg.click(".permsec[data-sbox=doc] .permsec-n")
                    verifica("módulo" in pg.inner_text(".permsec[data-sbox=doc] .permsec-res"), "Permissões: o cabeçalho mostra o resumo da secção")
                    tot = pg.evaluate("()=>document.querySelectorAll('#perms tr.perm-m').length")
                    pg.fill("#pm-busca", "apagar")
                    pg.wait_for_timeout(200)
                    ver = pg.evaluate("()=>[...document.querySelectorAll('#perms tr.perm-m')].filter(t=>t.style.display!=='none').length")
                    verifica(0 < ver < tot, "Permissões: a busca «apagar» filtra os módulos (%d de %d)" % (ver, tot))
                    pg.fill("#pm-busca", "")
                    pg.click("[data-pm-tudo=editar][data-sec=doc]")
                    verifica(pg.evaluate("()=>document.querySelectorAll('tr.perm-ac[data-pa=docs] input[data-px]:checked').length")>=2, "Permissões: «Marcar tudo» liga as ações da secção")
                    pg.evaluate("()=>document.getElementById('dlg').close()")
                    pg.evaluate("()=>{const i=UL.findIndex(u=>u.papel!=='admin');if(i>=0)editUser(i)}")
                    pg.wait_for_timeout(500)
                    if pg.locator("#dup").count():
                        pg.click("#dup")
                        pg.wait_for_timeout(500)
                        verifica("mesmas permissões" in pg.inner_text("#dlg"), "Utilizador: «Duplicar» abre um novo com as mesmas permissões")
                    pg.evaluate("()=>{const d=document.getElementById('dlg');if(d.open)d.close()}")
                    pg.click("#nrel")
                    pg.wait_for_timeout(500)
                    verifica(pg.locator(".ar tbody tr").count() >= 1 and pg.locator("#ar-xl").count() == 1, "Relatório de acessos: matriz de utilizadores e botão de exportar")
                    pg.evaluate("()=>document.getElementById('dlg').close()")
                    verifica(not erros, "Utilizador/permissões: sem erros no navegador", erros[:3])
                    # ---- erros com solução
                    er = pg.evaluate("()=>[mensagemComSolucao(403,'Sem permissão'),mensagemComSolucao(401,'Sessão terminada'),mensagemComSolucao(500,'Erro interno'),mensagemComSolucao(409,'x'),mensagemComSolucao(400,'Nome em falta'),erroDeRede()]")
                    verifica(all(("Como resolver" in t) for t in er[:3]) and er[0].startswith("Sem permissão"), "Erros: 403/401/500 trazem «Como resolver» e mantêm o texto original", er)
                    verifica(mensagemComSolucao_igual(pg) , "Erros: mensagem que já traz solução não é duplicada")
                    # ---- QR: botão nas fichas, janela com o código e abertura direta pela ligação
                    erros.clear()
                    pg.evaluate("()=>{entrarSecao('rmm',true);tab='rm_eq';render()}")
                    pg.wait_for_timeout(1000)
                    rid = pg.evaluate("()=>rmS.d.equipamentos[0].id")
                    pg.evaluate("(id)=>rmA.eqAbrir({id})", rid)
                    pg.wait_for_timeout(900)
                    verifica(pg.locator("dialog[open] .qr-btn[data-qr=rmm]").count() == 1, "QR: a ficha do RMM tem o botão «QR»")
                    pg.locator("dialog[open] .qr-btn").click()
                    pg.wait_for_timeout(400)
                    verifica(pg.locator("#dlg-qr[open] svg").count() == 1 and "#qr=rmm:%d" % rid in pg.inner_text("#dlg-qr"), "QR: a janela mostra o código e a ligação do RMM")
                    import socket as _so
                    verifica(("://%s" % _so.gethostname()) in pg.inner_text("#dlg-qr"), "QR: a ligação usa o nome do computador do servidor em vez de «localhost»", pg.inner_text("#dlg-qr")[:200])
                    pg.evaluate("()=>document.getElementById('dlg-qr').close()")
                    pg.evaluate("()=>{const d=document.getElementById('dlg');if(d&&d.open)d.close()}")
                    eid = pg.evaluate("()=>EQ&&EQ.equipamentos&&EQ.equipamentos[0]?EQ.equipamentos[0].id:null")
                    if eid is None:
                        pg.evaluate("()=>{entrarSecao('maq',true);tab='equ';render()}")
                        pg.wait_for_timeout(1200)
                        eid = pg.evaluate("()=>EQ&&EQ.equipamentos&&EQ.equipamentos[0]?EQ.equipamentos[0].id:null")
                    if eid is not None:
                        pg.evaluate("(id)=>eqAbrir(id)", eid)
                        pg.wait_for_timeout(800)
                        verifica(pg.locator("dialog[open] .qr-btn[data-qr=equip]").count() == 1, "QR: a ficha do equipamento tem o botão «QR»")
                        pg.evaluate("()=>{const d=document.getElementById('dlg');if(d&&d.open)d.close()}")
                    pg2 = ctx.new_page()
                    pg2.goto(base + "/#qr=rmm:%d" % rid)
                    try:
                        pg2.wait_for_function("()=>document.querySelectorAll('dialog[open]').length>0", timeout=20000)
                    except Exception:
                        pass
                    verifica(pg2.locator("dialog[open]").count() >= 1 and "qr=" not in pg2.evaluate("()=>location.hash") and "rmm" in pg2.inner_text("dialog[open]").lower() + pg2.evaluate("()=>location.hash"), "QR: abrir a ligação do QR vai direto à ficha do RMM", pg2.evaluate("()=>[location.hash, document.querySelectorAll('dialog[open]').length]"))
                    pg2.close()
                    verifica(not erros, "QR: sem erros no navegador", erros[:3])
                ctx.close()
            # ---- tema claro e escuro: o texto tem de ser legível (contraste WCAG: 4,5:1; 3:1 em texto grande)
            print("Tema claro e escuro")
            JS_CONTRASTE = r'''()=>{
 const lin=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};
 const lum=c=>.2126*lin(c[0])+.7152*lin(c[1])+.0722*lin(c[2]);
 const rgba=s=>{const cs=s.match(/color\(srgb ([^)]+)\)/);if(cs){const q=cs[1].split('/')[0].trim().split(/\s+/).map(x=>parseFloat(x)*255);return[q[0],q[1],q[2],1]};const m=s.match(/rgba?\(([^)]+)\)/);if(!m)return[0,0,0,0];const p=m[1].split(',').map(x=>parseFloat(x));return[p[0],p[1],p[2],p.length>3?p[3]:1]};
 const fundo=el=>{const cad=[];for(let e=el;e;e=e.parentElement)cad.push(e);let b=[255,255,255];
   for(let i=cad.length-1;i>=0;i--){const c=rgba(getComputedStyle(cad[i]).backgroundColor);if(c[3]>0)b=[0,1,2].map(k=>c[k]*c[3]+b[k]*(1-c[3]))}return b};
 const out=[],vistos=new Set(),raiz=document.querySelector('dialog[open]')||document.querySelector('#app');
 const w=document.createTreeWalker(raiz,NodeFilter.SHOW_TEXT);
 while(w.nextNode()){const n=w.currentNode,t=n.textContent.trim();if(!t)continue;const el=n.parentElement;if(!el||vistos.has(el))continue;vistos.add(el);
  const cs=getComputedStyle(el);if(cs.visibility==='hidden'||cs.display==='none'||+cs.opacity===0)continue;const bb=el.getBoundingClientRect();if(bb.width<2||bb.height<2)continue;
  if(el.closest('[disabled],.perm-off,.perm-ac-off,[hidden],option,.note'))continue;
  const fg=rgba(cs.color),bg=fundo(el),a=fg[3],f2=[0,1,2].map(k=>fg[k]*a+bg[k]*(1-a));
  const L1=lum(f2),L2=lum(bg),cr=(Math.max(L1,L2)+.05)/(Math.min(L1,L2)+.05);
  const grande=parseFloat(cs.fontSize)>=18||(parseFloat(cs.fontSize)>=14&&+cs.fontWeight>=700);
  if(cr<(grande?3:4.5))out.push([Math.round(cr*100)/100,t.slice(0,30),el.tagName+'.'+(el.className||'').toString().slice(0,24)]);}
 return out.sort((a,b)=>a[0]-b[0]).slice(0,10)}'''
            ctxt = nav.new_context(viewport={"width": 1366, "height": 768})
            ctxt.add_cookies(api.cookies())
            pt = ctxt.new_page()
            erros = []
            pt.on("pageerror", lambda e: erros.append(str(e)))
            pt.goto(base + "/")
            pt.wait_for_function("typeof entrarSecao==='function' && typeof U!=='undefined' && U", timeout=20000)
            for tema_, nome_t in (("claro", "claro"), ("escuro", "escuro")):
                pt.evaluate("(t)=>{U.pref=Object.assign(U.pref||{},{tema:t});aplicarTema()}", tema_)
                verifica(pt.evaluate("()=>document.documentElement.getAttribute('data-theme')") == ("dark" if tema_ == "escuro" else "light"), "Tema %s: foi aplicado" % nome_t)
                for rot_, cmd_ in (("Início", "entrarSecao(null,true);render()"), ("Documentos", "entrarSecao('doc',true);tab='docs';render()"), ("Planeamento", "entrarSecao('doc',true);tab='plan';render()"),
                                   ("NC e Ações", "entrarSecao('nc',true);render()"), ("RMM", "entrarSecao('rmm',true);tab='rm_eq';render()"), ("Painel do RMM", "entrarSecao('rmm',true);tab='rm_pn';render()"),
                                   ("Painel de Máquinas", "entrarSecao('maq',true);render()"), ("Soldadura", "entrarSecao('sol',true);render()")):
                    pt.evaluate("()=>{" + cmd_ + "}")
                    pt.wait_for_timeout(900)
                    mau = pt.evaluate(JS_CONTRASTE)
                    verifica(not mau, "Tema %s › %s: todo o texto é legível (contraste)" % (nome_t, rot_), mau[:3])
                pt.evaluate("()=>{entrarSecao('rmm',true);tab='rm_eq';render()}")
                pt.wait_for_timeout(900)
                pt.evaluate("(id)=>rmA.eqAbrir({id})", pt.evaluate("()=>rmS.d.equipamentos[0].id"))
                pt.wait_for_timeout(900)
                mau = pt.evaluate(JS_CONTRASTE)
                verifica(not mau, "Tema %s › ficha do RMM: todo o texto é legível" % nome_t, mau[:3])
                pt.keyboard.press("Escape")
                pt.wait_for_timeout(300)
            pt.evaluate("()=>{U.pref=Object.assign(U.pref||{},{tema:'claro'});aplicarTema()}")
            verifica(not erros, "Tema claro/escuro: sem erros no navegador", erros[:3])
            # ---- só com o teclado: Tab chega à lista, Enter abre a ficha, Tab fica dentro da janela, Esc fecha e devolve o foco
            print("Teclado")
            erros.clear()
            pt.evaluate("()=>{entrarSecao('rmm',true);tab='rm_eq';render()}")
            pt.wait_for_timeout(1000)
            pt.evaluate("()=>{document.activeElement&&document.activeElement.blur();window.scrollTo(0,0)}")
            chegou = False
            for _ in range(120):
                pt.keyboard.press("Tab")
                if pt.evaluate("()=>!!document.activeElement&&document.activeElement.matches('#lp-tb tr[tabindex]')"):
                    chegou = True
                    break
            verifica(chegou, "Teclado: com Tab chega-se a uma linha da lista de RMM")
            if chegou:
                foco = pt.evaluate("()=>{const c=getComputedStyle(document.activeElement);return (c.outlineStyle!=='none'&&parseFloat(c.outlineWidth)>0)||c.boxShadow!=='none'||c.backgroundColor!==getComputedStyle(document.activeElement.parentElement).backgroundColor}")
                verifica(foco, "Teclado: a linha com o foco tem um sinal visível (contorno, sombra ou fundo)")
                pt.keyboard.press("Enter")
                pt.wait_for_timeout(1200)
                verifica(pt.locator("dialog[open]").count() == 1, "Teclado: Enter abre a ficha")
                dentro = True
                for _ in range(45):
                    pt.keyboard.press("Tab")
                    if not pt.evaluate("()=>{const a=document.activeElement;return !a||a===document.body||!!a.closest('dialog[open]')}"):  # «body» = o foco passou pelo ecrã do navegador
                        dentro = False
                        break
                verifica(dentro, "Teclado: Tab não sai da ficha aberta")
                pt.keyboard.press("Escape")
                pt.wait_for_timeout(500)
                verifica(pt.locator("dialog[open]").count() == 0, "Teclado: Esc fecha a ficha")
                verifica(pt.evaluate("()=>!!document.activeElement&&document.activeElement!==document.body"), "Teclado: ao fechar, o foco volta a um elemento da página (não se perde)")
            verifica(not erros, "Teclado: sem erros no navegador", erros[:3])
            # ---- etiqueta com o QR que abre a ficha, e leitor de QR
            print("Etiqueta QR e leitor de QR")
            erros.clear()
            pt.evaluate("()=>{entrarSecao('rmm',true);tab='rm_eq';render()}")
            pt.wait_for_timeout(1000)
            rid_q = pt.evaluate("()=>rmS.d.equipamentos[0].id")
            verifica(pt.locator("[data-qrl]").count() == 0, "Ler QR: desligado por agora, a lista de RMM não mostra o botão «Ler QR»")
            pt.evaluate("()=>{QR_LEITOR_ATIVO=true;render()}")  # o código do leitor continua guardado: ligado à força, tem de funcionar
            pt.wait_for_timeout(800)
            verifica(pt.locator("[data-qrl]").count() >= 1, "Ler QR (ligado à força): a lista de RMM tem o botão «Ler QR»")
            pt.evaluate("(id)=>rmA.eqAbrir({id})", rid_q)
            pt.wait_for_timeout(900)
            pt.locator("dialog[open] .qr-btn").click()
            pt.wait_for_timeout(500)
            pt.locator("#qr-imp").click()
            pt.wait_for_timeout(1500)
            verifica(pt.locator("dialog.cdlg[open] button", has_text="Etiqueta QR do RMM").count() == 1, "Etiqueta QR: havendo várias etiquetas, pergunta qual usar (a «Etiqueta QR do RMM» está na lista)")
            pt.locator("dialog.cdlg[open] button", has_text="Etiqueta QR do RMM").click()
            pt.wait_for_timeout(1500)
            verifica(pt.locator("#rl-gen").count() == 1, "Etiqueta QR: «Imprimir etiqueta» abre a etiqueta desenhada (modelo guardado)")
            svg_q = pt.evaluate("()=>{const g=document.getElementById('rl-gen');return g?g.querySelectorAll('#rg-pv svg').length:0}")
            verifica(svg_q >= 1, "Etiqueta QR: a etiqueta mostra o código QR", svg_q)
            lig_ = pt.evaluate("()=>qrLigDe('#qr=rmm:7')")
            verifica(lig_.startswith("http") and lig_.endswith("#qr=rmm:7") and "://" in lig_, "Etiqueta QR: o valor «#qr=…» vira a ligação completa do programa", lig_)
            pt.evaluate("()=>{const g=document.getElementById('rl-gen');g&&g.remove()}")
            pt.keyboard.press("Escape")
            pt.wait_for_timeout(300)
            verifica(pt.evaluate("()=>qrInterpretar('http://SERVIDOR-SGQ:8080/#qr=rmm:12')?.id===12&&qrInterpretar('SGQ:R:TE-001')?.cod==='TE-001'&&qrInterpretar('SGQ:E:001')?.tipo==='equip'&&qrInterpretar('qualquer coisa')===null"), "Ler QR: reconhece a ligação do programa e os códigos «SGQ:R:» e «SGQ:E:»")
            pt.locator("[data-qrl]").first.click()
            pt.wait_for_timeout(500)
            verifica(pt.locator("#dlg-qrl[open]").count() == 1, "Ler QR: o botão abre a janela do leitor")
            verifica(pt.locator("#qrl-ligar").count() == 1 or pt.locator("#qrl-motivo").count() == 1, "Ler QR: oferece a câmara ou explica porque não está disponível")
            pt.fill("#qrl-txt", "http://SERVIDOR-SGQ:8080/#qr=rmm:%d" % rid_q)
            pt.keyboard.press("Enter")
            pt.wait_for_timeout(1500)
            verifica(pt.locator("dialog#dlg[open]").count() == 1 and "TE-" in pt.inner_text("dialog#dlg[open]"), "Ler QR: escrever/colar o código abre a ficha do RMM")
            pt.keyboard.press("Escape")
            pt.wait_for_timeout(300)
            pt.evaluate("()=>{QR_LEITOR_ATIVO=false;render()}")
            pt.evaluate("()=>{entrarSecao('maq',true);tab='equ';render()}")
            pt.wait_for_timeout(900)
            verifica(pt.locator("[data-qrl]").count() == 0, "Ler QR: desligado, a lista de equipamentos também não mostra o botão")
            pt.evaluate("()=>{entrarSecao('maq',true);tab='equ';EQS.sub='rel';render()}")
            pt.wait_for_timeout(1200)
            verifica(pt.locator("[data-eq=rlnovo][data-t=etiqueta]").count() == 1, "Etiquetas: Máquinas voltou a oferecer «Nova etiqueta»")
            verifica(pt.evaluate("()=>[...document.querySelectorAll('#app table td')].some(t=>/Etiqueta QR do equipamento/.test(t.textContent))"), "Etiquetas: Máquinas traz o modelo «Etiqueta QR do equipamento»")
            verifica(not erros, "Etiqueta QR e leitor: sem erros no navegador", erros[:3])
            ctxt.close()
            # ---- telemóvel (390×844): fichas de Máquinas e RMM sem rolar para o lado, alvos de toque grandes
            print("Telemóvel 390x844")
            ctxm = nav.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
            ctxm.add_cookies(api.cookies())
            pm = ctxm.new_page()
            erros = []
            pm.on("pageerror", lambda e: erros.append(str(e)))
            pm.goto(base + "/")
            pm.wait_for_function("typeof entrarSecao==='function' && typeof U!=='undefined' && U", timeout=20000)
            transborda = "()=>[...document.querySelectorAll('#dlg *')].filter(x=>{const b=x.getBoundingClientRect();return b.width>0&&b.right>innerWidth+1&&!x.closest('.tw')&&!x.closest('.lp-w')}).length"
            pm.evaluate("()=>{entrarSecao('rmm',true);tab='rm_eq';render()}")
            pm.wait_for_timeout(1200)
            rid = pm.evaluate("()=>rmS.d.equipamentos[0].id")
            pm.evaluate("(id)=>rmA.eqAbrir({id})", rid)
            pm.wait_for_timeout(1000)
            verifica(pm.evaluate("()=>document.documentElement.scrollWidth<=innerWidth"), "Telemóvel: a ficha do RMM não faz a página rolar para o lado")
            verifica(pm.evaluate(transborda) == 0, "Telemóvel: nada na ficha do RMM sai do ecrã")
            verifica(pm.evaluate("()=>document.getElementById('dlg').getBoundingClientRect().height>=window.innerHeight-4"), "Telemóvel: a ficha do RMM ocupa o ecrã todo")
            verifica(pm.evaluate("()=>{const l=[...document.querySelectorAll('#dlg label.so-toque')].find(x=>/Tirar foto/.test(x.textContent));return !!l&&l.getBoundingClientRect().width>0&&!!l.querySelector('input[capture]')}"), "Telemóvel: a ficha do RMM tem «Tirar foto» (abre logo a câmara)")
            pm.keyboard.press("Escape")
            pm.wait_for_timeout(300)
            pm.evaluate("()=>{entrarSecao('maq',true);tab='equ';render()}")
            pm.wait_for_timeout(1200)
            eid = pm.evaluate("()=>EQ.equipamentos[0].id") if pm.evaluate("()=>typeof EQ!=='undefined'&&!!EQ.equipamentos") else None
            if eid is not None:
                pm.evaluate("(id)=>eqAbrir(id)", eid)
                pm.wait_for_timeout(1000)
                verifica(pm.evaluate(transborda) == 0, "Telemóvel: a ficha da máquina não tem nada fora do ecrã (o plano vira cartões)")
                verifica(pm.evaluate("()=>{const t=document.querySelector('#dlg table.eqpl');return !!t&&getComputedStyle(t.querySelector('tr:nth-child(2)')).display==='grid'}"), "Telemóvel: o plano de verificações é uma lista de cartões")
                verifica(pm.evaluate("()=>{const l=[...document.querySelectorAll('#dlg label.so-toque')].find(x=>/Tirar foto/.test(x.textContent));return !!l&&l.getBoundingClientRect().width>0&&!!l.querySelector('input[capture]')}"), "Telemóvel: a ficha da máquina tem «Tirar foto» (abre logo a câmara)")
                pm.evaluate("()=>{const b=[...document.querySelectorAll('#dlg button')].find(x=>/Registar interven/i.test(x.textContent));b&&b.click()}")
                pm.wait_for_timeout(1200)
                verifica(pm.evaluate(transborda) == 0, "Telemóvel: registar intervenção cabe no ecrã")
                verifica(pm.evaluate("()=>[...document.querySelectorAll('#dlg label.eqr')].every(x=>x.getBoundingClientRect().height>=40)"), "Telemóvel: cada verificação a marcar tem pelo menos 40 px de altura")
            else:
                verifica(False, "Telemóvel: não foi possível abrir a ficha de uma máquina")
            verifica(not erros, "Telemóvel: sem erros no navegador", erros[:3])

            # ---- telemóvel e tablet em pé: nenhuma aba nem janela corta ou rola para o lado; notificações cabem no ecrã
            JS_MEDE = r'''()=>{
 const iw=Math.min(innerWidth,window.visualViewport?visualViewport.width:innerWidth),raiz=document.querySelector('dialog[open]')||document.body;
 const rolante=e=>{for(let p=e.parentElement;p&&p!==document.body;p=p.parentElement){const o=getComputedStyle(p).overflowX;if((o==='auto'||o==='scroll')&&p.scrollWidth>p.clientWidth+1)return p}return null};
 const fora=[...raiz.querySelectorAll('*')].filter(x=>{const b=x.getBoundingClientRect();if(b.width<=0||b.height<=0||x.closest('#lat,#toasts'))return false;return (b.right>iw+1||b.left<-1)&&!rolante(x)}).slice(0,3).map(x=>x.tagName+'.'+(x.className||'').toString().slice(0,24)+' r='+Math.round(x.getBoundingClientRect().right));
 const roll=[...document.querySelectorAll('#app *, dialog[open] *')].filter(x=>{if(x.closest('#lat'))return false;const o=getComputedStyle(x).overflowX;return (o==='auto'||o==='scroll')&&x.scrollWidth>x.clientWidth+2&&x.getBoundingClientRect().width>0}).slice(0,3).map(x=>x.tagName+'.'+(x.className||'').toString().slice(0,22)+' '+x.scrollWidth+'>'+x.clientWidth);
 return {pag:(document.documentElement.scrollWidth>iw+1||innerWidth>iw+1)?Math.max(document.documentElement.scrollWidth,innerWidth):0,fora,roll}}'''
            for (lw, lh, nome_d) in ((390, 844, "telemóvel 390"), (768, 1024, "tablet 768")):
                print("Auditoria %s" % nome_d)
                ctxa = nav.new_context(viewport={"width": lw, "height": lh}, has_touch=True, is_mobile=True)
                ctxa.add_cookies(api.cookies())
                pa = ctxa.new_page()
                erros = []
                pa.on("pageerror", lambda e: erros.append(str(e)))
                pa.goto(base + "/")
                pa.wait_for_function("typeof entrarSecao==='function' && typeof U!=='undefined' && U", timeout=20000)
                mau_tot = []
                n_ab = 0
                for sk in pa.evaluate("()=>SECOES.map(s=>s[0])"):
                    pa.evaluate("(k)=>{entrarSecao(k,true)}", sk)
                    pa.wait_for_timeout(350)
                    for tb in pa.evaluate("()=>tabs().map(t=>t[0])"):
                        pa.evaluate("(t)=>{tab=t;render()}", tb)
                        pa.wait_for_timeout(750)
                        n_ab += 1
                        r_ = pa.evaluate(JS_MEDE)
                        if r_["pag"] or r_["fora"] or r_["roll"]:
                            mau_tot.append("%s/%s %s" % (sk, tb, r_))
                verifica(n_ab >= 25 and not mau_tot, "%s: nenhuma das %d abas corta nem rola para o lado" % (nome_d, n_ab), mau_tot[:3])
                # janelas dos botões «Novo…», «Importar», «⚙ Colunas»… das abas com lista
                mau_j, n_j = [], 0
                for sk, tb in (("doc", "docs"), ("doc", "plan"), ("nc", "nc_reg"), ("maq", "equ"), ("rmm", "rm_eq"), ("rmm", "rm_cal"), ("sol", "sol_ce"), ("sol", "sol_ep")):
                    pa.evaluate("(k)=>{entrarSecao(k,true)}", sk)
                    pa.wait_for_timeout(300)
                    pa.evaluate("(t)=>{tab=t;render()}", tb)
                    pa.wait_for_timeout(800)
                    lista_js = "[...document.querySelectorAll('#app button')].filter(b=>/^(＋|[+]|Nov|⚙|Import)/.test(b.textContent.trim())&&b.getBoundingClientRect().width>0&&!b.disabled)"
                    for k_ in range(min(4, pa.evaluate("()=>" + lista_js + ".length"))):
                        if not pa.evaluate("(k)=>{const L=" + lista_js + ";if(!L[k])return false;L[k].click();return true}", k_):
                            continue
                        pa.wait_for_timeout(600)
                        if pa.evaluate("()=>!!document.querySelector('dialog[open]')"):
                            n_j += 1
                            r_ = pa.evaluate(JS_MEDE)
                            if r_["pag"] or r_["fora"]:
                                mau_j.append("%s/%s #%d %s" % (sk, tb, k_, r_))
                            pa.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close())}")
                verifica(n_j >= 10 and not mau_j, "%s: nenhuma das %d janelas corta ou rola para o lado" % (nome_d, n_j), mau_j[:3])
                # «Ordenar por» nos cartões: seletor + sentido, na lista de documentos (só no telemóvel; no tablet também há cartões)
                pa.evaluate("(k)=>{entrarSecao(k,true)}", "doc")
                pa.wait_for_timeout(300)
                pa.evaluate("(t)=>{tab=t;render()}", "docs")
                pa.wait_for_timeout(1000)
                verifica(pa.locator(".mv-ord").first.is_visible() and pa.locator(".mv-ord-c option").count() >= 3, "%s: nos cartões aparece «Ordenar por» com as colunas da lista" % nome_d)
                cods = lambda: pa.evaluate("()=>[...document.querySelectorAll('#app table.t-cartoes td[data-l=\"Código\"]')].slice(0,4).map(x=>x.textContent.trim())")
                antes_o = cods()
                pa.select_option(".mv-ord-c", "cod")
                pa.wait_for_timeout(700)
                asc_o = cods()
                pa.click(".mv-ord-d")
                pa.wait_for_timeout(700)
                desc_o = cods()
                verifica(len(asc_o) >= 3 and asc_o == sorted(asc_o) and desc_o == sorted(desc_o, reverse=True) and asc_o != desc_o, "%s: «Ordenar por» Código ordena de forma crescente e o botão troca para decrescente" % nome_d, (asc_o, desc_o))
                pa.click(".mv-ord-d")
                pa.wait_for_timeout(700)
                verifica(cods() == asc_o and "Crescente" in pa.inner_text(".mv-ord-d"), "%s: o botão de sentido volta ao crescente" % nome_d)
                pa.select_option(".mv-ord-c", "")
                pa.wait_for_timeout(700)
                verifica(cods() == antes_o and pa.is_disabled(".mv-ord-d"), "%s: «Ordem normal» repõe a ordem inicial e desativa o botão de sentido" % nome_d)
                # janela «O que mudou» (Novidades) com «Entendi»: centrada e inteira (apanhou um erro real em Android)
                pa.evaluate("()=>svJanelaAviso('<h3>O que mudou</h3><h4>Versão 2026.38.6 — Telemóvel e tablet: nada corta nem rola para o lado</h4><ul><li>Notificações: o painel do sino ocupava mais largura do que o ecrã e saía pela esquerda. Agora ocupa a largura do telemóvel e abre logo por baixo do sino.</li></ul>')")
                pa.wait_for_timeout(500)
                nv = pa.evaluate("()=>{const d=document.querySelector('dialog[open]');if(!d)return null;const b=d.getBoundingClientRect();return [b.left,b.right,innerWidth,Math.round(visualViewport.width)]}")
                verifica(nv is not None and nv[2] == nv[3] and nv[0] >= 0 and nv[1] <= nv[3] + 1 and abs((nv[0] + nv[1]) / 2 - nv[3] / 2) < 4, "%s: a janela «O que mudou» fica centrada e inteira no ecrã" % nome_d, nv)
                pa.evaluate("()=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close())}")
                # painel das notificações
                pa.evaluate("()=>{entrarSecao(null,true);render()}")
                pa.wait_for_timeout(600)
                pa.click("#bell")
                pa.wait_for_timeout(900)
                cx = pa.evaluate("()=>{const p=document.querySelector('.notp');if(!p||p.hidden)return null;const b=p.getBoundingClientRect();return [b.left,b.right,b.top,b.bottom,innerWidth,innerHeight]}")
                verifica(cx is not None and cx[0] >= 0 and cx[1] <= cx[4] + 1 and cx[2] >= 0 and cx[2] < cx[5] - 100, "%s: o painel das notificações aparece inteiro dentro do ecrã" % nome_d, cx)
                pa.keyboard.press("Escape")
                verifica(not erros, "%s: sem erros no navegador" % nome_d, erros[:3])
                ctxa.close()
            ctxm.close()
            # no computador não existe a barra «Ordenar por» (os cabeçalhos das colunas fazem esse trabalho)
            ctxd = nav.new_context(viewport={"width": 1366, "height": 768})
            ctxd.add_cookies(api.cookies())
            pd_ = ctxd.new_page()
            pd_.goto(base + "/")
            pd_.wait_for_function("typeof entrarSecao==='function' && typeof U!=='undefined' && U", timeout=20000)
            pd_.evaluate("()=>{entrarSecao('doc',true);tab='docs';render()}")
            pd_.wait_for_timeout(1000)
            verifica(pd_.locator("table.t-cartoes").count() == 0 and not any(pd_.locator(".mv-ord").nth(i).is_visible() for i in range(pd_.locator(".mv-ord").count())), "Computador: a lista não vira cartões e não mostra «Ordenar por»")
            ctxd.close()
            # ---- imagens dos certificados: ligadas no arranque (82 imagens a 77 certificados); coluna «Imagem» e pré-visualização na ficha
            print("Soldadura: imagens dos certificados")
            ctxi = nav.new_context(viewport={"width": 1366, "height": 768})
            ctxi.add_cookies(api.cookies())
            pi = ctxi.new_page()
            erros_i = []
            pi.on("pageerror", lambda e: erros_i.append(str(e)))
            pi.goto(base + "/")
            pi.wait_for_function("typeof entrarSecao==='function' && typeof U!=='undefined' && U", timeout=20000)
            pi.evaluate("()=>{entrarSecao('sol',true);tab='sol_ce';solS.cv='li';render()}")
            pi.wait_for_timeout(1800)
            verifica(pi.evaluate("()=>[solS.d.certs.filter(c=>c.nimg).length,solS.d.certs.reduce((t,c)=>t+c.nimg,0)]") == [77, 82], "Imagens dos certificados: já vêm ligadas (82 imagens em 77 certificados)")
            verifica(not pi.evaluate("()=>!!document.querySelector('button[data-k=imagens]')") , "Imagens dos certificados: não há menu de importação (a ligação é automática)")
            ths_ = pi.evaluate("()=>[...document.querySelectorAll('#app table.lp-tab th, #app .lp-tab th')].map(t=>t.textContent.replace(/[↕▲▼]/g,'').trim())")
            verifica("Imagem" in ths_ and ths_.index("Imagem") == ths_.index("Soldador") + 1, "Soldadura › Lista completa: a coluna «Imagem» aparece em 2.º lugar por padrão, logo a seguir a «Soldador»", ths_)
            pi.evaluate("()=>{solS.cv='pr';render()}")
            pi.wait_for_timeout(1200)
            ths_p = pi.evaluate("()=>[...document.querySelectorAll('#app table.lp-tab th, #app .lp-tab th')].map(t=>t.textContent.replace(/[↕▲▼]/g,'').trim())")
            verifica("Imagem" in ths_p and ths_p.index("Imagem") == ths_p.index("Soldador") + 1, "Soldadura › Prazos: a coluna «Imagem» também aparece em 2.º lugar por padrão", ths_p)
            pi.evaluate("()=>{solS.cv='li';render()}")
            pi.wait_for_timeout(1200)
            pi.fill("#app input[placeholder^=Pesquisar]", "Nelson")
            pi.wait_for_timeout(900)
            verifica(pi.locator(".sol-cth").count() >= 3, "Soldadura › Lista completa: a coluna mostra as miniaturas das imagens", pi.locator(".sol-cth").count())
            pi.evaluate("()=>solA.abrir({id:solS.d.certs.find(c=>c.codigo==='CERT-0000').id})")
            pi.wait_for_timeout(1200)
            verifica(pi.locator("dialog[open] #sol-pi-chips .sol-ps-chip").count() == 2 and pi.locator("dialog[open] #sol-pi-chips .sol-ps-th").count() == 2, "Soldadura › ficha: as imagens do cadastro aparecem como etiquetas com miniatura")
            pi.keyboard.press("Escape")
            verifica(all(t in ths_ for t in ("Processo", "Junta", "Posições", "Passes", "EPS do ensaio", "Última validação interna")), "Soldadura › Lista completa: mostra as colunas dos campos preenchidos (processo, junta, posições, passes, EPS, última validação)", str(ths_))
            verifica(pi.evaluate("()=>typeof LP!=='undefined' && !!LP.def['sol_li'].colunas.img"), "Soldadura › Lista completa: «Imagem» é uma coluna normal da lista padrão (aparece em ⚙ Colunas e muda de lugar)")
            # filtro por imagem na lista de certificados
            pi.fill("#app input[placeholder^=Pesquisar]", "")
            pi.wait_for_timeout(500)
            sel_img = pi.locator("#app select:has(option:text-is('Todas as imagens'))")
            verifica(sel_img.count() == 1 and sel_img.locator("option", has_text="EPS01-PF").count() == 1, "Soldadura › Lista completa: filtro «Todas as imagens» com as imagens do cadastro")
            esperados = pi.evaluate("()=>solS.d.certs.filter(c=>c.imgs.some(i=>i.nome==='EPS01-PF.png')).length")
            sel_img.select_option(label="EPS01-PF")
            pi.wait_for_timeout(900)
            verifica(esperados > 1 and re.search(r"\b%d de \d+ certificados" % esperados, pi.inner_text("#app")), "Soldadura › Lista completa: filtrar por imagem mostra só os certificados que a usam", esperados)
            pi.evaluate("()=>{solS.cv='li';render()}")
            # administração › Cadastro de imagens
            pi.evaluate("()=>{entrarSecao('sol',true);tab='sol_ad';solS.adSub='imagens';render()}")
            pi.wait_for_timeout(1800)
            verifica("Cadastro de imagens" in pi.inner_text("#app") and pi.locator("#app .sol-cth-g").count() >= 20 and pi.locator("#app [data-sol=imNova]").count() == 1, "Soldadura › Administração › Cadastro de imagens: lista com miniaturas e botão «Adicionar imagem»")
            verifica(pi.evaluate("()=>document.documentElement.scrollHeight<=innerHeight+1"), "Soldadura › Cadastro de imagens: a página não rola")
            n_img0 = pi.evaluate("()=>solS.d.imagens.length")
            pi.click("#app [data-sol=imNova]")
            pi.wait_for_timeout(600)
            verifica(pi.locator("dialog[open] #sol-im-f").count() == 1 and pi.locator("dialog[open] [data-f=nome]").count() == 1 and "Imagem *" in pi.inner_text("dialog[open]") and "Nome *" in pi.inner_text("dialog[open]"), "Soldadura › Adicionar imagem: janela com ficheiro e nome (obrigatórios com *)")
            pi.click("dialog[open] [data-sol=imNovaOk]")
            pi.wait_for_timeout(500)
            verifica(pi.evaluate("()=>solS.d.imagens.length") == n_img0, "Soldadura › Adicionar imagem: sem ficheiro não adiciona")
            _png_ui = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360f8cfc0f01f0005000201a5f645400000000049454e44ae426082")
            pi.set_input_files("dialog[open] #sol-im-f", files=[{"name": "ficheiro-qualquer.png", "mimeType": "image/png", "buffer": _png_ui}])
            pi.wait_for_timeout(400)
            verifica(pi.locator("dialog[open] #sol-im-pv img").count() == 1 and pi.input_value("dialog[open] [data-f=nome]") == "ficheiro-qualquer", "Soldadura › Adicionar imagem: pré-visualização e nome sugerido a partir do ficheiro")
            pi.fill("dialog[open] [data-f=nome]", "TESTE UI - Canto PB")
            pi.click("dialog[open] [data-sol=imNovaOk]")
            pi.wait_for_timeout(1500)
            verifica(pi.evaluate("()=>solS.d.imagens.some(i=>i.nome==='TESTE UI - Canto PB')") and pi.evaluate("()=>solS.d.imagens.length") == n_img0 + 1, "Soldadura › Adicionar imagem: a imagem entra no cadastro com o nome dado")
            _novo = pi.evaluate("()=>solS.d.imagens.find(i=>i.nome==='TESTE UI - Canto PB').id")
            api.pedir("DELETE", "/api/sol/imagens/%d" % _novo, None)
            pi.evaluate("()=>solA.imEd({id:solS.d.imagens[0].id})")
            pi.wait_for_timeout(900)
            verifica(pi.locator("dialog[open] .sol-imgv img").count() == 1 and pi.locator("dialog[open] [data-f=nome]").count() == 1 and "Nome *" in pi.inner_text("dialog[open]"), "Soldadura › Cadastro de imagens: janela da imagem (pré-visualização, nome obrigatório com *)")
            pi.keyboard.press("Escape")
            verifica(not erros_i, "Imagens dos certificados: sem erros no navegador", erros_i[:3])
            # aba EPS e habilitados: a miniatura da EPS não é afetada pelas miniaturas dos certificados e os detalhes podem ocultar-se para dar espaço à lista
            pi.evaluate("()=>{localStorage.removeItem('sgq-sol-eps-det');entrarSecao('sol',true);tab='sol_ep';solS.epsAberta=1;solS.eps=1;render()}")
            pi.wait_for_timeout(1500)
            alt_eps = lambda: pi.evaluate("()=>{const t=document.querySelector('#lp-tb');const w=t.closest('.tw,.lp-tw,.rm-tw')||t.parentElement;const R=w.getBoundingClientRect();return Math.round(Math.max(0,Math.min(R.bottom,innerHeight)-R.top))}")
            h_ant = alt_eps()
            verifica(pi.evaluate("()=>{const i=document.querySelector('.sol-anx img.sol-th');return !i||i.getBoundingClientRect().height>60}"), "Soldadura › EPS: a miniatura do anexo da EPS não fica achatada")
            pi.click("[data-sol=epsDet]")
            pi.wait_for_timeout(1000)
            h_dep = alt_eps()
            verifica(h_dep > h_ant + 60 and pi.evaluate("()=>localStorage.getItem('sgq-sol-eps-det')") == "0" and pi.locator(".sol-eh0").count() == 1, "Soldadura › EPS: «Ocultar detalhes» dá mais altura à lista de soldadores e fica lembrado", (h_ant, h_dep))
            verifica(pi.evaluate("()=>document.documentElement.scrollHeight<=innerHeight+1"), "Soldadura › EPS: a página continua sem rolar")
            pi.click("[data-sol=epsDet]")
            pi.wait_for_timeout(800)
            verifica(pi.locator(".sol-eh0").count() == 0 and alt_eps() == h_ant, "Soldadura › EPS: «Mostrar detalhes» volta ao tamanho de antes")
            # EPS: a lista padrão, abrir uma EPS pela linha e voltar; Dados a corrigir também em lista
            pi.evaluate("()=>{entrarSecao('sol',true);tab='sol_ep';solS.epsAberta=null;render()}")
            pi.wait_for_timeout(1200)
            verifica(pi.locator("#lp-tb tr").count() >= 1 and "Ações" in pi.inner_text("#app") and pi.locator("#app [data-lp=pilula]").count() >= 3, "Soldadura › EPS: lista padrão com todas as EPS, filtros e coluna Ações")
            verifica(pi.evaluate("()=>document.documentElement.scrollHeight<=innerHeight+1"), "Soldadura › EPS: a lista não faz a página rolar")
            pi.click("#lp-tb tr >> nth=0")
            pi.wait_for_timeout(1000)
            verifica(pi.evaluate("()=>solS.epsAberta")==1 and pi.locator("[data-sol=epsLista]").count()==1 and "Soldadores com certificado aplicável" in pi.inner_text("#app"), "Soldadura › EPS: clicar na linha abre a EPS com os soldadores habilitados")
            pi.click("[data-sol=epsLista]")
            pi.wait_for_timeout(800)
            verifica(pi.evaluate("()=>solS.epsAberta")==None and pi.locator("#lp-tb tr").count() >= 1, "Soldadura › EPS: «← Todas as EPS» volta à lista")
            pi.evaluate("()=>{entrarSecao('sol',true);tab='sol_co';render()}")
            pi.wait_for_timeout(1200)
            verifica(pi.locator("#lp-tb").count() == 1 and "Origem" in pi.inner_text("#app"), "Soldadura › Dados a corrigir: lista padrão")
            # aba Validações: registo interno/externo em duas sub-abas
            pi.evaluate("()=>{entrarSecao('sol',true);tab='sol_va';solS.vv='int';render()}")
            pi.wait_for_timeout(1500)
            verifica(pi.locator("#app [data-sol=vv]").count() == 2 and pi.locator("#app [data-sol=valNova]").count() == 1, "Soldadura › Validações: duas sub-abas (Internas, Externas) e o botão de registar", (pi.locator("#app [data-sol=vv]").count(), pi.locator("#app [data-sol=valNova]").count(), pi.evaluate("()=>tab+'|'+document.querySelector('#app').innerText.slice(0,120)")))
            verifica(pi.evaluate("()=>document.documentElement.scrollHeight<=innerHeight+1"), "Soldadura › Validações: a página não rola")
            verifica(pi.evaluate("()=>solS.d.vals.length")>0 and pi.locator("#lp-tb tr").count() > 0, "Soldadura › Validações: o registo inicial aparece na lista")
            sit = pi.evaluate("""()=>{
              const L=[{id:1,grupo:9,tipo:'int',data:'2026-01-10',ate:'2026-07-10',anulada:false},{id:2,grupo:9,tipo:'int',data:'2026-06-01',ate:'2026-12-01',anulada:false},
                       {id:3,grupo:9,tipo:'int',data:'2027-01-01',ate:'2099-12-31',anulada:false},{id:4,grupo:9,tipo:'int',data:'2027-02-01',ate:'2099-12-31',anulada:true},
                       {id:5,grupo:8,tipo:'int',data:'1999-01-10',ate:'1999-07-10',anulada:false},{id:6,grupo:9,tipo:'ext',data:'2025-01-01',ate:'2099-01-01',anulada:false}];
              return L.map(v=>solValSit(v,L)).join('')}""")
            verifica(sit == "ssvaxv", "Soldadura › Validações: só a mais recente de cada certificado e tipo é válida (as anteriores ficam «Substituídas», a anulada não conta)", sit)
            pi.click("#app [data-sol=vv][data-k=ext]")
            pi.wait_for_timeout(900)
            verifica("Entidade" in pi.inner_text("#app") and "Nova validade" in pi.inner_text("#app"), "Soldadura › Validações › Externas: colunas da entidade e da nova validade")
            pi.click("#app [data-sol=valNova]")
            pi.wait_for_timeout(700)
            verifica(pi.locator("dialog[open] [data-f=entidade]").count() == 1 and pi.locator("dialog[open] [data-f=ate]").count() == 1 and "Certificado *" in pi.inner_text("dialog[open]"), "Soldadura › Validações: o diálogo da externa pede entidade e nova validade (campos obrigatórios com *)")
            pi.keyboard.press("Escape")
            pi.evaluate("()=>solA.abrir({id:solS.d.certs.find(c=>c.codigo==='CERT-0000').id,sec:'val'})")
            pi.wait_for_timeout(1300)
            verifica("Validações" in pi.evaluate("()=>[...document.querySelectorAll('dialog[open] h4')].map(h=>h.textContent).join('|')") and pi.locator("dialog[open] [data-sol=valAba]").count() == 2, "Soldadura › ficha: secção «Validações» com as abas Internas e Externas")
            pi.keyboard.press("Escape")
            # Nova versão com anexo e «Juntar a outro certificado»
            pi.evaluate("()=>{entrarSecao('sol',true);tab='sol_ce';solS.cv='li';render()}")
            pi.wait_for_timeout(1200)
            pi.evaluate("()=>solA.versao({id:solS.d.certs.find(c=>c.codigo==='CERT-0000').id})")
            pi.wait_for_timeout(1200)
            verifica(pi.evaluate("()=>['ult_validacao','prox_validacao'].every(f=>{const t=document.querySelector('dialog[open] [data-f='+f+']');return t&&t.disabled})"), "Soldadura › Ficha do certificado: «Última» e «Próxima» validação são só de leitura (vêm das validações)")
            verifica(pi.locator("dialog[open] #sol-novo-up").count() == 1 and "não precisa de o remover" in pi.inner_text("dialog[open]"), "Soldadura › Nova versão: permite anexar o novo PDF (o antigo fica na sua versão)")
            pi.keyboard.press("Escape")
            # Novo certificado com PDF anexado: o ficheiro tem de ficar guardado no certificado criado
            pi.evaluate("()=>{entrarSecao('sol',true);tab='sol_ce';solS.cv='li';render()}")
            pi.wait_for_timeout(1000)
            pi.evaluate("()=>solA.novo()")
            pi.wait_for_timeout(1000)
            pi.fill("dialog[open] [data-f=soldador_num]", "99901")
            pi.fill("dialog[open] [data-f=soldador_nome]", "Soldador Anexo Teste")
            pi.fill("dialog[open] [data-f=codigo]", "ANEXO-TESTE-1")
            pi.fill("dialog[open] [data-f=execucao]", "2026-06-01")
            pi.fill("dialog[open] [data-f=vencimento]", "2030-01-31")
            pi.set_input_files("dialog[open] #sol-novo-up", {"name": "certificado-novo.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 novo certificado"})
            pi.wait_for_timeout(300)
            verifica("certificado-novo.pdf" in pi.inner_text("dialog[open] .drop.cheio"), "Caixa de anexos: mostra o nome do ficheiro escolhido (antes parecia que não entrava nada)")
            pi.set_input_files("dialog[open] #sol-novo-up", {"name": "relatorio-ensaio.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 ensaio"})
            pi.wait_for_timeout(200)
            pi.set_input_files("dialog[open] #sol-novo-up", {"name": "foto-junta.png", "mimeType": "image/png", "buffer": b"\x89PNG\r\n\x1a\n"})
            pi.wait_for_timeout(300)
            cx_ = pi.inner_text("dialog[open] .drop.cheio")
            verifica("certificado-novo.pdf" in cx_ and "relatorio-ensaio.pdf" in cx_ and "foto-junta.png" in cx_ and "3 ficheiros" in cx_, "Caixa de anexos: escolher outra vez ACRESCENTA (não substitui os anteriores)", cx_)
            pi.locator("dialog[open] .drop.cheio [data-dzx='1']").click()
            pi.wait_for_timeout(200)
            cx_ = pi.inner_text("dialog[open] .drop.cheio")
            verifica("relatorio-ensaio.pdf" not in cx_ and "foto-junta.png" in cx_ and "2 ficheiros" in cx_, "Caixa de anexos: o «×» tira só esse ficheiro", cx_)
            verifica(pi.locator("dialog.cdlg[open]").count() == 0, "Caixa de anexos: o «×» não abre o aviso de «alterações por guardar»", pi.inner_text("dialog.cdlg[open]") if pi.locator("dialog.cdlg[open]").count() else "")
            pi.locator("dialog[open] [data-sol=guardar]").click()
            pi.wait_for_timeout(3000)
            tx_ = pi.inner_text("dialog[open]") if pi.locator("dialog[open]").count() else ""
            verifica("certificado-novo.pdf" in tx_ and "foto-junta.png" in tx_ and "relatorio-ensaio.pdf" not in tx_, "Soldadura › Novo certificado: os anexos escolhidos (vários) ficam guardados no certificado criado, sem o que foi retirado", (tx_ + " | toasts: " + pi.inner_text("#toasts"))[:400])
            verifica("outros anexos" in tx_.lower() and "não saem nos relatórios" in tx_.lower(), "Soldadura › Ficha do certificado: secção «Outros anexos» (consulta, fora dos relatórios)")
            verifica("Prevista" in tx_ and "Confirmar" in tx_ and "Execução do ensaio" in tx_, "Soldadura › Novo certificado: a execução vira a 1.ª validação interna e as seguintes ficam «Previstas» com o botão «Confirmar»", tx_[:600])
            pi.keyboard.press("Escape")
            # Registar validação interna com anexo: aparece na tabela de validações da ficha do certificado
            cid_v = pi.evaluate("()=>solS.d.certs.find(c=>c.codigo==='CERT-0000').id")
            pi.evaluate("(i)=>solA.valNova({tipo:'int',id:i,vol:i})", cid_v)
            pi.wait_for_timeout(800)
            pi.fill("dialog[open] [data-f=data]", "2026-11-20")
            pi.fill("dialog[open] [data-f=por]", "Teste Anexo")
            pi.set_input_files("dialog[open] #sol-val-up", {"name": "ata-interna.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 ata interna"})
            pi.wait_for_timeout(300)
            verifica("ata-interna.pdf" in pi.inner_text("dialog[open] .drop.cheio"), "Validação interna: a caixa de anexos mostra o ficheiro escolhido")
            pi.set_input_files("dialog[open] #sol-val-up", {"name": "registo-interno.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 registo"})
            pi.wait_for_timeout(300)
            pi.locator("dialog[open] [data-sol=valGuardar]").click()
            pi.wait_for_timeout(3000)
            tv_ = pi.inner_text("dialog[open]")
            verifica("ata-interna.pdf" in tv_ and "registo-interno.pdf" in tv_ and "Validação interna de" in tv_, "Validação interna: o anexo aparece na ficha do certificado (tabela de validações e lista de ficheiros)", tv_[-500:] + " | " + pi.inner_text("#toasts"))
            pi.keyboard.press("Escape")
            # Manutenção › Geral: opção do suporte para apagar cadastros de Máquinas já usados
            pi.evaluate("()=>{GER=null;U.manutencao=true;abrirCfg();cfgSub='man';manSub='ger';render()}")
            pi.wait_for_timeout(1800)
            verifica(pi.locator("#ger-eqapagar").count() == 1 and not pi.locator("#ger-eqapagar").is_checked(), "Manutenção › Geral: opção «Permitir apagar cadastros de Máquinas que já foram usados» (desligada por omissão)")
            # Máquinas: nomes novos (Intervenções, Preventiva/Corretiva) e duração em horas + minutos
            pi.evaluate("()=>{entrarSecao('maq',true);tab='equ';EQS.sub='reg';render()}")
            pi.wait_for_timeout(1500)
            sub_txt = pi.inner_text(".subnav")
            verifica("Intervenções" in sub_txt and "Registo de tempos" not in sub_txt, "Máquinas: a sub-aba chama-se «Intervenções» (já não «Registo de tempos»)", sub_txt)
            pil = pi.inner_text("#app")
            verifica("Intervenção Corretiva" in pil and "Intervenção Preventiva" in pil and "Extras" not in pil, "Máquinas › Intervenções: abas «Intervenção Corretiva» e «Intervenção Preventiva» (já não Extras / Verificações)")
            pi.evaluate("()=>{const q=EQ.equipamentos.find(x=>x.plano.length)||EQ.equipamentos[0];EQS.ed={id:q.id,L:q.plano.map(l=>({...l})),q:''};eqFicha()}")
            pi.wait_for_timeout(800)
            ft = pi.inner_text("dialog[open]")
            verifica("Histórico de intervenções preventivas" in ft and "Histórico de intervenções corretivas" in ft and ("Ainda sem intervenções corretivas" in ft or "intervenção(ões) corretiva(s)" in ft), "Máquinas › Ficha do equipamento: tem o histórico de intervenções corretivas")
            pi.keyboard.press("Escape")
            # Movimentos › Novo movimento: compra com fornecedor e valor
            api.pedir("POST", "/api/equip/fornecedores", {"nome": "Fornecedor da compra", "ativo": True})
            pi.evaluate("async()=>{await carregarEqu()}")
            pi.evaluate("()=>{entrarSecao('maq',true);tab='maq_mt';EQS.sub='mat';EQS.cms='mov';render()}")
            pi.wait_for_timeout(900)
            verifica(pi.locator("[data-eq=mvnovo]").count() == 1, "Máquinas › Movimentos: tem o botão «Novo movimento»")
            pi.locator("[data-eq=mvnovo]").click()
            pi.wait_for_timeout(500)
            verifica(pi.locator("dialog[open] #mn4").count() == 1 and pi.locator("dialog[open] #mn-forn").is_visible(), "Novo movimento: compra mostra o fornecedor")
            pi.select_option("#mn0", "saida_man")
            pi.wait_for_timeout(200)
            verifica(not pi.locator("#mn-forn").is_visible() and "Motivo *" in pi.inner_text("#mn-mr"), "Novo movimento: saída esconde fornecedor/valor e pede o motivo")
            pi.select_option("#mn0", "compra")
            pi.fill("#mn2", "3")
            pi.fill("#mn5", "2.5")
            pi.wait_for_timeout(200)
            verifica("7,5" in pi.inner_text("#mn-tot") or "7.5" in pi.inner_text("#mn-tot"), "Novo movimento: mostra o total da linha (3 × 2,5)", pi.inner_text("#mn-tot"))
            pi.locator("dialog[open] [data-eq=mvsv]").click()
            pi.wait_for_timeout(300)
            verifica("fornecedor" in pi.inner_text("#toasts").lower() and pi.locator("dialog[open]").count() == 1, "Novo movimento: a compra sem fornecedor é recusada na tela (aviso)", pi.inner_text("#toasts"))
            pi.wait_for_timeout(6500)  # deixa passar o aviso anterior
            pi.select_option("#mn4", index=1)
            pi.locator("dialog[open] [data-eq=mvsv]").click()
            pi.wait_for_timeout(1500)
            LIN = "tr[data-lpk]"
            verifica(pi.locator("dialog[open]").count() == 0 and pi.locator(LIN, has_text="Compra").count() >= 1, "Novo movimento: a compra aparece na lista de movimentos (lista padrão)")
            verifica(pi.locator("[data-lp=pilula]").count() >= 6 and pi.locator("#lp-n").count() == 1, "Movimentos: usa a lista padrão (abas com contagem e total)")
            # Movimentos: detalhe, anexos e estorno
            pi.evaluate("()=>{EQS.cms='mov';render()}")
            pi.wait_for_timeout(900)
            pi.locator(LIN, has_text="Compra").first.click()
            pi.wait_for_timeout(900)
            dt_ = pi.inner_text("dialog[open]")
            verifica("Fornecedor da compra" in dt_ and "Valor total" in dt_ and "7,5" in dt_.replace(".", ",") and "Stock antes" in dt_ and "Registado por" in dt_, "Movimentos: clicar na linha abre os detalhes (fornecedor, valor, stock antes/depois, quem)", dt_[:300])
            verifica(pi.locator("dialog[open] [data-eq=cmed]").count() == 1 and pi.locator("dialog[open] [data-eq=cfed]").count() == 1, "Movimentos: detalhe tem atalhos para o material e o fornecedor")
            verifica(pi.locator("dialog[open] #mv-fin").count() == 1 and "Sem anexos" in dt_, "Movimentos: detalhe permite anexar a fatura")
            pi.set_input_files("#mv-fin", {"name": "fatura.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 teste"})
            pi.wait_for_timeout(1800)
            verifica("fatura.pdf" in pi.inner_text("dialog[open]"), "Movimentos: o anexo aparece no detalhe")
            pi.locator("dialog[open] [data-eq=mvest]").click()
            pi.wait_for_timeout(300)
            pi.locator("dialog[open] [data-eq=mvestgo]").click()
            pi.wait_for_timeout(600)
            verifica("motivo" in pi.inner_text("#toasts").lower() and pi.locator("dialog[open] #mve").count() == 1, "Estorno: exige o motivo", pi.inner_text("#toasts"))
            pi.wait_for_timeout(6500)
            pi.fill("#mve", "Teste de estorno")
            pi.locator("dialog[open] [data-eq=mvestgo]").click()
            pi.wait_for_timeout(3500)
            dt_ = pi.inner_text("dialog[open]")
            verifica("(estornado)" in dt_ and "Estornado por" in dt_ and pi.locator("dialog[open] [data-eq=mvest]").count() == 0, "Estorno: o movimento fica marcado como estornado e já não se estorna de novo", dt_[:200] + " | toasts: " + pi.inner_text("#toasts"))
            pi.locator("dialog[open] [data-eq=cmed]").click()
            pi.wait_for_timeout(900)
            verifica("#mv-det" not in pi.content() or pi.locator("#mv-det").count() == 0, "Movimentos › Abrir material: abre a ficha do material")
            pi.keyboard.press("Escape")
            pi.wait_for_timeout(900)
            verifica(pi.locator("dialog[open] #mv-det").count() == 1, "Movimentos › Abrir material: ao fechar a ficha volta ao movimento que estava aberto")
            # Cancelar (≠ estornar) e apagar
            novo_id = pi.evaluate("""async()=>{const b=EQS.mv.d.linhas.find(l=>l.tipo==='compra');
              const r=await jpost('/api/equip/movimentos','POST',{tipo:'compra',mid:b.mid,q:1,fornecedorId:b.fid,valor:2,doc:'CANC'});
              await eqAtualizar();EQS.mv.k='';await eqMovCarregar();eqMovDetalhe(r.id);return r.id}""")
            pi.wait_for_timeout(1500)
            verifica(pi.locator("dialog[open] [data-eq=mvcanc]").count() == 1 and pi.locator("dialog[open] [data-eq=mvest]").count() == 1 and pi.locator("dialog[open] [data-eq=mvapg]").count() == 1, "Movimento: o detalhe tem Cancelar…, Estornar… e Apagar…")
            pi.locator("dialog[open] [data-eq=mvcanc]").click()
            pi.wait_for_timeout(300)
            verifica("não chegou a concretizar-se" in pi.inner_text("dialog[open]"), "Cancelar: explica a diferença para o estorno")
            pi.fill("#mve", "Fornecedor não entregou")
            pi.locator("dialog[open] [data-eq=mvestgo]").click()
            pi.wait_for_timeout(3500)
            dt_ = pi.inner_text("dialog[open]")
            verifica("(cancelado)" in dt_ and "Cancelado por" in dt_, "Cancelar: o movimento fica marcado como cancelado (não «estornado»)", dt_[:200])
            pi.locator("dialog[open] [data-eq=mvapg]").click()
            pi.wait_for_timeout(400)
            verifica("já foi cancelado" in pi.inner_text("dialog[open]") and pi.locator("dialog[open] #mve").count() == 0, "Apagar: já cancelado não pede motivo e avisa que o stock não muda")
            pi.locator("dialog[open] [data-eq=mvapggo]").click()
            pi.wait_for_timeout(3000)
            verifica(pi.locator("dialog[open]").count() == 0 and not pi.evaluate("(i)=>EQS.mv.d.linhas.some(l=>l.id===i||l.estde===i)", novo_id), "Apagar: a janela fecha e o movimento sai da lista")
            pi.evaluate("()=>{EQS.cms='mov';render()}")
            pi.wait_for_timeout(500)
            pi.locator(LIN, has_text="Compra").first.click()
            pi.wait_for_timeout(1000)
            pi.keyboard.press("Escape")
            pi.wait_for_timeout(500)
            verifica(pi.locator(LIN, has_text="(estornado)").count() >= 1 and pi.locator(LIN, has_text="Estorno").count() >= 1, "Movimentos: a lista mostra o original estornado e o estorno")
            # Histórico de preços
            pi.evaluate("()=>eqPrecos(EQS.mv.d.linhas.find(l=>l.tipo==='compra').mid)")
            pi.wait_for_timeout(900)
            verifica("Histórico de preços" in pi.inner_text("dialog[open]"), "Material: histórico de preços abre (mesmo sem compras válidas)")
            pi.keyboard.press("Escape")
            # Contagem de inventário em lote
            pi.evaluate("()=>{EQS.cms='cont';render()}")
            pi.wait_for_timeout(900)
            q0 = pi.locator("input.ctq").first
            q0.fill("123")
            pi.wait_for_timeout(300)
            verifica(pi.locator("#ct-apl").is_enabled() and "(1)" in pi.inner_text("#ct-apl") and "1</b> material(is) contado(s)" in pi.inner_html("#ct-res"), "Contagem: escrever uma quantidade ativa «Aplicar contagem» e atualiza o resumo")
            pi.fill("#lp-q", "zzzz-nada")
            pi.wait_for_timeout(500)
            pi.fill("#lp-q", "")
            pi.wait_for_timeout(500)
            verifica(pi.locator("input.ctq").first.input_value() == "123", "Contagem: o que foi escrito fica guardado ao pesquisar")
            pi.locator("#ct-apl").click()
            pi.wait_for_timeout(500)
            pi.locator("dialog[open] [data-eq=ctgo]").click()
            pi.wait_for_timeout(1800)
            verifica("Contagem aplicada" in pi.inner_text("#toasts") and pi.locator("input.ctq").first.input_value() == "", "Contagem: aplicar gera os ajustes e limpa a contagem", pi.inner_text("#toasts"))
            # Material: sem «Stock mínimo», «Grupo» sem o texto entre parênteses, fornecedor do cadastro com atalho «＋»
            pi.evaluate("()=>{entrarSecao('maq',true);tab='maq_mt';EQS.sub='mat';EQS.cms='lista';render();eqMatForm(0)}")
            pi.wait_for_timeout(800)
            mt_txt = pi.inner_text("dialog[open]")
            pi.keyboard.press("Escape")
            abas = pi.evaluate("()=>[...document.querySelectorAll('[data-t]')].map(b=>b.textContent.replace('☆','').replace('★','').trim()).filter(x=>x)")
            verifica([a for a in abas if a in ("Painel", "Equipamentos", "Materiais", "Cadastros", "Administração")] == ["Painel", "Equipamentos", "Materiais", "Cadastros", "Administração"], "Máquinas: abas do topo na ordem Painel, Equipamentos, Materiais, Cadastros, Administração", abas)
            pi.evaluate("()=>{tab='cad';EQS.sub='eq';render()}")
            pi.wait_for_timeout(500)
            sub_cad = pi.evaluate("()=>[...document.querySelectorAll('.sub2 button')].map(b=>b.textContent.trim())")
            verifica(sub_cad == ["Equipamentos", "Tipos de intervenção preventiva", "Famílias e grupos de materiais", "Unidades", "Fornecedores"], "Máquinas › Cadastros: sem «Famílias e grupos de equipamentos» e sem «Materiais» (agora aba do topo)", sub_cad)
            pi.evaluate("()=>{tab='equ';EQS.sub='hoje';render();eqForm(0)}")
            pi.wait_for_timeout(600)
            verifica(pi.locator("dialog[open] #qe1").count() == 1 and pi.locator("dialog[open] #qe10, dialog[open] #qe11").count() == 0, "Máquinas › Equipamento: o formulário já não tem Família nem Grupo")
            pi.keyboard.press("Escape")
            pi.evaluate("()=>{tab='maq_mt';EQS.sub='mat';EQS.cms='lista';render();eqMatForm(0)}")
            pi.wait_for_timeout(600)
            verifica("Stock mínimo" not in mt_txt and "dentro da família" not in mt_txt and "Grupo" in mt_txt, "Máquinas › Material: sem «Stock mínimo» e o campo chama-se só «Grupo»")
            verifica(pi.locator("dialog[open] select#mt11").count() == 1 and pi.locator("dialog[open] input#mt11").count() == 0 and pi.locator("dialog[open] [data-eq=cfmini]").count() == 1, "Máquinas › Material: o fornecedor escolhe-se do cadastro e há um botão «＋» de atalho")
            pi.locator("dialog[open] [data-eq=cfmini]").click()
            pi.fill("#fn1", "Fornecedor do atalho")
            pi.locator("dialog[open] [data-eq=cfmsv]").click()
            pi.wait_for_timeout(1200)
            verifica(pi.evaluate("()=>{const s=document.querySelector('#mt11');return s.selectedOptions[0].textContent.includes('Fornecedor do atalho')&&document.querySelector('#mt-fn').hidden}"), "Máquinas › Material: o «＋» cadastra o fornecedor e deixa-o escolhido, sem fechar a ficha")
            pi.keyboard.press("Escape")
            pi.evaluate("()=>eqExtra()")
            pi.wait_for_timeout(800)
            verifica(pi.locator("dialog[open] h2", has_text="Intervenção Corretiva").count() == 1 and pi.locator("dialog[open] #xt2-h").count() == 1 and pi.locator("dialog[open] #xt2-m").count() == 1, "Máquinas › Intervenção Corretiva: a duração tem campos de horas e de minutos (quem pode editar o tempo)")
            pi.keyboard.press("Escape")
            pi.evaluate("()=>{const p=U.permissoes;window._pTmp=[U.papel,p.gerirEquipamentos,p.eqEditarTempo];U.papel='utilizador';p.gerirEquipamentos=false;p.eqEditarTempo=false;eqExtra()}")
            pi.wait_for_timeout(800)
            verifica(pi.locator("dialog[open] #xt2-h").count() == 0 and "cronómetro arranca" in pi.inner_text("dialog[open]"), "Máquinas › Intervenção Corretiva: sem a permissão não há campos de tempo (só o cronómetro)")
            pi.keyboard.press("Escape")
            pi.evaluate("()=>{const p=U.permissoes;[U.papel,p.gerirEquipamentos,p.eqEditarTempo]=window._pTmp}")
            # painel: gráfico; alertas: destinatários; por soldador: ficha PDF; separar versão
            pi.evaluate("()=>{entrarSecao('sol',true);tab='sol_pn';render()}")
            pi.wait_for_timeout(1000)
            vt_ = pi.inner_text("#app")
            verifica("Validações" in vt_ and pi.locator("#app div.sol-k[aria-label=Vencidas]").count() == 1 and pi.locator("#app div.sol-k[aria-label='A vencer']").count() == 1 and pi.locator("#app div.sol-k[aria-label='Em dia']").count() == 1 and "Externas:" in vt_ and "Internas:" in vt_, "Soldadura › Painel: tópico «Validações» com vencidas, a vencer e em dia (externas e internas)")
            geo = pi.evaluate("()=>{const c=[...document.querySelectorAll('#app .sol-duo > .sol-cartao')].map(e=>{const r=e.getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)]});return c}")
            verifica(len(geo) == 2 and geo[0][1] == geo[1][1] and abs(geo[0][2] - geo[1][2]) <= 2 and geo[0][3] == geo[1][3] and geo[1][0] > geo[0][0], "Soldadura › Painel: «Validações» e «Vencimentos» lado a lado, com a mesma largura e altura", geo)
            verifica(pi.locator("#app .sol-eps-sem .sol-chip").count() >= 1 and "EPS sem soldador habilitado" in vt_ or pi.locator("#app .sol-eps-sem").count() == 0, "Soldadura › Painel: «EPS sem soldador habilitado» em etiquetas, e o cartão só existe quando há EPS nessa situação")
            verifica("vencidos a conferir" in vt_.lower() and (pi.locator("#app [data-sol=arquivar]").count() >= 1 or "nenhum certificado vencido por tratar" in vt_.lower()), "Soldadura › Painel: secção «Vencidos a conferir» com as ações (Arquivar, Nova versão, Juntar)")
            verifica("30 dias" in vt_ and "20 dias" in vt_ or "dias antes" in vt_, "Soldadura › Painel: mostra os dias de aviso configurados", vt_[:300])
            verifica(pi.locator(".sol-grf .sol-grc").count() == 13 and pi.locator(".sol-grf .sol-grc.atraso").count() == 1, "Soldadura › Painel: gráfico dos vencimentos dos próximos 12 meses (+ «em atraso»)")
            barras = pi.evaluate("()=>[...document.querySelectorAll('button.sol-gcol')].map(b=>[+b.querySelector('b').textContent,b.dataset.t,b.dataset.m])")
            verifica(len(barras) >= 1 and pi.locator("button.sol-gcol").first.get_attribute("aria-label"), "Soldadura › Painel: as barras do gráfico com valor são botões (clicáveis)", barras)
            if barras:
                n, t_, m_ = sorted(barras)[0]
                pi.locator("button.sol-gcol[data-t='%s'][data-m='%s']" % (t_, m_)).click()
                pi.wait_for_timeout(1200)
                sel = pi.evaluate("()=>[LP.est.sol_pr.f.vt,LP.est.sol_pr.f.vm,solS.cv,tab]")
                verifica(sel == [t_, m_, "pr", "sol_ce"], "Soldadura › Painel: clicar numa barra abre Certificados › Prazos filtrado por tipo e mês", sel)
                nl = pi.locator("#app table tbody tr").count()
                verifica(nl == n, "Soldadura › Painel: a lista aberta tem tantos certificados como o número da barra (%d)" % n, nl)
                verifica(pi.locator("select[data-k=vt]").count() == 1 and pi.locator("select[data-k=vm]").count() == 1, "Soldadura › Prazos: seletores «tipo de prazo» e «mês» visíveis")
            pi.evaluate("()=>{entrarSecao('sol',true);tab='sol_ad';solS.adSub='alertas';solS.cfg=null;render()}")
            pi.wait_for_timeout(1500)
            verifica(pi.locator("#sol-fcfg [data-f=avisarVencidas]").count() == 1 and pi.locator("#sol-fcfg [data-f=avisarPorVencer]").count() == 1 and pi.locator("#sol-fcfg [data-f=avisarEmDia]").count() == 1, "Soldadura › Alertas: escolher o que avisar (vencidas, a vencer, em dia)")
            verifica(pi.locator("#sol-fcfg [data-f=avisoExterno]").input_value() == "30" and pi.locator("#sol-fcfg [data-f=avisoInterno]").input_value() == "20", "Soldadura › Alertas: dias por omissão 30 (externa) e 20 (interna)")
            verifica(pi.locator("#mn-destq").count() == 1 and pi.locator("#sol-dest").count() == 0 and pi.locator("select[data-f=modo]").count() == 0, "Soldadura › Alertas: escolha de quem recebe (sem avisos por marcos)")
            pi.evaluate("()=>{entrarSecao('sol',true);tab='sol_rel';solS.rp=null;render()}")
            pi.wait_for_timeout(1500)
            verifica(pi.locator("#sol-rp [data-f=de]").count() == 0 and pi.locator("#sol-rp [data-sol=rpFiltro]").count() == 1, "Soldadura › Relatórios: relatório por período fechado (só o botão «Filtro»)")
            pi.click("#sol-rp [data-sol=rpFiltro]")
            verifica(pi.locator("#sol-rp [data-f=de]").count() == 1 and pi.locator("#sol-rp [data-f=ate]").count() == 1 and pi.locator("#sol-rp select[data-f=soldador] option").count() >= 2 and pi.locator("#sol-rp [data-sol=rpGerar]").count() == 1, "Soldadura › Relatórios: o filtro abre com datas, soldador e «Gerar relatório»")
            pi.fill("#sol-rp [data-f=de]", "2000-01-01")
            pi.fill("#sol-rp [data-f=ate]", "2099-12-31")
            pi.click("#sol-rp [data-sol=rpGerar]")
            pi.wait_for_timeout(1500)
            verifica(pi.locator("#sol-rp table tbody tr").count() >= 2 and pi.locator("#sol-rp [data-sol=rpAba]").count() == 2 and "certificado(s)" in pi.inner_text("#sol-rp") and pi.locator("#sol-rp [data-sol=rpBaixar][data-ext=zip]").count() == 1 and pi.locator("#sol-rp [data-f=de]").count() == 0, "Soldadura › Relatórios: gerar fecha o filtro e mostra os certificados e as validações, com CSV e ZIP")
            verifica(pi.locator("#sol-rp [data-sol=rpBaixar][data-ext=pdf]").count() == 1, "Soldadura › Relatórios: botão «PDF único»")
            pi.click("#sol-rp [data-sol=rpFiltro]")
            verifica(pi.locator("#sol-rp [data-sol=rpGerar]").count() == 1 and pi.locator("#sol-rp [data-f=de]").input_value() == "2000-01-01", "Soldadura › Relatórios: depois de gerar, o filtro volta a abrir (com «Gerar relatório») para outro relatório")
            pi.click("#sol-rp [data-sol=rpGerar]")
            pi.wait_for_timeout(1200)
            pi.click("#sol-rp [data-sol=rpAba][data-k=v]")
            verifica(pi.locator("#sol-rp th:has-text('Tipo')").count() == 1 and pi.locator("#sol-rp table tbody tr").count() <= 100, "Soldadura › Relatórios: separador Validações, paginado")
            pi.evaluate("()=>{entrarSecao('sol',true);tab='sol_ce';solS.cv='so';render()}")
            pi.wait_for_timeout(1000)
            verifica(pi.locator("th", has_text="Ações").count() >= 1 and pi.locator("a[href*='/ficha.pdf']").count() >= 1, "Soldadura › Por soldador: coluna de ações com a «Ficha PDF»")
            pi.evaluate("()=>solA.soldador({n:solS.d.certs[0].num})")
            pi.wait_for_timeout(1000)
            tops = pi.evaluate("()=>[...document.querySelectorAll('dialog[open] .sol-kp > div')].map(d=>[Math.round(d.getBoundingClientRect().top),Math.round(d.getBoundingClientRect().height)])")
            verifica(len(tops) == 4 and len({t[0] for t in tops}) == 1 and max(t[1] for t in tops) < 60, "Soldadura › Ficha do soldador: os 4 números ficam lado a lado, em cartões pequenos", tops)
            pi.keyboard.press("Escape")
            pi.evaluate("()=>{solS.cv='li';render()}")
            pi.evaluate("()=>solA.separar({id:solS.d.certs[0].id})")
            pi.wait_for_timeout(1200)
            verifica("Separar esta versão" in pi.inner_text("dialog[open]") and pi.locator("dialog[open] [data-sol=separarOk]").count() == 1, "Soldadura › Separar versão: janela de confirmação")
            pi.keyboard.press("Escape")
            subst = pi.evaluate("()=>{const c=solS.d.certs.find(z=>z.substituto);return c?c.id:0}")
            verifica(subst > 0, "Soldadura: há certificados «substituídos» para testar o Juntar")
            if subst:
                pi.evaluate("(id)=>solA.juntar({id})", subst)
                pi.wait_for_timeout(1500)
                verifica(pi.locator("dialog[open] select[data-f=destinoId]").count() == 1 and "sugerido" in pi.inner_text("dialog[open]") and "Juntar ao certificado *" in pi.inner_text("dialog[open]"), "Soldadura › Juntar: o diálogo sugere o certificado que o substitui")
                pi.keyboard.press("Escape")
            pi.evaluate("()=>solA.abrir({id:solS.d.certs.find(c=>c.codigo==='CERT-0000')?.id||solS.d.certs[0].id})")
            pi.wait_for_timeout(1200)
            mini = pi.evaluate("()=>[...document.querySelectorAll('dialog[open] .sol-anexar-m .drop.drop-mini')].map(d=>Math.round(d.getBoundingClientRect().height))")
            verifica(len(mini) >= 1 and max(mini) < 40, "Soldadura › Ficha: a caixa de anexar PDF é compacta (uma linha)", mini)
            pi.wait_for_timeout(1300)
            verifica(pi.locator("dialog[open] [data-sol=juntar]").count() == 1, "Soldadura › ficha: botão «Juntar a outro certificado…»")
            pi.keyboard.press("Escape")
            # ficha: qualificação só com «Passes» e a lista de EPS a vincular
            pi.evaluate("()=>solA.abrir({id:solS.d.certs.find(c=>c.eps_cor&&c.eps_cor.length).id})")
            pi.wait_for_timeout(1300)
            verifica(pi.locator("dialog[open] #sol-fq [data-f]").count() == 1 and pi.locator("dialog[open] #sol-fq [data-f=ml]").count() == 1 and pi.locator("dialog[open] #sol-fq [data-f=pr], dialog[open] #sol-fq [data-f=j], dialog[open] #sol-fq [data-f=tm]").count() == 0, "Soldadura › ficha: a qualificação só tem o campo «Passes» (os outros foram retirados)")
            verifica(pi.locator("dialog[open] .sol-ps-chip").count() >= 1 and pi.locator("dialog[open] #sol-epsq").count() == 1, "Soldadura › ficha: EPS vinculadas aparecem como etiquetas, com campo para escrever")
            n0 = pi.locator("dialog[open] .sol-ps-chip").count()
            pi.click("dialog[open] #sol-epsq")
            pi.wait_for_timeout(300)
            verifica(pi.locator("dialog[open] .sol-ps-op").count() >= 1, "Soldadura › ficha: ao clicar no campo aparece a lista de EPS por vincular")
            pi.fill("dialog[open] #sol-epsq", "topo a topo")
            pi.wait_for_timeout(300)
            verifica(0 < pi.locator("dialog[open] .sol-ps-op").count() < 40 and all("topo" in t.lower() for t in pi.locator("dialog[open] .sol-ps-op").all_inner_texts()), "Soldadura › ficha: a lista filtra pelo que se escreve")
            pi.press("dialog[open] #sol-epsq", "Enter")
            pi.wait_for_timeout(300)
            verifica(pi.locator("dialog[open] .sol-ps-chip").count() == n0 + 1, "Soldadura › ficha: Enter escolhe a primeira EPS e fica vinculada (etiqueta)")
            pi.click("dialog[open] .sol-ps-chip .sol-ps-x")
            pi.wait_for_timeout(300)
            verifica(pi.locator("dialog[open] .sol-ps-chip").count() == n0, "Soldadura › ficha: o × retira a EPS")
            pi.keyboard.press("Escape")
            # ---- Gestão Estratégica
            print("Gestão Estratégica: abas, indicadores, dados de base, riscos, revisão e administração")
            erros_i.clear()
            for k_, t_ in (("ge_pn", "Eficácia do SGQ"), ("ge_in", "Indicadores"), ("ge_da", "Dados de base"), ("ge_ev", "Evolução e análise"), ("ge_ri", "Riscos e oportunidades"), ("ge_rv", "Revisão pela gestão"), ("ge_ad", "Administração")):
                pi.evaluate("(k)=>{entrarSecao('ge',true);tab=k;render()}", k_)
                pi.wait_for_timeout(1200)
                verifica(t_.lower() in pi.inner_text("#app").lower(), "Gestão Estratégica › %s: a página abre" % t_)
            pi.evaluate("()=>{tab='ge_pn';render()}")
            pi.wait_for_timeout(900)
            verifica(pi.locator("#app .ge-k").count() == 9 and pi.locator("#app section.ge-cartao").count() == 5, "Gestão Estratégica › Painel: 6 indicadores, o semáforo (3) e 5 quadros")
            verifica(pi.evaluate("()=>[...document.querySelectorAll('.ge-k')].every(b=>b.getBoundingClientRect().width>100)"), "Gestão Estratégica › Painel: os cartões têm largura")
            pi.select_option("[data-gec=ano]", "2026")
            pi.wait_for_timeout(1200)
            verifica(pi.evaluate("()=>geS.ano") == 2026 and "10" in pi.inner_text("#app .ge-k.v"), "Gestão Estratégica › Painel: mudar o ano recalcula (2026: 10 cumprem)")
            pi.click("#app .ge-k.r")
            pi.wait_for_timeout(900)
            verifica(pi.evaluate("()=>tab") == "ge_in" and pi.evaluate("()=>LP.est.ge_in.p") == "n", "Gestão Estratégica › Painel: clicar em «Não cumprem» abre a lista filtrada")
            verifica(pi.locator("#lp-tb tr").count() == 10, "Gestão Estratégica › Indicadores: 10 não cumprem em 2026", pi.locator("#lp-tb tr").count())
            pi.click("#lp-tb tr >> nth=0")
            pi.wait_for_timeout(700)
            verifica(pi.locator("dialog[open] .ge-meses input").count() == 12 and pi.locator("dialog[open] svg.ge-grf").count() == 1, "Gestão Estratégica › Indicador: ficha com 12 meses e gráfico")
            verifica(pi.locator("dialog[open] .ge-meses label.calc").count() == 0 and pi.locator("dialog[open] [data-ge=indGravar]").count() == 1, "Gestão Estratégica › Indicador: meses de histórico editáveis")
            pi.keyboard.press("Escape")
            pi.evaluate("()=>{geS.ano=2027;geS.d=null;tab='ge_da';render()}")
            pi.wait_for_timeout(1500)
            verifica(pi.locator("#lp-tb tr").count() > 5 and "Preencher um mês" in pi.inner_text("#app"), "Gestão Estratégica › Dados de base: lista com «Preencher um mês»")
            pi.click("[data-ge=daMes]")
            pi.wait_for_timeout(600)
            verifica(pi.locator("dialog[open] #ge-ml .ge-linha").count() > 3, "Gestão Estratégica › Preencher um mês: lista os dados")
            pi.locator("dialog[open] #ge-ml input").first.fill("123,5")
            pi.click("dialog[open] [data-ge=mesGravar]")
            pi.wait_for_timeout(1500)
            verifica(pi.locator("dialog[open]").count() == 0 and pi.evaluate("()=>geS.d.dados.some(x=>x.v.some(v=>v===123.5))"), "Gestão Estratégica › Preencher um mês: o valor ficou gravado")
            pi.evaluate("()=>{tab='ge_ev';geS.evVista='grafico';render()}")
            pi.wait_for_timeout(900)
            verifica(pi.locator("#app svg.ge-grf").count() == 1 and pi.locator("#app [data-gec=evInd] option").count() == 30, "Gestão Estratégica › Evolução: gráfico e escolha do indicador")
            pi.evaluate("()=>{tab='ge_ri';geS.riVista='mapa';render()}")
            pi.wait_for_timeout(900)
            verifica(pi.locator("#app table.ge-mapa").count() == 2 and pi.locator("#app table.ge-mapa tbody tr").count() == 10 and pi.locator("#app table.ge-mapa tbody tr:first-child td").count() == 10, "Gestão Estratégica › Riscos: dois mapas de calor 5×5")
            pi.evaluate("()=>{geS.riVista='lista';render()}")
            pi.wait_for_timeout(700)
            pi.click("[data-ge=riNovo]")
            pi.wait_for_timeout(500)
            verifica("Descrição *" in pi.inner_text("dialog[open]") and "Tipo *" in pi.inner_text("dialog[open]"), "Gestão Estratégica › Novo item: campos obrigatórios com *")
            pi.click("dialog[open] [data-ge=riGravar]")
            pi.wait_for_timeout(400)
            verifica(pi.locator("dialog[open]").count() == 1, "Gestão Estratégica › Novo item: sem descrição não grava")
            pi.wait_for_timeout(900)  # o programa ignora um segundo clique no mesmo botão durante 0,7 s
            pi.fill("dialog[open] [data-f=texto]", "TESTE UI risco")
            pi.select_option("dialog[open] [data-f=p]", "4")
            pi.select_option("dialog[open] [data-f=s]", "5")
            pi.click("dialog[open] [data-ge=riGravar]")
            try:
                pi.wait_for_function("()=>geS.d.itens.some(x=>x.texto==='TESTE UI risco')", timeout=8000)
            except Exception:
                pass
            verifica(pi.evaluate("()=>geS.d.itens.some(x=>x.texto==='TESTE UI risco'&&x.nivel===20)"), "Gestão Estratégica › Novo item: gravado com nível 20", pi.evaluate("()=>document.body.innerText.slice(-200)"))
            _rid = pi.evaluate("()=>{const x=geS.d.itens.find(x=>x.texto==='TESTE UI risco');return x?x.id:0}")
            if _rid:
                api.pedir("DELETE", "/api/ge/itens/%d" % _rid, None)
            pi.evaluate("()=>{tab='ge_rv';geS.ano=2026;geS.d=null;render()}")
            pi.wait_for_timeout(1500)
            pi.fill("#app [data-f=concl]", "Conclusão de teste UI")
            pi.click("[data-ge=revGravar]")
            pi.wait_for_timeout(1200)
            verifica(pi.evaluate("()=>geS.d.revisao.concl") == "Conclusão de teste UI" and pi.locator("#app [data-ge=pdfRevisao]").count() == 1, "Gestão Estratégica › Revisão: guarda o texto e oferece o PDF")
            pi.evaluate("()=>{tab='ge_ad';geS.adSub='avisos';geS.cfg=null;render()}")
            pi.wait_for_timeout(1500)
            verifica(pi.locator("#ge-fcfg [data-f=diaDados]").count() == 1 and pi.locator("#ge-destq").count() == 1 and pi.locator("[data-ge=prev]").count() == 1, "Gestão Estratégica › Administração › Avisos: configuração e destinatários")
            pi.click("[data-ge=prev]")
            pi.wait_for_timeout(900)
            verifica("Resumo de hoje" in pi.inner_text("dialog[open]"), "Gestão Estratégica › Avisos: «Ver o resumo de hoje» abre")
            pi.keyboard.press("Escape")
            pi.evaluate("()=>{geS.adSub='pessoas';geS.lig=null;render()}")
            pi.wait_for_timeout(1500)
            verifica(pi.locator("#ge-lig-d select").count() > 0 and pi.locator("[data-ge=ligAuto]").count() == 1, "Gestão Estratégica › Administração › Responsáveis: lista por ligar às Pessoas")
            n_lx = pi.evaluate("()=>1")
            pi.select_option("#ge-lig-d select >> nth=0", index=1)
            pi.wait_for_timeout(500)
            verifica(pi.locator("dialog[open]").count() == 0 and pi.evaluate("()=>document.querySelector('#ge-lig-d select').value") != "", "Gestão Estratégica › Responsáveis: escolher a pessoa não aciona o «Apagar» da Reciclagem")
            pi.evaluate("()=>{geS.adSub='indicadores';render()}")
            pi.wait_for_timeout(900)
            pi.click("[data-ge=geIndNovo]")
            pi.wait_for_timeout(500)
            verifica("Processo *" in pi.inner_text("dialog[open]") and "Indicador *" in pi.inner_text("dialog[open]"), "Gestão Estratégica › Novo indicador: campos obrigatórios com *")
            pi.keyboard.press("Escape")
            pi.evaluate("()=>{geS.adSub='lixeira';LIX=null;render()}")
            pi.wait_for_timeout(1200)
            verifica(pi.locator("#app #lp-tb").count() >= 1 or "Reciclagem" in pi.inner_text("#app"), "Gestão Estratégica › Administração › Reciclagem abre")
            verifica(not erros_i, "Gestão Estratégica: sem erros no navegador", erros_i[:3])
            # ---- Auditorias
            print("Auditorias: abas, janela do registo (anexos, histórico, fecho) e administração")
            erros_i.clear()
            for k_, t_ in (("aut_pn", "Painel"), ("aut_in", "Auditorias internas"), ("aut_ex", "Auditorias externas"), ("aut_cf", "Clientes e fornecedores"), ("aut_ef", "Eficácia pendente"), ("aut_dc", "Documentos"),
                           ("aut_lc", "Lacunas"), ("aut_rt", "Roteiro"), ("aut_rq", "Requisitos"), ("aut_rl", "Relatórios"), ("aut_ad", "Administração")):
                pi.evaluate("(k)=>{entrarSecao('aut',true);tab=k;render()}", k_)
                pi.wait_for_timeout(1000)
                verifica(t_.lower() in pi.inner_text("#app").lower(), "Auditorias › %s: a página abre" % t_)
            pi.evaluate("()=>{tab='aut_pn';render()}")
            pi.wait_for_timeout(900)
            txt = pi.inner_text("#app")
            verifica("O que pede atenção" in txt and "Alertas para 2027" not in txt and "Descarregar PDF" in txt and pi.locator("#app .aut-al li").count() >= 3, "Auditorias › Painel: alertas calculados dos dados e PDF")
            verifica(pi.evaluate("()=>autS.d.cons.every(x=>x.classe)") and pi.evaluate("()=>autS.d.prog.every(x=>x.classe)"), "Auditorias: todas as auditorias e constatações têm classe")
            pi.evaluate("()=>{tab='aut_pn';render()}")
            pi.wait_for_timeout(700)
            pi.click("#app .mn-duo section:nth-child(2) button.mn-k >> nth=2")
            pi.wait_for_timeout(900)
            verifica(pi.evaluate("()=>tab")=="aut_ex" and pi.evaluate("()=>autS.sub.ex")=="co" and pi.evaluate("()=>LP.est.aut_ex_co.p")=="n", "Auditorias › Painel: clicar em «PAC» abre as constatações externas filtradas")
            pi.evaluate("()=>{tab='aut_pn';render()}")
            pi.wait_for_timeout(700)
            pi.click("#app .mn-duo section:nth-child(1) button.mn-k >> nth=0")
            pi.wait_for_timeout(900)
            verifica(pi.evaluate("()=>tab")=="aut_in" and pi.evaluate("()=>autS.sub.in")=="pr" and pi.evaluate("()=>LP.est.aut_in_pr.p")=="r", "Auditorias › Painel: clicar em «Atividades realizadas» abre as internas já filtradas")
            pi.evaluate("()=>{tab='aut_in';autS.sub.in='co';render()}")
            pi.wait_for_timeout(900)
            cid = pi.evaluate("()=>{const x=autS.d.cons.find(c=>c.aberta&&!c.efPend&&c.classe==='Interna');autAbrir('cons',x.id);return x.id}")
            pi.wait_for_timeout(900)
            dl = pi.inner_text("dialog[open]")
            verifica("Classe *" in dl and "Anexos (evidências)" in dl and "Histórico de alterações" in dl and "Fecho da constatação" in dl and "Responsável" in dl, "Auditorias › Constatação: classe, anexos, histórico e fecho na janela")
            verifica(pi.locator("dialog[open] #aut-hist table, dialog[open] #aut-hist p").count() == 1 and pi.locator("dialog[open] #aut-anx").count() == 1, "Auditorias › Constatação: anexos e histórico carregam")
            pi.click("dialog[open] [data-aut=fechar]")
            pi.wait_for_timeout(700)
            verifica("Decisão de eficácia *" in pi.inner_text("dialog[open]"), "Auditorias › Fechar: pede a decisão de eficácia")
            pi.click("dialog[open] [data-aut=fecharOk]")
            pi.wait_for_timeout(400)
            verifica(pi.locator("dialog[open]").count() == 1, "Auditorias › Fechar: sem decisão não fecha")
            pi.select_option("dialog[open] [data-f=decisao]", "Eficaz")
            pi.wait_for_timeout(800)  # o programa ignora um segundo clique no mesmo botão durante 0,7 s
            pi.click("dialog[open] [data-aut=fecharOk]")
            pi.wait_for_timeout(1500)
            verifica(pi.locator("dialog[open]").count() == 0 and pi.evaluate("(i)=>{const x=autS.d.cons.find(c=>c.id===i);return x.decisao==='Eficaz'&&x.estado==='Fechada – eficaz'&&!x.aberta}", cid), "Auditorias › Fechar: a constatação fica fechada (eficaz)")
            pi.evaluate("(i)=>autAbrir('cons',i)", cid)
            pi.wait_for_timeout(900)
            verifica("Reabrir" in pi.inner_text("dialog[open]") and "Decisão de eficácia" in pi.inner_text("dialog[open]") and pi.locator("dialog[open] #aut-hist tbody tr").count() >= 1, "Auditorias › Constatação fechada: mostra Reabrir e o histórico do fecho")
            pi.click("dialog[open] [data-aut=reabrir]")
            pi.wait_for_timeout(700)
            pi.click("dialog[open] [data-aut=reabrirOk]")
            pi.wait_for_timeout(400)
            verifica(pi.locator("dialog[open]").count() == 1, "Auditorias › Reabrir: sem motivo não reabre")
            pi.fill("dialog[open] [data-f=motivo]", "Pedido de nova evidência")
            pi.wait_for_timeout(800)
            pi.click("dialog[open] [data-aut=reabrirOk]")
            pi.wait_for_timeout(1500)
            verifica(pi.locator("dialog[open]").count() == 0 and pi.evaluate("(i)=>{const x=autS.d.cons.find(c=>c.id===i);return x.estado==='Reaberta'&&!x.decisao&&x.aberta}", cid), "Auditorias › Reabrir: a constatação volta a estar por fechar")
            pi.evaluate("()=>{tab='aut_cf';autS.sub.cf='pr';render()}")
            pi.wait_for_timeout(900)
            pi.click("[data-aut=novo]")
            pi.wait_for_timeout(600)
            verifica("Classe *" in pi.inner_text("dialog[open]") and pi.evaluate("()=>document.querySelector('dialog[open] [data-f=classe]').value") == "Cliente" and "Responsável" in pi.inner_text("dialog[open]"), "Auditorias › Nova auditoria de cliente: a classe vem preenchida")
            pi.keyboard.press("Escape")
            pi.evaluate("()=>{tab='aut_ad';autS.adSub='avisos';autS.cfg=null;render()}")
            pi.wait_for_timeout(1500)
            verifica("Quem recebe o resumo completo" in pi.inner_text("#app") and pi.locator("#app [data-aut=avisosJa]").count() == 1, "Auditorias › Administração › Avisos")
            pi.evaluate("()=>{autS.adSub='textos';autS.txt=null;render()}")
            pi.wait_for_timeout(1500)
            verifica(pi.locator("#app textarea[id^=aut-t-]").count() == 7 and "Textos descritivos" in pi.inner_text("#app"), "Auditorias › Administração › Textos: 7 textos editáveis")
            pi.fill("#aut-t-roteiro", "Roteiro alterado no teste")
            pi.click("[data-aut=txtOk][data-k=roteiro]")
            pi.wait_for_timeout(1500)
            verifica(pi.evaluate("()=>autS.d.textos.roteiro") == "Roteiro alterado no teste" and pi.locator("[data-aut=txtRepor][data-k=roteiro]").count() == 1, "Auditorias › Administração › Textos: guardar um texto")
            pi.evaluate("()=>{autS.adSub='lixeira';LIX=null;render()}")
            pi.wait_for_timeout(1200)
            verifica(pi.locator("#app #lp-tb").count() >= 1 or "Reciclagem" in pi.inner_text("#app"), "Auditorias › Administração › Reciclagem abre")
            verifica(not erros_i, "Auditorias: sem erros no navegador", erros_i[:3])
            # ---- Orçamentação › Painel: cartões, linhas dos Valores e dos anos levam à lista já filtrada
            pi.evaluate("()=>{entrarSecao('orc',true);tab='orc_pn';render()}")
            pi.wait_for_timeout(1500)
            pi.click("#app tr[data-orc=irLista][data-p=v]")
            pi.wait_for_timeout(800)
            verifica(pi.evaluate("()=>tab")=="orc_lt" and pi.evaluate("()=>LP.est.orc_lt.p")=="v", "Orçamentação › Painel: a linha «Enviado» dos Valores abre a lista dos enviados")
            pi.evaluate("()=>{tab='orc_pn';render()}")
            pi.wait_for_timeout(800)
            if pi.locator("#app tr[data-orc=irLista][data-ano]").count():
                ano = pi.get_attribute("#app tr[data-orc=irLista][data-ano] >> nth=0", "data-ano")
                pi.click("#app tr[data-orc=irLista][data-ano] >> nth=0 >> td >> nth=0")
                pi.wait_for_timeout(800)
                verifica(pi.evaluate("()=>LP.est.orc_lt.f.ano") == ano and pi.evaluate("()=>tab")=="orc_lt", "Orçamentação › Painel: a linha do ano abre a lista desse ano")
            # ---- Orçamentação › ficha: subir/descer linhas, histórico, fechar por estado, duplicar
            pi.evaluate("""async()=>{entrarSecao('orc',true);const o=await mnEnviar('POST','/api/orc/orcamentos',{num:'TELA-1',rev:0,cliente:'C',obra:'O',data:'2026-12-01',km:50,esq:'C3-M',exc:'EXC2',valid:30,montSel:'auto',estado:'Em elaboração',lines:[{tipo:'gen',cap:'Serralharias',desc:'A',un:'un',qtd:1,custo:10},{tipo:'gen',cap:'Serralharias',desc:'B',un:'un',qtd:1,custo:20}]});await orcCarregar();tab='orc_lt';await orcAbrir(o.id)}""")
            pi.wait_for_timeout(1200)
            verifica(pi.locator("#app [data-orc=sobe]").count() == 2 and pi.locator("#app [data-orc=desce]").count() == 2, "Orçamentação › ficha: cada linha tem ↑ ↓ e ×")
            pi.click("#app [data-orc=desce] >> nth=0")
            pi.wait_for_timeout(1200)
            verifica(pi.evaluate("()=>orcS.o.lines[0].desc") == "B", "Orçamentação › ficha: «↓» passa a linha para baixo e grava")
            pi.click("#app [data-orc=sub][data-k=his]")
            pi.wait_for_timeout(600)
            verifica("Linhas reordenadas" in pi.inner_text("#app") and "Criado" in pi.inner_text("#app"), "Orçamentação › ficha: separador Histórico mostra as alterações")
            pi.click("#app [data-orc=sub][data-k=orc]")
            pi.wait_for_timeout(600)
            pi.select_option("#app select[data-k=estado]", "Enviado")
            pi.wait_for_timeout(1500)
            verifica("fechado para alterações" in pi.inner_text("#app") and pi.locator("#app [data-orc=sobe]").count() == 0 and pi.locator("#app input[data-k=obra]").is_disabled(), "Orçamentação › ficha: «Enviado» fecha o orçamento (campos bloqueados)")
            pi.click("#app .bar [data-orc=duplicar], #app [data-orc=duplicar] >> nth=0")
            pi.wait_for_timeout(600)
            pi.fill("#orc-fdup input", "TELA-2")
            pi.click("[data-orc=duplicarOk]")
            pi.wait_for_timeout(1800)
            verifica(pi.evaluate("()=>orcS.o && orcS.o.num") == "TELA-2" and pi.evaluate("()=>orcS.o.rev") == 0 and pi.evaluate("()=>orcS.o.lines.length") == 2, "Orçamentação › ficha: «Duplicar» cria o orçamento com o Nº novo e as linhas")
            # ---- Orçamentação › Resumo de custos: calculadora de uma coluna
            pi.evaluate("""async()=>{entrarSecao('orc',true);const o=await mnEnviar('POST','/api/orc/orcamentos',{num:'TELA-3',rev:0,cliente:'C',obra:'O',data:'2026-12-01',km:50,esq:'C3-M',exc:'EXC2',valid:30,montSel:'auto',estado:'Em elaboração',lines:[{tipo:'kg',cap:'Estrutura Principal',desc:'Perfis',un:'kg',qtd:1000,mat:'perfil',cat:'pesada',mont:'pesada',trat:'',marg:''}]});await orcCarregar();tab='orc_lt';orcS.sub='cus';await orcAbrir(o.id)}""")
            pi.wait_for_timeout(1500)
            verifica(pi.locator("#app input[data-orc=calc][data-k=fab]").count() == 1, "Orçamentação › Resumo de custos: as casas de custo abrem a calculadora")
            pi.click("#app input[data-orc=calc][data-k=fab]")
            pi.wait_for_timeout(700)
            verifica("Calculadora de Fabrico" in pi.inner_text("dialog[open]") and "€/un" in pi.inner_text("#orc-cr"), "Orçamentação › calculadora: abre com o resultado estimado")
            pi.fill("#orc-calc input[data-orcc=cm][data-k=h]", "10")
            pi.wait_for_timeout(300)
            verifica("10,00 h/ton" in pi.inner_text("#orc-cx"), "Orçamentação › calculadora: a conta atualiza ao escrever")
            pi.click("[data-orc=calcOk]")
            pi.wait_for_timeout(1500)
            verifica(pi.evaluate("()=>orcS.o.lines[0].cc.fab.h") == 10 and pi.evaluate("()=>orcS.o.lines[0].ov.fab") > 0 and pi.locator("#app input[data-orc=calc][data-k=fab].ed").count() == 1, "Orçamentação › calculadora: «Confirmar» grava o valor e os números usados (casa a laranja)")
            pi.click("#app input[data-orc=calc][data-k=fab]")
            pi.wait_for_timeout(500)
            verifica(pi.input_value("#orc-calc input[data-orcc=cm][data-k=h]") == "10", "Orçamentação › calculadora: reabre com os números guardados")
            pi.click("[data-orc=calcRepor]")
            pi.wait_for_timeout(1500)
            verifica(pi.evaluate("()=>!(orcS.o.lines[0].ov && 'fab' in orcS.o.lines[0].ov)") and pi.evaluate("()=>!(orcS.o.lines[0].cc && 'fab' in orcS.o.lines[0].cc)"), "Orçamentação › calculadora: «Repor calculado» volta ao valor automático")
            # ---- Dossiers › Administração › «+ Capítulo» e «+ Item»
            print("Dossiers: modelo de índice (novo capítulo e novo item)")
            erros_i.clear()
            pi.evaluate("()=>{entrarSecao('dos',true);tab='dos_ad';dosS.adSub='modelo';dosS.modelo=null;render()}")
            pi.wait_for_timeout(1500)
            n_c = pi.locator(".dos-cap").count()
            pi.click("[data-dos=capNovo]")
            pi.wait_for_timeout(1200)
            verifica(n_c >= 1 and pi.locator(".dos-cap").count() == n_c + 1, "Dossiers › Modelo: «+ Capítulo» acrescenta um capítulo", (n_c, pi.locator(".dos-cap").count()))
            verifica(pi.evaluate("()=>document.activeElement&&document.activeElement.value")=="Novo capítulo" and pi.evaluate("()=>{const r=document.activeElement.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight}"), "Dossiers › Modelo: o capítulo novo fica à vista e com o cursor no nome")
            pi.wait_for_timeout(800)
            pi.click("[data-dos=itNovo] >> nth=0")
            pi.wait_for_timeout(1000)
            verifica(pi.evaluate("()=>document.activeElement&&document.activeElement.value")=="Novo item", "Dossiers › Modelo: «+ Item» põe o cursor no item novo")
            verifica(not erros_i, "Dossiers: sem erros no navegador", erros_i[:3])
            ctxi.close()
            # ---- sem «criar» e sem «exportar»: os botões nem aparecem
            api.pedir("POST", "/api/utilizadores", {"username": "sem_cr_ex", "senha": "senha-forte-123", "papel": "utilizador",
                                                    "permissoes": {"modulos": {"docs": "editar", "plan": "editar", "nc": "editar", "rmm": "editar", "sol": "editar"},
                                                                   "docCriar": False, "planCriar": False, "ncCriar": False, "rmmCriar": False, "solCriar": False,
                                                                   "docExportar": False, "ncExportar": False, "rmmExportar": False, "solExportar": False}})
            api2 = Api(base)
            api2.pedir("POST", "/api/login", {"username": "sem_cr_ex", "senha": "senha-forte-123"})
            ctx2 = nav.new_context(viewport={"width": 1366, "height": 768})
            ctx2.add_cookies(api2.cookies())
            p2 = ctx2.new_page()
            erros = []
            p2.on("pageerror", lambda e: erros.append(str(e)))
            p2.goto(base + "/")
            p2.wait_for_function("typeof entrarSecao==='function' && typeof U!=='undefined' && U", timeout=20000)
            def ve(cmd, sel):
                p2.evaluate("()=>{" + cmd + "}")
                p2.wait_for_timeout(1100)
                return p2.locator(sel).count()
            verifica(ve("entrarSecao('rmm',true);tab='rm_eq';render()", "[data-rm=eqNovo]") == 0, "Sem «criar»: a lista de RMM não mostra «Novo RMM»")
            verifica(p2.locator("[data-colx], a[href*='/exportar/']").count() == 0, "Sem «exportar»: a lista de RMM não mostra «Exportar lista» nem o CSV do plano")
            verifica(ve("entrarSecao('doc',true);tab='docs';render()", "#nd") == 0, "Sem «criar»: a lista de Documentos não mostra «Novo documento»")
            verifica(p2.locator("[data-colx]").count() == 0, "Sem «exportar»: a lista de Documentos não mostra «Exportar lista»")
            verifica(ve("entrarSecao('doc',true);tab='plan';render()", "#nt") == 0, "Sem «criar»: o Planeamento não mostra «Nova tarefa»")
            verifica(ve("entrarSecao('nc',true);render()", "[data-nc=novo]") == 0, "Sem «criar»: as NC não mostram «Novo registo»")
            verifica(ve("entrarSecao('sol',true);tab='sol_cert';render()", "[data-sol=novo]") == 0, "Sem «criar»: a Soldadura não mostra «Novo certificado»")
            verifica(p2.locator("a[href*='/exportar/']").count() == 0, "Sem «exportar»: a Soldadura não mostra o CSV")
            p2.evaluate("()=>{entrarSecao('rmm',true);tab='rm_eq';render()}")
            p2.wait_for_timeout(900)
            verifica(p2.evaluate("()=>{let ok=false;try{baixarXlsx('x.xlsx',[{nome:'a',linhas:[['a']]}])}catch(e){};return !!document.querySelector('#toasts .erro, #toasts [class*=erro]')||document.getElementById('toasts').innerText.includes('exportar')}"), "Sem «exportar»: mesmo chamando a exportação, o Excel é recusado com aviso")
            verifica(not erros, "Sem «criar»/«exportar»: sem erros no navegador", erros[:3])
            ctx2.close()
            nav.close()
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=10)
        except Exception:
            srv.kill()
        psql(a.pg, "DROP DATABASE IF EXISTS %s" % nome)
    print("\n%d verificações ok, %d falhas" % (OK, len(FALHAS)))
    for f in FALHAS:
        print("  ✗", f)
    return 1 if FALHAS else 0


if __name__ == "__main__":
    sys.exit(main())
