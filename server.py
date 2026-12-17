#!/usr/bin/env python3
"""SGQ – Sistema de gestão da qualidade: ponto de arranque.

Uso:  python server.py [--porta 8080] [--rede] [--sem-browser] [--repor-senha UTILIZADOR] [--criar-admin NOME]

Todo o código está no pacote «sgq/» (veja sgq/README.md para o mapa das pastas):
  sgq/nucleo/      base: constantes, ligação à BD, schemas, cópias, versão, servidor HTTP, arranque
  sgq/comum/       partilhado, em subpastas (acesso, cadastros, entrada_dados, registos, saidas, pesquisa, personalizacao, avisos)
  sgq/documental/  gestão documental: documentos, tarefas, normas, requisitos
  sgq/maquinas/    equipamentos e materiais
  sgq/rmm/         módulo RMM (reservado)

Atualização com reinício automático: se uma atualização aplicada pelo programa não chegar a arrancar (3 arranques seguidos sem o
servidor responder), os ficheiros anteriores são repostos aqui, antes de importar o resto do programa. Esta parte só usa a biblioteca
padrão, para continuar a funcionar mesmo que a atualização tenha deixado o programa partido.
"""
import json
import os
import shutil
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
_PASTA_ATU = os.path.join(BASE, "dados", "atualizacoes")


def _ler_json(caminho):
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _gravar_json(caminho, dados):
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=1)


def _reverter_atualizacao(pend, motivo):
    """Repõe os ficheiros guardados em dados/atualizacoes/<nome>/antes e apaga os que a atualização tinha criado."""
    nome = pend.get("nome", "")
    pasta = os.path.join(_PASTA_ATU, nome)
    info = _ler_json(os.path.join(pasta, "manifesto.json"))
    if not info:
        return False
    for rel in info.get("substituidos", []):
        bk = os.path.join(pasta, "antes", *rel.split("/"))
        if os.path.exists(bk):
            destino = os.path.join(BASE, *rel.split("/"))
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            shutil.copy2(bk, destino)
    for rel in info.get("criados", []):
        try:
            os.remove(os.path.join(BASE, *rel.split("/")))
        except OSError:
            pass
    info.update({"revertida": True, "estado": "revertida-auto", "avisar": True, "motivoReversao": motivo,
                 "revertidaEm": time.strftime("%Y-%m-%d %H:%M:%S")})
    _gravar_json(os.path.join(pasta, "manifesto.json"), info)
    _gravar_json(os.path.join(_PASTA_ATU, "reversao-automatica.json"),
                 {"nome": nome, "motivo": motivo, "versaoAntes": info.get("versaoAntes", ""), "versaoDepois": info.get("versaoDepois", "")})
    try:
        os.remove(os.path.join(_PASTA_ATU, "pendente.json"))
    except OSError:
        pass
    print("ATENÇÃO: a atualização %s não arrancou e foi revertida automaticamente (%s)." % (nome, motivo))
    return True


def _verificar_atualizacao_pendente(forcar=False):
    """Conta este arranque. Ao 3.º arranque sem confirmação (ou já, com «forcar», se o supervisor viu que o servidor não subiu) reverte."""
    pend = _ler_json(os.path.join(_PASTA_ATU, "pendente.json"))
    if not pend or pend.get("bd_falhou"):
        return
    if not forcar:
        pend["tentativas"] = int(pend.get("tentativas", 0)) + 1
        try:
            _gravar_json(os.path.join(_PASTA_ATU, "pendente.json"), pend)
        except OSError:
            return
    if (forcar and int(pend.get("tentativas", 0)) >= 1) or int(pend.get("tentativas", 0)) >= 3:
        try:
            _reverter_atualizacao(pend, ("a verificação da instalação falhou: " + pend["motivo"]) if pend.get("motivo") else "o servidor não arrancou %d vez(es) seguida(s) depois da atualização" % int(pend.get("tentativas", 0)))
        except Exception as x:  # nunca impedir o arranque
            print("Não foi possível reverter a atualização:", x)


if __name__ == "__main__":
    if "--reverter-pendente" in sys.argv:  # usado pelo reinício sem supervisor: o servidor novo não subiu
        _verificar_atualizacao_pendente(forcar=True)
        sys.exit(0)
    _verificar_atualizacao_pendente()
    from sgq.nucleo.arranque import main
    sys.exit(main())
