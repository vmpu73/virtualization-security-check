'use strict';
/* VMware 가상화 보안점검 화면. 서버가 계산한 결과(D)를 보여 주기만 하고, 판정은 서버에서 한다. */
const $ = i => document.getElementById(i);
const X = s => String(s ?? '').replace(/ — /g, ': ').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const uniq = a => [...new Set(a)], sum = a => a.reduce((x, y) => x + y, 0), when = t => (t || '').replace('T', ' ').slice(0, 16);

/* ── 아이콘 ── */
const IC = {
  home: '<path d="M3 11 12 4l9 7M5.500 9.500V20h13V9.500M10 20v-6h4v6"/>', bug: '<path d="M12 3 21 19.500H3Z"/><path d="M12 9.500v5M12 17v.1"/>', gear: '<path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h9M17 18h3"/><circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="15" cy="18" r="2"/>',
  flag: '<path d="M6 21V4h12l-2.500 4L18 12H6"/>', chain: '<circle cx="5" cy="6" r="2.200"/><circle cx="19" cy="12" r="2.200"/><circle cx="5" cy="18" r="2.200"/><path d="M7.200 6H13a4 4 0 0 1 4 4M7.200 18H13a4 4 0 0 0 4-4"/>', srv: '<rect x="4" y="4" width="16" height="7" rx="1"/><rect x="4" y="13" width="16" height="7" rx="1"/><path d="M7.500 7.500h.1M7.500 16.500h.1M11 7.500h6M11 16.500h6"/>',
  plan: '<path d="M9 6h11M9 12h11M9 18h11M4 6l1 1 2-2M4 12l1 1 2-2M4 18l1 1 2-2"/>', ask: '<path d="M4 5h16v11h-8l-4 4v-4H4Z"/><path d="M10 8.800a2 2 0 1 1 2.700 1.900c-.5.200-.7.500-.7 1.100M12 13.600v.1"/>', hist: '<path d="M4 12a8 8 0 1 0 2.500-5.800L4 8.500M4 4v4.500h4.500M12 8v4.500l3 2"/>', doc: '<path d="M6 3h8l4 4v14H6Z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>',
  book: '<path d="M5 4h6a2 2 0 0 1 1 1v15a2 2 0 0 0-1-1H5ZM19 4h-6a2 2 0 0 0-1 1v15a2 2 0 0 1 1-1h6Z"/>', env: '<rect x="3" y="4" width="18" height="12" rx="1"/><path d="M12 16v4M8 20h8"/>', log: '<path d="M5 4h14v16H5ZM8.500 8.500h7M8.500 12h7M8.500 15.500h4"/>',
  ok: '<path d="m5 12.500 4.500 4.500L19 7.500"/>', no: '<path d="m7 7 10 10M17 7 7 17"/>', ex: '<path d="M12 5v9M12 18v.1"/>', q: '<path d="M9 9a3 3 0 1 1 4.200 2.800c-.9.400-1.200.9-1.200 1.900M12 17.500v.1"/>', dash: '<path d="M6 12h12"/>', fire: '<path d="M12 3c1 4 5 5 5 10a5 5 0 0 1-10 0c0-2 1-3 2-4 .3 1.500 1 2 1.800 2.200C10.500 8 11 5 12 3Z"/>',
  dn: '<path d="m7 10 5 5 5-5"/>', rt: '<path d="m10 7 5 5-5 5"/>', play: '<path d="M8 5.500v13l10-6.500Z"/>', stop: '<rect x="7" y="7" width="10" height="10"/>', find: '<circle cx="11" cy="11" r="6"/><path d="m20 20-4.500-4.500"/>', sun: '<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.600 5.600 7 7M17 17l1.400 1.400M18.400 5.600 17 7M7 17l-1.400 1.400"/>', moon: '<path d="M19 14.500A7.500 7.500 0 0 1 9.500 5a7.500 7.500 0 1 0 9.500 9.500Z"/>', user: '<circle cx="12" cy="8.500" r="3.500"/><path d="M5 20c.6-4 3.500-6 7-6s6.400 2 7 6"/>', add: '<path d="M12 5v14M5 12h14"/>', down: '<path d="M12 4v11M7.500 11l4.500 4.500L16.500 11M5 20h14"/>', side: '<path d="m13 7-5 5 5 5M18 7l-5 5 5 5"/>', shield: '<path d="M12 3 20 6v6c0 5-3.500 7.700-8 9-4.500-1.300-8-4-8-9V6Z"/><path d="m8.500 12 2.500 2.500 4.500-5"/>'
};
const ic = n => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true">${IC[n]}</svg>`;

/* ── 결과 표시 ── */
const SN = { fail: '미충족', review: '확인 필요', ask: '고객 확인', unread: '미수집', pass: '충족', na: '해당 없음' };
const VN = { fail: '미적용', review: '확인 필요', pass: '적용됨', na: '해당 없음' }, RN = { ...VN, pass: '이상 없음' };
const PN = { fail: '막지 못함', review: '일부만 막음', pass: '막음', na: '고객 확인', ask: '고객 확인' };
const OR = ['fail', 'review', 'unread', 'ask', 'pass', 'na'], SI = { fail: 'no', review: 'ex', ask: 'q', unread: 'q', pass: 'ok', na: 'dash' };
const st = (s, n) => `<span class="st s-${s}">${ic(SI[s])}${X(n || SN[s])}</span>`;
const kev = v => v.kev.on ? `<span class="st s-kev">${ic('fire')}${v.kev.ransom ? '랜섬웨어 악용' : '실제 악용'}</span>` : '';
const sev = n => n >= 9 ? ['치명', 'c-fail'] : n >= 7 ? ['높음', 'c-review'] : n >= 4 ? ['보통', 'c-ask'] : ['낮음', 'c-na'];
const PR = { P0: '최우선', P1: '권장', P2: '선택' };
const rank = s => OR.indexOf(s), hit = (q, ...a) => !q || a.join(' ').toLowerCase().includes(q.toLowerCase()), cn = (b, k) => b.filter(i => i.status === k).length;
const K = [['fail', '미충족'], ['review', '확인 필요'], ['pass', '충족'], ['ask', '고객 확인 · 미수집'], ['na', '해당 없음']];
const LG = `<div class="lg">${K.map(k => `<span><i class="dot c-${k[0]}"></i>${k[1]}</span>`).join('')}</div>`;
const bar = a => `<div class="bar">${K.map(([k, n]) => { const v = a[k] + (k === 'ask' ? a.unread : 0); return v ? `<i class="c-${k}" style="flex:${v}" title="${n} ${v}개"></i>` : ''; }).join('')}</div>`;
const pct = (a, b) => b ? Math.round(a / b * 100) : 0;
function donut(a, b, name) {
  const r = 40, c = 2 * Math.PI * r, v = b ? a / b * c : 0;
  return `<svg class="donut" viewBox="0 0 100 100" role="img" aria-label="${name} ${pct(a, b)}%"><circle cx="50" cy="50" r="${r}" stroke="var(--track)"/><circle cx="50" cy="50" r="${r}" stroke="var(--passf)" stroke-dasharray="${v} ${c}" transform="rotate(-90 50 50)"/><text x="50" y="57" font-size="22" font-weight="400">${pct(a, b)}%</text></svg>`;
}

/* ── 상태 ── */
let L = [], cur = '', D = null, H = [], J = {}, AU = null, tab = 'home', F = {}, SO = {}, DR = null, stage = 1, sub = '', phase = null, base = '', PT = 0, setup = false, ver = '';
const env = () => L.find(x => x.key === cur);
const reset = () => { F = { q: '', s: '', a: '', c: '' }; sub = ''; closeDr(); };
const MENU = [['현황', [['site', '전체 환경', 'env'], ['home', '종합 현황', 'home'], ['hist', '점검 이력', 'hist']]],
  ['점검 결과', [['vuln', '보안 취약점', 'bug'], ['items', '보안 설정', 'gear'], ['kisa', '국내 기준(KISA)', 'flag'], ['path', '공격 시나리오', 'chain'], ['asset', '대상별 보기', 'srv']]],
  ['조치', [['plan', '조치 계획', 'plan'], ['ask', '고객 확인', 'ask'], ['report', '보고서', 'doc']]],
  ['기준과 관리', [['basis', '점검 기준', 'book'], ['env', '점검 환경', 'env'], ['audit', '감사 기록', 'log']]]];
const NODATA = ['site', 'env', 'audit'];
function go(t, f) { reset(); Object.assign(F, f || {}); tab = t; if (location.hash.slice(1) !== t) history.pushState(null, '', '#' + t); if (t === 'audit') AU = null; draw(); scrollTo(0, 0); }
addEventListener('popstate', () => { const t = location.hash.slice(1); reset(); tab = MENU.some(g => g[1].some(m => m[0] === t)) ? t : 'home'; draw(); scrollTo(0, 0); });

/* ── 공통 조각 ── */
const head = (t, p, act = '', tb = '') => `<div class="ph ${tb ? 'tb' : ''}"><div><h1>${t}</h1><p>${p}</p></div>${act ? `<div class="act">${act}</div>` : ''}</div>${tb}`;
const tabs = (l, on) => `<div class="tabs" role="tablist">${l.map(([k, n, c]) => `<button role="tab" data-sub="${k}" class="${k === on ? 'on' : ''}" aria-selected="${k === on}">${n}${c !== undefined ? `<small>${c}</small>` : ''}</button>`).join('')}</div>`;
const card = (t, p, body, rt = '') => `<section class="card"><header><h2>${t}</h2>${p ? `<p>${p}</p>` : ''}${rt ? `<div class="rt">${rt}</div>` : ''}</header>${body}</section>`;
const find = ph => `<label class="sr">${ic('find')}<input type="search" id="q" placeholder="${ph}" aria-label="검색" value="${X(F.q)}"></label>`;
const pick = (k, all, l) => `<select class="sel" data-k="${k}" aria-label="${all}"><option value="">${all}</option>${l.map(c => `<option ${c === F[k] ? 'selected' : ''}>${X(c)}</option>`).join('')}</select>`;
const seg = l => `<div class="sg" role="group" aria-label="결과 거르기">${l.map(([k, n, c]) => `<button data-f="${k}" class="${F.s === k ? 'on' : ''}" aria-pressed="${F.s === k}">${n}<b>${c}</b></button>`).join('')}</div>`;
/* 표: 열마다 {t 제목, h 내용, s 정렬값, w 너비, c 클래스}. 제목을 누르면 정렬한다 */
function table(id, cols, rows, none, open) {
  const so = SO[id]; if (so) { const f = cols[so[0]].s; rows = [...rows].sort((a, b) => { const x = f(a), y = f(b); return (typeof x === 'number' ? x - y : String(x).localeCompare(String(y), 'ko', { numeric: true })) * so[1]; }); }
  return `<div class="tw"><table><thead><tr>${cols.map((c, i) => `<th class="${c.c || ''}" ${c.w ? `style="width:${c.w}"` : ''} ${so && so[0] === i ? `aria-sort="${so[1] > 0 ? 'ascending' : 'descending'}"` : ''}>${c.s ? `<button data-so="${id}:${i}">${c.t}</button>` : c.t}</th>`).join('')}</tr></thead><tbody>${rows.map(r => { const o = open && open(r); return `<tr ${o ? `class="x ${DR === o ? 'on' : ''}" data-d="${X(o)}" tabindex="0"` : ''}>${cols.map(c => `<td class="${c.c || ''}">${c.h(r)}</td>`).join('')}</tr>`; }).join('') || `<tr><td colspan="${cols.length}" class="empty">${none || '조건에 맞는 항목이 없습니다.'}</td></tr>`}</tbody></table></div>`;
}
const itemCols = [{ t: '결과', w: '118px', s: i => rank(i.status), h: i => st(i.status) + (i.ans && i.ans.s === 'exc' ? '<div class="m">예외로 기록</div>' : '') }, { t: '점검 항목', s: i => i.title, h: i => `<b>${X(i.title)}</b><div class="m">${X(i.area)}</div>` }, { t: '제품', w: '120px', s: i => i.comp, h: i => X(i.comp) },
  { t: '현재 상태', w: '27%', h: i => X(i.value) }, { t: '권장값', w: '20%', h: i => X(i.want || '자체 기준') }, { t: '중요도', w: '88px', s: i => i.prio || 'P9', h: i => PR[i.prio] || '-' }];
