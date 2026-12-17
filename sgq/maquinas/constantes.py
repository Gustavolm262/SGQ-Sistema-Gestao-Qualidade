"""Constantes dos equipamentos/materiais (unidades, tipos extra, configuração padrão)."""


# ---------------------------------------------------------------- equipamentos (manutenção, intervenções, avarias)
EQ_UNID = {"d": "dias", "m": "meses", "a": "anos"}

EQ_EXTRA_TIPOS = ("Avaria", "Reparação", "Outra")

EQ_UNIDADES_MAT = ("un", "l", "ml", "kg", "g", "m")

EQ_CFG_PADRAO = {"ativo": True, "dias": [30, 7], "atraso": True, "repetirDias": 7, "maxDias": 365, "stockNeg": "avisar"}

EQ_STOCK_NEG = {"permitir": "Permitir (o stock pode ficar negativo)", "avisar": "Avisar e pedir confirmação", "bloquear": "Bloquear (não deixa concluir)"}

EQ_ROT = {"cod": "Código", "descricao": "Descrição", "marca": "Marca", "serie": "N.º de série", "localizacao": "Localização",
          "obs": "Observações", "area": "Setor", "responsavel": "Responsável", "ativo": "Estado", "grupo": "Família", "familia": "Grupo"}
