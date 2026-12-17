"""main(): lê a configuração, liga à BD, arranca as threads de fundo (cópias, e-mail, tarefas periódicas) e o servidor HTTP/HTTPS. Também --repor-senha e --criar-admin."""

import os
from http.server import ThreadingHTTPServer


def _alguem_escuta(host, porta):
    """Há mesmo um programa a atender nesta porta? (se não houver, a porta só está «presa» por ligações recém-fechadas)"""
    import socket
    try:
        socket.create_connection((host if host not in ("", "0.0.0.0", "::") else "127.0.0.1", porta), 1.5).close()
        return True
    except OSError:
        return False


def _versao_na_porta(host, porta):
    """Versão do SGQ que está a atender nesta porta (None se não houver nenhum SGQ a responder)."""
    import json, urllib.request
    h = host if host not in ("", "0.0.0.0", "::") else "127.0.0.1"
    try:
        r = urllib.request.urlopen("http://%s:%d/api/aparencia" % (h, porta), timeout=3)
        return json.loads(r.read().decode("utf-8", "replace")).get("versaoSite")
    except Exception:
        return None


def _esperar_se_ja_ha_um(host, porta):
    """Arranque duplicado (ex.: dois «arrancadores» ao mesmo tempo depois de um reinício): se já há um SGQ da MESMA versão a servir, este fica de reserva
    (sem fazer cópias, e-mails nem tarefas em duplicado) e só segue quando o outro parar. Sem isto, o duplicado falhava com «porta já usada»
    e o supervisor voltava a lançá-lo de 6 em 6 segundos."""
    import time
    from sgq.nucleo.versao import VERSAO
    if _versao_na_porta(host, porta) != VERSAO:
        return
    LOG.info("Já há um SGQ %s a atender a porta %d: este arranque fica de reserva e só abre a porta se o outro parar.", VERSAO, porta)
    while _alguem_escuta(host, porta):
        time.sleep(5)
    LOG.info("O outro SGQ parou: a arrancar.")


def _versao_atual():
    from sgq.nucleo.versao import VERSAO
    return VERSAO


