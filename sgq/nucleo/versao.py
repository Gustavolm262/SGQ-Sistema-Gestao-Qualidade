"""Versão do programa (VERSAO), deteção de ficheiros desatualizados (MANIFESTO dos ficheiros estáticos com o seu «build»), informação do servidor e pedido de reinício."""

import datetime
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time


# ---------------------------------------------------------------- versão do pacote e reinício do servidor
VERSAO = "2026.49.1"  # formato ano.entrega.release (2026.27.1, 2026.27.2… e 2026.28.1 numa entrega nova); o navegador compara com esta (se não bater, pede Ctrl+F5)

# Ficheiros do site que levam a marca «build:N» na primeira linha. Se um ficheiro desta lista estiver mais antigo do que aqui se
# espera (atualização feita a meio), Configurações › Cópias › Servidor avisa qual é. Cada entrega sobe o «N» dos ficheiros que mudou.
MANIFESTO = {"static/ambiente/js/ambiente.js": 1, "static/auditorias/js/auditorias.js": 8, "static/auditorias/js/aut-listas.js": 5, "static/capa/js/capa.js": 26, "static/capa/js/resumo-geral.js": 3, "static/comum/js/acesso-registo.js": 1, "static/comum/js/acessos-relatorio.js": 1, "static/comum/js/aparencia.js": 16, "static/comum/js/auditoria.js": 8, "static/comum/js/base-dados.js": 2, "static/comum/js/definicoes-copias.js": 1, "static/comum/js/definicoes.js": 53, "static/comum/js/diagnostico.js": 26, "static/comum/js/email.js": 1, "static/comum/js/enviar-email.js": 4, "static/comum/js/extras.js": 27, "static/comum/js/ferramentas-suporte.js": 3, "static/comum/js/importar.js": 10, "static/comum/js/ligacao-bd.js": 1, "static/comum/js/mod-novo.js": 1, "static/comum/js/notificacoes.js": 5, "static/comum/js/pessoas.js": 18, "static/comum/js/relatorio.js": 1, "static/comum/js/setores.js": 10, "static/comum/js/utilizadores.js": 5, "static/documental/js/dados-exemplo.js": 1, "static/documental/js/documentos-versoes.js": 1, "static/documental/js/documentos.js": 15, "static/documental/js/massa.js": 2, "static/documental/js/matriz.js": 3, "static/documental/js/normas.js": 4, "static/documental/js/painel.js": 2, "static/documental/js/planeamento.js": 11, "static/documental/js/resumo.js": 5, "static/dossiers/js/dos-indice.js": 3, "static/dossiers/js/dossiers.js": 5, "static/estrategica/js/estrategica.js": 7, "static/estrategica/js/ge-admin.js": 7, "static/estrategica/js/ge-dados.js": 5, "static/estrategica/js/ge-evolucao.js": 2, "static/estrategica/js/ge-indicadores.js": 5, "static/estrategica/js/ge-painel.js": 5, "static/estrategica/js/ge-revisao.js": 2, "static/estrategica/js/ge-riscos.js": 5, "static/maquinas/js/codigos.js": 1, "static/maquinas/js/equip-cad-acoes.js": 10, "static/maquinas/js/equip-cadastros.js": 29, "static/maquinas/js/equip-compras.js": 2, "static/maquinas/js/equip-designer-eventos.js": 1, "static/maquinas/js/equip-designer-imagens.js": 1, "static/maquinas/js/equip-designer.js": 7, "static/maquinas/js/equip-eventos.js": 4, "static/maquinas/js/equip-gerar.js": 2, "static/maquinas/js/equip-historico.js": 1, "static/maquinas/js/equip-janelas.js": 16, "static/maquinas/js/equip-painel.js": 7, "static/maquinas/js/equip-relatorios.js": 7, "static/maquinas/js/equip-stock.js": 6, "static/maquinas/js/equipamentos.js": 31, "static/maquinas/js/qr-ligacao.js": 6, "static/nc/js/nc-base.js": 7, "static/nc/js/nc-config.js": 8, "static/nc/js/nc-ficha.js": 13, "static/nc/js/nc-gravar.js": 1, "static/nc/js/nc-imprimir.js": 1, "static/nc/js/nc-painel.js": 5, "static/nc/js/nc-registos.js": 10, "static/nucleo/js/ajuda-guia.js": 5, "static/nucleo/js/ajuda-topicos.js": 14, "static/nucleo/js/ajuda.js": 29, "static/nucleo/js/anexos.js": 1, "static/nucleo/js/arranque.js": 3, "static/nucleo/js/autenticacao.js": 4, "static/nucleo/js/colunas.js": 7, "static/nucleo/js/config.js": 264, "static/nucleo/js/dados.js": 3, "static/nucleo/js/dicas.js": 1, "static/nucleo/js/erros.js": 3, "static/nucleo/js/exportar.js": 2, "static/nucleo/js/impressao.js": 1, "static/nucleo/js/lateral.js": 12, "static/nucleo/js/lista-padrao.js": 14, "static/nucleo/js/melhorias.js": 9, "static/nucleo/js/modelos.js": 2, "static/nucleo/js/movel.js": 2, "static/nucleo/js/navegacao.js": 54, "static/nucleo/js/paginacao.js": 1, "static/nucleo/js/textos.js": 5, "static/nucleo/js/utilitarios.js": 6, "static/obras/js/obras.js": 1, "static/orcamentacao/js/orc-calc.js": 2, "static/orcamentacao/js/orc-custos.js": 6, "static/orcamentacao/js/orc-lista.js": 14, "static/orcamentacao/js/orc-param.js": 1, "static/orcamentacao/js/orcamentacao.js": 4, "static/rh/js/rh.js": 1, "static/rmm/js/rmm-admin.js": 12, "static/rmm/js/rmm-base.js": 16, "static/rmm/js/rmm-calib.js": 22, "static/rmm/js/rmm-criterios.js": 15, "static/rmm/js/rmm-equip.js": 29, "static/rmm/js/rmm-excel.js": 6, "static/soldadura/js/sol-admin.js": 17, "static/soldadura/js/sol-base.js": 25, "static/soldadura/js/sol-cad-imagens.js": 3, "static/soldadura/js/sol-cert.js": 33, "static/soldadura/js/sol-eps.js": 3, "static/soldadura/js/sol-imagens.js": 2, "static/soldadura/js/sol-lista.js": 18, "static/soldadura/js/sol-validacoes.js": 8, "static/soldadura/js/soldadura.js": 1}

