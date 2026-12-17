"""Atualização guiada: o administrador envia o .zip da atualização, o programa verifica-o, mostra o que muda, guarda cópia dos
ficheiros substituídos (para reverter), aplica e pede o reinício. Nunca mexe em dados/, config.ini nem em ficheiros fora do programa."""

import datetime
import io
import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
import time
import zipfile
from sgq.nucleo.constantes import BASE, DADOS, SEM_JANELA  # usados já ao importar

PASTA = os.path.join(DADOS, "atualizacoes")
PENDENTE = os.path.join(PASTA, "pendente.json")  # atualização aplicada que ainda não foi confirmada por um arranque saudável (ver server.py)
REVERSAO_AUTO = os.path.join(PASTA, "reversao-automatica.json")  # deixado pelo server.py quando reverteu sozinho
MAX_ZIP = 100 * 1024 * 1024
MAX_DESCOMPRIMIDO = 300 * 1024 * 1024
MAX_FICHEIROS = 3000
RAIZES = ("sgq/", "static/", "docs/", "tests/")
RAIZ_FICHEIROS = re.compile(r"^(server\.py|migrar_para_postgres\.py|LEIA-ME\.md|README\.md|config\.exemplo\.ini|requirements\.txt|Dockerfile|docker-compose\.yml|sgi\.service|[A-Za-z0-9._-]+\.(bat|vbs))$")
PROIBIDOS = {"config.ini", "config.ini.bak"}
_RE_TOKEN = re.compile(r"^[0-9a-f]{16}$")
_RE_PASTA = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{6}$")
_RE_VERSAO = re.compile(r"""^VERSAO\s*=\s*["']([0-9.]+)["']""", re.M)


def _permitido(rel):
    """Devolve None se o ficheiro pode ser atualizado, ou o motivo de ser ignorado."""
    partes = rel.split("/")
    if any(p in ("", ".", "..") for p in partes) or rel.startswith("/") or ":" in rel:
        return "caminho inválido"
    if "__pycache__" in partes or rel.endswith((".pyc", ".pyo", ".DS_Store")) or partes[-1] in ("Thumbs.db",):
        return "ficheiro temporário"
    if partes[-1] in PROIBIDOS:
        return "configuração local (não se substitui)"
    if rel.startswith(RAIZES):
        return None
    if len(partes) == 1 and RAIZ_FICHEIROS.match(rel):
        return None
    return "fora das pastas do programa (sgq/, static/, docs/, tests/ e ficheiros da raiz)"


