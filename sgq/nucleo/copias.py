"""Cópias de segurança: configuração, agendamento diário/por hora, criar/listar/apagar/restaurar (pg_dump/pg_restore no PostgreSQL), cópia externa e informação para o painel Configurações › Cópias."""

import datetime
import json
import os
import re
import shutil
import sqlite3
import subprocess
import time
from sgq.nucleo import bd
from sgq.nucleo.constantes import DADOS, SEM_JANELA  # usado já ao importar


BACKUP_PADRAO = {"ativo": True, "hora": "00:00", "manter": 30, "pastaExtra": "", "manterDiasExtra": 30, "manterAntes": 3, "pastaPg": ""}

_RE_COPIA = re.compile(r"^sgi-\d{4}-\d{2}-\d{2}(_\d{6}(-(manual|antes-restauro|antes-atualizacao))?)?\.(db|dump)$")

_RE_COPIA_AUTO = re.compile(r"^sgi-\d{4}-\d{2}-\d{2}(_\d{6})?\.(db|dump)$")
# Cópias que o sistema faz sozinho antes de instalar uma atualização: também se apagam sozinhas (ficam só as mais recentes).
_RE_COPIA_ANTES_ATUALIZACAO = re.compile(r"^sgi-\d{4}-\d{2}-\d{2}_\d{6}-antes-atualizacao\.(db|dump)$")
MANTER_ANTES_ATUALIZACAO = 3  # valor de origem; a definição «Cópias antes da atualização a guardar» (manterAntes) é que manda

PASTA_COPIAS = os.path.join(DADOS, "copias")


def ler_backup_cfg(c=None):
    """Configuração das cópias: o que foi guardado em Configurações › Cópias; o que faltar vem do config.ini."""
    cfg = dict(BACKUP_PADRAO)
    cfg["pastaExtra"] = (CFG.get("copias_pasta_extra") or "").strip()
    try:
        cfg["manterDiasExtra"] = int(CFG.get("copias_manter_dias") or 30)
    except (TypeError, ValueError):
        pass
    try:
        fechar = c is None
        c = c or ligar()
        try:
            r = c.execute("SELECT valor FROM meta WHERE chave='backup_cfg'").fetchone()
        finally:
            if fechar:
                c.close()
        if r:
            cfg.update({k: v for k, v in json.loads(r[0]).items() if k in BACKUP_PADRAO})
    except Exception:
        pass  # antes da primeira inicialização a tabela meta ainda não existe
    return cfg


def validar_backup_cfg(d):
    cfg = dict(BACKUP_PADRAO)
    cfg["ativo"] = bool(d.get("ativo", True))
    hora = _txt(d.get("hora", "00:00")).strip()
    if not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", hora):
        raise ValueError("A hora da cópia deve ter o formato HH:MM (ex.: 02:30).")
    cfg["hora"] = hora
    cfg["manter"] = _int_entre(d.get("manter", 30), 1, 365, "Cópias a guardar")
    cfg["manterDiasExtra"] = _int_entre(d.get("manterDiasExtra", 30), 1, 3650, "Dias a guardar na pasta externa")
    cfg["manterAntes"] = _int_entre(d.get("manterAntes", MANTER_ANTES_ATUALIZACAO), 1, 50, "Cópias «antes da atualização» a guardar")
    extra = _txt(d.get("pastaExtra")).strip()
    if len(extra) > 300:
        raise ValueError("O caminho da pasta externa é demasiado longo.")
    if extra:
        try:  # testa já se dá para escrever lá (disco de rede desligado, sem permissão…)
            os.makedirs(extra, exist_ok=True)
            teste = os.path.join(extra, ".teste-sgq")
            with open(teste, "w") as f:
                f.write("ok")
            os.remove(teste)
        except OSError as x:
            raise ValueError("Não foi possível escrever na pasta externa «%s»: %s" % (extra, x.strerror or x))
    cfg["pastaExtra"] = extra
    pg = _txt(d.get("pastaPg")).strip().strip('"')
    if pg and not _pg_em(pg, "pg_dump"):
        raise ValueError("Não encontrei o pg_dump na pasta «%s». Indique a pasta «bin» do PostgreSQL (ex.: C:\\Program Files\\PostgreSQL\\16\\bin)." % pg)
    cfg["pastaPg"] = pg
    return cfg