_RE_BUILD = re.compile(r"build:(\d+)")

INICIO_SERVIDOR = datetime.datetime.now()


def _build_ficheiro(rel):
    try:
        with open(os.path.join(BASE, rel.replace("/", os.sep)), "rb") as f:
            m = _RE_BUILD.search(f.read(300).decode("utf-8", "replace"))
        return int(m.group(1)) if m else 0
    except OSError:
        return None  # ficheiro em falta


def estado_ficheiros():
    """Lista os ficheiros com a marca de versão e diz se algum está desatualizado ou em falta."""
    out = []
    for rel, esperado in sorted(MANIFESTO.items()):
        tem = _build_ficheiro(rel)
        out.append({"f": rel, "esperado": esperado, "tem": tem, "ok": tem is not None and tem >= esperado})
    return out


def _supervisionado():
    """O servidor arranca de novo sozinho se parar? (ciclo do iniciar-sgi.bat, systemd, contentor). SGQ_SUPERVISOR=1/0 força a resposta."""
    forcar = os.environ.get("SGQ_SUPERVISOR")
    if forcar in ("0", "1"):
        return forcar == "1"
    try:
        if os.getpid() == 1:  # contentor: a política «restart» do Docker volta a arrancar
            return True
        pai = os.getppid()
        if os.name == "nt":
            r = subprocess.run(["powershell", "-NoProfile", "-Command",
                                "(Get-CimInstance Win32_Process -Filter 'ProcessId=%d').CommandLine" % pai],
                               capture_output=True, timeout=15, creationflags=0x08000000)
            linha = r.stdout.decode("utf-8", "replace").lower()
            return "iniciar-sgi" in linha or "instalar" in linha
        with open("/proc/%d/comm" % pai, encoding="utf-8") as f:
            return f.read().strip() in ("systemd", "docker-init", "tini", "init", "supervisord")
    except Exception:
        return False


