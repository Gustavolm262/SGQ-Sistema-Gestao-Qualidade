"""Classe Pedido (servidor HTTP): autenticação, resposta JSON/ficheiros, ficheiros estáticos, login/logout/senha. Junta as rotas das áreas (comum, documental, maquinas) e despacha cada pedido GET/PUT/POST/DELETE."""

from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, unquote
from urllib.parse import urlparse
import gzip
import hashlib
import http.cookies
import json
import mimetypes
import os
import re
import socket
import time
import traceback
from sgq.nucleo.constantes import MAX_FICHEIRO, MAX_JSON  # valores por omissão de métodos
from sgq.comum.rotas import ComumRotas  # as classes-base têm de existir já ao definir o Pedido
from sgq.documental.rotas import DocumentalRotas
from sgq.maquinas.rotas import MaquinasRotas
from sgq.nc.rotas import NcRotas
from sgq.rmm.rotas import RmmRotas
from sgq.soldadura.rotas import SolRotas
from sgq.estrategica.rotas import GeRotas
from sgq.orcamentacao.rotas import OrcRotas
from sgq.auditorias.rotas import AutRotas
from sgq.dossiers.rotas import DosRotas


# «Geração» dos dados: um número que sobe sempre que alguém grava algo (POST/PUT/DELETE com sucesso). Vai em todas as respostas
# (cabeçalho X-SGQ-Geracao) e em GET /api/geracao; os ecrãs perguntam só isto de 10 em 10 s e só recarregam os dados quando muda.
# Começa na hora do arranque, por isso um reinício do servidor também faz todos os ecrãs recarregarem.
_GERACAO = [int(time.time())]

# ficheiros do site: versão (muda quando qualquer ficheiro muda), referências a .js/.css do index.html e cópias comprimidas em memória
_RE_REF_SITE = re.compile(r'''(src|href)="((?!https?:|//|data:)[^"?#]+\.(?:js|css))"''')
_GZ_SITE = {}
_VER_SITE = [0.0, ""]