def _int_entre(v, lo, hi, nome):
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise ValueError("«%s» tem de ser um número inteiro." % nome)
    if not lo <= n <= hi:
        raise ValueError("«%s» tem de estar entre %d e %d." % (nome, lo, hi))
    return n


def _rotulos_backup(cfg):
    return {"Pasta do pg_dump": cfg["pastaPg"] or "(automática)", "Cópia diária automática": "sim" if cfg["ativo"] else "não", "Hora da cópia": cfg["hora"],
            "Cópias automáticas a guardar": str(cfg["manter"]), "Cópias «antes da atualização» a guardar": str(cfg["manterAntes"]), "Pasta externa": cfg["pastaExtra"] or "(nenhuma)",
            "Dias a guardar na pasta externa": str(cfg["manterDiasExtra"])}


def gravar_backup_cfg(c, u, d):
    novo = validar_backup_cfg(d)
    antes = ler_backup_cfg(c)
    with c:
        _meta(c, "backup_cfg", json.dumps(novo))
        a, b = _rotulos_backup(antes), _rotulos_backup(novo)
        difs = {k: [a[k], b[k]] for k in a if a[k] != b[k]}
        if difs:
            auditar(c, u["username"], "alterar", "backup", None, "Cópias de segurança", json.dumps(difs, ensure_ascii=False))
    return novo


def _fazer_copia(destino):
    """Cria a cópia em «destino». SQLite: copia o ficheiro (de forma consistente). PostgreSQL: usa o pg_dump."""
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    if bd.usa_postgres():
        if not _tem_pg_dump():
            raise ValueError("O programa pg_dump não foi encontrado neste computador (ver LEIA-ME.md, capítulo 8.6).")
        try:
            subprocess.run([_achar_pg("pg_dump"), "--format=custom", "--file", destino, bd.URL], check=True, timeout=600,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, **SEM_JANELA)
        except Exception as x:
            if os.path.exists(destino):
                os.remove(destino)
            raise ValueError("Falhou a cópia com o pg_dump: %s" % ((getattr(x, "stderr", None) or b"").decode("utf-8", "replace").strip() or x))
    else:
        if not os.path.exists(DB):
            raise ValueError("Ainda não existe base de dados para copiar.")
        origem = sqlite3.connect(DB)
        copia = sqlite3.connect(destino)
        try:
            origem.backup(copia)
        finally:
            copia.close()
            origem.close()


_copia_falhou_em = 0.0  # instante da última falha (para não repetir o erro a cada verificação)


def _ultimo_horario(hora):
    """O horário de cópia mais recente que já passou (hoje à hora indicada, ou ontem se ainda não chegou)."""
    h, m = (int(x) for x in hora.split(":"))
    agora_l = datetime.datetime.now()
    marca = agora_l.replace(hour=h, minute=m, second=0, microsecond=0)
    return marca - datetime.timedelta(days=1) if marca > agora_l else marca


def copia_seguranca():
    """Cópia automática diária à hora configurada. Se o computador estava desligado a essa hora, a cópia faz-se logo que o servidor
    arranca (ou na primeira verificação seguinte). Está «em falta» quando a última cópia automática é anterior ao último horário
    marcado. Guarda as últimas N automáticas e, se houver, copia também para a pasta externa."""
    global _copia_falhou_em
    cfg = ler_backup_cfg()
    if not cfg["ativo"] or time.time() - _copia_falhou_em < 3600:
        return
    if not bd.usa_postgres() and not os.path.exists(DB):
        return
    autos = sorted(n for n in os.listdir(PASTA_COPIAS) if _RE_COPIA_AUTO.match(n)) if os.path.isdir(PASTA_COPIAS) else []
    ultima = os.path.getmtime(os.path.join(PASTA_COPIAS, autos[-1])) if autos else 0
    if ultima >= _ultimo_horario(cfg["hora"]).timestamp():
        return  # já há cópia feita depois do último horário marcado
    agora_l = datetime.datetime.now()
    destino = os.path.join(PASTA_COPIAS, "sgi-%s.%s" % (agora_l.strftime("%Y-%m-%d_%H%M%S"), "dump" if bd.usa_postgres() else "db"))
    try:
        _fazer_copia(destino)
    except ValueError as x:
        _copia_falhou_em = time.time()
        _registar_copia("ERRO na cópia de segurança (nova tentativa dentro de 1 hora): %s" % x)
        _alertar_falha("automática", x)
        return
    _guardar_config(destino)
    _registar_copia("Cópia automática criada: %s" % destino)
    limpar_antigas(cfg)
    _copia_externa(destino, cfg)