def _enderecos_rede():
    """Nome do computador e endereços IPv4 da rede local (para outros computadores se ligarem)."""
    nome = socket.gethostname()
    ips = []
    try:  # endereço usado para sair para a rede (não envia nada: só pergunta qual seria a rota)
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ips.append(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        for r in socket.getaddrinfo(nome, None, socket.AF_INET):
            if r[4][0] not in ips:
                ips.append(r[4][0])
    except OSError:
        pass
    return nome, [i for i in ips if not i.startswith("127.") and not i.startswith("169.254.")]


def _exibida():
    from sgq.nucleo.novidades import versao_exibida
    return versao_exibida()


def info_servidor():
    nome, ips = _enderecos_rede()
    host = CFG.get("host") or "127.0.0.1"
    return {"nomeMaquina": nome, "ips": ips, "porta": CFG.get("porta"),
            "rede": host not in ("127.0.0.1", "localhost", "::1"), "versao": _exibida(), "versaoSite": VERSAO, "motor": NOME_BANCO(), "pid": os.getpid(), "python": sys.version.split()[0],
            "inicio": INICIO_SERVIDOR.strftime("%Y-%m-%d %H:%M:%S"), "supervisionado": _supervisionado(),
            "ficheiros": estado_ficheiros()}


def _reiniciar_processo(supervisionado):
    """Termina o processo (o supervisor volta a arrancá-lo) ou, sem supervisor, lança um novo que espera pela porta e sai."""
    time.sleep(1.2)  # deixa a resposta chegar ao navegador
    LOG.info("Reinício pedido pelo administrador (%s)", "supervisionado" if supervisionado else "novo processo")
    if not supervisionado:
        args = [sys.executable] + sys.argv
        if "--sem-browser" not in args:
            args.append("--sem-browser")
        # ajudante: espera que este processo largue a porta, lança o novo e, se houver atualização pendente e o novo não responder em ~60 s, reverte-a e relança
        codigo = ("import sys,time,subprocess,socket,os\n"
                  "d,porta,pend=sys.argv[1],int(sys.argv[2]),sys.argv[3]\n"
                  "a=sys.argv[4:]\n"
                  "kw=dict(cwd=d,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL," + ("creationflags=0x08000208" if os.name == "nt" else "start_new_session=True") + ")\n"
                  "def sobe():\n"
                  " try:\n  socket.create_connection(('127.0.0.1',porta),1).close();return True\n except OSError:\n  return False\n"
                  "time.sleep(3);p=subprocess.Popen(a,**kw)\n"
                  "if os.path.exists(pend):\n"
                  " for _ in range(60):\n  time.sleep(1)\n  if sobe() or not os.path.exists(pend):break\n"
                  " if os.path.exists(pend) and not sobe():\n"
                  "  try:p.kill()\n  except Exception:pass\n"
                  "  subprocess.run([a[0],a[1],'--reverter-pendente'],**kw);subprocess.Popen(a,**kw)\n")
        kw = {"creationflags": 0x08000208} if os.name == "nt" else {"start_new_session": True}
        subprocess.Popen([sys.executable, "-c", codigo, os.getcwd(), str(CFG.get("porta") or 8080), os.path.join(BASE, "dados", "atualizacoes", "pendente.json")] + args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)
    for h in list(LOG.handlers):
        try:
            h.flush()
        except Exception:
            pass
    os._exit(3)


def pedir_reinicio(u):
    sup = _supervisionado()
    c = ligar()
    try:
        with c:
            auditar(c, u["username"], "reiniciar", "servidor", None, "Servidor SGQ", json.dumps({"supervisionado": sup}))
    finally:
        c.close()
    threading.Thread(target=_reiniciar_processo, args=(sup,), daemon=True).start()
    return {"ok": True, "supervisionado": sup}


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import NOME_BANCO, ligar
from sgq.nucleo.constantes import BASE, CFG
from sgq.nucleo.log import LOG