def _bloquear_arranque():
    """Trinco de arranque (dados/arranque.lock): se dois arranques começam ao mesmo tempo, o segundo espera que o primeiro abra a porta, em vez de
    correrem em paralelo (migrações e cópias duplicadas, corrida pela porta). Um trinco com mais de 5 minutos é considerado abandonado."""
    import time
    caminho = os.path.join(DADOS, "arranque.lock")
    fim = time.time() + 90
    while True:
        try:
            os.makedirs(DADOS, exist_ok=True)
            fd = os.open(caminho, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return caminho
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(caminho) > 300:
                    os.remove(caminho)
                    continue
            except OSError:
                pass
            if time.time() > fim:
                return None  # não se prende o arranque por causa do trinco
            time.sleep(0.5)
        except OSError:
            return None


def _soltar_arranque(caminho):
    if caminho:
        try:
            os.remove(caminho)
        except OSError:
            pass


def _abrir_ou_reserva(host, porta):
    """Abre a porta e devolve o servidor. Se, mesmo assim, o outro arranque ganhou a corrida (os dois começaram ao mesmo tempo), e é da mesma versão,
    fica de reserva até ele parar e tenta de novo. Só devolve um erro (OSError) se a porta estiver mesmo ocupada por outro programa ou versão."""
    import time
    from sgq.nucleo.versao import VERSAO
    while True:
        try:
            return _abrir_servidor(host, porta)
        except OSError as x:
            if _versao_na_porta(host, porta) != VERSAO:
                return x
            LOG.info("O outro arranque (SGQ %s) abriu a porta %d primeiro: este fica de reserva.", VERSAO, porta)
            while _alguem_escuta(host, porta):
                time.sleep(5)


def _abrir_servidor(host, porta):
    """Abre a porta. Depois de um reinício, o Windows mantém a porta ocupada por ligações recém-fechadas (TIME_WAIT) durante 1-2 minutos, o que
    fazia o arranque falhar com «porta já usada» mesmo sem nenhum outro processo. Se ninguém estiver a escutar, abre-se sem o modo exclusivo;
    outros erros transitórios repetem-se durante ~40 s. Só falha se houver mesmo outro servidor na porta (ou o tempo esgotar)."""
    import time
    fim, avisou = time.time() + 40, False
    while True:
        try:
            return _Servidor((host, porta), Pedido)
        except OSError as x:
            uso = getattr(x, "winerror", None) == 10048 or x.errno in (98, 48, 10048)
            if not uso or _alguem_escuta(host, porta) or time.time() > fim:
                raise
            if os.name == "nt" and _Servidor.exclusivo:
                _Servidor.exclusivo = False
            if not avisou:
                LOG.warning("A porta %d ainda está presa por ligações do arranque anterior; a aguardar/repetir (sem outro servidor a correr).", porta)
                avisou = True
            time.sleep(1)


class _Servidor(ThreadingHTTPServer):
    """Em Windows o «reuse address» deixa DOIS processos usarem a mesma porta (o antigo continua a atender com o código velho): aqui exige-se a porta só para este."""
    allow_reuse_address = os.name != "nt"
    exclusivo = True  # Windows: porta exclusiva (ver server_bind); desliga-se se a porta só estiver «presa» por ligações em TIME_WAIT
    request_queue_size = 128  # por omissão são 5: com muitos pedidos ao mesmo tempo o sistema recusava/atrasava ligações

    def server_bind(self):
        if os.name == "nt" and self.exclusivo:
            import socket
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()
import getpass
import json
import os
import time
import sys
import threading
import webbrowser
from sgq.nucleo import bd
from sgq.nucleo import config
from sgq.nucleo.constantes import DADOS
from sgq.nucleo.http import Pedido


def repor_senha(nome):
    """Recuperação: python server.py --repor-senha UTILIZADOR (só quem tem acesso ao servidor)."""
    iniciar_bd()
    s1 = getpass.getpass("Nova palavra-passe: ")
    if s1 != getpass.getpass("Repetir: "):
        print("As palavras-passe não coincidem.")
        return
    try:
        validar_senha(s1)
    except ValueError as x:
        print(x)
        return
    c = ligar()
    try:
        with c:
            n = c.execute("UPDATE utilizadores SET senha_hash=?, ativo=1 WHERE lower(username)=lower(?)", (hash_senha(s1), nome)).rowcount
            if n:
                c.execute("DELETE FROM sessoes WHERE utilizador_id=(SELECT id FROM utilizadores WHERE lower(username)=lower(?))", (nome,))
                auditar(c, "(servidor)", "repor_senha", "utilizador", None, nome, "via linha de comandos")
    finally:
        c.close()
    print("Palavra-passe de '%s' alterada." % nome if n else "Utilizador '%s' não existe." % nome)


def criar_admin(nome):
    """Cria o primeiro administrador a partir do servidor (útil sem navegador local):
    python server.py --criar-admin NOME"""
    if not RE_USER.match(nome):
        print("O utilizador deve ter 3 a 40 caracteres (letras, números, ponto, hífen ou sublinhado).")
        return
    iniciar_bd()
    s1 = getpass.getpass("Palavra-passe do administrador (mínimo 8 caracteres): ")
    if s1 != getpass.getpass("Repita a palavra-passe: "):
        print("As palavras-passe não coincidem.")
        return
    try:
        validar_senha(s1)
    except ValueError as x:
        print(x)
        return
    c = ligar()
    try:
        c.bloquear()
        with c:
            if c.execute("SELECT COUNT(*) FROM utilizadores").fetchone()[0]:
                print("O sistema já tem utilizadores. Para recuperar um acesso use: python server.py --repor-senha NOME")
                return
            pid = c.execute("INSERT INTO pessoas(nome,setor,criado_por,criado_em) VALUES(?,?,?,?)", (nome, "", nome, agora())).lastrowid
            uid = c.execute("INSERT INTO utilizadores(username,pessoa_id,papel,senha_hash,criado_por,criado_em) VALUES(?,?,'admin',?,?,?)",
                            (nome, pid, hash_senha(s1), nome, agora())).lastrowid
            auditar(c, nome, "setup", "utilizador", uid, nome, "administrador inicial (linha de comandos)")
    finally:
        c.close()
    print("Administrador '%s' criado." % nome)


def _confirmar_atualizacao(porta):
    """Se há uma atualização por confirmar, espera que este servidor responda a si próprio e então confirma-a (senão o server.py reverte-a ao fim de 3 arranques)."""
    if not os.path.exists(PENDENTE):
        return
    import urllib.request
    time.sleep(4)
    for _ in range(25):
        try:
            r = urllib.request.urlopen("http://127.0.0.1:%d/api/aparencia" % porta, timeout=5)
            if r.status == 200:
                _verificar_e_confirmar(porta)
                return
        except Exception:
            pass
        time.sleep(3)
    LOG.error("O servidor arrancou mas não respondeu a si próprio: a atualização não foi confirmada.")


def _verificar_e_confirmar(porta):
    """O servidor já responde: testa a instalação (ficheiros do site, modelos, rotas, base de dados, versões). Se passar, confirma a atualização;
    se falhar, não confirma e reinicia já com a contagem em 2, para o arranque seguinte reverter para a versão anterior e avisar os administradores."""
    from sgq.nucleo.autoverificacao import verificar_instalacao
    r = verificar_instalacao(porta)
    if r["ok"]:
        LOG.info("Verificação da instalação: %d testes ok.", r["testes"])
        confirmar()
        return
    for f in r["falhas"]:
        LOG.error("Verificação da instalação falhou: %s", f)
    try:
        with open(PENDENTE, encoding="utf-8") as fh:
            p = json.load(fh)
        p["tentativas"] = 2
        p["motivo"] = " ".join("; ".join(r["falhas"][:3]).split())[:300]
        with open(PENDENTE, "w", encoding="utf-8") as fh:
            json.dump(p, fh)
    except (OSError, ValueError):
        return
    LOG.error("A atualização não passou na verificação: o servidor vai reiniciar para a reverter.")
    from sgq.nucleo.versao import _reiniciar_processo, _supervisionado
    _reiniciar_processo(_supervisionado())


def main():
    args = sys.argv[1:]
    CFG.clear()
    CFG.update(config.carregar(BASE, args))  # no próprio dicionário: os outros módulos partilham-no
    bd.configurar(CFG["banco_url"])
    if "--repor-senha" not in args and "--criar-admin" not in args:
        iniciar_log()
    if "--repor-senha" in args:
        return repor_senha(args[args.index("--repor-senha") + 1])
    if "--criar-admin" in args:
        return criar_admin(args[args.index("--criar-admin") + 1])
    host, porta = CFG["host"], CFG["porta"]
    rede = host not in ("127.0.0.1", "localhost", "::1")
    if bd.usa_postgres():
        try:  # falha cedo e com mensagem clara se não houver ligação ao PostgreSQL
            ligar().close()
        except Exception as x:
            print("ERRO: não foi possível ligar ao PostgreSQL (%s):\n  %s" % (config.banco_sem_senha(bd.URL), x))
            LOG.critical("Não foi possível ligar ao PostgreSQL (%s): %s", config.banco_sem_senha(bd.URL), x)
            marcar_bd_falhou()  # não é culpa de uma atualização recente: não a reverter por isto
            return 1
    while True:
        _esperar_se_ja_ha_um(host, porta)
        trinco = _bloquear_arranque()
        if _versao_na_porta(host, porta) == _versao_atual():  # enquanto esperava pelo trinco, o outro arranque abriu a porta
            _soltar_arranque(trinco)
            continue
        break
    try:
        copia_seguranca()  # se a cópia diária estiver em falta (PC desligado à hora marcada), faz-se já, antes de abrir/migrar a BD
        iniciar_bd()
        processar_reversao_automatica()  # se o server.py reverteu uma atualização sozinho, avisa os administradores
        srv = _abrir_ou_reserva(host, porta)
    finally:
        _soltar_arranque(trinco)
    if isinstance(srv, OSError):  # porta ocupada por outro programa (ou por outra versão do SGQ, ainda a correr invisível em Windows)
        x = srv
        outra = _versao_na_porta(host, porta)
        quem = ("outra versão do SGQ (%s) ainda está a correr em segundo plano" % outra) if outra else "outro programa (ou um SGQ que não responde) está a usar a porta"
        msg = ("A porta %d já está a ser usada (%s): %s. Abra o Gestor de Tarefas, termine todos os «python.exe»/«Python» e arranque o SGQ outra vez "
               "(ou, numa janela de comandos: taskkill /F /IM python.exe). Se já fez isto, espere 1-2 minutos antes de tentar de novo." % (porta, x, quem))
        print("ERRO:", msg)
        LOG.critical(msg)
        marcar_bd_falhou()  # não é culpa de uma atualização recente: não a reverter por isto
        return 1
    # as tarefas de fundo só arrancam depois de a porta ser conquistada (um arranque de reserva não faz cópias nem e-mails em duplicado)
    threading.Thread(target=_ciclo_copias, daemon=True).start()  # cópias à hora marcada
    if EMAIL_DISPONIVEL:
        threading.Thread(target=_ciclo_email, daemon=True).start()  # envia os e-mails da fila
    iniciar_ciclo_rmm()  # notificações diárias do RMM (calibrações a vencer)
    _semear_soldadura()  # certificados, EPS e avisos iniciais (uma só vez)
    iniciar_ciclo_sol()  # notificações diárias da Soldadura (certificados e revalidações a vencer)
    _semear_estrategica()  # indicadores, dados de base, histórico 2023-2026 e riscos (uma só vez)
    iniciar_ciclo_orc()  # avisos da Orçamentação (validade dos orçamentos)
    iniciar_ciclo_aut()  # avisos das Auditorias (atrasos, eficácia, lacunas)
    _semear_auditorias()  # programa de auditorias 2025-2027 (uma só vez)
    iniciar_ciclo_ge()  # avisos da Gestão Estratégica (dados por preencher, indicadores fora da meta, riscos sem medida)
    threading.Thread(target=_ciclo_recorrentes, daemon=True).start()  # cria as tarefas periódicas (ao arrancar e de 10 em 10 min)
    url = "http://%s:%d" % ("localhost" if not rede else _nome_maquina(), porta)
    print("SGQ a funcionar em", url)
    LOG.info("Servidor arrancado em %s (%s, Python %s)", url,
             "PostgreSQL [%s]" % bd.nome_driver() if bd.usa_postgres() else "SQLite", sys.version.split()[0])
    if bd.usa_postgres():
        print("Base de dados: PostgreSQL (%s) [driver: %s]" % (config.banco_sem_senha(bd.URL), bd.nome_driver()))
    else:
        print("Base de dados: SQLite local (%s)" % DB)
        if rede:
            print("AVISO: em rede recomenda-se PostgreSQL (SGI_DATABASE_URL ou config.ini). Veja o LEIA-ME.md.")
    if rede:
        print("Acessível na rede: outros computadores abrem  %s  (o firewall tem de permitir a porta %d)." % (url, porta))
        if not CFG["proxy_confiavel"]:
            print("AVISO: a ligação é HTTP simples (sem cifra). Em rede de confiança é aceitável; fora dela use um proxy HTTPS (ver LEIA-ME.md).")
    threading.Thread(target=_confirmar_atualizacao, args=(porta,), daemon=True).start()  # atualização pendente: confirma quando o servidor responder
    print("Na primeira utilização abra o endereço NO COMPUTADOR DO SERVIDOR para criar o administrador")
    print("(ou use: python server.py --criar-admin NOME).")
    print("Para terminar feche esta janela ou carregue em Ctrl+C.")
    if CFG["abrir_browser"]:
        threading.Timer(1, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        LOG.info("Servidor parado (Ctrl+C)")


def _nome_maquina():
    import socket
    try:
        return socket.gethostname()
    except Exception:
        return "servidor"


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.avisos.correio import EMAIL_DISPONIVEL, _ciclo_email
from sgq.comum.acesso.seguranca import hash_senha, validar_senha
from sgq.documental.tarefas import _ciclo_recorrentes
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import ligar
from sgq.nucleo.constantes import BASE, CFG, DB, RE_USER
from sgq.nucleo.atualizar import PENDENTE, confirmar, marcar_bd_falhou, processar_reversao_automatica
from sgq.nucleo.copias import _ciclo_copias, copia_seguranca
from sgq.nucleo.log import LOG, iniciar_log
from sgq.rmm.saidas import iniciar_ciclo as iniciar_ciclo_rmm
from sgq.soldadura.saidas import iniciar_ciclo as iniciar_ciclo_sol
from sgq.estrategica.saidas import iniciar_ciclo as iniciar_ciclo_ge
from sgq.orcamentacao.saidas import iniciar_ciclo as iniciar_ciclo_orc
from sgq.auditorias.saidas import iniciar_ciclo as iniciar_ciclo_aut


def _semear_estrategica():
    """Traz, na primeira vez, os dados iniciais da Gestão Estratégica (ver estrategica/dados.py). Uma falha aqui nunca impede o servidor de arrancar."""
    from sgq.estrategica.dados import semear
    from sgq.estrategica.historico import garantir_base
    try:
        c = ligar()
        try:
            with c:
                n = semear(c)
                garantir_base(c)  # indicadores já existentes ganham a «situação inicial» do histórico de alterações
            if n:
                LOG.info("Gestão Estratégica: %d indicadores e o histórico 2023-2026 trazidos do programa anterior", n)
        finally:
            c.close()
    except Exception as x:
        LOG.error("Gestão Estratégica: não foi possível trazer os dados iniciais: %s", x)


def _semear_soldadura():
    """Traz, na primeira vez, os dados iniciais da Soldadura (ver soldadura/dados.py). Uma falha aqui nunca impede o servidor de arrancar."""
    from sgq.soldadura.dados import semear
    try:
        c = ligar()
        try:
            with c:
                semear(c)
        finally:
            c.close()
    except Exception as x:
        LOG.error("Soldadura: não foi possível trazer os dados iniciais: %s", x)
    from sgq.soldadura.dados import ficheiros_por_versao, ligar_imagens_iniciais, limpar_validacoes_duplicadas, migrar_imagens_catalogo, validacoes_iniciais
    try:  # o registo de validações começa com o que os certificados já têm (uma só vez)
        c = ligar()
        try:
            with c:
                nmig = migrar_imagens_catalogo(c)  # as imagens já ligadas passam para o cadastro de imagens (uma só vez)
                nfv = ficheiros_por_versao(c)  # cada PDF antigo passa a pertencer à sua versão (uma só vez)
                n = validacoes_iniciais(c)
                ndup = limpar_validacoes_duplicadas(c)  # tira os iniciais repetidos que um arranque duplo possa ter criado
            if nmig:
                LOG.info("Soldadura: %d imagem(ns) de certificados passaram para o cadastro de imagens", nmig)
            if nfv:
                LOG.info("Soldadura: %d ficheiro(s) ligado(s) à versão do certificado a que pertencem", nfv)
            if ndup:
                LOG.info("Soldadura: %d validação(ões) inicial(is) repetida(s) removida(s)", ndup)
            if n:
                LOG.info("Soldadura: %d validação(ões) iniciais registadas a partir dos certificados", n)
        finally:
            c.close()
    except Exception as x:
        LOG.error("Soldadura: não foi possível criar o registo inicial de validações: %s", x)
    try:  # as imagens da qualificação ligam-se aos certificados uma só vez; uma falha aqui também nunca impede o arranque
        c = ligar()
        try:
            with c:
                n, saltadas = ligar_imagens_iniciais(c)
            if n:
                LOG.info("Soldadura: %d imagem(ns) da qualificação ligada(s) aos certificados (%d linha(s) saltada(s))", n, saltadas)
        finally:
            c.close()
    except Exception as x:
        LOG.error("Soldadura: não foi possível ligar as imagens dos certificados: %s", x)
from sgq.nucleo.migracoes import iniciar_bd
from sgq.nucleo.util import agora


def _semear_auditorias():
    """Traz, na primeira vez, o programa de auditorias do documento original (auditorias/semente.json). Uma falha aqui nunca impede o servidor de arrancar."""
    from sgq.auditorias.dados import migrar, semear
    try:
        c = ligar()
        try:
            with c:
                feito = semear(c)
                migrar(c)  # classe e ligações entre listas (uma só vez)
            if feito:
                LOG.info("Auditorias: programa 2025-2027 trazido do documento original")
        finally:
            c.close()
    except Exception as x:
        LOG.error("Auditorias: não foi possível trazer os dados iniciais: %s", x)