def limpar_antigas(cfg=None):
    """Apaga as cópias automáticas além das N que se guardam (definição «Cópias automáticas a guardar») e as «antes da atualização» além
    das últimas «manterAntes» (por omissão MANTER_ANTES_ATUALIZACAO = 3). As manuais e as «antes do restauro» nunca se apagam sozinhas. Devolve os nomes apagados."""
    cfg = cfg or ler_backup_cfg()
    if not os.path.isdir(PASTA_COPIAS):
        return []
    nomes = os.listdir(PASTA_COPIAS)
    autos = sorted(n for n in nomes if _RE_COPIA_AUTO.match(n))
    antes = sorted(n for n in nomes if _RE_COPIA_ANTES_ATUALIZACAO.match(n))
    velhos = autos[:max(0, len(autos) - int(cfg["manter"]))] + antes[:max(0, len(antes) - int(cfg.get("manterAntes") or MANTER_ANTES_ATUALIZACAO))]
    for velho in velhos:
        try:
            _apagar_com_config(os.path.join(PASTA_COPIAS, velho))
        except OSError as x:
            _registar_copia("Não foi possível apagar a cópia antiga %s: %s" % (velho, x))
    if velhos:
        _registar_copia("Cópias antigas apagadas: %s" % ", ".join(velhos))
    return velhos


def _ciclo_copias():
    """Verifica de 30 em 30 segundos se há cópia automática a fazer (à hora marcada, ou em falta por o computador estar desligado)."""
    try:
        limpar_antigas()  # ao arrancar: limpa o que ficou de trás (por exemplo, cópias «antes da atualização» acumuladas)
    except Exception as x:
        _registar_copia("ERRO ao limpar cópias antigas: %s" % x)
    while True:
        try:
            copia_seguranca()
        except Exception as x:
            _registar_copia("ERRO na cópia de segurança: %s" % x)
            _alertar_falha("automática", x)
        time.sleep(max(1, int(os.environ.get("SGQ_CICLO_COPIAS", "30"))))


SUFIXO_CONFIG = ".config.ini"


def _config_ini():
    return os.path.join(BASE, "config.ini")


def _guardar_config(destino):
    """Guarda uma cópia do config.ini ao lado da cópia da base de dados (para restaurar uma máquina inteira). Falhar aqui nunca estraga a cópia."""
    try:
        if os.path.isfile(_config_ini()):
            shutil.copy2(_config_ini(), destino + SUFIXO_CONFIG)
            try:
                os.chmod(destino + SUFIXO_CONFIG, 0o600)  # tem a palavra-passe da base de dados
            except OSError:
                pass
    except OSError as x:
        _registar_copia("AVISO: não foi possível guardar a cópia do config.ini: %s" % x)


def _apagar_com_config(caminho):
    os.remove(caminho)
    if os.path.exists(caminho + SUFIXO_CONFIG):
        os.remove(caminho + SUFIXO_CONFIG)


def caminho_config_copia(nome):
    """Caminho do config.ini guardado junto com a cópia «nome» (404 se essa cópia não o tem)."""
    c = _caminho_copia(nome) + SUFIXO_CONFIG
    if not os.path.isfile(c):
        raise ErroHTTP(404, "Esta cópia não tem o config.ini guardado (foi feita antes desta função, ou o computador não tinha config.ini).")
    return c


def _caminho_copia(nome):
    if not _RE_COPIA.match(nome or ""):
        raise ErroHTTP(404, "Cópia não encontrada.")
    caminho = os.path.join(PASTA_COPIAS, nome)
    if not os.path.isfile(caminho):
        raise ErroHTTP(404, "Cópia não encontrada.")
    return caminho