const items = (id, r, none) => table(id, itemCols, r, none, i => 'i:' + i.id);
const byRank = (x, y) => rank(x.status) - rank(y.status) || (x.prio || 'P1').localeCompare(y.prio || 'P1');

/* ── 대상별 집계 ── */
function assets() {
  const m = new Map(), hosts = new Set(D.items.filter(i => i.scope === '호스트').flatMap(i => i.rows.map(r => r[0])));
  for (const i of D.items) for (const r of i.rows) {
    const n = r[0].split(' — ')[0].split(' → ')[0], p = i.id;
    const k = hosts.has(n) ? 'ESX 호스트' : /^(vm-9|guest-9|RW\.old-snap)/.test(p) ? 'VM' : /^(nsx-9|RW\.dfw)/.test(p) ? 'NSX' : /^vcenter-9\.(network|service|drs|content)/.test(p) ? '클러스터와 네트워크' : '';
    if (!k) continue; const id = k + '|' + n; if (!m.has(id)) m.set(id, { id, n, k, l: [], fail: 0, review: 0, pass: 0, na: 0 });
    const a = m.get(id); a.l.push({ i, s: r[1], v: r[2] || r[0].split(' — ')[1] || '' }); a[r[1]] = (a[r[1]] || 0) + 1;
  }
  for (const a of m.values()) { const p = D.products.find(p => (a.k === 'ESX 호스트' ? p.comp === 'ESX' : p.comp !== 'VMware Tools') && p.names.includes(a.n)); a.p = p; a.vf = p ? p.fail : 0; }
  return [...m.values()];
}

