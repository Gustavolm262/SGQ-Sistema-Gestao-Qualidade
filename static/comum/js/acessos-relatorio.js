/* build:1 */
/* =====================================================================
   CONFIGURAÇÕES › UTILIZADORES › «Relatório de acessos» — quem pode o quê (matriz utilizador × permissão), com exportação para Excel.
   Só lê o que já está carregado na lista de utilizadores (UL); não grava nada.
   Células: E = pode editar · V = só consulta · — = sem acesso · ✔ = ação permitida (as ações só valem com «Pode editar» no módulo).
   Administradores: acesso total (a Matriz de conformidade e a Auditoria são sempre só de consulta).
   ===================================================================== */

/** Colunas do relatório: [grupo, rótulo, função(utilizador) → texto]. */
function acessosColunas() {
  const cols = [];
  const nivel = (u, g, k) => {
    if (u.papel === 'admin') return k === 'req' || CFG_SO_VER.includes(k) ? 'ver' : 'editar';
    return u.permissoes?.[g]?.[k] || 'nada';
  };
  const txt = n => (n === 'editar' ? 'E' : n === 'ver' ? 'V' : '—');
  SECOES.forEach(([sk, nome, , , mods]) => {
    MODS.filter(m => mods.includes(m[0])).forEach(([k, l]) => {
      cols.push([nome, l, u => txt(nivel(u, 'modulos', k))]);
      Object.keys(EXTRA_MOD)
        .filter(x => EXTRA_MOD[x] === k)
        .forEach(x => cols.push([nome, '↳ ' + EXTRAS_PERM.find(a => a[0] === x)[1].replace(/\s*\(exige[^)]*\)/, ''), u => (u.papel === 'admin' || (u.permissoes?.[x] && nivel(u, 'modulos', k) === 'editar') ? '✔' : '')]));
    });
  });
  CFG_SEC.forEach(([k, l]) => cols.push(['Configurações', l.replace(/ \(.*\)/, ''), u => txt(nivel(u, 'config', k))]));
  cols.push(['Configurações', 'Restaurar cópias de segurança', u => (u.papel === 'admin' || u.permissoes?.restaurarCopias ? '✔' : '')]);
  return cols;
}

function acessosRelatorio() {
  const cols = acessosColunas(),
    L = [...(UL || [])].sort((a, b) => a.username.localeCompare(b.username, 'pt'));
  // cabeçalho em dois níveis: o grupo (secção) e o rótulo na vertical
  const grupos = [];
  cols.forEach(c => {
    const g = grupos[grupos.length - 1];
    if (g && g.nome === c[0]) g.n++;
    else grupos.push({ nome: c[0], n: 1 });
  });
  const cel = t => `<td class="ar-c ar-${t === 'E' ? 'e' : t === 'V' ? 'v' : t === '✔' ? 'a' : 'n'}">${t}</td>`;
  $('#dlg').innerHTML = `<h2 style="margin-top:0">Relatório de acessos — quem pode o quê</h2>
<p class="note"><b>E</b> pode editar · <b>V</b> só consulta · <b>—</b> sem acesso · <b>✔</b> ação permitida (↳ ações de cada módulo). Administradores têm acesso total. Desativados aparecem a cinzento.</p>
<div class="ar-w"><table class="ar"><thead><tr><th rowspan="2" class="ar-u">Utilizador</th>${grupos.map(g => `<th colspan="${g.n}" class="ar-g">${e(g.nome)}</th>`).join('')}</tr>
<tr>${cols.map(c => `<th class="ar-h"><span>${e(c[1])}</span></th>`).join('')}</tr></thead>
<tbody>${L.map(u => `<tr class="${u.ativo ? '' : 'ar-off'}"><th class="ar-u">${e(u.username)}<small>${e(u.pessoa || '')}${u.papel === 'admin' ? ' · admin' : ''}</small></th>${cols.map(c => cel(c[2](u))).join('')}</tr>`).join('')}</tbody></table></div>
<div class="bar" style="margin:14px 0 0"><button class="p" id="ar-xl">⬇ Exportar Excel</button><button class="s" id="ar-x">Fechar</button></div>`;
  window.dlgLarga = true;
  abrirDialogo();
  $('#ar-x').onclick = () => $('#dlg').close();
  $('#ar-xl').onclick = () =>
    baixarXlsx('acessos-' + hojeNome() + '.xlsx', [
      {
        nome: 'Acessos',
        linhas: [['Utilizador', 'Pessoa', 'Papel', 'Estado', ...cols.map(c => c[0] + ' · ' + c[1])], ...L.map(u => [u.username, u.pessoa || '', u.papel === 'admin' ? 'Administrador' : 'Utilizador', u.ativo ? 'Ativo' : 'Desativado', ...cols.map(c => c[2](u))])]
      }
    ]);
}
