"""Aparência da aplicação: nome, cores, logótipo."""

import base64
import json
import re


# ---------------------------------------------------------------- aparência (nome, cores, logótipo)
APARENCIA_PADRAO = {"titulo": "Sistema Integrado de Gestão", "subtitulo": "Qualidade · Ambiente · Processos · Pessoas · Projetos", "cor": "#2f5d73", "menuCor": "#2f5d73", "menuDestaque": "#f6c76b",
                    "corNormas": {}, "semaforo": {"vermelho": 40, "amarelo": 80},
                    "semaforoEq": {"amarelo": 30}}  # equipamentos: vermelho = em atraso; amarelo = vence em até N dias; verde = em dia

_COR = re.compile(r"^#[0-9a-fA-F]{6}$")

RE_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def ler_aparencia(c):
    ap = json.loads(json.dumps(APARENCIA_PADRAO))
    r = c.execute("SELECT valor FROM meta WHERE chave='aparencia'").fetchone()
    if r and r[0]:
        try:
            ap.update({k: v for k, v in json.loads(r[0]).items() if k in ap})
        except ValueError:
            pass
    lg = c.execute("SELECT atualizado_em FROM logotipo WHERE id=1").fetchone()
    ap["logo"] = bool(lg)
    ap["logoV"] = (lg[0] or "") if lg else ""
    fv = c.execute("SELECT valor FROM meta WHERE chave='fundo_v'").fetchone()   # foto de fundo do ecrã inicial (guardada na tabela meta)
    ap["fundo"] = bool(fv and fv[0])
    ap["fundoV"] = (fv[0] or "") if fv else ""
    return ap


def ler_fundo(c):
    """(tipo, bytes) da foto de fundo do ecrã inicial, ou None se não houver."""
    m = c.execute("SELECT valor FROM meta WHERE chave='fundo_mime'").fetchone()
    i = c.execute("SELECT valor FROM meta WHERE chave='fundo_img'").fetchone()
    if not m or not i or not i[0]:
        return None
    return m[0], base64.b64decode(i[0])


def gravar_fundo(c, u, mime, dados):
    with c:
        _meta(c, "fundo_mime", mime)
        _meta(c, "fundo_img", base64.b64encode(dados).decode("ascii"))
        _meta(c, "fundo_v", agora())
        auditar(c, u["username"], "alterar", "aparencia", None, "Aparência", "foto de fundo substituída")


def apagar_fundo(c, u):
    with c:
        c.execute("DELETE FROM meta WHERE chave IN ('fundo_mime','fundo_img','fundo_v')")
        auditar(c, u["username"], "alterar", "aparencia", None, "Aparência", "foto de fundo removida")


def gravar_aparencia(c, u, d):
    titulo, sub, cor = _txt(d.get("titulo")).strip(), _txt(d.get("subtitulo")).strip(), _txt(d.get("cor")).strip()
    if not titulo or len(titulo) > 80:
        raise ValueError("Indique o nome do sistema (até 80 caracteres).")
    if len(sub) > 200:
        raise ValueError("O subtítulo pode ter no máximo 200 caracteres.")
    if not _COR.match(cor):
        raise ValueError("Cor principal inválida.")
    atual = ler_aparencia(c)
    mc, md = _txt(d.get("menuCor") or atual["menuCor"]).strip(), _txt(d.get("menuDestaque") or atual["menuDestaque"]).strip()
    if not _COR.match(mc) or not _COR.match(md):
        raise ValueError("Cor do menu inválida.")
    cn = d["corNormas"] if "corNormas" in d else atual["corNormas"]   # o que não vem no pedido mantém-se (ex.: em Máquinas não se mexe nas normas)
    if not isinstance(cn, dict) or len(cn) > 100 or any(not _COR.match(_txt(v)) for v in cn.values()):
        raise ValueError("Cores das normas inválidas.")
    if "semaforo" in d:
        sf = d.get("semaforo") or {}
        try:
            ver, ama = int(sf.get("vermelho")), int(sf.get("amarelo"))
        except (TypeError, ValueError):
            raise ValueError("Limites do semáforo inválidos.")
        if not 0 <= ver < ama <= 100:
            raise ValueError("O limite do vermelho tem de ser menor que o do amarelo (entre 0 e 100).")
    else:
        ver, ama = atual["semaforo"]["vermelho"], atual["semaforo"]["amarelo"]
    if "semaforoEq" in d:
        try:
            dias = int((d.get("semaforoEq") or {}).get("amarelo"))
        except (TypeError, ValueError):
            raise ValueError("Os dias do semáforo dos equipamentos têm de ser um número.")
        if not 1 <= dias <= 365:
            raise ValueError("O amarelo dos equipamentos (dias antes do vencimento) tem de estar entre 1 e 365.")
    else:
        dias = atual["semaforoEq"]["amarelo"]
    novo = {"titulo": titulo, "subtitulo": sub, "cor": cor.lower(), "menuCor": mc.lower(), "menuDestaque": md.lower(),
            "corNormas": {_txt(k): _txt(v).lower() for k, v in cn.items()}, "semaforo": {"vermelho": ver, "amarelo": ama},
            "semaforoEq": {"amarelo": dias}}
    with c:
        _meta(c, "aparencia", json.dumps(novo, ensure_ascii=False))
        auditar(c, u["username"], "alterar", "aparencia", None, "Aparência", "nome, cores e limites do semáforo")


def _tipo_imagem(b):
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if b[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if b[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        return "image/webp"
    return None


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.nucleo.auditoria import auditar
from sgq.nucleo.bd_acesso import _meta
from sgq.nucleo.util import _txt, agora