/* ── 화면 ── */
const chain = on => `<div class="chain">${D.path.map((p, i) => `<button data-ph="${i}" class="t-${p.s} ${on === i ? 'on' : ''}" aria-pressed="${on === i}"><i>${ic(SI[p.s === 'na' ? 'ask' : p.s])}</i><b>${i + 1}. ${X(p.t)}</b><div>${st(p.s === 'na' ? 'ask' : p.s, PN[p.s])}</div></button>`).join('')}</div>`;
const V = {
  home() {
    const v = D.vcnt, c = D.cnt, k = D.kcnt, o = D.path.filter(p => p.s === 'fail').length, by = {};
    D.vuln.filter(x => x.status === 'fail').forEach(x => { by[x.id] = Math.max(by[x.id] || 0, x.cvss); }); const g = [0, 0, 0, 0]; Object.values(by).forEach(n => g[n >= 9 ? 0 : n >= 7 ? 1 : n >= 4 ? 2 : 3]++);
    const cls = v.fail ? '' : c.fail ? 'wa' : 'ok', ask = D.open;
    return head('종합 현황', `vCenter ${X(D.version)} · ESX ${D.hosts}대 · VM ${D.vms}대${D.nsx ? ' · NSX' : ''}. 마지막 점검 ${when(D.at)}`, `<button class="bt g" data-go="report">${ic('doc')}보고서 만들기</button>`) + `<div class="bd">
    <section class="card vd ${cls}">${ic(cls === 'ok' ? 'shield' : 'bug')}<div><b>${v.kev ? '실제 공격에 쓰인 취약점이 남아 있습니다. 보안 패치를 가장 먼저 적용해야 합니다.' : v.fail ? '적용하지 않은 보안 패치가 있습니다.' : c.fail ? '미적용 보안 권고는 없습니다. 보안 설정을 보완해야 합니다.' : '확인한 범위에서 미충족 항목이 없습니다.'}</b><p>${v.kev ? `미적용 보안 권고 ${v.fail}건 가운데 ${v.kev}건은 미국 CISA가 실제 악용을 확인했습니다. ` : ''}${o ? `공격 시나리오 ${D.path.length}단계 가운데 ${o}단계는 막는 설정이 없습니다.` : ''}</p></div><button class="bt" data-go="plan">조치 계획</button></section>
    <div class="g4">
      <button class="kc" data-go="vuln" data-fs="fail"><h2>미적용 보안 권고 ${ic('rt')}</h2><div class="big">${v.fail}<small>건</small></div><div class="m">실제 악용 ${v.kev}건, 랜섬웨어 악용 ${v.ransom}건</div><div class="bt2"><div class="bar">${g.map((n, i) => n ? `<i class="${['c-fail', 'c-review', 'c-ask', 'c-na'][i]}" style="flex:${n}"></i>` : '').join('')}</div><div class="lg" style="margin-top:7px">${['치명', '높음', '보통', '낮음'].map((n, i) => g[i] ? `<span><i class="dot ${['c-fail', 'c-review', 'c-ask', 'c-na'][i]}"></i>${n} ${g[i]}</span>` : '').join('')}</div></div></button>
      <button class="kc" data-go="items" data-fs="fail"><h2>보안 설정 충족률 ${ic('rt')}</h2><div class="dn">${donut(c.pass, c.pass + c.fail, '보안 설정 충족률')}<div><i class="dot c-pass"></i>충족 ${c.pass}개<br><i class="dot c-fail"></i>미충족 ${c.fail}개<br><i class="dot c-na"></i>판정 제외 ${c.review + c.ask + c.unread + c.na}개</div></div></button>
      <button class="kc" data-go="kisa" data-fs="fail"><h2>국내 기준(KISA) 충족률 ${ic('rt')}</h2><div class="dn">${donut(k.pass, k.pass + k.fail, '국내 기준 충족률')}<div><i class="dot c-pass"></i>충족 ${k.pass}개<br><i class="dot c-fail"></i>미충족 ${k.fail}개<br><i class="dot c-na"></i>판정 제외 ${k.review + k.unread + k.ask + k.na}개</div></div></button>
      <button class="kc" data-go="ask"><h2>고객 확인 대기 ${ic('rt')}</h2><div class="big">${ask}<small>건</small></div><div class="m">장비에서 읽을 수 없거나 용도를 알아야 판정하는 항목</div><div class="bt2"><div class="pg"><i style="width:${pct(D.asked - ask, D.asked)}%"></i></div><div class="m" style="margin-top:6px">전체 ${D.asked}건 중 ${Math.max(0, D.asked - ask)}건 확인</div></div></button></div>
    ${card('공격 시나리오별 방어 상태', '계정 탈취에서 암호화까지, 단계마다 막는 설정이 있는지 보여 줍니다.', chain(null))}
    <div class="g2">${card('먼저 조치할 항목', '', table('top', [{ t: '', w: '34px', c: 'm', h: t => D.top.indexOf(t) + 1 }, { t: '항목', h: t => `<b>${X(t.t)}</b><div class="m">${X(t.v)}</div>` }, { t: '조치', w: '46%', h: t => t.kind === '패치' ? `<b>${X(t.to)}</b>으로 올립니다.` : (i => `${i.want ? `<b>${X(i.want)}</b>` : ''}<div class="${i.want ? 'm' : ''}">${X(i.how || t.to)}</div>`)(D.items.find(i => i.id === t.id) || {}) }], D.top, '급한 항목이 없습니다.', t => t.id ? 'i:' + t.id : 'p:' + t.t.replace(' 보안 패치', '')), '')}
    ${card('영역별 설정 상태', '', `<div style="padding:8px 0">${D.areas.map(a => `<button class="ar" data-go="items" data-ar="${X(a.area)}"><b>${X(a.area)}</b>${bar(a)}<span>미충족 ${a.fail} / ${a.n}</span></button>`).join('')}</div><div class="fn">${LG}</div>`)}</div>
    ${card('제품별 상태', '행을 누르면 해당 제품의 보안 권고와 대상을 보여 줍니다.', table('prod', [{ t: '제품', s: p => p.comp, h: p => `<b>${X(p.comp)}</b>` }, { t: '현재 버전', h: p => X(p.ver) }, { t: '대수', c: 'num', s: p => p.n, h: p => p.n }, { t: '미적용 보안 권고', s: p => p.fail, h: p => p.fail ? `${st('fail', p.fail + '건')} ${p.kev ? `<span class="st s-kev">${ic('fire')}실제 악용 ${p.kev}건</span>` : ''}` : p.review ? st('review', '확인 필요 ' + p.review + '건') : st('pass', '없음') }, { t: '올릴 버전', h: p => p.fix ? `<b>${X(p.fix)}</b>` : '-' }, { t: '설정 미충족', c: 'num', s: p => p.sf, h: p => p.sn ? `${p.sf} / ${p.sn}` : `<span class="m">${p.comp === 'Avi' ? '공식 기준 없음' : '고객 확인'}</span>` }, { t: '일반 지원 종료', s: p => p.end || '9', h: p => p.end || '-' }], D.products, '', p => 'p:' + p.comp + '|' + p.ver))}</div>`;
  },
  site() {
    const R = L.filter(e => e.last && e.last.cnt), s = f => R.reduce((a, e) => a + f(e.last), 0), P2 = c => c.pass + c.fail ? pct(c.pass, c.pass + c.fail) + '%' : '-';
    return head('전체 환경', '이 사이트에 등록한 모든 환경의 최근 점검 결과입니다. 환경마다 버전이 달라도 한 화면에서 비교합니다.', R.length ? `<button class="bt g" data-site>${ic('doc')}통합 보고서</button>` : '') + `<div class="bd"><div class="g4">${[['점검한 환경', R.length + ' / ' + L.length], ['ESX 호스트', s(l => l.hosts)], ['미적용 보안 권고', s(l => l.vcnt.fail)], ['설정 미충족', s(l => l.cnt.fail)]].map(([t, v]) => `<section class="kc"><h2>${t}</h2><div class="big">${v}</div></section>`).join('')}</div>
      <section class="card wr">${table('si', [{ t: '환경', s: e => (e.grp || '~') + e.name, h: e => `<b>${X(e.name)}</b>${e.grp ? `<div class="m">${X(e.grp)}</div>` : ''}` }, { t: 'vCenter 버전', s: e => e.last.version || '', h: e => X(e.last.version || '-') }, { t: 'ESX', c: 'num', h: e => e.last.hosts ?? '-' }, { t: 'VM', c: 'num', h: e => e.last.vms ?? '-' }, { t: '미적용 보안 권고', c: 'num', s: e => e.last.vcnt ? e.last.vcnt.fail : -1, h: e => e.last.vcnt ? `<b>${e.last.vcnt.fail}</b>` : '-' }, { t: '설정 미충족', c: 'num', s: e => e.last.cnt ? e.last.cnt.fail : -1, h: e => e.last.cnt ? e.last.cnt.fail : '-' }, { t: '설정 충족률', c: 'num', h: e => e.last.cnt ? P2(e.last.cnt) : '-' }, { t: 'KISA 미충족', c: 'num', h: e => e.last.kcnt ? e.last.kcnt.fail : '-' }, { t: '마지막 점검', s: e => e.at, h: e => e.at ? when(e.at) : '점검 전' }, { t: '', w: '90px', c: 'num', h: e => `<button class="bt t s" data-open="${e.key}">열기</button>` }], L)}</section></div>`;
  },
  hist() {
    const n = H.length, N = H[n - 1]; let b = '<div class="card empty">점검을 실행하면 결과가 여기에 쌓입니다. 최근 20번까지 보관합니다.</div>';
    if (n) {
      const B = n > 1 ? H.find(x => x.at === base) || H[n - 2] : null; let c = '';
      if (B) {
        const T = { ...Object.fromEntries(D.items.map(i => [i.id, [i.title, '보안 설정', 'i:' + i.id]])), ...Object.fromEntries(D.advs.map(a => [a.id, [a.id + ' ' + a.what, '보안 권고', 'a:' + a.id]])), ...Object.fromEntries(D.kisa.map(k => [k.code, [k.code + ' ' + k.title, '국내 기준', 'k:' + k.code]])) }, df = [];
        for (const f of ['st', 'vs', 'ks']) for (const id in N[f]) { const x = B[f][id], y = N[f][id]; if (x && x !== y && T[id]) df.push({ id, x, y, t: T[id][0], g: T[id][1], o: T[id][2], z: y === 'fail' ? 0 : x === 'fail' ? 1 : 2 }); }
        const Z = ['새로 미충족', '해결됨', '그 밖의 변화'], r = df.filter(q => !F.s || q.z === +F.s).sort((p, q) => p.z - q.z), nm = (q, s) => q.g === '보안 권고' ? RN[s] : SN[s];
        c = card('두 점검의 차이', '', `<div class="fl"><span>기준 점검</span><select class="sel" id="base" aria-label="비교할 점검">${H.slice(0, -1).reverse().map(x => `<option value="${x.at}" ${x === B ? 'selected' : ''}>${when(x.at)}</option>`).join('')}</select><span>→ 최근 점검 <b>${when(N.at)}</b></span>${seg([['', '전체', df.length], ...Z.map((z, i) => [String(i), z, df.filter(q => q.z === i).length])])}</div>` + table('df', [{ t: '변화', w: '130px', s: q => q.z, h: q => st(['fail', 'pass', 'na'][q.z], Z[q.z]) }, { t: '항목', s: q => q.t, h: q => `<b>${X(q.t)}</b>` }, { t: '구분', w: '150px', s: q => q.g, h: q => q.g }, { t: '이전 결과', w: '140px', h: q => st(q.x, nm(q, q.x)) }, { t: '최근 결과', w: '140px', h: q => st(q.y, nm(q, q.y)) }], r, '달라진 항목이 없습니다.', q => q.o));
      }
      b = (n > 1 ? card('미충족 변화', '조치한 뒤 다시 점검하면 줄어드는지 확인합니다.', `<div class="p">${trend()}</div>`) : '<div class="card empty">점검을 한 번 더 하면 두 결과의 차이를 보여 줍니다. 조치가 끝난 뒤 다시 점검하십시오.</div>') + c +
        card('점검 목록', '최근 20번까지 보관합니다.', table('hs', [{ t: '점검 시각', s: x => x.at, h: x => `<b>${when(x.at)}</b>` }, { t: 'vCenter 버전', h: x => X(x.version) }, { t: 'ESX', c: 'num', h: x => x.hosts }, { t: 'VM', c: 'num', h: x => x.vms }, { t: '미적용 보안 권고', c: 'num', h: x => x.vcnt.fail }, { t: '설정 미충족', c: 'num', h: x => x.cnt.fail }, { t: '설정 충족률', c: 'num', h: x => pct(x.cnt.pass, x.cnt.pass + x.cnt.fail) + '%' }, { t: 'KISA 미충족', c: 'num', h: x => x.kcnt.fail }], [...H].reverse()));
    }
    return head('점검 이력', '점검할 때마다 남긴 결과를 비교해 조치 효과와 새로 생긴 문제를 확인합니다.') + `<div class="bd">${b}</div>`;
  },
  vuln() {
    const all = D.vuln, b = all.filter(v => (!F.c || v.comp === F.c) && hit(F.q, v.id, v.what, v.comp, v.cves.join(' '))), r = b.filter(v => !F.s || (F.s === 'kev' ? v.kev.on && v.status !== 'pass' : v.status === F.s)).sort((x, y) => rank(x.status) - rank(y.status) || y.kev.ransom - x.kev.ransom || y.kev.on - x.kev.on || y.cvss - x.cvss);
    return head('보안 취약점', `2020년 이후 발표된 VMware 보안 권고 ${D.vcnt.total}건을 현재 버전과 대조했습니다. 권고 하나가 여러 제품에 해당하면 제품마다 한 줄로 표시합니다.`) + `<div class="bd"><section class="card"><div class="fl">${find('권고 번호, CVE, 내용 검색')}${pick('c', '전체 제품', uniq(all.map(v => v.comp)))}${seg([['', '전체', b.length], ['fail', '미적용', cn(b, 'fail')], ['kev', '실제 악용', b.filter(v => v.kev.on && v.status !== 'pass').length], ['review', '확인 필요', cn(b, 'review')], ['pass', '적용됨', cn(b, 'pass')]])}</div>` +
      table('vu', [{ t: '결과', w: '112px', s: v => rank(v.status), h: v => st(v.status, VN[v.status]) }, { t: '심각도', w: '122px', s: v => -v.cvss, h: v => `<span class="sv"><i class="${sev(v.cvss)[1]}"></i>${sev(v.cvss)[0]} ${v.cvss}</span>` }, { t: '보안 권고', w: '150px', s: v => v.date, h: v => `<b class="nw">${X(v.id)}</b><div class="m">${v.date}</div>` }, { t: '제품', w: '130px', s: v => v.comp, h: v => `${X(v.comp)}<div class="m">${X(v.n)}</div>` }, { t: '내용', h: v => `${X(v.what)} ${kev(v)}` }, { t: '현재 버전', w: '150px', h: v => X(v.cur) }, { t: '수정 버전', w: '120px', h: v => `<b>${X(v.fix || '-')}</b>` }], r, '', v => 'v:' + D.vuln.indexOf(v)) + `</section></div>`;
  },
  items() {
    const b = D.items.filter(i => (!F.a || i.area === F.a) && (!F.c || i.comp === F.c) && hit(F.q, i.id, i.title, i.otitle, i.value)), r = b.filter(i => !F.s || i.status === F.s || (F.s === 'ask' && i.status === 'unread')).sort(byRank);
    return head('보안 설정', `Broadcom 공식 보안 통제 ${D.official}개와 자체 점검 ${D.own}개의 결과입니다. 행을 누르면 이유, 대상, 조치 명령을 보여 줍니다.${D.base === '8.0' ? ' vSphere 8.0 공식 기준으로 판정했습니다.' : D.version.startsWith('9') ? '' : ` 이 환경은 ${X(D.version.slice(0, 3))} 버전이며 최신 공식 기준 9.1로 판정했습니다.`}`) + `<div class="bd"><section class="card"><div class="fl">${find('항목 이름, 통제 번호 검색')}${pick('a', '전체 영역', D.areas.map(a => a.area))}${pick('c', '전체 제품', uniq(D.items.map(i => i.comp)))}${seg([['', '전체', b.length], ...['fail', 'review', 'ask', 'pass', 'na'].map(k => [k, SN[k] + (k === 'ask' ? ' · 미수집' : ''), cn(b, k) + (k === 'ask' ? cn(b, 'unread') : 0)])])}</div>${items('it', r)}</section></div>`;
  },
  kisa() {
    const b = D.kisa.filter(i => (!F.c || i.group === F.c) && hit(F.q, i.code, i.title, i.v)), r = b.filter(i => !F.s || i.s === F.s || (F.s === 'review' && i.s === 'unread'));
    return head('국내 기준(KISA)', '한국인터넷진흥원의 주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드 2026판에서 가상화 장비 25개 항목(HV-01~HV-25)을 판정했습니다.') + `<div class="bd"><section class="card"><div class="fl">${find('코드, 항목 이름 검색')}${pick('c', '전체 분류', uniq(D.kisa.map(i => i.group)))}${seg([['', '전체', b.length], ...['fail', 'review', 'pass', 'na'].map(k => [k, SN[k], b.filter(i => i.s === k || (k === 'review' && i.s === 'unread')).length])])}</div>` +
      table('ki', [{ t: '결과', w: '118px', s: i => rank(i.s), h: i => st(i.s) }, { t: '코드', w: '84px', s: i => i.code, h: i => i.code }, { t: '점검 항목', s: i => i.title, h: i => `<b>${X(i.title)}</b><div class="m">${X(i.group)}</div>` }, { t: '양호 기준', w: '24%', h: i => X(i.want) }, { t: '현재 상태', w: '30%', h: i => X(i.v) }, { t: '중요도', w: '88px', s: i => '상중하'.indexOf(i.sev), h: i => i.sev }], r, '', i => 'k:' + i.code) + '</section></div>';
  },
  path() {
    if (phase === null) phase = Math.max(0, D.path.findIndex(p => p.s === 'fail')); const p = D.path[phase];
    return head('공격 시나리오', '관리자 계정 탈취에서 전체 암호화까지 이어지는 대표적인 공격을 7단계로 나누어 단계마다 막는 설정을 확인합니다. 설정값으로 판정하며 실제 공격은 하지 않습니다.') + `<div class="bd"><section class="card">${chain(phase)}</section>${card(`${phase + 1}단계. ${X(p.t)}`, X(p.d), table('pc', [{ t: '결과', w: '118px', h: c => st(c.s) }, { t: '이 단계를 막는 설정', h: c => `<b>${X(c.t)}</b>` }, { t: '현재 상태', w: '50%', h: c => X(c.v) }], p.checks, '이 환경에서 읽은 값이 없습니다. 고객 확인에서 답변합니다.', c => D.items.some(i => i.id === c.id) ? 'i:' + c.id : '') + (p.note ? `<div class="fn">${X(p.note)}</div>` : ''), st(p.s === 'na' ? 'ask' : p.s, PN[p.s]))}</div>`;
  },
  asset() {
    const A = assets(), G = ['ESX 호스트', 'VM', 'NSX', '클러스터와 네트워크'], g = sub || G[0], b = A.filter(a => a.k === g && hit(F.q, a.n)).sort((x, y) => y.fail + y.vf - x.fail - x.vf || x.n.localeCompare(y.n)), h = g === G[0];
    return head('대상별 보기', '장비나 VM 하나에 걸린 문제를 모아서 봅니다. 담당자별로 조치를 나눌 때 사용합니다.', '', tabs(G.map(k => [k, k, A.filter(a => a.k === k).length]), g)) + `<div class="bd"><section class="card"><div class="fl">${find('이름 검색')}<span class="m">문제가 하나라도 있거나 값을 읽은 대상 ${b.length}개</span></div>` +
      table('as' + g, [{ t: '이름', s: a => a.n, h: a => `<b>${X(a.n)}</b>` }, ...(h ? [{ t: '버전', w: '190px', s: a => a.p ? a.p.ver : '', h: a => X(a.p ? a.p.ver : '-') }, { t: '미적용 보안 권고', w: '150px', c: 'num', s: a => a.vf, h: a => a.vf ? st('fail', a.vf + '건') : '0' }] : []), { t: '설정 미충족', w: '130px', c: 'num', s: a => a.fail, h: a => a.fail ? st('fail', a.fail + '개') : '0' }, { t: '확인 필요', w: '120px', c: 'num', s: a => a.review, h: a => a.review || 0 }, ...(h ? [{ t: '충족', w: '100px', c: 'num', s: a => a.pass, h: a => a.pass }] : []), { t: '주요 항목', w: '34%', h: a => X(a.l.filter(x => x.s === 'fail').sort((x, y) => (x.i.prio || 'P1').localeCompare(y.i.prio || 'P1')).slice(0, 3).map(x => x.i.title).join(', ') || '-') }], b, '', a => 'o:' + a.id) + '</section></div>';
  },
  plan() {
    const I = D.items.filter(i => i.stage === stage).sort((a, b) => (a.prio || 'P1').localeCompare(b.prio || 'P1')), n = k => k === 1 ? D.patch.length : D.items.filter(i => i.stage === k).length, s = D.stage[stage - 1];
    return head('조치 계획', '급하고 업무 영향이 적은 것부터 4단계로 나눴습니다. 기간은 제안이며 업무 일정에 맞춰 조정합니다. 이 제품은 조치를 실행하지 않습니다.', `<button class="bt g" data-go="report">${ic('down')}조치 목록 Excel</button>`) + `<div class="bd"><div class="stg">${D.stage.map((x, i) => `<button class="${stage === i + 1 ? 'on' : ''}" data-s="${i + 1}" aria-pressed="${stage === i + 1}"><span>${x.no} · ${x.when}</span><b>${x.t}</b><span>${i ? '설정' : '제품'} ${n(i + 1)}개</span></button>`).join('')}</div>` +
      card(s.t, X(s.d), stage > 1 ? items('pl' + stage, I, '이 단계에서 할 조치가 없습니다.') : table('pt', [{ t: '제품', h: p => `<b>${X(p.comp)}</b> <span class="m">${p.n}대</span>` }, { t: '현재 버전', h: p => X(p.ver) }, { t: '올릴 버전', h: p => `<b>${X(p.fix)}</b> 이상` }, { t: '해결되는 보안 권고', h: p => (p.fail ? `미적용 ${p.fail}건` : `확인 필요 ${p.review}건`) + (p.kev ? ` <span class="st s-kev">${ic('fire')}실제 악용 ${p.kev}건</span>` : '') }], D.patch, '적용할 패치가 없습니다.', p => 'p:' + p.comp + '|' + p.ver)) +
      (stage === 1 && D.bridge.length ? card('패치 전까지 쓸 수 있는 수단', '제품 소개 자료의 조건으로 판정했습니다. 도입 전에 공식 문서로 다시 확인합니다.', table('br', [{ t: '수단', w: '28%', h: b => `<b>${X(b.t)}</b>` }, { t: '조건과 현재 상태', h: b => b.need.map(q => `<div style="margin-bottom:6px">${st(q[1])} ${X(q[0])} <span class="m">${X(q[2])}</span></div>`).join('') }, { t: '유의 사항', w: '34%', h: b => X(b.note) }], D.bridge)) : '') + '</div>';
  },
  ask() {
    const q = [...D.items.filter(i => i.auto || ['ask', 'review', 'unread'].includes(i.status)).map(i => ({ id: i.id, g: i.comp, t: i.title, w: i.why, v: i.seen || (i.status === 'review' ? i.value : ''), want: i.want, loc: i.where, a: i.ans })), ...D.kisa.filter(k => k.open).map(k => ({ id: k.code, g: '국내 기준(KISA)', t: k.code + ' ' + k.title, w: k.note, v: k.seen || k.v, want: k.want, loc: '', a: k.ans })), ...D.checklist.filter(c => c.open).map(c => ({ id: c.id, g: '운영 절차 자가 점검', t: c.t, w: c.area, v: c.s === 'review' ? c.v : '', want: '', loc: '', a: c.ans }))];
    const dn = q.filter(x => x.a && x.a.s).length, b = q.filter(x => (!F.c || x.g === F.c) && hit(F.q, x.t, x.id) && (!F.s || (F.s === 'done') === !!(x.a && x.a.s)));
    return head('고객 확인', '장비에서 읽을 수 없거나 용도를 알아야 판정할 수 있는 항목입니다. 담당자와 답을 고르면 바로 저장되고 결과와 보고서에 반영됩니다.') + `<div class="bd"><section class="card"><header><h2>답변 ${dn} / ${q.length}</h2><div class="pg" style="flex:1"><i style="width:${pct(dn, q.length)}%"></i></div><span class="m">${pct(dn, q.length)}%</span></header><div class="fl">${find('항목 검색')}${pick('c', '전체 구분', uniq(q.map(x => x.g)))}${seg([['', '전체', q.length], ['wait', '답변 대기', q.length - dn], ['done', '답변 완료', dn]])}</div>` +
      (uniq(b.map(x => x.g)).map(g => `<div class="gh">${X(g)}</div>` + b.filter(x => x.g === g).map(x => `<div class="q" data-q="${X(x.id)}"><div><b>${X(x.t)}</b><div class="m">${X(x.w)}</div></div><div>${x.v ? `<div>점검에서 읽은 값: ${X(x.v)}</div>` : ''}${x.want ? `<div>권장: ${X(x.want)}</div>` : ''}${x.loc && x.loc !== 'N/A' ? `<div class="m">확인 위치: ${X(x.loc)}</div>` : ''}</div><div><div class="sg" role="group" aria-label="답변">${[['pass', '충족'], ['fail', '미충족'], ['na', '해당 없음'], ['', '미정']].map(([k, n]) => `<button data-an="${k}" class="${((x.a && x.a.s) || '') === k ? 'on' : ''}" aria-pressed="${((x.a && x.a.s) || '') === k}">${n}</button>`).join('')}</div><input placeholder="메모 (근거, 담당자, 예정일)" aria-label="메모" value="${X(x.a && x.a.note)}"></div></div>`).join('')).join('') || '<div class="empty">조건에 맞는 항목이 없습니다.</div>') + '</section></div>';
  },
  report() {
    const f = D.form || {}, d = new Date(), t = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
    const R = [['customer', '고객사'], ['target', '점검 대상'], ['org', '작성 기관'], ['date', '작성일']];
    return head('보고서', '점검 결과를 고객에게 전달할 파일로 만듭니다. 화면과 같은 값을 사용하며 고객 확인 답변도 함께 들어갑니다.') + `<div class="bd">${D.open ? `<section class="card vd wa">${ic('ask')}<div><b>답변하지 않은 확인 항목이 ${D.open}건 있습니다.</b><p>지금 만들면 표지에 중간본으로 표시되고 남은 항목은 8장에 목록으로 들어갑니다.</p></div><button class="bt g" data-go="ask" data-fs="wait">답변하기</button></section>` : ''}
    <div class="g2">${card('표지 내용', '', `<div class="p"><div class="form">${R.map(([k, n]) => `<label for="f-${k}">${n}</label><input id="f-${k}" data-cv="${k}" ${k === 'date' ? 'type="date"' : ''} maxlength="80" value="${X(k === 'date' ? t : f[k] || '')}">`).join('')}<label for="f-lang">보고서 언어</label><select id="f-lang"><option value="en" ${LG0 === 'en' ? 'selected' : ''}>English</option><option value="ko" ${LG0 === 'ko' ? 'selected' : ''}>한국어</option></select></div></div>
      ${table('rf', [{ t: '파일', w: '210px', h: r => `<b>${r[0]}</b><div class="m">${r[1]}</div>` }, { t: '들어가는 내용', h: r => r[2] }, { t: '', w: '130px', h: r => `<button class="bt" data-rp="${r[3]}">${ic('down')}만들기</button>` }], [['PDF 보고서', '의사 결정자와 담당자용', '결과 요약, 점검 개요, 보안 취약점, 보안 설정, 국내 기준, 공격 시나리오, 조치 계획, 확인이 필요한 항목. 부록에 통제 전체 결과와 권고 전체 대조 결과', 'pdf'], ['조치 목록 Excel', '조치 담당자용', `조치 목록(명령, 담당자, 목표일, 진행 상태), 고칠 대상 목록, 보안 취약점, 고객 확인 답변 칸, 국내 기준 25개, 통제 ${D.official + D.own}개, 권고 ${D.vcnt.total}건`, 'xlsx']])}<div class="fn" id="rm" role="status">두 파일에는 장비 이름, 버전, 미적용 취약점이 들어 있습니다. 고객이 정한 보안 경로로만 전달합니다.</div>`)}
    ${card('표지 미리 보기', '', `<div class="p"><div class="cv"><span class="m" style="color:#6a7782">${D.open ? '중간본' : '최종본'}</span><b>VMware 가상화<br>보안점검 보고서</b><span id="c-target" style="font-size:13px">${X(f.target || '점검 대상')}</span><dl><dt>고객사</dt><dd id="c-customer">${X(f.customer || '-')}</dd><dt>점검일</dt><dd>${D.at.slice(0, 10)}</dd><dt>작성일</dt><dd id="c-date">${t}</dd><dt>작성</dt><dd id="c-org">${X(f.org || '-')}</dd></dl></div></div>`)}</div></div>`;
  },
  basis() {
    const B = D.basis, T = [['', '기준 자료', B.src.length], ['ctl', '보안 통제', D.items.length], ['adv', '보안 권고', D.advs.length], ['rule', '판정 방법과 한계']], h = head('점검 기준', '무엇을 근거로 점검했고 무엇을 점검하지 못했는지 보여 줍니다.', '', tabs(T, sub)); let b;
    if (sub === 'ctl') { const l = D.items.filter(i => (!F.c || i.comp === F.c) && hit(F.q, i.id, i.title, i.otitle)); b = `<section class="card"><div class="fl">${find('통제 번호, 항목 이름 검색')}${pick('c', '전체 제품', uniq(D.items.map(i => i.comp)))}<span class="m">${l.length}개</span></div>` + table('bc', [{ t: '통제 번호', w: '24%', s: i => i.no, h: i => `<span class="mono">${X(i.no)}</span>` }, { t: '점검 항목', s: i => i.title, h: i => `<b>${X(i.title)}</b><div class="m">${X(i.otitle)}</div>` }, { t: '권장값', w: '22%', h: i => X(i.want || '자체 기준') }, { t: '중요도', w: '90px', s: i => i.prio || 'P9', h: i => PR[i.prio] || '-' }, { t: '출처', w: '80px', s: i => i.origin, h: i => i.origin }, { t: '결과', w: '118px', s: i => rank(i.status), h: i => st(i.status) }], l, '', i => 'i:' + i.id) + '</section>'; }
    else if (sub === 'adv') { const l = D.advs.filter(a => hit(F.q, a.id, a.what, a.prods.join(' ')) && (!F.s || a.s === F.s)); b = `<section class="card"><div class="fl">${find('권고 번호, 제품, 내용 검색')}${seg([['', '전체', D.advs.length], ...['fail', 'review', 'pass', 'na'].map(k => [k, RN[k], D.advs.filter(a => a.s === k).length])])}</div>` + table('ba', [{ t: '권고 번호', w: '150px', s: a => a.id, h: a => `<b class="nw">${X(a.id)}</b>` }, { t: '발표일', w: '110px', s: a => a.date, h: a => a.date }, { t: '내용', h: a => `${X(a.what)} ${kev(a)}` }, { t: '제품', w: '24%', h: a => X(a.prods.join(', ')) }, { t: '이번 결과', w: '150px', s: a => rank(a.s), h: a => st(a.s, RN[a.s]) + (a.s === 'na' ? `<div class="m">${X(a.r)}</div>` : '') }], l, '', a => 'a:' + a.id) + '</section>'; }
    else if (sub === 'rule') b = `<div class="g2 e">${card('결과 구분', '', table('ru', [{ t: '결과', w: '120px', h: r => st(r[0], r[1]) }, { t: '뜻', h: r => X(r[2]) }], B.rule))}${card('점검하지 못한 것과 한계', '', `<div class="p"><ul>${B.limits.map(x => `<li>${X(x)}</li>`).join('')}</ul></div>`)}</div>`;
    else b = card('기준 자료', '판정에 사용한 원문과 판입니다. 장비에서 읽은 값은 이 자료와만 비교합니다.', table('sr', [{ t: '자료', w: '30%', h: s => s.url ? `<a href="${X(s.url)}" target="_blank" rel="noopener">${X(s.name)}</a>` : `<b>${X(s.name)}</b>` }, { t: '발행', w: '150px', h: s => X(s.org) }, { t: '사용한 내용', h: s => X(s.what) }, { t: '판', w: '160px', h: s => X(s.ver) }], B.src));
    return h + `<div class="bd">${b}</div>`;
  },
  env() {
    if (!L.length) return head('점검 환경', '점검할 vCenter와 NSX Manager를 등록합니다.') + `<div class="bd">${card('시작하기', '', `<div class="st3"><div>${ic('env')}<b>1. 환경 등록</b>vCenter와 NSX Manager 주소를 넣고 인증서 지문을 확인합니다. 장비 암호는 저장하지 않습니다.</div><div>${ic('play')}<b>2. 점검 실행</b>점검할 때만 암호를 입력합니다. 설정을 읽기만 하며 장비를 변경하지 않습니다.</div><div>${ic('doc')}<b>3. 확인과 보고서</b>담당자 확인 항목에 답하고 PDF 보고서와 조치 목록 Excel을 만듭니다.</div></div><div class="p" style="padding-top:0"><button class="bt g" data-vcf>${ic('add')}VCF 등록</button> <button class="bt" data-ev="">${ic('add')}환경 등록</button></div>`)}${need}</div>`;
    return head('점검 환경', '점검할 vCenter와 NSX Manager를 등록합니다. 장비 암호는 저장하지 않으며 점검할 때마다 입력합니다.', `<button class="bt g" data-vcf>${ic('add')}VCF 등록</button><button class="bt" data-ev="">${ic('add')}환경 등록</button>`) + `<div class="bd"><section class="card">${table('en', [{ t: '환경 이름', s: e => e.name, h: e => `<b>${X(e.name)}</b>${e.grp ? `<div class="m">${X(e.grp)}</div>` : ''}` }, { t: 'vCenter', h: e => `${X(e.vc)}<div class="m">${X(e.user)}</div>` }, { t: 'NSX Manager', h: e => e.nsx ? `${X(e.nsx)}<div class="m">${X(e.nsxuser)}</div>` : '<span class="m">등록하지 않음</span>' }, { t: '관리 제품', h: e => e.mg.length ? e.mg.map(m => `<div>${X(MK[m.k][0])} <span class="m">${X(m.host)}</span></div>`).join('') : '<span class="m">등록하지 않음</span>' }, { t: '마지막 점검', s: e => e.at || '', h: e => e.at ? when(e.at) : e.done ? '완료' : '점검 전' }, { t: '', w: '150px', c: 'num nw', h: e => `<button class="bt t s" data-ev="${e.key}">수정</button><button class="bt t s" data-del="${e.key}">삭제</button>` }], L)}</section>${need}</div>`;
  },
  audit() {
    if (!AU) { get('/api/audit').then(r => r.json()).then(a => { AU = a; if (tab === 'audit') draw(); }); return head('감사 기록', '불러오는 중입니다.'); }
    const l = AU.filter(a => hit(F.q, ...a));
    return head('감사 기록', '로그인, 환경 변경, 점검, 보고서 다운로드를 시각과 접속 주소로 남깁니다. 최근 500건을 표시합니다.') + `<div class="bd"><section class="card"><div class="fl">${find('시각, 접속 주소, 내용 검색')}<span class="m">${l.length}건</span></div>${table('au', [{ t: '시각', w: '190px', s: a => a[0], h: a => X(a[0]) }, { t: '사용자와 접속 주소', w: '240px', s: a => a[1], h: a => X(a[1]) }, { t: '내용', h: a => X(a[2]) }], l, '기록이 없습니다.')}</section></div>`;
  }
};
const need = card('점검에 필요한 것', '', `<div class="tw"><table><thead><tr><th style="width:190px">항목</th><th>조건</th></tr></thead><tbody><tr><td><b>네트워크</b></td><td>이 어플라이언스에서 vCenter와 NSX Manager의 TCP 443으로 접속할 수 있어야 합니다. vCenter의 TCP 636은 로그인 정책을 읽을 때만 사용합니다.</td></tr><tr><td><b>vCenter 계정</b></td><td>관리자 역할이면 모든 항목을 읽습니다. 권한이 부족해 읽지 못한 항목은 충족으로 세지 않고 미수집으로 표시합니다.</td></tr><tr><td><b>NSX 계정</b></td><td>읽기 전용(Auditor) 역할을 권장합니다.</td></tr><tr><td><b>관리 제품 계정</b></td><td>선택 사항입니다. 등록한 제품은 실제 버전과 설정을 직접 읽습니다. 등록하지 않은 제품은 vCenter에 배포할 때 기록된 버전으로 대조합니다. Operations for Logs는 TCP 9543, 나머지는 TCP 443을 사용합니다.</td></tr><tr><td><b>점검이 끝난 뒤</b></td><td>보고서를 전달했으면 환경을 삭제해 이 어플라이언스에 남은 점검 결과를 지웁니다.</td></tr></tbody></table></div>`);
/* 이력 그래프: 같은 단위(건수)인 세 계열만 그린다 */
function trend() {
  const S = [['설정 미충족', x => x.cnt.fail, 'var(--fail)'], ['미적용 보안 권고', x => x.vcnt.fail, 'var(--revf)'], ['KISA 미충족', x => x.kcnt.fail, 'var(--askf)']], W = 1100, Q = 210, l = 40, r = 190, top = 14, bt = 30, mx = Math.max(5, ...H.flatMap(x => S.map(s => s[1](x)))), u = [5, 10, 20, 25, 50, 100, 200].find(s => mx / s <= 5) || 500, M = Math.ceil(mx / u) * u;
  const x = i => l + (W - l - r) * i / (H.length - 1), y = v => top + (Q - top - bt) * (1 - v / M), e = S.map(s => y(s[1](H[H.length - 1]))), o = [0, 1, 2].sort((a, b) => e[a] - e[b]); for (let i = 1; i < 3; i++) if (e[o[i]] - e[o[i - 1]] < 17) e[o[i]] = e[o[i - 1]] + 17;
  let g = ''; for (let v = 0; v <= M; v += u) g += `<path d="M${l} ${y(v)}H${W - r}" stroke="var(--line2)"/><text x="${l - 8}" y="${y(v) + 4}" text-anchor="end">${v}</text>`;
  const sk = Math.ceil(H.length / 8);
  return `<svg viewBox="0 0 ${W} ${Q}" width="100%" role="img" aria-label="점검별 미충족 건수" style="font-size:12px;fill:var(--mut)">${g}${H.map((h, i) => (H.length - 1 - i) % sk ? '' : `<text x="${x(i)}" y="${Q - 8}" text-anchor="${i ? i === H.length - 1 ? 'end' : 'middle' : 'start'}">${h.at.slice(5, 10)}</text>`).join('')}${S.map((s, k) => `<path d="M${H.map((h, i) => x(i) + ' ' + y(s[1](h))).join('L')}" fill="none" stroke="${s[2]}" stroke-width="2"/>${H.map((h, i) => `<circle cx="${x(i)}" cy="${y(s[1](h))}" r="4" fill="${s[2]}" stroke="var(--card)" stroke-width="2"><title>${when(h.at)} ${s[0]} ${s[1](h)}</title></circle>`).join('')}<text x="${W - r + 12}" y="${e[k] + 4}" fill="var(--fg)">${s[0]} <tspan font-weight="600">${s[1](H[H.length - 1])}</tspan></text>`).join('')}</svg>`;
}

