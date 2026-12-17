# O site (`static/`)

Tudo o que o navegador recebe. Está organizado **por módulo** e, dentro de cada módulo, em três pastas com um `README.md` cada:

```
static/
  index.html            Estrutura da página (cabeçalho, menu lateral, <main>) e lista dos <link> e <script> pela ordem certa
  <módulo>/
    html/               O CORPO das páginas, escrito em HTML (modelos com marcadores {{…}})
    css/                Os estilos do módulo
    js/                 O código: busca os dados, preenche os modelos e liga os botões
```

| Módulo | Pasta | Estado |
|---|---|---|
| Núcleo (arranque, navegação, menu lateral, ajuda, utilitários) | `nucleo/` | ativo |
| Capa (ecrã inicial: cartões dos módulos e favoritos) | `capa/` | ativo |
| Comum (utilizadores, pessoas, setores, importar, auditoria, aparência…) | `comum/` | ativo |
| Gestão documental | `documental/` | ativo |
| Não conformidades e ações | `nc/` | ativo |
| Máquinas | `maquinas/` | ativo |
| Equipamentos e RMM | `rmm/` | ativo |
| Soldadura · Gestão Estratégica · Auditorias · Recursos Humanos · Ambiente (ISO 14001) · Obras / Projetos | `soldadura/` `estrategica/` `auditorias/` `rh/` `ambiente/` `obras/` | por desenvolver (pastas e modelos de arranque prontos) |

## Onde procurar uma coisa na página

1. **O texto, os botões, as listas e a estrutura da tabela** → `<módulo>/html/<ecrã>.html` (cada marcador `{{…}}` diz o que o código lhe põe).
2. **Cores, tamanhos, posições** → `<módulo>/css/`.
3. **O que acontece ao clicar, de onde vêm os dados, regras** → `<módulo>/js/`.

## Como os modelos HTML funcionam

- O servidor junta todos os `static/*/html/*.html` num só pedido (`/modelos.json`); `nucleo/js/modelos.js` guarda-os ao arrancar.
- `modelo('nc/registos', { q: 'texto', linhas: '<tr>…</tr>' })` devolve o HTML preenchido. O nome é «pasta do módulo / nome do ficheiro sem .html».
- `{{nome}}` põe texto **protegido** (seguro para nomes e textos escritos por pessoas); `{{{nome}}}` põe HTML **já pronto** (linhas de tabela, `<option>`, botões). Comentários `<!-- … -->` não vão para o ecrã.
- Ficheiro novo em `html/` é apanhado sozinho. Ficheiro novo de `.css` ou `.js` precisa de uma linha no `index.html`.
- **Migração concluída:** todos os módulos (Capa, Gestão documental, Não conformidades, Máquinas, RMM, Comum/Configurações e Núcleo) têm o corpo das páginas e das janelas em `html/`. No `.js` ficam a lógica e os pequenos pedaços que se repetem (linhas de tabela, listas de opções, células). Funções chamadas quando os scripts carregam (por exemplo `ic()`, dos ícones) não podem usar `modelo()`, porque os modelos só chegam do servidor em `iniciar()`.

## Como o programa carrega tudo

- Não há *bundler*: o `index.html` carrega cada ficheiro com `<link rel="stylesheet" href="<módulo>/css/…">` e `<script src="<módulo>/js/…">`, **por uma ordem fixa** (os `.js` partilham o mesmo espaço global; o `arranque.js` é o último).
- A 1.ª linha `/* build:N */` de alguns `.js` alimenta o aviso «ficheiros desatualizados» (lista `MANIFESTO` em `sgq/nucleo/versao.py`; os caminhos têm de coincidir com estes).
