"""auditar(): grava uma linha no registo de auditoria (quem, quando, o quê)."""


def auditar(c, utilizador, acao, entidade, entidade_id=None, referencia=None, detalhe=None):
    """Regista na mesma transação da alteração: ou grava tudo ou nada."""
    c.execute("INSERT INTO auditoria(quando,utilizador,acao,entidade,entidade_id,referencia,detalhe) VALUES(?,?,?,?,?,?,?)",
              (agora(), utilizador, acao, entidade, None if entidade_id is None else str(entidade_id), referencia, detalhe))


AUDITORIA_MESES_PADRAO = 36  # a auditoria é a memória do sistema: só se apaga o que tem mais de 3 anos (0 na tabela «meta», chave auditoria_meses, desliga a limpeza)


def purgar_auditoria(c):
    """Apaga da auditoria o que tem mais de N meses (por omissão 36) e deixa uma linha a dizê-lo. Corre com as tarefas periódicas."""
    import datetime
    from sgq.comum.acesso.retencao import valor
    meses = valor(c, "auditoria_meses")
    if not meses:
        return 0
    corte = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=round(meses * 30.5))).strftime("%Y-%m-%d %H:%M:%S")
    n = c.execute("DELETE FROM auditoria WHERE quando < ?", (corte,)).rowcount
    if n:
        auditar(c, "(automático)", "eliminar", "auditoria", None, "Auditoria", "%d registo(s) com mais de %d meses apagados" % (n, meses))
    return n


# importações no fim do ficheiro: evitam problemas de importação circular entre módulos
from sgq.nucleo.util import agora