/* ── 오른쪽 상세 ── */
const sec = (t, b) => b ? `<section><h3>${t}</h3>${b}</section>` : '';
const cmpv = (a, b, n1 = '현재 상태', n2 = '권장값') => `<div class="cmpv"><div><span>${n1}</span><b>${a}</b></div><div><span>${n2}</span><b>${b}</b></div></div>`;
const tgt = (rows, h) => rows.length ? sec(`대상 ${rows.length}개`, `<div class="sc"><table><thead><tr><th>이름</th>${h ? '<th>결과</th><th>현재 값</th>' : ''}</tr></thead><tbody>${[...rows].sort((a, b) => rank(a[1]) - rank(b[1]) || a[0].localeCompare(b[0])).slice(0, 500).map(r => `<tr><td>${X(r[0])}</td>${h ? `<td>${st(r[1])}</td><td>${X(r[2])}</td>` : ''}</tr>`).join('')}</tbody></table></div>${rows.length > 500 ? '<div class="m">500개까지 표시합니다. 전체는 Excel에 있습니다.</div>' : ''}`) : '';
const link = (u, t) => `<a href="${X(u)}" target="_blank" rel="noopener">${X(t)}</a>`;
const DV = {
  i(id) {
    const i = D.items.find(x => x.id === id); if (!i) return; const ex = i.ans && i.ans.s === 'exc';
    return [`${st(i.status)}${ex ? ' ' + st('na', '예외로 기록') : ''}`, i.title, `${X(i.comp)} · ${X(i.area)}${i.prio ? ' · 중요도 ' + PR[i.prio] : ''}`, cmpv(X(i.value), X(i.want || '공식 기준값 없음')) + sec('확인하는 이유', X(i.why)) + sec('조치 방법', X(i.how) + (i.where && i.where !== 'N/A' ? `<div class="m" style="margin-top:5px">설정 위치: ${X(i.where)}</div>` : '')) + (i.cmd && i.status !== 'pass' ? sec('공식 조치 명령', `<div class="cp"><pre>${X(i.cmd)}</pre><button class="bt s" data-cp>복사</button></div>`) : '') + tgt(i.rows, i.scope === '호스트') +
      (i.status === 'fail' ? sec('예외 처리', `<div class="ex" data-q="${X(i.id)}"><input placeholder="바꿀 수 없는 이유" aria-label="예외 사유" value="${X(ex ? i.ans.note : '')}"><button class="bt g" data-an="exc">예외로 기록</button>${ex ? '<button class="bt t" data-an="">취소</button>' : ''}</div><div class="m" style="margin-top:6px">예외로 기록해도 미충족으로 세며 사유가 보고서에 함께 표시됩니다.</div>`) : '') +
      sec('기준 출처', i.origin === '공식' ? (i.base === '8.0' ? `Broadcom vSphere Security Configuration Guide 8, ${link(i.url8, i.id8)}` : `Broadcom VCF Security Configuration Guide 9.1, ${link(i.url, i.id)}`) + `<div class="m">${X(i.otitle)}</div>${i.base === '9.1+' ? '<div class="m">8.0 기준에는 없고 9.1 기준에 새로 들어간 통제입니다.</div>' : ''}` : '공식 기준값이 없어 자체로 정한 점검입니다.')];
  },
  v(n) {
    const v = D.vuln[+n]; if (!v) return;
    return [`${st(v.status, VN[v.status])} ${kev(v)}`, v.what, `${X(v.id)} · ${v.date} · ${X(v.comp)} ${X(v.n)}`, cmpv(X(v.cur), X(v.fix || '문서 참고'), '현재 버전', '수정 버전') + sec('심각도', `<span class="sv"><i class="${sev(v.cvss)[1]}"></i>${sev(v.cvss)[0]}</span> (CVSS ${v.cvss})`) + sec('취약점 번호', v.cves.map(X).join(', ')) + (v.kev.on ? sec('실제 악용', `${v.kev.cves.map(X).join(', ')}<div class="m">괄호는 미국 CISA의 실제 악용 목록에 오른 날짜입니다.${v.kev.ransom ? ' 랜섬웨어 공격에 쓰인 것으로 표시되어 있습니다.' : ''}</div>`) : '') + (v.id === 'VMSA-2026-0006' && v.kev.on ? sec('출처 차이', 'Broadcom 안내에는 악용 정보가 없지만 CISA는 실제 악용으로 등록했습니다. 더 위험한 쪽으로 판정했습니다.') : '') + sec('참고', X(v.note)) + tgt(v.vms.map(x => [x])) + sec('원문', link(v.url, 'Broadcom ' + v.id))];
  },
  a(id) {
    const a = D.advs.find(x => x.id === id); if (!a) return; const l = D.vuln.filter(v => v.id === id);
    return [`${st(a.s, RN[a.s])} ${kev(a)}`, a.what, `${X(a.id)} · ${a.date}`, sec('해당 제품', X(a.prods.join(', '))) + (a.s === 'na' ? sec('해당 없음으로 판정한 이유', X(a.r)) : '') + (l.length ? sec('이 환경의 제품', `<div class="sc"><table><thead><tr><th>제품</th><th>현재 버전</th><th>수정 버전</th><th>결과</th></tr></thead><tbody>${l.map(v => `<tr><td>${X(v.comp)}</td><td>${X(v.cur)}</td><td>${X(v.fix || '-')}</td><td>${st(v.status, VN[v.status])}</td></tr>`).join('')}</tbody></table></div>`) : '') + sec('원문', link(a.url, 'Broadcom ' + a.id))];
  },
  k(c) { const k = D.kisa.find(x => x.code === c); if (!k) return; return [st(k.s), `${k.code} ${k.title}`, `${X(k.group)} · 중요도 ${k.sev}`, cmpv(X(k.v), X(k.want), '현재 상태', '양호 기준') + sec('조치 방법', X(k.how)) + sec('참고', X(k.note)) + tgt(k.rows, true) + sec('기준 출처', link(D.basis.src.find(s => s.org.includes('인터넷') || s.name.includes('기반시설')).url, '주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드 2026판'))]; },
  o(id) {
    const a = assets().find(x => x.id === id); if (!a) return; const l = [...a.l].sort((x, y) => rank(x.s) - rank(y.s) || (x.i.prio || 'P1').localeCompare(y.i.prio || 'P1')), v = a.p ? D.vuln.filter(q => q.comp === a.p.comp && a.p.ver.startsWith(q.cur.split(' ')[0]) && q.status === 'fail') : [];
    return [a.fail || a.vf ? st('fail', `미충족 ${a.fail}개`) : st('pass', '미충족 없음'), a.n, `${a.k}${a.p ? ' · ' + X(a.p.comp) + ' ' + X(a.p.ver) : ''}`, (v.length ? sec(`미적용 보안 권고 ${uniq(v.map(x => x.id)).length}건`, `<div class="sc"><table><tbody>${v.map(q => `<tr class="x" data-d="v:${D.vuln.indexOf(q)}" tabindex="0"><td class="nw"><b>${X(q.id)}</b></td><td>${X(q.what)} ${kev(q)}</td><td class="nw">${X(q.fix)}</td></tr>`).join('')}</tbody></table></div>`) : '') + sec(`설정 ${l.length}개`, `<div class="sc" style="max-height:none"><table><thead><tr><th>결과</th><th>항목</th><th>현재 값</th></tr></thead><tbody>${l.map(x => `<tr class="x" data-d="i:${X(x.i.id)}" tabindex="0"><td>${st(x.s)}</td><td><b>${X(x.i.title)}</b></td><td>${X(x.v || '-')}</td></tr>`).join('')}</tbody></table></div>`)];
  },
  p(id) {
    const [c, vv] = id.split('|'), p = D.products.find(x => x.comp === c && (!vv || x.ver === vv)); if (!p) return; const l = D.vuln.filter(v => v.comp === c && p.ver.startsWith(v.cur.split(' ')[0]) && ['fail', 'review'].includes(v.status)).sort((x, y) => rank(x.status) - rank(y.status) || y.cvss - x.cvss);
    return [p.fail ? st('fail', `미적용 보안 권고 ${p.fail}건`) : p.review ? st('review', `확인 필요 ${p.review}건`) : st('pass', '미적용 없음'), c, `${p.n}대${p.end ? ' · 일반 지원 종료 ' + p.end : ''}`, cmpv(X(p.ver), p.fix ? X(p.fix) + ' 이상' : '올릴 필요 없음', '현재 버전', '올릴 버전') + (l.length ? sec('보안 권고', `<div class="sc"><table><thead><tr><th>결과</th><th>권고</th><th>내용</th><th>수정 버전</th></tr></thead><tbody>${l.map(v => `<tr class="x" data-d="v:${D.vuln.indexOf(v)}" tabindex="0"><td>${st(v.status, VN[v.status])}</td><td class="nw"><b>${X(v.id)}</b></td><td>${X(v.what)} ${kev(v)}</td><td class="nw">${X(v.fix || '-')}</td></tr>`).join('')}</tbody></table></div>`) : '') + (p.sn ? sec('보안 설정', `판정한 ${p.sn}개 가운데 ${p.sf}개 미충족. <button class="bt t s" data-go="items" data-co="${X(c)}">설정 보기</button>`) : '') + tgt(p.names.map(x => [x]))];
  }
};
function openDr(d) {
  const j = d.indexOf(':'), v = DV[d.slice(0, j)](d.slice(j + 1)); if (!v) return; DR = d; const e = $('dr'), y = e.dataset.d === d ? e.querySelector('.in')?.scrollTop : 0;
  e.dataset.d = d; e.innerHTML = `<header><div>${v[0]}<h2>${X(v[1])}</h2><div class="m">${v[2]}</div></div><button class="x0" data-x0 aria-label="닫기">${ic('no')}</button></header><div class="in"><div style="height:14px"></div>${v[3]}</div>`; e.hidden = false; e.querySelector('.in').scrollTop = y || 0;
  document.querySelectorAll('#body tr.on').forEach(t => t.classList.remove('on')); document.querySelectorAll('#body tr.x').forEach(t => t.dataset.d === d && t.classList.add('on'));
}
function closeDr() { DR = null; const e = $('dr'); e.hidden = true; e.innerHTML = ''; e.dataset.d = ''; document.querySelectorAll('#body tr.on').forEach(t => t.classList.remove('on')); }