def _ler_zip(dados):
    """Lê o zip e devolve ({caminho relativo: bytes}, [(caminho, motivo)]). Aceita o zip com ou sem uma pasta à volta (ex.: «alterados/»)."""
    if len(dados) > MAX_ZIP:
        raise ValueError("O ficheiro é demasiado grande (máximo %d MB)." % (MAX_ZIP // 1024 // 1024))
    try:
        z = zipfile.ZipFile(io.BytesIO(dados))
    except zipfile.BadZipFile:
        raise ValueError("Este ficheiro não é um .zip válido.")
    infos = [i for i in z.infolist() if not i.is_dir() and not i.filename.startswith("__MACOSX/")]
    if not infos:
        raise ValueError("O .zip está vazio.")
    if len(infos) > MAX_FICHEIROS or sum(i.file_size for i in infos) > MAX_DESCOMPRIMIDO:
        raise ValueError("O .zip tem demasiados ficheiros ou é demasiado grande depois de aberto.")
    nomes = [i.filename.replace("\\", "/") for i in infos]
    melhor = (-1, 0)
    for prof in range(0, 3):  # quantas pastas «à volta» é preciso tirar para os caminhos baterem com os do programa
        n = sum(1 for x in nomes if len(x.split("/")) > prof and _permitido("/".join(x.split("/")[prof:])) is None)
        if n > melhor[0]:
            melhor = (n, prof)
    if melhor[0] <= 0:
        raise ValueError("Não encontrei no .zip nenhum ficheiro do programa (esperava pastas «sgq/» e «static/» ou ficheiros como o server.py).")
    prof = melhor[1]
    ficheiros, ignorados = {}, []
    for i, x in zip(infos, nomes):
        rel = "/".join(x.split("/")[prof:])
        motivo = _permitido(rel) if len(x.split("/")) > prof else "fora das pastas do programa"
        if motivo:
            ignorados.append((rel or x, motivo))
        else:
            ficheiros[rel] = z.read(i)
    return ficheiros, ignorados


def _versao_de(dados):
    m = _RE_VERSAO.search(dados.decode("utf-8", "replace"))
    return m.group(1) if m else ""


def _tuplo(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or ""))


_RE_MANIFESTO = re.compile(r"^MANIFESTO\s*=\s*(\{.*\})\s*(?:#.*)?$", re.M)
_RE_BUILD_B = re.compile(rb"build:(\d+)")


def _manifesto_de(dados):
    """O dicionário MANIFESTO (ficheiro do site → «build» esperado) de um versao.py; {} se não se conseguir ler."""
    m = _RE_MANIFESTO.search(dados.decode("utf-8", "replace"))
    if not m:
        return {}
    try:
        import ast
        r = ast.literal_eval(m.group(1))
        return r if isinstance(r, dict) else {}
    except (ValueError, SyntaxError):
        return {}


def _build_de(dados):
    m = _RE_BUILD_B.search((dados or b"")[:300])
    return int(m.group(1)) if m else 0


def _faltas_de_pacotes_anteriores(ficheiros):
    """Simula o resultado da atualização: o versao.py do pacote diz que «build» cada ficheiro do site deve ter. Se um deles ficaria mais antigo
    (ou em falta), é porque um pacote anterior não foi instalado. Devolve a lista de frases de erro (vazia = bem)."""
    nov = ficheiros.get("sgq/nucleo/versao.py")
    if not nov:
        return []
    esperado = _manifesto_de(nov)
    faltas = []
    for rel, b in sorted(esperado.items()):
        if not isinstance(b, int):
            continue
        dados = ficheiros[rel] if rel in ficheiros else _ler(os.path.join(BASE, *rel.split("/")))
        if dados is None:
            faltas.append("%s (em falta, devia ter o build %d)" % (rel, b))
        elif _build_de(dados) < b:
            faltas.append("%s (ficaria com o build %d, devia ter o %d)" % (rel, _build_de(dados), b))
    return faltas


_JS_LOTE = (
    "const fs=require('fs'),vm=require('vm');const L=JSON.parse(fs.readFileSync(process.argv[1],'utf8'));const out={};"
    "for(const [i,f] of L){try{new vm.Script(fs.readFileSync(f,'utf8'),{filename:f})}catch(e){const m=/:(\\d+)/.exec(String(e.stack||''));"
    "out[i]=String(e.message||e).split('\\n')[0]+(m?' (linha '+m[1]+')':'')}}console.log(JSON.stringify(out))"
)


def _verificar_js_lote(pendentes):
    """Verifica a sintaxe de vários .js com UM só arranque do Node (antes era um arranque por ficheiro: ~0,1 s cada, e o pacote cresce a cada entrega).
    pendentes = {caminho: bytes}. Devolve {caminho: mensagem de erro} (vazio se estiver tudo bem) ou None se não houver Node."""
    node = shutil.which("node")
    if not node:
        return None
    if not pendentes:
        return {}
    with tempfile.TemporaryDirectory() as t:
        lista = []
        nomes = list(pendentes)
        for n, rel in enumerate(nomes):
            f = os.path.join(t, "%d.js" % n)
            with open(f, "wb") as fh:
                fh.write(pendentes[rel])
            lista.append([n, f])
        ind = os.path.join(t, "lista.json")
        with open(ind, "w", encoding="utf-8") as fh:
            json.dump(lista, fh)
        r = subprocess.run([node, "-e", _JS_LOTE, ind], capture_output=True, timeout=60, **SEM_JANELA)
        if r.returncode != 0:
            raise RuntimeError(r.stderr.decode("utf-8", "replace")[-200:])
        return {nomes[int(k)]: v[:200] for k, v in json.loads(r.stdout.decode("utf-8", "replace") or "{}").items()}


LISTA_REMOVIDOS = "docs/ficheiros-removidos.txt"  # um caminho por linha (# = comentário); vai em todos os pacotes, por isso é cumulativa


def _obsoletos(ficheiros):
    """Ficheiros listados em docs/ficheiros-removidos.txt (dentro do pacote) que ainda existem aqui. Só sgq/ e static/, nunca algo que o pacote traga."""
    if LISTA_REMOVIDOS not in ficheiros:
        return []
    out = []
    for linha in ficheiros[LISTA_REMOVIDOS].decode("utf-8", "ignore").splitlines():
        rel = linha.strip().replace("\\", "/")
        if not rel or rel.startswith("#") or rel in ficheiros or not rel.startswith(("sgq/", "static/")) or _permitido(rel) is not None:
            continue
        if os.path.isfile(os.path.join(BASE, *rel.split("/"))):
            out.append(rel)
    return sorted(set(out))


def _analisar(ficheiros, ignorados):
    erros, avisos, lista = [], [], []
    atual = _versao_de(_ler(os.path.join(BASE, "sgq", "nucleo", "versao.py")) or b"")
    nova = _versao_de(ficheiros.get("sgq/nucleo/versao.py", b"")) if "sgq/nucleo/versao.py" in ficheiros else ""
    if nova and atual and _tuplo(nova) < _tuplo(atual):
        avisos.append("A versão deste pacote (%s) é MAIS ANTIGA do que a instalada (%s)." % (nova, atual))
    elif nova and nova == atual:
        avisos.append("Este pacote tem a mesma versão que a instalada (%s)." % atual)
    if nova and atual and _tuplo(nova) >= _tuplo(atual):
        faltas = _faltas_de_pacotes_anteriores(ficheiros)
        if faltas:
            erros.append("Faltam ficheiros de pacotes anteriores (instale primeiro o pacote que os traz, pela ordem, ou junte-os a este): " + "; ".join(faltas[:6])
                         + (" … e mais %d." % (len(faltas) - 6) if len(faltas) > 6 else "."))
    sem_node = False
    js_pend = {}
    for rel in sorted(ficheiros):
        dados = ficheiros[rel]
        atual_b = _ler(os.path.join(BASE, *rel.split("/")))
        estado = "novo" if atual_b is None else ("igual" if atual_b == dados else "alterado")
        if estado == "igual":
            pass  # já é igual ao instalado (e esse já foi verificado): não se verifica outra vez, o que torna a análise mais rápida
        elif rel.endswith(".py"):
            try:
                compile(dados, rel, "exec")
            except (SyntaxError, ValueError) as x:
                erros.append("%s tem erro de sintaxe (linha %s): %s" % (rel, getattr(x, "lineno", "?"), getattr(x, "msg", x)))
        elif rel.endswith(".js"):
            js_pend[rel] = dados

        if rel.endswith(".js"):
            mb = re.search(rb"build:(\d+)", dados[:300])
            ma = re.search(rb"build:(\d+)", (atual_b or b"")[:300])
            if mb and ma and int(mb.group(1)) < int(ma.group(1)):
                avisos.append("%s é mais antigo (build %s) do que o instalado (build %s)." % (rel, mb.group(1).decode(), ma.group(1).decode()))
        lista.append({"f": rel, "estado": estado, "tam": len(dados)})
    if js_pend:
        try:
            res = _verificar_js_lote(js_pend)
        except Exception:
            res = {}
        if res is None:
            sem_node = True
        else:
            for rel, m in sorted(res.items()):
                erros.append("%s tem erro de sintaxe: %s" % (rel, m))
    for rel in _obsoletos(ficheiros):  # ficheiros que o programa já não usa (ex.: movidos para outra pasta)
        lista.append({"f": rel, "estado": "remover", "tam": 0})
    raiz = [x["f"] for x in lista if x["estado"] not in ("igual", "remover") and "/" not in x["f"] and not x["f"].endswith((".md", ".ini"))]
    if raiz:
        avisos.append("O pacote inclui ficheiros da raiz (%s). O servidor só os lê ao reiniciar, e os .bat/.vbs só fazem efeito quando forem executados de novo (ex.: reiniciar-oculto.bat)." % ", ".join(raiz[:6]))
    if sem_node:
        avisos.append("Os ficheiros .js não foram verificados (este computador não tem o Node.js); verificam-se ao abrir o site.")
    if not any(x["estado"] != "igual" for x in lista):
        avisos.append("Todos os ficheiros do pacote já são iguais aos instalados: não há nada para atualizar.")
    nv = nova or atual
    pacote = entrada_do_pacote(ficheiros["sgq/nucleo/novidades.py"], nv) if "sgq/nucleo/novidades.py" in ficheiros else None
    novidade = pacote or entrada_atual(nv) or {"versao": nv, "titulo": "", "itens": [], "data": ""}
    return {"novidade": novidade, "ficheiros": lista, "ignorados": [{"f": f, "motivo": m} for f, m in ignorados[:200]], "erros": erros, "avisos": avisos,
            "versaoAtual": atual, "versaoNova": nova or atual}


def _ler(caminho):
    try:
        with open(caminho, "rb") as f:
            return f.read()
    except OSError:
        return None


def _limpar_pendentes():
    try:
        for n in os.listdir(PASTA):
            if n.startswith("pendente-") and time.time() - os.path.getmtime(os.path.join(PASTA, n)) > 3600:
                os.remove(os.path.join(PASTA, n))
    except OSError:
        pass


def previsao(dados):
    """Verifica o .zip enviado e guarda-o à espera da confirmação. Devolve o que vai mudar, os avisos e os erros."""
    ficheiros, ignorados = _ler_zip(dados)
    r = _analisar(ficheiros, ignorados)
    os.makedirs(PASTA, exist_ok=True)
    _limpar_pendentes()
    token = secrets.token_hex(8)
    with open(os.path.join(PASTA, "pendente-%s.zip" % token), "wb") as f:
        f.write(dados)
    r["token"] = token
    r["podeAplicar"] = not r["erros"] and any(x["estado"] != "igual" for x in r["ficheiros"])
    return r


def aplicar(u, token, copia_antes=True, reiniciar=False, versao_nome="", titulo="", itens=None):
    if not _RE_TOKEN.match(token or ""):
        raise ValueError("Pedido inválido.")
    caminho_zip = os.path.join(PASTA, "pendente-%s.zip" % token)
    dados = _ler(caminho_zip)
    if dados is None:
        raise ValueError("O pacote já não está disponível (expirou). Envie o .zip outra vez.")
    ficheiros, ignorados = _ler_zip(dados)
    r = _analisar(ficheiros, ignorados)
    if r["erros"]:
        raise ValueError("O pacote tem erros e não foi aplicado: " + "; ".join(r["erros"][:3]))
    mudar = [x["f"] for x in r["ficheiros"] if x["estado"] not in ("igual", "remover")]
    remover = [x["f"] for x in r["ficheiros"] if x["estado"] == "remover"]
    if not mudar and not remover:
        raise ValueError("Não há nada para atualizar: os ficheiros já são iguais.")
    nome_versao, titulo, itens = validar_entrada(versao_nome or r["versaoNova"], titulo if itens is not None else r["novidade"]["titulo"],
                                                 itens if itens is not None else r["novidade"]["itens"])  # antes de mexer em ficheiros: se o texto for inválido, nada é alterado
    copia = ""
    if copia_antes:
        try:
            copia = copia_agora(u, "antes-atualizacao")
        except ValueError as x:
            raise ValueError("Não foi possível fazer a cópia de segurança da base de dados antes de atualizar (%s). "
                             "Resolva isso ou desmarque «Fazer cópia da base de dados antes»." % x)
    nome = datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    pasta = os.path.join(PASTA, nome)
    antes = os.path.join(pasta, "antes")
    criados, substituidos = [], []
    try:
        os.makedirs(antes, exist_ok=True)
        for rel in mudar:
            destino = os.path.join(BASE, *rel.split("/"))
            if os.path.exists(destino):
                bk = os.path.join(antes, *rel.split("/"))
                os.makedirs(os.path.dirname(bk), exist_ok=True)
                shutil.copy2(destino, bk)
                substituidos.append(rel)
            else:
                criados.append(rel)
        for rel in remover:  # a cópia fica em «antes» (como «substituído»), por isso reverter e a reversão automática repõem-nos
            destino = os.path.join(BASE, *rel.split("/"))
            bk = os.path.join(antes, *rel.split("/"))
            os.makedirs(os.path.dirname(bk), exist_ok=True)
            shutil.copy2(destino, bk)
            substituidos.append(rel)
        for rel in mudar:
            destino = os.path.join(BASE, *rel.split("/"))
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            with open(destino + ".novo", "wb") as f:
                f.write(ficheiros[rel])
            os.replace(destino + ".novo", destino)
        for rel in remover:
            os.remove(os.path.join(BASE, *rel.split("/")))
    except Exception as x:
        _repor(pasta, {"criados": criados, "substituidos": substituidos})
        raise ValueError("A atualização falhou a meio e foi desfeita (%s)." % x)
    try:  # nome da versão e texto «O que mudou» (editados na janela de atualização)
        c = ligar()
        try:
            with c:
                if titulo or itens:
                    guardar_entrada(c, u, nome_versao, titulo, itens, (r["novidade"].get("data") or None) if nome_versao == r["novidade"].get("versao") else None)
                definir_versao_exibida(c, nome_versao, r["versaoNova"])
        finally:
            c.close()
    except Exception as x:
        LOG.warning("Não foi possível guardar o texto da versão %s: %s", nome_versao, x)
    info = {"em": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "por": u["username"], "versaoAntes": r["versaoAtual"], "versaoDepois": r["versaoNova"], "versaoNome": nome_versao,
            "criados": criados, "substituidos": substituidos, "removidos": remover, "copiaBD": copia, "revertida": False, "estado": "pendente" if reiniciar else "aplicada"}
    with open(os.path.join(pasta, "manifesto.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    shutil.move(caminho_zip, os.path.join(pasta, "pacote.zip"))
    try:
        podar()
    except Exception as x:
        LOG.warning("Não foi possível arquivar atualizações antigas: %s", x)
    _auditar(u, "atualizar", "%s → %s (%d ficheiro(s))" % (r["versaoAtual"], r["versaoNova"], len(mudar) + len(remover)))
    LOG.info("Atualização aplicada por %s: %s → %s, %d ficheiros (%s)", u["username"], r["versaoAtual"], r["versaoNova"], len(mudar), nome)
    if reiniciar:  # o server.py conta os arranques até estes serem confirmados; se o servidor novo não subir, repõe os ficheiros antigos sozinho
        with open(PENDENTE, "w", encoding="utf-8") as f:
            json.dump({"nome": nome, "em": info["em"], "tentativas": 0, "bd_falhou": False}, f)
        from sgq.nucleo.versao import pedir_reinicio
        pedir_reinicio(u)
    return {"ok": True, "nome": nome, "ficheiros": len(mudar) + len(remover), "versaoNova": nome_versao, "copiaBD": copia, "reiniciando": bool(reiniciar)}


MANTER_REGISTOS = 20  # o histórico guarda só as 20 atualizações mais recentes; as mais antigas são apagadas sozinhas
MANTER_COPIAS = 1  # só a atualização mais recente guarda os ficheiros antigos e o pacote (para reverter); as outras ficam só no registo
HISTORICO = os.path.join(PASTA, "historico.json")  # registo único de todas as atualizações antigas (quando, quem, versões e ficheiros que mudaram)


def _ler_historico():
    try:
        with open(HISTORICO, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _forcar_apagar(func, caminho, _exc):
    """Windows: ficheiros marcados «só de leitura» (ex.: vindos de um .zip ou de .git) não se apagam; tira-se a marca e tenta-se de novo."""
    try:
        os.chmod(caminho, 0o700)
        func(caminho)
    except OSError:
        pass


def podar():
    """Liberta espaço: das atualizações antigas apaga a pasta inteira (ficheiros antigos e pacote) e passa o manifesto para um único
    ficheiro, historico.json. Fica com cópia só a mais recente que não foi revertida. Devolve quantos bytes libertou."""
    if not os.path.isdir(PASTA):
        return 0
    libertado, mantidas, hist, mudou = 0, 0, None, False
    for n in sorted((x for x in os.listdir(PASTA) if _RE_PASTA.match(x)), reverse=True):
        info = _manifesto(n)
        if info is None:
            continue
        if not info.get("revertida") and mantidas < MANTER_COPIAS:
            mantidas += 1
            continue
        pasta = os.path.join(PASTA, n)
        for raiz, _, fs in os.walk(pasta):
            for f in fs:
                try:
                    libertado += os.path.getsize(os.path.join(raiz, f))
                except OSError:
                    pass
        if hist is None:
            hist = _ler_historico()
        info["arquivada"] = True
        hist[n] = info
        with open(HISTORICO + ".novo", "w", encoding="utf-8") as f:  # grava o registo antes de apagar a pasta
            json.dump(hist, f, ensure_ascii=False, indent=1)
        os.replace(HISTORICO + ".novo", HISTORICO)
        shutil.rmtree(pasta, onerror=_forcar_apagar)
        if os.path.isdir(pasta):
            shutil.rmtree(pasta, ignore_errors=True)
        mudou = True
    if mudou:
        LOG.info("Atualizações antigas arquivadas em historico.json: %.1f MB libertados.", libertado / 1048576)
    _limitar_historico()
    return libertado


def _limitar_historico():
    """Apaga do histórico (e do disco) tudo o que passa das MANTER_REGISTOS atualizações mais recentes (os nomes são datas, por isso ordenam por tempo)."""
    hist = _ler_historico()
    pastas = [x for x in os.listdir(PASTA) if _RE_PASTA.match(x)] if os.path.isdir(PASTA) else []
    velhas = sorted(set(hist) | set(pastas), reverse=True)[MANTER_REGISTOS:]
    if not velhas:
        return
    for n in velhas:
        hist.pop(n, None)
        if n in pastas:
            shutil.rmtree(os.path.join(PASTA, n), onerror=_forcar_apagar)
    with open(HISTORICO + ".novo", "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False, indent=1)
    os.replace(HISTORICO + ".novo", HISTORICO)
    LOG.info("Histórico de atualizações: %d registo(s) antigo(s) apagado(s) (ficam os %d mais recentes).", len(velhas), MANTER_REGISTOS)


def _repor(pasta, info):
    """Volta a pôr os ficheiros guardados em «antes» e apaga os que a atualização tinha criado."""
    antes = os.path.join(pasta, "antes")
    for rel in info.get("substituidos", []):
        bk = os.path.join(antes, *rel.split("/"))
        if os.path.exists(bk):
            destino = os.path.join(BASE, *rel.split("/"))
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            shutil.copy2(bk, destino)
    for rel in info.get("criados", []):
        try:
            os.remove(os.path.join(BASE, *rel.split("/")))
        except OSError:
            pass


def listar():
    try:
        podar()
    except Exception as x:
        LOG.warning("Não foi possível arquivar atualizações antigas: %s", x)
    regs = dict(_ler_historico())
    if os.path.isdir(PASTA):
        for n in (x for x in os.listdir(PASTA) if _RE_PASTA.match(x)):
            i = _manifesto(n)
            if i is not None:
                regs[n] = i
    out = []
    for n in sorted(regs, reverse=True)[:MANTER_REGISTOS]:
        i = regs[n]
        out.append({"nome": n, "em": i.get("em", ""), "por": i.get("por", ""), "de": i.get("versaoAntes", ""), "para": i.get("versaoDepois", ""),
                    "n": len(i.get("criados", [])) + len(i.get("substituidos", [])), "revertida": bool(i.get("revertida")), "estado": i.get("estado", "aplicada"),
                    "arquivada": bool(i.get("arquivada")), "ficheiros": {"criados": i.get("criados", []), "removidos": i.get("removidos", []),
                                                                                                     "substituidos": [f for f in i.get("substituidos", []) if f not in i.get("removidos", [])]}})
    livre = True  # só a atualização mais recente que ainda não foi revertida se pode reverter
    for x in out:
        x["podeReverter"] = livre and not x["revertida"] and not x["arquivada"]
        if not x["revertida"]:
            livre = False
    return out


def reverter(u, nome):
    ativas = [x for x in listar() if not x["revertida"]]
    if not ativas or ativas[0]["nome"] != nome or not _RE_PASTA.match(nome or ""):
        raise ValueError("Só se pode reverter a atualização mais recente que ainda não foi revertida.")
    pasta = os.path.join(PASTA, nome)
    with open(os.path.join(pasta, "manifesto.json"), encoding="utf-8") as f:
        info = json.load(f)
    _repor(pasta, info)
    try:
        remover_entrada(info.get("versaoNome", ""))
    except Exception as x:
        LOG.warning("Reverter: não foi possível limpar o texto da versão (%s)", x)
    info["revertida"] = True
    info["estado"] = "revertida"
    info["revertidaEm"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(os.path.join(pasta, "manifesto.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    try:
        os.remove(PENDENTE)
    except OSError:
        pass
    _auditar(u, "reverter atualização", "%s ← %s" % (info.get("versaoAntes", ""), info.get("versaoDepois", "")))
    LOG.info("Atualização %s revertida por %s", nome, u["username"])
    return {"ok": True, "versao": info.get("versaoAntes", "")}


# ---------------------------------------------------------------- reinício automático: confirmação e reversão automática
def _manifesto(nome):
    try:
        with open(os.path.join(PASTA, nome, "manifesto.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _gravar_manifesto(nome, info):
    with open(os.path.join(PASTA, nome, "manifesto.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)


def marcar_bd_falhou():
    """O arranque falhou por a base de dados não responder: isso não é culpa da atualização, por isso não conta para a reversão automática."""
    try:
        with open(PENDENTE, encoding="utf-8") as f:
            p = json.load(f)
        p["bd_falhou"] = True
        with open(PENDENTE, "w", encoding="utf-8") as f:
            json.dump(p, f)
    except (OSError, ValueError):
        pass


def confirmar():
    """Chamado quando o servidor novo já responde: a atualização pendente fica confirmada (deixa de poder ser revertida sozinha)."""
    try:
        with open(PENDENTE, encoding="utf-8") as f:
            p = json.load(f)
    except (OSError, ValueError):
        return False
    info = _manifesto(p.get("nome", ""))
    if info is not None:
        info["estado"] = "confirmada"
        info["confirmadaEm"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        _gravar_manifesto(p["nome"], info)
    try:
        os.remove(PENDENTE)
    except OSError:
        pass
    LOG.info("Atualização %s confirmada: o servidor novo arrancou e responde.", p.get("nome"))
    _avisar_admins("Atualização confirmada", "O programa foi atualizado para a versão %s e está a funcionar." % (info or {}).get("versaoDepois", "?"))
    return True


def processar_reversao_automatica():
    """Depois de um arranque que seguiu uma reversão automática: avisa os administradores (Notificações) e guarda o motivo no log."""
    try:
        with open(REVERSAO_AUTO, encoding="utf-8") as f:
            r = json.load(f)
    except (OSError, ValueError):
        return
    try:
        m = _manifesto(r.get("nome")) or {}
        remover_entrada(m.get("versaoNome", ""))
    except Exception as x:
        LOG.warning("Reversão automática: não foi possível limpar o texto da versão (%s)", x)
    LOG.error("Reversão automática: a atualização %s não arrancou e foi desfeita (%s).", r.get("nome"), r.get("motivo", ""))
    _avisar_admins("Atualização revertida automaticamente",
                   "A atualização para a versão %s não arrancou e os ficheiros anteriores (versão %s) foram repostos sozinhos. Veja Configurações › Diagnóstico para o motivo."
                   % (r.get("versaoDepois", "?"), r.get("versaoAntes", "?")))
    try:
        os.remove(REVERSAO_AUTO)
    except OSError:
        pass


def _avisar_admins(titulo, texto):
    try:
        c = ligar()
        try:
            with c:
                _notificar(c, "sis:atualizacao", titulo, None, None, None, texto, "(automático)", "sistema_atualizacao")
        finally:
            c.close()
    except Exception as x:
        LOG.error("Aviso da atualização: %s", x)


def estado_atualizacao():
    """A última atualização (para o ecrã): estado «pendente», «confirmada», «revertida-auto», «revertida» ou «aplicada», e se há aviso por ler."""
    L = listar()
    if not L:
        return None
    x = L[0]
    info = _manifesto(x["nome"]) or {}
    return {"nome": x["nome"], "em": x["em"], "de": x["de"], "para": x["para"], "estado": x["estado"], "avisar": bool(info.get("avisar")), "motivo": info.get("motivoReversao", "")}


def limpar_aviso():
    L = listar()
    if L:
        info = _manifesto(L[0]["nome"])
        if info and info.get("avisar"):
            info["avisar"] = False
            _gravar_manifesto(L[0]["nome"], info)


def _auditar(u, acao, texto):
    c = ligar()
    try:
        with c:
            auditar(c, u["username"], "alterar", "servidor", None, "Servidor SGQ", json.dumps({"Atualização": [acao, texto]}, ensure_ascii=False))
    finally:
        c.close()


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.avisos.notificacoes import _notificar
from sgq.nucleo.novidades import definir_versao_exibida, entrada_atual, entrada_do_pacote, guardar_entrada, remover_entrada, validar_entrada
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import ligar
from sgq.nucleo.copias import copia_agora
from sgq.nucleo.log import LOG