def _tipo_copia(nome):
    return "manual" if "-manual." in nome else "antes do restauro" if "-antes-restauro." in nome else "antes da atualização" if "-antes-atualizacao." in nome else "automática"


def listar_copias():
    if not os.path.isdir(PASTA_COPIAS):
        return []
    out = []
    for nome in sorted(os.listdir(PASTA_COPIAS), reverse=True):
        if _RE_COPIA.match(nome):
            st = os.stat(os.path.join(PASTA_COPIAS, nome))
            out.append({"nome": nome, "tamanho": st.st_size, "tipo": _tipo_copia(nome), "config": os.path.isfile(os.path.join(PASTA_COPIAS, nome + SUFIXO_CONFIG)),
                        "em": datetime.datetime.fromtimestamp(st.st_mtime, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")})
    return out


def info_backup(c):
    log = []
    try:
        with open(os.path.join(DADOS, "copias.log"), encoding="utf-8") as f:
            log = [l.rstrip("\n") for l in f.readlines()[-15:]][::-1]  # mais recente primeiro
    except OSError:
        pass
    try:
        livre = shutil.disk_usage(DADOS).free
    except OSError:
        livre = None
    return {"cfg": ler_backup_cfg(c), "copias": listar_copias(),
            "info": {"motor": NOME_BANCO(), "pgDump": _tem_pg_dump(), "pgRestore": _achar_pg("pg_restore") is not None, "pgDumpCaminho": _achar_pg("pg_dump") or "",
                     "pasta": PASTA_COPIAS, "log": log, "livre": livre}}


def copia_agora(u, motivo="manual"):
    """Cria já uma cópia (a pedido, ou como rede de segurança antes de restaurar). Devolve o nome do ficheiro."""
    agora_local = datetime.datetime.now()
    nome = "sgi-%s_%s-%s.%s" % (agora_local.strftime("%Y-%m-%d"), agora_local.strftime("%H%M%S"), motivo,
                               "dump" if bd.usa_postgres() else "db")
    destino = os.path.join(PASTA_COPIAS, nome)
    try:
        _fazer_copia(destino)
    except ValueError as x:
        _registar_copia("ERRO na cópia %s: %s" % (motivo, x))
        raise
    _guardar_config(destino)
    _registar_copia("Cópia %s criada por %s: %s" % (motivo, u["username"], destino))
    if motivo == "antes-atualizacao":
        limpar_antigas()
    if motivo == "manual":
        c = ligar()
        try:
            with c:
                auditar(c, u["username"], "criar", "backup", None, nome, "cópia manual (%.1f MB)" % (os.path.getsize(destino) / 1048576))
        finally:
            c.close()
    return nome


def apagar_copia(c, u, nome):
    caminho = _caminho_copia(nome)
    _apagar_com_config(caminho)
    with c:
        auditar(c, u["username"], "eliminar", "backup", None, nome, "cópia apagada (%s)" % _tipo_copia(nome))
    _registar_copia("Cópia apagada por %s: %s" % (u["username"], nome))


def _dump_antigo(caminho):
    """Cópia PostgreSQL anterior aos schemas? (as tabelas estão em «public»)"""
    try:
        r = subprocess.run([_achar_pg("pg_restore"), "--list", caminho], timeout=120, capture_output=True, **SEM_JANELA)
        return re.search(r"\bTABLE public pessoas\b", r.stdout.decode("utf-8", "replace")) is not None
    except Exception:
        return False


def restaurar_copia(u, nome, token_hash, com_config=False):
    """Repõe a base de dados a partir de uma cópia. Antes guarda uma cópia do estado atual (…-antes-restauro) para se poder desfazer."""
    caminho = _caminho_copia(nome)
    pg = bd.usa_postgres()
    if nome.endswith(".dump") != pg:
        raise ErroHTTP(409, "Esta cópia (%s) não serve para a base de dados em uso (%s)." % (nome.rsplit(".", 1)[1], NOME_BANCO()))
    if pg and not _achar_pg("pg_restore"):
        raise ErroHTTP(409, "O programa pg_restore não foi encontrado neste computador. Restaure a cópia no servidor da base de dados (ver LEIA-ME.md).")
    if not pg:
        try:
            t = sqlite3.connect(caminho)
            try:
                if t.execute("PRAGMA quick_check").fetchone()[0] != "ok" or t.execute("SELECT COUNT(*) FROM utilizadores").fetchone()[0] < 1:
                    raise sqlite3.DatabaseError("sem utilizadores")
            finally:
                t.close()
        except sqlite3.Error:
            raise ErroHTTP(409, "A cópia está danificada ou não é uma base de dados do SGQ. Nada foi alterado.")
    c = ligar()
    try:
        ver_antes = _versao(c)
    finally:
        c.close()
    seguranca = copia_agora(u, "antes-restauro")
    if pg:
        if _dump_antigo(caminho):  # cópia feita antes dos schemas: tudo em «public». Limpa os schemas atuais; o iniciar_bd() move depois as tabelas
            c = ligar()
            try:
                c.execute("DROP SCHEMA IF EXISTS comum, documental, maquinas, rmm, nc, soldadura, estrategica, orcamentacao, auditorias, dossiers CASCADE")
                c.commit()
            finally:
                c.close()
        r = subprocess.run([_achar_pg("pg_restore"), "--clean", "--if-exists", "--no-owner", "--no-privileges", "--dbname", bd.URL, caminho],
                           timeout=900, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, **SEM_JANELA)
        bd._fechar_pool()  # as ligações antigas conhecem a estrutura anterior
        if r.returncode != 0:
            erro = (r.stderr or b"").decode("utf-8", "replace").strip()[-400:]
            _registar_copia("AVISO: pg_restore terminou com avisos/erros: %s" % erro)
    else:
        origem, destino = sqlite3.connect(caminho), sqlite3.connect(DB, timeout=60)
        try:
            origem.backup(destino)
        finally:
            destino.close()
            origem.close()
    iniciar_bd()  # a cópia pode ser de uma versão antiga: acrescenta as colunas e tabelas que faltem
    c = ligar()
    mantida = False
    try:
        with c:
            _meta(c, "versao", str(max(ver_antes, _versao(c)) + 1))  # os outros browsers recarregam os dados
            r = c.execute("SELECT id FROM utilizadores WHERE username=? AND ativo=1 AND papel='admin'", (u["username"],)).fetchone()
            if r and token_hash:  # quem restaurou continua com a sessão aberta
                c.execute("INSERT INTO sessoes(token_hash,utilizador_id,criado_em,expira_em) VALUES(?,?,?,?) ON CONFLICT(token_hash) DO NOTHING",
                          (token_hash, r["id"], agora(), daqui_horas(SESSAO_HORAS)))
                mantida = True
            auditar(c, u["username"], "restaurar", "backup", None, nome, "estado anterior guardado em " + seguranca)
    finally:
        c.close()
    _registar_copia("Base de dados restaurada por %s a partir de %s (estado anterior: %s)" % (u["username"], nome, seguranca))
    config = False
    if com_config:  # restaura também o config.ini guardado com a cópia (o atual fica em config.ini.bak); só vale depois de reiniciar
        origem_cfg = caminho + SUFIXO_CONFIG
        if os.path.isfile(origem_cfg):
            if os.path.isfile(_config_ini()):
                shutil.copy2(_config_ini(), _config_ini() + ".bak")
            shutil.copy2(origem_cfg, _config_ini())
            config = True
            _registar_copia("config.ini restaurado a partir de %s (o anterior ficou em config.ini.bak). Reinicie o servidor." % nome)
    return {"ok": True, "seguranca": seguranca, "sessaoMantida": mantida, "configRestaurada": config}


def _registar_copia(msg):
    """Escreve no ecrã e em dados/copias.log (para se ver mais tarde se as cópias estão a funcionar)."""
    linha = "%s  %s" % (agora(), msg)
    print(linha)
    LOG.info("[cópias] %s", msg)
    try:
        os.makedirs(DADOS, exist_ok=True)
        with open(os.path.join(DADOS, "copias.log"), "a", encoding="utf-8") as f:
            f.write(linha + "\n")
    except OSError:
        pass


def _alertar_falha(onde, msg):
    """Avisa os administradores (Notificações) de que uma cópia falhou. No máximo um aviso por dia para o mesmo local."""
    try:
        c = ligar()
        try:
            limite = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=20)).strftime("%Y-%m-%d %H:%M:%S")
            tid = "sis:copia:" + onde
            if c.execute("SELECT 1 FROM notificacoes WHERE tarefa_id=? AND criado_em>=?", (tid, limite)).fetchone():
                return
            with c:
                _notificar(c, tid, "Falha na cópia de segurança (%s)" % onde, None, None, None,
                           "A cópia de segurança não foi feita: %s. Verifique em Configurações › Cópias." % str(msg).strip(), "(automático)", "sistema_copia")
        finally:
            c.close()
    except Exception as x:  # o aviso nunca pode estragar o ciclo das cópias
        LOG.error("Aviso de falha na cópia: %s", x)


def _copia_externa(origem, cfg=None):
    """Copia a cópia do dia para a pasta externa (disco de rede, disco externo…) e apaga as mais antigas que N dias."""
    cfg = cfg or ler_backup_cfg()
    extra = (cfg.get("pastaExtra") or "").strip()
    if not extra or not os.path.exists(origem):
        return
    destino = os.path.join(extra, os.path.basename(origem))
    try:
        os.makedirs(extra, exist_ok=True)
        if not os.path.exists(destino):
            shutil.copy2(origem, destino + ".parcial")
            os.replace(destino + ".parcial", destino)
            if os.path.exists(origem + SUFIXO_CONFIG):
                shutil.copy2(origem + SUFIXO_CONFIG, destino + SUFIXO_CONFIG)
            _registar_copia("Cópia externa criada: %s" % destino)
        limite = time.time() - 86400 * max(1, int(cfg.get("manterDiasExtra") or 30))
        for nome in os.listdir(extra):
            if nome.startswith("sgi-") and nome.endswith((".dump", ".db", SUFIXO_CONFIG)):
                caminho = os.path.join(extra, nome)
                if os.path.getmtime(caminho) < limite:
                    os.remove(caminho)
                    _registar_copia("Cópia externa antiga apagada: %s" % nome)
    except Exception as x:
        _registar_copia("ERRO na cópia externa para «%s»: %s" % (extra, x))
        _alertar_falha("pasta externa", "não foi possível copiar para «%s» (%s)." % (extra, x))


def _pg_em(pasta, nome):
    """Caminho completo do programa «nome» (pg_dump, pg_restore) se existir nessa pasta, senão None."""
    return shutil.which(nome, path=pasta) if pasta and os.path.isdir(pasta) else None


def _achar_pg(nome):
    """Procura o programa do PostgreSQL por esta ordem: pasta indicada em Configurações › Cópias, PATH do Windows,
    C:\\Program Files\\PostgreSQL\\16\\bin e as outras versões instaladas em Program Files. Devolve o caminho completo ou None."""
    r = _pg_em(ler_backup_cfg().get("pastaPg", ""), nome) or shutil.which(nome)
    if r:
        return r
    bases = [os.environ.get("ProgramFiles"), os.environ.get("ProgramW6432"), r"C:\Program Files"]
    fixas = [r"C:\Program Files\PostgreSQL\16\bin"]
    for base in dict.fromkeys(b for b in bases if b):
        raiz = os.path.join(base, "PostgreSQL")
        try:
            vers = sorted((v for v in os.listdir(raiz) if v.isdigit()), key=int, reverse=True)
        except OSError:
            vers = []
        fixas += [os.path.join(raiz, v, "bin") for v in vers]
    for pasta in fixas:
        r = _pg_em(pasta, nome)
        if r:
            return r
    return None


def _tem_pg_dump():
    return _achar_pg("pg_dump") is not None


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.avisos.notificacoes import _notificar
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import NOME_BANCO, _meta, _versao, ligar
from sgq.nucleo.constantes import BASE, CFG, DB, SESSAO_HORAS
from sgq.nucleo.erros import ErroHTTP
from sgq.nucleo.log import LOG
from sgq.nucleo.migracoes import iniciar_bd
from sgq.nucleo.util import _txt, agora, daqui_horas