/* ── 그리기 ── */
function draw() {
  const n = D ? { vuln: [D.vcnt.fail, 1], items: [D.cnt.fail, 1], kisa: [D.kcnt.fail, 1], ask: [D.open, 0] } : {}, e = env();
  $('nav').innerHTML = MENU.map(g => `<h3>${g[0]}</h3>` + g[1].map(([k, t, i]) => `<button data-t="${k}" class="${k === tab ? 'on' : ''}" title="${t}" ${k === tab ? 'aria-current="page"' : ''}>${ic(i)}<span>${t}</span>${n[k] && n[k][0] ? `<em class="${n[k][1] ? 'f' : ''}">${n[k][0]}</em>` : ''}</button>`).join('')).join('') + `<div class="ft"><p>장비의 설정을 읽기만 하며<br>변경하지 않습니다.</p><button class="cl" data-side aria-label="메뉴 접기와 펼치기">${ic('side')}</button></div>`;
  $('envb').innerHTML = `${ic('env')}<div><b>${X(e ? e.name : '등록한 환경 없음')}</b><span>${e ? X(e.vc) + (e.at ? ' · 점검 ' + when(e.at).slice(5) : ' · 점검 전') : '환경을 먼저 등록하십시오'}</span></div>${ic('dn')}`;
  const run = J.run ? `<section class="card" style="margin:20px 28px 0"><header>${'<h2>점검하고 있습니다</h2>'}<p>${X(J.msg)}</p><div class="rt"><button class="bt g" data-stop>${ic('stop')}중지</button></div></header><div class="steps">${J.steps.map((s, i) => `<div class="${i < J.no ? 'dn' : i === J.no ? 'now' : ''}">${i < J.no ? ic('ok') : i === J.no ? '<i class="spin"></i>' : '<u></u>'}${s}</div>`).join('')}</div></section>` : '';
  const no = J.run ? '' : `<div class="bd"><section class="card empty"><b style="display:block;font-size:17px;font-weight:500;color:var(--fg);margin-bottom:6px">점검 결과가 없습니다</b>점검을 실행하면 이 화면에 결과가 표시됩니다.<div style="margin-top:16px"><button class="bt" data-scan>${ic('play')}점검 실행</button></div></section></div>`;
  $('body').innerHTML = run + (tab === 'site' && !e ? V.env() : NODATA.includes(tab) ? V[tab]() : !e ? V.env() : D ? V[tab]() : no);
  $('go').innerHTML = J.run ? `<i class="spin"></i>점검 중` : `${ic('play')}점검 실행`; $('go').hidden = !e; $('go').disabled = !!J.run;
  $('stat').textContent = J.run ? `${J.no + 1} / ${J.steps.length} 단계` : ''; if (DR && D) openDr(DR);
}
let TT = 0; function toast(t) { const e = $('toast'); e.textContent = t; e.hidden = !t; clearTimeout(TT); TT = setTimeout(() => { e.hidden = true; }, 3500); }

