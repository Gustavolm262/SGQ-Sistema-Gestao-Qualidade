/* build:4 */
'use strict';
/* Máquinas › Equipamentos: eventos (um só ouvinte para a página) e atualização automática.
   (continuação de equip-janelas.js; carrega logo a seguir a ele). */
// ------------------------------------------------------------------ EVENTOS (um só ouvinte para a aba e para as janelas)
async function eqFazer(a, t, ev) {
  const x = t.dataset.x,
    id = x ? +x : null,
    w = EQS.ed;
  try {
    if (a === 'pn') {
      if (ev) ev.preventDefault();
      eqPnIr(x, t.dataset.id ? +t.dataset.id : null);
    } else if (a === 'sub') {
      EQS.sub = x;
      render();
    } else if (a === 'rt') {
      EQ = null;
      render();
    } else if (a === 'fechar') $('#dlg').close();
    else if (a === 'ed') {
      if (ev) ev.preventDefault();
      eqAbrir(id);
    } else if (a === 'idet') eqDet(id);
    else if (a === 'ifotox') {
      if (!(await confirmar('Retirar esta foto da intervenção?', { ok: 'Retirar' }))) return;
      await api('/api/equip/intervencoes/' + id + '/fotos?f=' + t.dataset.f, { method: 'DELETE' });
      await eqAtualizar();
      eqDet(id);
    }
    else if (a === 'ied') eqIEd(id);
    else if (a === 'iedsv') eqIEdSv(id);
    else if (a === 'rord') {
      EQS.ord = -EQS.ord;
      eqRepintar();
    } else if (a === 'per') eqPeriodo(t.dataset.p);
    else if (a === 'mnx') eqMnxAbrir();
    else if (a === 'mnxsv') eqMnxGravar();
    else if (a === 'mnxc') $('#eq-mnx').innerHTML = '';
    else if (a === 'run') eqRun(id);
    else if (a === 'go') eqGo(id);
    else if (a === 'fin') eqFin(id);
    else if (a === 'done') eqDone(id);
    else if (a === 'xm') eqExtra(id);
    else if (a === 'xg') eqExtraGo();
    else if (a === 'am') $('#eq-mt').insertAdjacentHTML('beforeend', eqMrow());
    else if (a === 'sug') eqSugAdd(t);
    else if (a === 'sugall') document.querySelectorAll('.eqsug [data-eq=sug]').forEach(eqSugAdd);
    else if (a === 'rm') t.closest('.eqmr').remove();
    else if (a === 'hord') {
      EQS.ho = -EQS.ho;
      eqRepintar();
    } else if (a === 'so') {
      // cabeçalho ordenável: 1.º clique crescente, 2.º decrescente
      const o = ((EQS.so = EQS.so || {})[t.dataset.l] = EQS.so[t.dataset.l] || { k: '', d: 1 });
      if (o.k === t.dataset.c) o.d = -o.d;
      else (o.k = t.dataset.c), (o.d = 1);
      eqRepintar();
    } else if (a === 'novo') eqForm(null);
    else if (a === 'eddados') eqForm(id);
    else if (a === 'dupeq') eqForm(null, id);
    else if (a === 'rel') eqRelatorio(id);
    else if (a === 'prt') eqImprimir();
    else if (a === 'dl') eqDescarregar();
    else if (a === 'xlsx') eqExportar();
    else if (a === 'mg') {
      EQS.mg = !EQS.mg;
      eqRepintar();
    } else if (a === 'pausa' || a === 'retoma') {
      try {
        await jpost('/api/equip/intervencoes/' + id + '/' + (a === 'pausa' ? 'pausar' : 'retomar'), 'PUT', {});
        await eqAtualizar();
        toast(a === 'pausa' ? 'Intervenção em pausa: o tempo parou.' : 'Intervenção retomada: o tempo voltou a contar.', 'info');
      } catch (x) {
        eqErro(x);
      }
    } else if (a === 'canc') {
      if (await confirmar('Cancelar esta intervenção em curso? Não fica nenhum registo de tempo.', { ok: 'Cancelar intervenção' })) {
        await api('/api/equip/intervencoes/' + id, { method: 'DELETE' });
        await eqAtualizar();
      }
    } else if (a === 'dix') {
      if (await confirmar('Apagar este registo de intervenção? Esta ação fica na Auditoria mas não pode ser desfeita.', { ok: 'Apagar' })) {
        await api('/api/equip/intervencoes/' + id, { method: 'DELETE' });
        await eqAtualizar();
      }
    } else if (a === 'semear') {
      if (!(await confirmar('Carregar os 103 equipamentos, os 114 tipos de intervenção preventiva e os planos do ficheiro «Gestão de Equipamentos»?', { ok: 'Carregar', perigo: false }))) return;
      const r = await jpost('/api/equip/semear', 'POST', {});
      await eqAtualizar();
      toast(`Carregados ${r.equipamentos} equipamentos, ${r.tipos} intervenções preventivas e ${r.linhas} linhas de plano.`, 'info', 8000);
    } else if (a === 'fotoformx') {
      if (EQS.nf?.url) URL.revokeObjectURL(EQS.nf.url);
      EQS.nf = { blob: null, url: '', rem: true };
      $('#qe-prev').innerHTML = '<span class="eqph sem">Sem foto</span>';
      $('#qe-fx').hidden = true;
      if ($('#qe-foto')) $('#qe-foto').value = '';
    } else if (a === 'svdados') {
      const corpo = { cod: $('#qe1').value, desc: $('#qe2').value, marca: $('#qe3').value, serie: $('#qe4').value, local: $('#qe5').value, areaId: $('#qe6').value ? +$('#qe6').value : null, respId: $('#qe7').value ? +$('#qe7').value : null, ativo: $('#qe8').value === '1', obs: $('#qe9').value };
      if (!corpo.cod.trim()) return eqMsg('Indique o código do equipamento.');
      if (!corpo.desc.trim()) return eqMsg('Indique o nome do equipamento.');
      const r = await jpost(id ? '/api/equip/equipamentos/' + id : '/api/equip/equipamentos', id ? 'PUT' : 'POST', corpo);
      const nf = EQS.nf || {};
      if (!id && EQS.dup && EQS.dup.plano.length) {
        try {
          await jpost('/api/equip/equipamentos/' + r.id + '/plano', 'PUT', { linhas: EQS.dup.plano });
        } catch (x) {
          toast('O equipamento foi criado, mas o plano não foi copiado: ' + x.message, 'erro');
        }
      }
      EQS.dup = null;
      try {
        if (nf.blob) await api('/api/equip/foto/' + (id || r.id), { method: 'POST', body: nf.blob });
        else if (nf.rem && id) await api('/api/equip/foto/' + id, { method: 'DELETE' });
      } catch (x) {
        toast('O equipamento foi guardado, mas a foto não: ' + x.message, 'erro');
      }
      await carregarEqu();
      render();
      $('#dlg').close();
      toast('Equipamento guardado.', 'info');
    } else if (a === 'apagareq') {
      if (!(await confirmar('Apagar o equipamento «' + eqRef(eqEq(id)) + '»? Vai para a Reciclagem (Administração › Reciclagem), de onde se pode restaurar. Só é possível se não tiver intervenções registadas; senão ponha-o Inativo.', { ok: 'Apagar' }))) return;
      await api('/api/equip/equipamentos/' + id, { method: 'DELETE' });
      $('#dlg').close();
      await eqAtualizar();
    } else if (a === 'del') {
      w.L.splice(+t.dataset.i, 1);
      eqFicha();
    } else if (a === 'adl') {
      const v = $('#eq-av').value;
      if (v) {
        w.L.push({ tipoId: +v, n: 12, u: 'm', d: '' });
        eqFicha();
      }
    } else if (a === 'cpp') {
      const o = eqEq(+$('#eq-cp').value);
      if (!o) return;
      const tem = new Set(w.L.map(l => l.tipoId));
      o.plano.filter(l => !tem.has(l.tipoId) && EQT[l.tipoId]?.ativo).forEach(l => w.L.push({ tipoId: l.tipoId, n: l.n, u: l.u, d: '' }));
      eqFicha();
    } else if (a === 'svp') {
      await jpost('/api/equip/equipamentos/' + w.id + '/plano', 'PUT', { linhas: w.L.map(l => ({ tipoId: l.tipoId, n: l.n, u: l.u, d: l.d || null })) });
      await carregarEqu();
      render();
      $('#dlg').close();
      toast('Plano guardado.', 'info');
    } else if (a === 'hx') {
      // cartão expansível: abrir um recolhe o anterior
      EQS.hx = EQS.hx === +t.dataset.x ? 0 : +t.dataset.x;
      document.querySelectorAll('.eqac').forEach(c => {
        const ab = +c.dataset.id === EQS.hx;
        c.classList.toggle('aberto', ab);
        c.querySelector('.eqh').setAttribute('aria-expanded', String(ab));
      });
      if (EQS.hx) document.querySelector('.eqac.aberto')?.scrollIntoView({ block: 'nearest' });
    } else if (a === 'cfx') {
      EQS.cf[t.dataset.t] = {};
      if (EQS.so) delete EQS.so[t.dataset.t];
      if (t.dataset.t === 'eq') Object.assign(EQS, { fa: '', fi: 'ativos', q: '' });
      if (t.dataset.t === 'tp') EQS.tq = '';
      eqRepintar();
    } else if (a === 'fotox') {
      await api('/api/equip/foto/' + w.id, { method: 'DELETE' });
      await carregarEqu();
      render();
      eqAbrir(w.id);
    } else if (a === 'anxx') {
      if (await confirmar('Apagar este ficheiro?', { ok: 'Apagar' })) {
        await api('/api/equip/ficheiros/' + id, { method: 'DELETE' });
        await carregarEqu();
        eqFicha();
      }
    } else if (a === 'tnovo') {
      const v = $('#eq-nt').value.trim();
      if (!v) return;
      await jpost('/api/equip/tipos', 'POST', { t: v });
      await eqAtualizar();
    } else if (a === 'tedit') eqTipoForm(id);
    else if (a === 'tsv') {
      await jpost('/api/equip/tipos/' + id, 'PUT', { t: $('#tp1').value, ativo: $('#tp2').value === '1' });
      $('#dlg').close();
      await eqAtualizar();
    } else if (a === 'tdel') {
      if (await confirmar('Apagar esta intervenção preventiva do catálogo?', { ok: 'Apagar' })) {
        await api('/api/equip/tipos/' + id, { method: 'DELETE' });
        $('#dlg').close();
        await eqAtualizar();
      }
    } else if (a === 'cfgsv') {
      const dias = $('#ec-dias').value.split(/[,;\s]+/).filter(Boolean).map(Number);
      if (dias.some(n => !Number.isInteger(n) || n < 0)) return eqMsg('Indique os dias como números inteiros separados por vírgula (ex.: 30, 7).');
      EQ.cfg = await jpost('/api/equip/cfg', 'PUT', { ativo: $('#ec-ativo').checked, dias, atraso: $('#ec-atr').checked, repetirDias: +$('#ec-rep').value || 0, maxDias: +$('#ec-max').value || 1, stockNeg: $('#ec-sn').value });
      toast('Avisos guardados.', 'info');
      eqRepintar();
    }
  } catch (z) {
    if (z.status === 401) return;
    eqErro(z);
  }
}
document.addEventListener('click', ev => {
  const t = ev.target.closest('[data-eq]');
  if (!t || !EQ || t.matches('input,select,textarea,label') || t.closest('label.eqlbl')) return;
  if (t.tagName === 'TR' && ev.target.closest('button,a,input,select')) return;
  eqFazer(t.dataset.eq, t, ev);
});
document.addEventListener('keydown', ev => {
  if ((ev.key === 'Enter' || ev.key === ' ') && ev.target.classList && ev.target.classList.contains('fo-ord') && ev.target.dataset.eq && EQ) {
    ev.preventDefault();
    eqFazer(ev.target.dataset.eq, ev.target, ev);
  }
  if ((ev.key === 'Enter' || ev.key === ' ') && ev.target.classList && ev.target.classList.contains('eqh') && EQ) {
    ev.preventDefault();
    eqFazer('hx', ev.target, ev);
  }
});
document.addEventListener('change', async ev => {
  const t = ev.target,
    a = t.dataset?.eq;
  if (!a || !EQ) return;
  const w = EQS.ed;
  if (a === 'f' || a === 'fa' || a === 'fr' || a === 'fi' || a === 'hs') {
    EQS[a] = t.value;
    eqRepintar();
  } else if (a === 'cf') {
    if (t.tagName !== 'SELECT') return; // as caixas de texto filtram à medida que se escreve
    (EQS.cf[t.dataset.t] = EQS.cf[t.dataset.t] || {})[t.dataset.c] = t.value;
    eqRepintar();
  } else if (a === 'h') {
    EQS.h = +t.value;
    eqRepintar();
  } else if (a === 'day') {
    const unico = EQS.day === EQS.day2; // dia único: mantém-se dia único ao mudar a data
    EQS.day = t.value || eqHoje();
    if (unico || EQS.day2 < EQS.day) EQS.day2 = EQS.day;
    eqRepintar();
  } else if (a === 'day2') {
    EQS.day2 = t.value || EQS.day;
    if (EQS.day2 < EQS.day) EQS.day = EQS.day2;
    eqRepintar();
  } else if (a === 'ry') {
    EQS.ry = t.value;
    eqRepintar();
  } else if (a === 'yr') {
    EQS.yr = t.value;
    eqFicha();
  } else if (a === 'ryr') {
    EQS.rcy = t.value;
    eqRelatorio(EQS.rc);
  } else if (a === 'le') {
    const l = w.L[+t.dataset.i],
      k = t.dataset.k;
    l[k] = k === 'n' ? +t.value : t.value || (k === 'd' ? '' : t.value);
    const st = eqSt(l);
    t.closest('tr').querySelector('.nx').innerHTML = st.nx ? eqBd(st.s, fmt(st.nx)) : '—';
  } else if (a === 'fotoform') {
    try {
      const f = t.files[0];
      if (!f) return;
      const b = await eqRedim(f);
      if (EQS.nf?.url) URL.revokeObjectURL(EQS.nf.url);
      EQS.nf = { blob: b, url: URL.createObjectURL(b), rem: false };
      $('#qe-prev').innerHTML = `<img class="eqph" src="${EQS.nf.url}" alt="">`;
      $('#qe-fx').hidden = false;
    } catch (x) {
      eqErro(x);
    }
  } else if (a === 'ifoto') {
    const iid = +t.dataset.x;
    try {
      for (const f of [...t.files]) {
        const b = await eqRedim(f, 1600);
        await api('/api/equip/intervencoes/' + iid + '/fotos?nome=' + encodeURIComponent(f.name || 'foto.jpg'), { method: 'POST', body: b });
      }
      await eqAtualizar();
      toast('Foto(s) acrescentada(s).', 'info');
      eqDet(iid);
    } catch (x) {
      toast(x.message, 'erro');
    }
  } else if (a === 'foto') {
    try {
      const f = t.files[0];
      if (!f) return;
      const b = await eqRedim(f);
      await api('/api/equip/foto/' + w.id, { method: 'POST', body: b });
      await carregarEqu();
      render();
      eqAbrir(w.id);
    } catch (x) {
      eqErro(x);
    }
  } else if (a === 'anx') {
    try {
      for (const f of [...t.files]) await api('/api/equip/ficheiros?equipamento=' + w.id + '&nome=' + encodeURIComponent(f.name) + '&tipo=' + encodeURIComponent(f.type || ''), { method: 'POST', body: f });
      await carregarEqu();
      eqFicha();
    } catch (x) {
      eqErro(x);
    }
  }
});
document.addEventListener('input', ev => {
  const a = ev.target.dataset?.eq;
  if (!EQ || (a !== 'q' && a !== 'mq' && a !== 'cf' && a !== 'hq' && a !== 'tq')) return;
  if (a === 'cf') (EQS.cf[ev.target.dataset.t] = EQS.cf[ev.target.dataset.t] || {})[ev.target.dataset.c] = ev.target.value;
  else EQS[a] = ev.target.value;
  eqRepintar(ev.target.id);
});

// ------------------------------------------------------------------ ATUALIZAÇÃO AUTOMÁTICA
// de 10 em 10 s: se outra pessoa gravou, recarrega; de 30 em 30 s redesenha «Hoje» para o tempo das intervenções em curso andar
let eqTic = 0,
  eqGer = null;
setInterval(async () => {
  if (!U || !EQ || EQ.erro || eqProm || $('#dlg').open) return;
  eqTic++;
  try {
    // se a «geração» dos dados não mudou (ninguém gravou), nem pergunta a versão dos equipamentos; a cada 60 s pergunta sempre
    const g = await geracaoServidor(),
      mudou = g !== eqGer || eqTic % 6 === 0;
    eqGer = g;
    const v = mudou ? (await api('/api/equip/versao').then(r => r.json())).versao : EQ.versao;
    if (v !== EQ.versao) {
      await carregarEqu();
      if (emEqu() || tab === 'resumo') render();
    } else if (tab === 'equ' && EQS.sub === 'hoje' && eqTic % 3 === 0 && EQ.intervencoes.some(i => !i.t1)) eqRepintar();
  } catch (x) {}
}, 10000);

