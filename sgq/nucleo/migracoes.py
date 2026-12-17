"""Arranque da base de dados: iniciar_bd() (cria schemas e tabelas, migra, semeia dados iniciais) e migrar() (acrescenta colunas novas a tabelas existentes)."""

import os
from sgq.nucleo import esquema


def migrar(c):
    for tabela, colunas in esquema.novas_colunas().items():
        existentes = c.colunas(tabela)
        for nome, tipo in colunas:
            if nome not in existentes:
                c.adicionar_coluna(tabela, nome, tipo)


def iniciar_bd():
    os.makedirs(DADOS, exist_ok=True)
    c = ligar()
    esquema.mover_tabelas_antigas(c)  # bases anteriores aos schemas: passa as tabelas de «public» para o schema da área
    esquema.criar_tudo(c)
    migrar(c)
    c.execute("INSERT INTO meta(chave,valor) VALUES('versao','1') ON CONFLICT(chave) DO NOTHING")
    migrar_setores(c)
    migrar_setores_exec(c)
    unificar_areas(c)
    migrar_campos_pessoa(c)
    semear_unidades(c)
    migrar_movimentos(c)
    migrar_fornecedores(c)
    semear_grupos_familias(c)
    c.execute("UPDATE rmm_equipamentos SET estado='Inativo' WHERE estado='Abatido'")  # RMM: «Abatido» passou a chamar-se «Inativo»
    if not c.execute("SELECT 1 FROM meta WHERE chave='notif_sempre'").fetchone():  # as notificações das tarefas passaram a estar sempre ativas
        c.execute("UPDATE tarefas SET notificar=1 WHERE notificar=0")
        _meta(c, "notif_sempre", "1")
    c.commit()
    semear_nc(c)
    c.commit()
    carregar_dados_iniciais_nc(c)
    c.commit()
    semear_normas(c)
    semear_perfis(c)
    c.close()


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.comum.acesso.perfis import semear_perfis
from sgq.comum.cadastros.pessoas import migrar_campos_pessoa
from sgq.comum.cadastros.setores import migrar_setores, migrar_setores_exec, unificar_areas
from sgq.documental.normas import semear_normas
from sgq.nc.configuracao import semear as semear_nc
from sgq.nc.importar import carregar_dados_iniciais as carregar_dados_iniciais_nc
from sgq.maquinas.grupos import semear_grupos_familias
from sgq.maquinas.migracoes import migrar_fornecedores, migrar_movimentos, semear_unidades
from sgq.nucleo.bd_acesso import _meta, ligar
from sgq.nucleo.constantes import DADOS