/* ── 서버 ── */
const get = async u => { const r = await fetch(u); if (r.status === 401) gate(); return r; };
const post2 = async (u, b) => { const r = await fetch(u, { method: 'POST', headers: { 'X-Scan': '1', 'Content-Type': 'application/json' }, body: JSON.stringify(b || {}) }); if (r.status === 401 && u !== '/api/login') gate(); return r; }, post = (u, b) => post2(u + cur, b);
const err = async r => r.ok ? '' : ((await r.json()).msg || '처리하지 못했습니다.');
async function list(k) { L = await (await get('/api/envs')).json(); if (k && L.some(l => l.key === k)) cur = k; else if (!env()) cur = (L.find(l => l.done) || L[0] || { key: '' }).key; }
async function load() {
  phase = null; base = ''; closeDr(); clearTimeout(PT); J = {}; const k = cur; D = null; H = []; if (!k) { return draw(); }
  const r = await get('/api/result/' + k), h = await get('/api/history/' + k); if (cur !== k) return; D = r.ok ? await r.json() : null; H = h.ok ? await h.json() : []; draw(); poll();
}
async function poll() {
  clearTimeout(PT); const k = cur; if (!k) return; const r = await get('/api/job/' + k); if (!r.ok || cur !== k) return; const was = J.run, old = J.msg + J.no; J = await r.json();
  if (J.run) { if (!was || old !== J.msg + J.no) draw(); PT = setTimeout(poll, 1200); return; }
  if (was) { const m = J.msg, w = J.warn; await list(k); await load(); toast(m || (w ? '점검을 마쳤습니다. ' + w : '점검을 마쳤습니다.')); }
}
async function ans(id, s, note) { const r = await post('/api/answer/', { id, s, note }); if (!r.ok) return toast('저장하지 못했습니다.'); const f = D.form, y = scrollY; D = await r.json(); D.form = f; draw(); scrollTo(0, y); toast('저장했습니다.'); }