def _versao_estatica():
    """Uma etiqueta que muda sempre que qualquer ficheiro do site muda (recalculada, no máximo, de 3 em 3 segundos)."""
    if time.time() - _VER_SITE[0] > 3:
        m = n = 0
        for r, _, fs in os.walk(STATIC):
            for f in fs:
                try:
                    st = os.stat(os.path.join(r, f))
                except OSError:
                    continue
                m, n = max(m, st.st_mtime_ns // 1000000), n + st.st_size
        _VER_SITE[:] = [time.time(), "%x%x" % (m, n)]
    return _VER_SITE[1]


def geracao():
    return _GERACAO[0]


def subir_geracao():
    _GERACAO[0] += 1


class Pedido(BaseHTTPRequestHandler, ComumRotas, DocumentalRotas, MaquinasRotas, RmmRotas, NcRotas, SolRotas, GeRotas, OrcRotas, AutRotas, DosRotas):
    server_version = "SGQ"
    # HTTP/1.1: o navegador reutiliza a mesma ligação para os ~120 ficheiros do site (com HTTP/1.0 abria uma ligação nova por ficheiro, o que na rede da empresa
    # — antivírus, firewall — tornava o primeiro arranque muito lento). Ligações paradas fecham-se sozinhas ao fim de «timeout» segundos.
    protocol_version = "HTTP/1.1"
    timeout = 30

    def log_message(self, fmt, *args):
        pass

    def _ip(self):
        """IP do cliente. Atrás de um proxy de confiança (nginx, Caddy…) usa o cabeçalho X-Forwarded-For."""
        if CFG.get("proxy_confiavel"):
            enc = self.headers.get("X-Forwarded-For", "")
            if enc:
                return enc.split(",")[0].strip()
        return self.client_address[0]

    def _resp(self, codigo, corpo=b"", tipo="text/plain; charset=utf-8", extra=None, gz=False):
        comprimido = gz  # gz=True: o corpo já vem comprimido (ficheiros do site, comprimidos uma só vez e guardados em memória)
        # respostas JSON grandes seguem comprimidas (gzip) se o navegador aceitar: a lista de NC, por exemplo, passa a pesar uma fração
        if not gz and codigo == 200 and len(corpo) > 1400 and tipo.startswith("application/json") and "gzip" in (self.headers.get("Accept-Encoding") or ""):
            corpo, comprimido = gzip.compress(corpo, 5), True
        if codigo < 400 and self.command in ("POST", "PUT", "PATCH", "DELETE") and self.path.startswith("/api/"):
            subir_geracao()
        self.send_response(codigo)
        if self.command not in ("GET", "HEAD"):
            # pedidos com corpo (POST/PUT/DELETE): fecha a ligação, para um corpo que não foi lido (erro antes de o ler) nunca ser tomado como o pedido seguinte
            self.close_connection = True
            self.send_header("Connection", "close")
        self.send_header("X-SGQ-Geracao", str(geracao()))
        self.send_header("Content-Type", tipo)
        if comprimido:
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", (extra or {}).get("Cache-Control", "no-store"))
        self.send_header("X-Frame-Options", "SAMEORIGIN")   # só o próprio sistema pode mostrar páginas/PDFs em janelas internas
        self.send_header("Referrer-Policy", "same-origin")
        for k, v in (extra or {}).items():
            if k != "Cache-Control":
                self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(corpo)

    def _json(self, obj, codigo=200, extra=None):
        self._resp(codigo, json.dumps(obj, ensure_ascii=False).encode(), "application/json; charset=utf-8", extra)

    def _corpo(self, limite=MAX_FICHEIRO):
        n = int(self.headers.get("Content-Length") or 0)
        if n > limite:
            raise ValueError("Pedido demasiado grande (máximo %d MB)." % (limite // 1024 // 1024))
        return self.rfile.read(n)

    def _json_corpo(self):
        d = json.loads(self._corpo(MAX_JSON) or b"{}")
        if not isinstance(d, dict):
            raise ValueError("Pedido inválido.")
        return d

    def _executar(self, fn):
        try:
            fn()
        except ErroHTTP as x:
            if x.codigo == 503:  # sistema em manutenção: é esperado, não é uma falha
                LOG.info("%s %s -> 503 %s", self.command, self.path, x.msg)
            elif x.codigo >= 500:
                LOG.error("%s %s -> %d %s", self.command, self.path, x.codigo, x.msg)
            self._resp_seguro(x.codigo, x.msg.encode())
        except (ConnectionError, TimeoutError) as x:  # o navegador fechou a ligação a meio (recarregou a página, mudou de separador…): não é erro do servidor
            LOG.info("%s %s: o cliente fechou a ligação (%s)", self.command, self.path, x.__class__.__name__)
        except (ValueError, KeyError, TypeError) as x:  # JSONDecodeError e UnicodeDecodeError são ValueError
            LOG.warning("%s %s -> 400 Pedido inválido: %r", self.command, self.path, x)
            if isinstance(x, (UnicodeDecodeError, json.JSONDecodeError)):
                msg = "Não foi possível ler os dados enviados. Atualize a página (Ctrl+F5); se continuar, reinicie o servidor (pode ter ficado uma versão antiga a correr)."
            elif isinstance(x, KeyError):
                msg = "Falta um dado obrigatório no pedido (%s). Atualize a página (Ctrl+F5) e tente de novo." % str(x).strip("'\"")
            elif isinstance(x, TypeError):
                msg = "Os dados enviados não têm o formato esperado. Atualize a página (Ctrl+F5) e tente de novo."
            else:
                msg = str(x) or "Pedido inválido."  # as mensagens de validação do programa já vêm em português claro
            self._resp_seguro(400, msg.encode())
        except Exception as x:
            LOG.error("%s %s -> 500 %s\n%s", self.command, self.path, x, traceback.format_exc())
            self._resp_seguro(500, "Ocorreu um erro inesperado no servidor. Tente de novo; se se repetir, avise o administrador (o detalhe ficou em Configurações › Manutenção › Diagnóstico).".encode())

    def _resp_seguro(self, codigo, corpo):
        """Responde a um erro; se o navegador já fechou a ligação não há a quem responder (não é um erro do servidor)."""
        try:
            self._resp(codigo, corpo)
        except (ConnectionError, TimeoutError) as x:
            LOG.info("%s %s: o cliente fechou a ligação antes da resposta (%s)", self.command, self.path, x.__class__.__name__)


    # --- autenticação
    def _token(self):
        try:
            ck = http.cookies.SimpleCookie()
            ck.load(self.headers.get("Cookie", ""))
            m = ck.get(COOKIE)
            return m.value if m else None
        except http.cookies.CookieError:
            return None

    def _auth(self):
        t = self._token()
        u = sessao_valida(t) if t else None
        if not u:
            raise ErroHTTP(401, "Sessão inválida ou expirada. Inicie sessão.")
        if em_manutencao() and not e_suporte(u):
            raise ErroHTTP(503, "O sistema está em manutenção. Volte a tentar dentro de alguns minutos.")
        if u.get("verComo") and self.command not in ("GET", "HEAD"):
            raise ErroHTTP(403, "Está a ver o programa como outro utilizador: é só leitura. Volte ao seu utilizador para alterar.")
        return u

    def _permitir(self, chave):
        u = self._auth()
        if u["papel"] != "admin" and not u.get("permissoes", {}).get(chave, False):
            raise ErroHTTP(403, "Não tem permissão para aceder a esta funcionalidade.")
        return u

    def _exportar(self, flag, mod, rotulo):
        """Exige a permissão «exportar» da secção (além do acesso ao módulo). Vale para o que o servidor gera (PDF, CSV)."""
        u = self._modulo(mod)
        if u["papel"] != "admin" and not (u.get("permissoes") or {}).get(flag):
            raise ErroHTTP(403, "Não tem permissão para exportar. Peça ao administrador para ativar «%s» no seu perfil (Configurações › Utilizadores)." % rotulo)
        return u

    def _modulo(self, mod, minimo="ver"):
        """Exige que o utilizador tenha, no módulo, pelo menos o nível indicado («ver» ou «editar»)."""
        u = self._auth()
        if _RANK[nivel_modulo(u, mod)] < _RANK[minimo]:
            raise ErroHTTP(403, "Não tem permissão para %s em «%s»." % ("alterar" if minimo == "editar" else "aceder a", MODULOS[mod]))
        return u

    def _cfg(self, secao, minimo="ver"):
        """Exige o nível indicado («ver» ou «editar») numa secção de Configurações."""
        u = self._auth()
        if _RANK[nivel_cfg(u, secao)] < _RANK[minimo]:
            raise ErroHTTP(403, "Não tem permissão para %s em Configurações › %s." % ("alterar" if minimo == "editar" else "aceder a", CFG_SECOES[secao]))
        return u

    def _cfg_perfis_ver(self):
        """Os perfis veem-se com acesso aos Perfis, ou a quem edita Utilizadores (para aplicar um perfil a uma conta)."""
        u = self._auth()
        if nivel_cfg(u, "perfis") == "nada" and nivel_cfg(u, "utilizadores") != "editar":
            raise ErroHTTP(403, "Não tem permissão para aceder a Configurações › Perfis.")
        return u

    def _admin(self):
        u = self._auth()
        if u["papel"] != "admin":
            raise ErroHTTP(403, "Apenas administradores podem fazer isto.")
        return u

    @staticmethod
    def _id(caminho):
        return int(caminho.rsplit("/", 1)[1])

    @staticmethod
    def _sid(caminho):
        """Último segmento do caminho como texto (ids de normas e requisitos são texto, ex. 9001-4.1)."""
        return unquote(caminho.rsplit("/", 1)[1])


    # --- GET
    def do_GET(self):
        self._executar(self._get)

    def _sessao(self):
        c = ligar()
        try:
            n = c.execute("SELECT COUNT(*) FROM utilizadores").fetchone()[0]
        finally:
            c.close()
        if n == 0:
            return self._json({"setup": True, "utilizador": None})
        try:
            u = self._auth()
        except ErroHTTP:
            u = None
        if u:
            u = dict(u, suporte=e_suporte(u), manutencao=liberada(u, self._token()))
        self._json({"setup": False, "utilizador": u, "computador": socket.gethostname()})  # o QR das fichas usa este nome em vez de «localhost»

    def _modelos_html(self):
        """Todos os modelos de página (static/<módulo>/html/*.html) num só pedido: {"nc/registos": "<html…>", …}.
        O nome é «pasta do módulo/nome». Um ficheiro pode guardar VÁRIOS modelos pequenos: cada um começa numa linha
        «<!--# nome -->» e o nome do modelo é esse «nome»; sem estas linhas, o nome é o do ficheiro (o texto que vem antes da primeira marca também fica com o nome do ficheiro)."""
        base = os.path.realpath(STATIC)
        marca = re.compile(r"^<!--#\s*([A-Za-z0-9_-]+)\s*-->[ \t]*$", re.M)
        out = {}  # modelos de ficheiros com várias marcas (têm prioridade)
        simples = {}  # modelos de ficheiros sem marcas (o nome é o do ficheiro): se sobrar um ficheiro antigo («painel.html» de uma versão anterior), não tapa o modelo «painel» de um ficheiro com marcas
        for mod in sorted(os.listdir(base)):
            pasta = os.path.join(base, mod, "html")
            if not os.path.isdir(pasta):
                continue
            for f in sorted(os.listdir(pasta)):
                if not f.endswith(".html"):
                    continue
                with open(os.path.join(pasta, f), "r", encoding="utf-8") as fh:
                    txt = fh.read()
                partes = list(marca.finditer(txt))
                if not partes:
                    simples["%s/%s" % (mod, f[:-5])] = txt
                    continue
                inicio = txt[:partes[0].start()]
                if re.sub(r"<!--.*?-->", "", inicio, flags=re.S).strip():  # texto antes da 1.ª marca = modelo com o nome do ficheiro
                    out["%s/%s" % (mod, f[:-5])] = inicio.strip("\n") + "\n"
                for i, m in enumerate(partes):
                    fim = partes[i + 1].start() if i + 1 < len(partes) else len(txt)
                    out["%s/%s" % (mod, m.group(1))] = txt[m.end():fim].strip("\n") + "\n"
        out = {**simples, **out}
        corpo = json.dumps(out, ensure_ascii=False).encode()
        etag = '"%s"' % hashlib.md5(corpo).hexdigest()[:20]
        extra = {"ETag": etag, "Cache-Control": "no-cache"}  # volta a perguntar, mas só descarrega se mudou (304)
        if self.headers.get("If-None-Match") == etag:
            return self._resp(304, b"", "application/json; charset=utf-8", extra)
        self._resp(200, corpo, "application/json; charset=utf-8", extra)

    def _estatico(self, caminho):
        """Ficheiros do site. Para o primeiro arranque (e a volta ao site) não pesarem:
        · seguem comprimidos (gzip) — o site tem ~1,4 MB e comprimido fica em ~0,5 MB; a compressão faz-se uma vez por ficheiro;
        · o index.html pede cada .js/.css com «?v=<versão>» e esses ficheiros levam «Cache-Control: immutable» (o navegador guarda-os
          e, ao voltar, não pede nenhum: só o index.html e os dados); a versão muda com cada atualização, por isso nunca fica código velho;
        · tudo o resto (e o próprio index.html) leva ETag: o navegador pergunta e o servidor responde «304, não mudou» sem corpo."""
        if caminho == "/modelos.json":
            return self._modelos_html()
        caminho = "/index.html" if caminho in ("", "/") else caminho
        alvo = os.path.realpath(os.path.join(STATIC, unquote(caminho).lstrip("/")))
        if not alvo.startswith(os.path.realpath(STATIC) + os.sep) or not os.path.isfile(alvo):
            return self._resp(404, b"Nao encontrado")
        tipo = mimetypes.guess_type(alvo)[0] or "application/octet-stream"
        if tipo.startswith("text/") or "javascript" in tipo:
            tipo += "; charset=utf-8"
        st = os.stat(alvo)
        eh_index = alvo == os.path.realpath(os.path.join(STATIC, "index.html"))
        versionado = "v" in parse_qs(urlparse(self.path).query) and not eh_index
        etag = '"%x-%x%s"' % (st.st_mtime_ns // 1000, st.st_size, "-" + _versao_estatica() if eh_index else "")
        extra = {"ETag": etag, "Cache-Control": "public, max-age=31536000, immutable" if versionado else "no-cache"}
        if self.headers.get("If-None-Match") == etag:
            return self._resp(304, b"", tipo, extra)
        with open(alvo, "rb") as f:
            dados = f.read()
        if eh_index:
            ver = _versao_estatica()
            dados = _RE_REF_SITE.sub(lambda m: '%s="%s?v=%s"' % (m.group(1), m.group(2), ver), dados.decode("utf-8")).encode("utf-8")
        comprimivel = len(dados) > 1400 and (tipo.startswith("text/") or "javascript" in tipo or "json" in tipo or "svg" in tipo)
        if comprimivel and "gzip" in (self.headers.get("Accept-Encoding") or ""):
            ch = (alvo, etag)
            if ch not in _GZ_SITE:
                if len(_GZ_SITE) > 600:
                    _GZ_SITE.clear()
                _GZ_SITE[ch] = gzip.compress(dados, 6)
            return self._resp(200, _GZ_SITE[ch], tipo, extra, gz=True)
        self._resp(200, dados, tipo, extra)


    # --- PUT
    def do_PUT(self):
        self._executar(self._put)


    # --- POST
    def do_POST(self):
        self._executar(self._post)

    def _login(self):
        d = self._json_corpo()
        nome = _txt(d.get("username")).strip()[:80]
        senha = _txt(d.get("senha"))
        ip = self._ip()
        ch_ip, ch_u = "ip:" + ip, "u:" + nome.lower()
        if bloqueado(ch_ip, 20) or bloqueado(ch_u, 5):
            raise ErroHTTP(429, "Demasiadas tentativas falhadas. Aguarde um minuto e tente de novo.")
        c = ligar()
        try:
            r = c.execute("SELECT * FROM utilizadores WHERE lower(username)=lower(?)", (nome,)).fetchone()
            certa = verificar_senha(senha, r["senha_hash"] if r else HASH_FALSO)
            if not (r and certa and r["ativo"]):
                regista_falha(ch_ip)
                regista_falha(ch_u)
                with c:
                    if r and not r["ativo"]:  # conta existe mas está desativada: fica à vista na Auditoria (quem vê não é informado)
                        auditar(c, r["username"], "login_desativado", "sessao", None, None,
                                "IP %s; conta desativada (palavra-passe %s)" % (ip, "correta" if certa else "incorreta"))
                    else:
                        auditar(c, nome or "?", "login_falhou", "sessao", None, None, "IP " + ip)
                raise ErroHTTP(401, "Utilizador ou palavra-passe incorretos.")
            limpa_falhas(ch_u)
            if em_manutencao() and not e_suporte({"papel": r["papel"], "username": r["username"]}):
                raise ErroHTTP(503, "O sistema está em manutenção. Só o suporte pode entrar; volte a tentar dentro de alguns minutos.")
            with c:
                cookie = criar_sessao(c, r["id"], ip, self.headers.get("User-Agent", ""))
                c.execute("UPDATE utilizadores SET ultimo_login=? WHERE id=?", (agora(), r["id"]))
            u = _util_json(c, c.execute(_SQL_UTIL + " WHERE u.id=?", (r["id"],)).fetchone())
        finally:
            c.close()
        u = dict(u, suporte=e_suporte(u), manutencao=e_suporte(u))
        self._json({"utilizador": u}, extra={"Set-Cookie": cookie})

    def _setup(self):
        if self._ip() not in ("127.0.0.1", "::1", "::ffff:127.0.0.1"):
            # (para criar o administrador a partir do servidor, sem navegador: python server.py --criar-admin NOME)
            raise ErroHTTP(403, "A configuração inicial só pode ser feita no computador onde o servidor está a correr.")
        d = self._json_corpo()
        nome, user, senha = _txt(d.get("nome")).strip(), _txt(d.get("username")).strip(), d.get("senha")
        if not nome:
            raise ValueError("Indique o seu nome.")
        if not RE_USER.match(user):
            raise ValueError("O utilizador deve ter 3 a 40 caracteres (letras, números, ponto, hífen ou sublinhado).")
        validar_senha(senha)
        c = ligar()
        try:
            c.bloquear()
            with c:
                if c.execute("SELECT COUNT(*) FROM utilizadores").fetchone()[0]:
                    raise ErroHTTP(409, "O sistema já foi configurado.")
                pid = c.execute("INSERT INTO pessoas(nome,setor,criado_por,criado_em) VALUES(?,?,?,?)",
                                (nome, "", user, agora())).lastrowid
                uid = c.execute("INSERT INTO utilizadores(username,pessoa_id,papel,senha_hash,criado_por,criado_em,ultimo_login) "
                                "VALUES(?,?,'admin',?,?,?,?)", (user, pid, hash_senha(senha), user, agora(), agora())).lastrowid
                auditar(c, user, "setup", "utilizador", uid, user, "administrador inicial")
                cookie = criar_sessao(c, uid, self._ip(), self.headers.get("User-Agent", ""))
            u = _util_json(c, c.execute(_SQL_UTIL + " WHERE u.id=?", (uid,)).fetchone())
        finally:
            c.close()
        u = dict(u, suporte=e_suporte(u), manutencao=e_suporte(u))
        self._json({"utilizador": u}, extra={"Set-Cookie": cookie})

    def _logout(self):
        t = self._token()
        u = sessao_valida(t) if t else None
        if t:
            terminar_ver_como(t)
            c = ligar()
            try:
                with c:
                    c.execute("DELETE FROM sessoes WHERE token_hash=?", (hashlib.sha256(t.encode()).hexdigest(),))
            finally:
                c.close()
        self._json({"ok": True}, extra={"Set-Cookie": cookie_limpo()})

    def _senha(self, u):
        ch = "senha:%d" % u["id"]
        if bloqueado(ch, 5):
            raise ErroHTTP(429, "Demasiadas tentativas falhadas. Aguarde um minuto e tente de novo.")
        d = self._json_corpo()
        validar_senha(d.get("nova"))
        c = ligar()
        try:
            r = c.execute("SELECT senha_hash FROM utilizadores WHERE id=?", (u["id"],)).fetchone()
            if not verificar_senha(_txt(d.get("atual")), r["senha_hash"]):
                regista_falha(ch)
                raise ErroHTTP(403, "A palavra-passe atual está incorreta.")
            with c:
                c.execute("UPDATE utilizadores SET senha_hash=? WHERE id=?", (hash_senha(d["nova"]), u["id"]))
                c.execute("DELETE FROM sessoes WHERE utilizador_id=?", (u["id"],))  # termina as outras sessões
                cookie = criar_sessao(c, u["id"], self._ip(), self.headers.get("User-Agent", ""))
                auditar(c, u["username"], "senha", "utilizador", u["id"], u["username"])
        finally:
            c.close()
        self._json({"ok": True}, extra={"Set-Cookie": cookie})


    # --- DELETE
    def do_DELETE(self):
        self._executar(self._delete)

    def _get(self):
        url = urlparse(self.path)
        p = url.path
        if not p.startswith("/api/"):
            return self._estatico(p)
        if p == "/api/sessao":
            return self._sessao()
        if p == "/api/manutencao/aviso":  # público: o ecrã de bloqueio e a contagem decrescente precisam de o ler
            return self._json(estado_aviso())
        if p.startswith(PREFIXOS):
            exigir(p, self._auth(), self._token())
        for rotas in (self._rotas_get_comum, self._rotas_get_documental, self._rotas_get_maquinas, self._rotas_get_rmm, self._rotas_get_nc, self._rotas_get_sol, self._rotas_get_ge, self._rotas_get_orc, self._rotas_get_aut, self._rotas_get_dos):
            r = rotas(p, url)
            if r is not NAO_TRATADO:
                return r
        raise ErroHTTP(404, "Nao encontrado")

    def _put(self):
        url = urlparse(self.path)
        p = url.path
        if p.startswith(PREFIXOS):
            exigir(p, self._auth(), self._token())
        for rotas in (self._rotas_put_comum, self._rotas_put_documental, self._rotas_put_maquinas, self._rotas_put_rmm, self._rotas_put_nc, self._rotas_put_sol, self._rotas_put_ge, self._rotas_put_orc, self._rotas_put_aut, self._rotas_put_dos):
            r = rotas(p, url)
            if r is not NAO_TRATADO:
                return r
        raise ErroHTTP(404, "Nao encontrado")

    def _post(self):
        url = urlparse(self.path)
        p = url.path
        if p == "/api/login":
            return self._login()
        if p == "/api/setup":
            return self._setup()
        if p == "/api/logout":
            return self._logout()
        u = self._auth()
        exigir(p, u, self._token())
        for rotas in (self._rotas_post_comum, self._rotas_post_documental, self._rotas_post_maquinas, self._rotas_post_rmm, self._rotas_post_nc, self._rotas_post_sol, self._rotas_post_ge, self._rotas_post_orc, self._rotas_post_aut, self._rotas_post_dos):
            r = rotas(p, url, u)
            if r is not NAO_TRATADO:
                return r
        if p == "/api/senha":
            return self._senha(u)
        raise ErroHTTP(404, "Nao encontrado")

    def _delete(self):
        url = urlparse(self.path)
        p = url.path
        if p == "/api/suporte/ver-como":  # sair do modo «ver como» (tem de funcionar com o utilizador visto, por isso não passa pelo _auth)
            return self._json({"ok": terminar_ver_como(self._token())})
        if p.startswith(PREFIXOS):
            exigir(p, self._auth(), self._token())
        for rotas in (self._rotas_delete_comum, self._rotas_delete_documental, self._rotas_delete_maquinas, self._rotas_delete_rmm, self._rotas_delete_nc, self._rotas_delete_sol, self._rotas_delete_ge, self._rotas_delete_orc, self._rotas_delete_aut, self._rotas_delete_dos):
            r = rotas(p, url)
            if r is not NAO_TRATADO:
                return r
        raise ErroHTTP(404, "Nao encontrado")


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.acesso.manutencao import PREFIXOS, e_suporte, em_manutencao, estado_aviso, exigir, liberada
from sgq.comum.acesso.permissoes import CFG_SECOES, MODULOS, _RANK, nivel_cfg, nivel_modulo
from sgq.comum.acesso.seguranca import (HASH_FALSO,
    bloqueado,
    hash_senha,
    limpa_falhas,
    regista_falha,
    validar_senha,
    verificar_senha)
from sgq.comum.acesso.sessoes import _SQL_UTIL, _util_json, cookie_limpo, criar_sessao, sessao_valida, terminar_ver_como
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import ligar
from sgq.nucleo.constantes import CFG, COOKIE, MAX_FICHEIRO, MAX_JSON, RE_USER, STATIC
from sgq.nucleo.erros import ErroHTTP, NAO_TRATADO
from sgq.nucleo.log import LOG
from sgq.nucleo.util import _txt, agora
