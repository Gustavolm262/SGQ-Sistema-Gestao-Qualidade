# Site — Não Conformidades e Ações (NC)

Tudo o que é das NC começa por `nc` (`ncS` = estado, `ncA` = ações dos botões `data-nc`, `ncI` = escrita em campos `data-nci`, `ncC` = escolhas `data-ncc`).

| Ficheiro | O que contém |
|---|---|
| `nc-base.js` | Estado, permissões (`ncEd`, `ncFec`, `ncCfgEd`), ajudas, comunicação com o servidor, janela (`ncDlg`), eventos, ordenação, registo das colunas (⚙ Colunas com cenários) e `vNc()` que desenha a aba. |
| `nc-painel.js` | Painel (números, por ano, por tipo, por departamento — barras alinhadas —, o que pede atenção) e aba Custos. |
| `nc-registos.js` | Listas Registos e Ações (filtros, colunas, paginação, exportar) . |
| `nc-ficha.js` | A ficha do registo: fases com progresso, campos por tipo, causas e ações em linhas, gravar, fechar, arquivar, histórico e impressão/PDF (pelo modelo comum `nucleo/js/impressao.js`). |
| `nc-gravar.js` | Gravar, fechar e arquivar o registo; apagar com confirmação. Carrega depois de `nc-ficha.js`. |
| `nc-imprimir.js` | Impressão da ficha (PDF pelo navegador). |
| `nc-config.js` | Configuração (tipos, listas, campos e fases) com rascunho até «Guardar configuração», e importação com pré-visualização. |

Ligações com o resto do programa: abas em `nucleo/config.js` (`TABS0`, `SECOES`, `SEC_TABS`, `SEC_DA_ABA`), permissões por aba em `nucleo/navegacao.js` (`MOD_ABA`), cartão e faixa do Início em `nucleo/capa.js`, quadro de permissões em `comum/definicoes.js`, ajuda em `nucleo/ajuda.js`, estilos `.nc-*` no fim de `style.css`.