/* ── 누르기 ── */
document.addEventListener('click', async e => {
  const p = $('pop'); if (!p.hidden && !e.target.closest('#pop,#envb,#me')) p.hidden = true;
  if (e.target.closest('a,input,select,dialog') || !$('app').contains(e.target)) return; const b = e.target.closest('button,tr.x'); if (!b) return; const d = b.dataset;
  if ('x0' in d) return closeDr(); if ('t' in d) return go(d.t); if ('side' in d) return $('lay').classList.toggle('min');
  if ('scan' in d || b.id === 'go') return scanDlg(); if ('stop' in d) { toast('중지하는 중입니다.'); return post('/api/stop/'); }
  if ('vcf' in d) return vcfDlg(); if ('site' in d) return siteDlg(); if (d.open) { await list(d.open); go('home'); return load(); }
  if ('ev' in d) return envDlg(L.find(x => x.key === d.ev)); if (d.del) return delDlg(L.find(x => x.key === d.del));
  if ('ph' in d) { if (tab !== 'path') go('path'); phase = +d.ph; return draw(); }
  if (d.go) return go(d.go, { a: d.ar || '', c: d.co || '', s: d.fs || '' });
  if ('d' in d) return openDr(d.d);
  if (d.so) { const [i, c] = d.so.split(':'), o = SO[i]; SO[i] = o && o[0] === +c ? (o[1] > 0 ? [+c, -1] : null) : [+c, 1]; return draw(); }
  if ('cp' in d) { const t = b.previousElementSibling.textContent; try { await navigator.clipboard.writeText(t); } catch { const r = document.createRange(); r.selectNodeContents(b.previousElementSibling); getSelection().removeAllRanges(); getSelection().addRange(r); document.execCommand('copy'); } b.textContent = '복사됨'; setTimeout(() => { b.textContent = '복사'; }, 1500); return; }
  if ('sub' in d) { const s = d.sub; F = { q: '', s: '', a: '', c: '' }; closeDr(); sub = s; return draw(); }
  if ('f' in d) { F.s = d.f; return draw(); } if (d.s) { stage = +d.s; closeDr(); return draw(); }
  if ('an' in d) { const q = b.closest('[data-q]'), n = q.querySelector('input').value.trim(); if (d.an === 'exc' && !n) { q.querySelector('input').focus(); return toast('예외 사유를 입력하십시오.'); } return ans(q.dataset.q, d.an, d.an === '' && q.className === 'ex' ? '' : n); }
  if (d.rp) {
    const v = { kind: d.rp, lang: $('f-lang').value }; for (const k of ['customer', 'target', 'org', 'date']) v[k] = $('f-' + k).value.trim(); if (Object.values(v).some(x => !x)) { $('rm').textContent = '표지 내용을 모두 입력하십시오.'; return; }
    b.disabled = true; $('rm').textContent = '파일을 만드는 중입니다.'; const r = await post('/api/report/', v); b.disabled = false; if (!r.ok) { $('rm').textContent = await err(r); return; }
    const n = decodeURIComponent(r.headers.get('X-Name')), a = document.createElement('a'); a.href = URL.createObjectURL(await r.blob()); a.download = n; a.click(); D.form = v; $('rm').textContent = n + ' 파일을 다운로드했습니다.';
  }
});
document.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target.matches('tr.x')) { e.preventDefault(); e.target.click(); } if (e.key === 'Escape' && !$('dg').open) { if (!$('pop').hidden) $('pop').hidden = true; else if (DR) closeDr(); } });
const find2 = () => { draw(); const q = $('q'); q.focus(); q.setSelectionRange(F.q.length, F.q.length); };
$('body').addEventListener('input', e => { if (e.target.id === 'q') { F.q = e.target.value; if (!e.isComposing) find2(); } if (e.target.dataset.cv) $('c-' + e.target.dataset.cv).textContent = e.target.value || '-'; });
$('body').addEventListener('compositionend', e => { if (e.target.id === 'q') { F.q = e.target.value; find2(); } });
$('body').addEventListener('change', e => { const k = e.target.dataset.k; if (k) { F[k] = e.target.value; return draw(); } if (e.target.id === 'base') { base = e.target.value; return draw(); } const q = e.target.closest('.q'); if (q) ans(q.dataset.q, q.querySelector('.sg .on')?.dataset.an || '', e.target.value.trim()); });

/* ── 대화상자 ── */
function dlg(t, p, b, ok, fn, red) {
  const g = $('dg'); g.innerHTML = `<form><h2 id="dt">${t}</h2><p>${p}</p>${b}<div class="err" id="de" role="alert"></div><div class="act">${fn ? '<button type="button" class="bt t" id="dc">취소</button>' : ''}<button class="bt ${red ? 'r' : ''}" id="dk">${ok}</button></div></form>`; if (fn) $('dc').onclick = () => g.close();
  g.querySelector('form').onsubmit = async e => { e.preventDefault(); if (!fn) return g.close(); $('dk').disabled = true; $('de').textContent = ''; let m; try { m = await fn(); } catch { m = '서버에 연결하지 못했습니다.'; } if ($('dk')) $('dk').disabled = false; if (m) $('de').textContent = m; else if (m !== null) { g.close(); g.innerHTML = ''; } }; if (!g.open) g.showModal();
}
const fld = (id, n, v, a = '') => `<label for="${id}">${n}</label><input id="${id}" value="${X(v || '')}" maxlength="200" ${a}>`, fpt = s => s.toUpperCase().match(/../g).join(':');
const MK = { sddc: ['SDDC Manager', 'admin@local'], ops: ['VCF Operations(vROps)', 'admin'], logs: ['Operations for Logs(vRLI)', 'admin'], networks: ['Operations for Networks(vRNI)', 'admin@local'], vr: ['vSphere Replication', 'admin'], srm: ['Site Recovery Manager', 'admin'] };
const mgRow = m => `<div class="mg"><select aria-label="제품">${Object.entries(MK).map(([k, v]) => `<option value="${k}" ${k === m.k ? 'selected' : ''}>${v[0]}</option>`).join('')}</select><input aria-label="주소" placeholder="FQDN 또는 IP" value="${X(m.host || '')}" maxlength="200"><input aria-label="계정" placeholder="${MK[m.k][1]}" value="${X(m.user || '')}" maxlength="200" autocomplete="off"><button type="button" class="bt t s" data-mx aria-label="제품 빼기">${ic('no')}</button></div>`;
const mgBox = l => `<div class="mgs"><h3>관리 제품 <span class="m">선택 사항. 등록한 제품은 직접 접속해 버전과 설정을 읽습니다.</span></h3><div id="mgl">${l.map(mgRow).join('')}</div><button type="button" class="bt t s" id="mga">${ic('add')}제품 추가</button></div>`;
function mgWire() {
  const l = $('mgl'); $('mga').onclick = () => { const u = [...l.querySelectorAll('select')].map(s => s.value), k = Object.keys(MK).find(x => x !== 'sddc' && !u.includes(x)) || 'ops'; l.insertAdjacentHTML('beforeend', mgRow({ k })); l.lastChild.querySelector('input').focus(); };
  l.onclick = e => { const b = e.target.closest('[data-mx]'); if (b) b.parentNode.remove(); }; l.onchange = e => { if (e.target.tagName === 'SELECT') e.target.parentNode.querySelectorAll('input')[1].placeholder = MK[e.target.value][1]; };
}
const mgGet = () => [...$('mgl').children].map(r => ({ k: r.children[0].value, host: r.children[1].value.trim(), user: r.children[2].value.trim() }));
const mgPins = l => l.map(m => `<b>${MK[m.k][0]}</b> ${X(m.host)}<div class="fpr">${fpt(m.pin)}</div>`).join('');
const save = async r => { const n = decodeURIComponent(r.headers.get('X-Name')), a = document.createElement('a'); a.href = URL.createObjectURL(await r.blob()); a.download = n; a.click(); return n; };
function siteDlg() {
  const f = D && D.form || {}, n = L.filter(e => e.last && e.last.cnt).length;
  dlg('통합 보고서', `점검한 환경 ${n}개의 결과를 PDF 하나로 만듭니다. 환경별 근거와 조치 방법은 환경별 보고서에 있습니다.`, `<div class="form">${fld('g-customer', '고객사', f.customer, 'required')}${fld('g-target', '점검 대상', '', 'required placeholder="예: 전체 가상화 환경"')}${fld('g-org', '작성 기관', f.org, 'required')}${fld('g-date', '작성일', new Date().toLocaleDateString('sv'), 'type="date" required')}<label for="g-lang">보고서 언어</label><select id="g-lang"><option value="en" ${LG0 === 'en' ? 'selected' : ''}>English</option><option value="ko" ${LG0 === 'ko' ? 'selected' : ''}>한국어</option></select></div>`, 'PDF 만들기', async () => { const r = await post2('/api/sitereport', Object.fromEntries(['customer', 'target', 'org', 'date', 'lang'].map(k => [k, $('g-' + k).value.trim()]))); if (!r.ok) return err(r); toast(await save(r) + ' 파일을 다운로드했습니다.'); });
}
function vcfDlg() {
  const q = {};
  dlg('VCF 등록', 'SDDC Manager에서 도메인과 vCenter, NSX 주소를 찾아 환경으로 등록합니다. VCF 5.x와 9.x에서 사용합니다.', `<div class="form">${fld('v-name', 'VCF 이름', '', 'required placeholder="예: 서울 VCF"')}${fld('v-host', 'SDDC Manager 주소', '', 'required placeholder="FQDN 또는 IP"')}${fld('v-user', 'SDDC Manager 계정', '', 'required placeholder="administrator@vsphere.local" autocomplete="off"')}</div>`, '인증서 확인', async () => {
    q.grp = $('v-name').value.trim(); q.host = $('v-host').value.trim(); q.user = $('v-user').value.trim(); const r = await post2('/api/discover', q); if (!r.ok) return err(r); q.pin = (await r.json()).pin; vcf2(q); return null;
  });
}
function vcf2(q) {
  dlg('SDDC Manager 확인', '장비 관리자에게 받은 SHA-256 지문과 같으면 암호를 넣습니다. 암호는 도메인을 찾는 데만 쓰고 저장하지 않습니다.', `<b>SDDC Manager</b> ${X(q.host)}<div class="fpr">${fpt(q.pin)}</div><div class="form">${fld('v-pw', 'SDDC Manager 암호', '', 'type="password" required autocomplete="off"')}</div>`, '도메인 찾기', async () => { const r = await post2('/api/discover', { ...q, pw: $('v-pw').value }); if (!r.ok) return err(r); vcf3(q, await r.json()); return null; });
}
function vcf3(q, v) {
  const N = v.domains.map((d, i) => ({ d, i })).filter(x => x.d.vc.length);
  dlg('점검할 도메인', `SDDC Manager ${X(v.ver)}에서 도메인 ${v.domains.length}개를 찾았습니다. 점검할 도메인을 고르고 vCenter와 NSX 계정을 확인합니다.`, `<div class="dm">${N.map(({ d, i }) => `<div class="mg d" data-i="${i}"><label><input type="checkbox" checked><b>${X(d.name)}</b><span class="m">${d.type === 'MANAGEMENT' ? '관리 도메인' : '워크로드 도메인'}</span></label><div><label for="dv${i}">${X(d.vc[0].host)}<span class="m"> vCenter ${X(d.vc[0].ver)}</span></label><input id="dv${i}" value="${X(d.sso ? 'administrator@' + d.sso : '')}" maxlength="200" autocomplete="off">${d.nsx ? `<label for="dn${i}">${X(d.nsx)}<span class="m"> NSX ${X(d.nsxver)}</span></label><input id="dn${i}" value="admin" maxlength="200" autocomplete="off">` : ''}</div></div>`).join('')}</div>`, '인증서 확인', async () => {
    const O = [], mgd = N.find(x => x.d.type === 'MANAGEMENT') || N[0], P = N.filter(x => document.querySelector(`.mg.d[data-i="${x.i}"] input[type=checkbox]`).checked); if (!P.length) return '점검할 도메인을 하나 이상 고르십시오.'; const at = P.includes(mgd) ? mgd : P[0];
    for (const x of P) { const { d, i } = x, r = await post2('/api/peer', { name: q.grp + ' ' + d.name, grp: q.grp, vc: d.vc[0].host, user: $('dv' + i).value.trim(), nsx: d.nsx, nsxuser: d.nsx ? $('dn' + i).value.trim() : '', mg: x === at ? [{ k: 'sddc', host: q.host, user: q.user }] : [] }); if (!r.ok) return d.name + ': ' + await err(r); const z = await r.json(); z.mg.forEach(m => { m.pin = q.pin; }); O.push(z); }
    dlg('인증서 지문 확인', '장비 관리자에게 받은 SHA-256 지문과 같은지 확인합니다. 이후 지문이 바뀌면 암호를 보내지 않고 점검을 멈춥니다.', `<div class="dm">${O.map(p => `<b>vCenter</b> ${X(p.vc)}<div class="fpr">${fpt(p.pin)}</div>${p.nsx ? `<b>NSX Manager</b> ${X(p.nsx)}<div class="fpr">${fpt(p.nsxpin)}</div>` : ''}`).join('')}</div>`, `환경 ${O.length}개 저장`, async () => { let k = ''; for (const p of O) { const r = await post2('/api/env', p); if (!r.ok) return p.name + ': ' + await err(r); k = k || (await r.json()).key; } await list(k); tab = 'env'; history.pushState(null, '', '#env'); await load(); }); return null;
  });
}
function envDlg(e) {
  e = e || {}; const q = { grp: e.grp || '' };
  dlg(e.key ? '환경 수정' : '환경 등록', '주소를 넣으면 장비의 인증서를 먼저 확인합니다. 암호는 여기서 묻지 않습니다.', `<div class="form">${fld('e-name', '환경 이름', e.name, 'required placeholder="예: 운영 환경"')}${fld('e-vc', 'vCenter 주소', e.vc, 'required placeholder="FQDN 또는 IP"')}${fld('e-user', 'vCenter 계정', e.user, 'required placeholder="administrator@vsphere.local" autocomplete="off"')}${fld('e-nsx', 'NSX 주소', e.nsx, 'placeholder="NSX가 없으면 비워 둠"')}${fld('e-nsxuser', 'NSX 계정', e.nsxuser, 'placeholder="읽기 전용(Auditor) 권장" autocomplete="off"')}</div>${mgBox(e.mg || [])}`, '인증서 확인', async () => {
    q.mg = mgGet(); for (const k of ['name', 'vc', 'user', 'nsx', 'nsxuser']) q[k] = $('e-' + k).value.trim(); const r = await post2('/api/peer', q); if (!r.ok) return err(r); const p = await r.json();
    dlg('인증서 지문 확인', '장비 관리자에게 받은 SHA-256 지문과 같은지 확인합니다. 이후 지문이 바뀌면 암호를 보내지 않고 점검을 멈춥니다.', `<b>vCenter</b> ${X(p.vc)}<div class="fpr">${fpt(p.pin)}</div>${p.nsx ? `<b>NSX Manager</b> ${X(p.nsx)}<div class="fpr">${fpt(p.nsxpin)}</div>` : ''}${mgPins(p.mg)}${p.ldappin ? '' : '<p>vCenter의 TCP 636에 접속하지 못했습니다. 로그인 정책 항목은 미수집으로 표시됩니다.</p>'}`, '확인하고 저장', async () => { const r = await post2('/api/env', { ...p, key: e.key || '' }); if (!r.ok) return err(r); const k = (await r.json()).key; await list(k); if (!e.key) { tab = 'home'; history.pushState(null, '', '#home'); } await load(); }); return null;
  }); mgWire();
}
function delDlg(e) { dlg('환경 삭제', `<b>${X(e.name)}</b> 환경의 접속 정보, 점검 결과, 점검 이력, 고객 확인 답변을 삭제합니다. 되돌릴 수 없습니다. 다운로드한 보고서 파일은 삭제되지 않습니다.`, '', '삭제', async () => { const r = await post2('/api/delete/' + e.key); if (!r.ok) return err(r); if (cur === e.key) cur = ''; await list(); await load(); }, 1); }
function scanDlg() { const e = env(); dlg('점검 실행', `<b>${X(e.name)}</b> 환경의 설정을 읽습니다. 암호는 점검하는 동안만 메모리에 두고 저장하지 않습니다.`, `<div class="form">${fld('s-pw', 'vCenter 암호', '', 'type="password" required autocomplete="off"')}<span></span><span class="m">${X(e.user)}</span>${e.nsx ? fld('s-nsx', 'NSX 암호', '', 'type="password" required autocomplete="off"') + `<span></span><span class="m">${X(e.nsxuser)}</span>` : ''}${e.mg.map((m, i) => fld('s-m' + i, MK[m.k][0], '', 'type="password" autocomplete="off" placeholder="비우면 이 제품은 건너뜀"') + `<span></span><span class="m">${X(m.user)}, ${X(m.host)}</span>`).join('')}</div>`, '점검 시작', async () => { const r = await post('/api/scan/', { pw: $('s-pw').value, mgpw: Object.fromEntries(e.mg.map((m, i) => [i, $('s-m' + i).value])), nsxpw: e.nsx ? $('s-nsx').value : '' }); if (!r.ok) return err(r); closeDr(); poll(); }); }
function about() { const s = D ? D.basis.src : []; dlg('제품 정보', 'VMware 가상화 보안점검', `<div class="form" style="gap:8px 18px"><b>버전</b><span>${X(ver)}</span>${s.slice(0, 3).map(x => `<b>${X(x.name.split('(')[0].replace('Known Exploited Vulnerabilities Catalog', 'CISA 악용 목록').replace('VCF Security Configuration Guide 9.1', '보안 구성 가이드').replace('VMware Security Advisory', '보안 권고'))}</b><span>${X(x.ver)}</span>`).join('')}<b>오픈소스</b><span><a href="/oss" target="_blank">라이선스 고지</a></span></div><p class="m" style="margin-top:16px">이 도구는 Broadcom 기술 지원 엔지니어가 현장 보안점검을 돕기 위해 제공합니다. Broadcom 정식 제품이 아니며, 표준 지원 프로그램의 지원 대상이 아닙니다. 어떠한 보증도 없이 있는 그대로(AS IS) 제공됩니다.</p>`, '닫기'); }
function pwDlg() { dlg('관리자 암호 변경', '10자 이상이며 영문, 숫자, 특수문자를 모두 사용합니다. 변경하면 모든 접속이 로그아웃됩니다.', `<div class="form">${fld('p-o', '현재 암호', '', 'type="password" required autocomplete="current-password"')}${fld('p-n', '새 암호', '', 'type="password" required autocomplete="new-password"')}${fld('p-c', '새 암호 확인', '', 'type="password" required autocomplete="new-password"')}</div>`, '변경', async () => { if ($('p-n').value !== $('p-c').value) return '새 암호가 서로 다릅니다.'; const r = await post2('/api/password', { old: $('p-o').value, pw: $('p-n').value }); if (!r.ok) return err(r); gate(); }); }

/* ── 머리띠 메뉴 ── */
function pop(at, h, fn) { const p = $('pop'), r = at.getBoundingClientRect(); if (!p.hidden && p.at === at) { p.hidden = true; return; } p.at = at; p.innerHTML = h; p.hidden = false; p.style.top = r.bottom + 'px'; p.style.left = Math.min(r.left, innerWidth - p.offsetWidth - 8) + 'px'; p.onclick = e => { const b = e.target.closest('button'); if (b) { p.hidden = true; fn(b.dataset.p); } }; }
$('envb').onclick = e => { e.stopPropagation(); pop($('envb'), L.map(l => `<button data-p="${l.key}" class="${l.key === cur ? 'on' : ''}"><b>${X(l.name)}</b><span>${X(l.vc)}${l.at ? ' · 점검 ' + when(l.at) : ' · 점검 전'}</span></button>`).join('') + `${L.length ? '<hr>' : ''}<button data-p="+">환경 등록</button>`, k => { if (k === '+') return envDlg(); cur = k; load(); }); };
$('me').onclick = e => { e.stopPropagation(); pop($('me'), `<button data-p="pw">암호 변경</button><button data-p="ab">제품 정보</button><button data-p="lg">${LG0 === 'en' ? '한국어로 보기' : '영어로 보기'}</button><hr><button data-p="out">로그아웃</button>`, async k => { if (k === 'pw') pwDlg(); else if (k === 'ab') about(); else if (k === 'lg') lang(LG0 === 'en' ? 'ko' : 'en'); else { await post2('/api/logout'); gate(); } }); };
const paint = () => { $('theme').innerHTML = ic(document.documentElement.dataset.theme === 'dark' ? 'sun' : 'moon'); }; $('theme').onclick = () => { const t = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'; document.documentElement.dataset.theme = t; localStorage.setItem('theme', t); paint(); };

/* ── 로그인 ── */
const LG0 = document.documentElement.lang === 'ko' ? 'ko' : 'en';
const lang = v => { document.cookie = 'lang=' + v + '; Path=/; Max-Age=31536000; SameSite=Strict'; location.reload(); };
$('lang').value = LG0; $('lang').onchange = e => lang(e.target.value);
const feats = n => { $('lf4').innerHTML = [['bug', '보안 취약점 대조', '2020년 이후 발표된 VMware 보안 권고 #건과 미국 CISA의 실제 악용 목록을 현재 버전과 비교합니다.', n[0]], ['gear', '보안 설정 점검', 'Broadcom 공식 보안 기준과 KISA 가상화 장비 기준의 #개 항목을 확인합니다.', n[1] + n[2]], ['ok', '읽기 전용', '장비를 변경하지 않으며 장비 암호를 저장하지 않습니다. 인터넷 연결 없이 동작합니다.'], ['plan', '조치 계획과 보고서', '조치할 항목을 급한 순서로 정리하고 PDF 보고서와 Excel 조치 목록을 만듭니다.']].map(f => `<li>${ic(f[0])}<div><b>${f[1]}</b><p>${f[2].replace('#', f[3])}</p></div></li>`).join(''); };
async function gate() {
  const m = await (await fetch('/api/me')).json(); ver = m.ver; feats(m.n); $('ver').textContent = '버전 ' + m.ver; $('app').hidden = !m.ok; $('login').hidden = m.ok; $('pop').hidden = true; if ($('dg').open) $('dg').close(); clearTimeout(PT); paint(); $('me').innerHTML = ic('user') + '<span>admin</span>' + ic('dn');
  if (m.ok) { const t = location.hash.slice(1); tab = MENU.some(g => g[1].some(x => x[0] === t)) ? t : 'home'; reset(); await list(); return load(); }
  D = null; L = []; cur = ''; J = {}; $('body').innerHTML = ''; closeDr(); setup = m.setup; $('lp').textContent = setup ? '처음 접속했습니다. 관리자 아이디는 admin입니다. 사용할 암호를 정하십시오. 10자 이상이며 영문, 숫자, 특수문자를 모두 사용합니다.' : '취약점과 보안 설정을 점검하고 조치할 순서를 정리합니다.'; $('l2w').hidden = !setup; $('l0').value = setup ? 'admin' : ''; $('l0').readOnly = setup; $('l1').value = $('l2').value = ''; $('le').textContent = ''; $(setup ? 'l1' : 'l0').focus();
}
$('lf').onsubmit = async e => { e.preventDefault(); if (setup && $('l1').value !== $('l2').value) { $('le').textContent = '암호가 서로 다릅니다.'; return; } const r = await post2(setup ? '/api/setup' : '/api/login', { id: $('l0').value.trim(), pw: $('l1').value }); if (!r.ok) { $('le').textContent = await err(r); return; } $('l1').value = $('l2').value = ''; gate(); };
gate();
