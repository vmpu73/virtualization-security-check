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
  dn: '<path d="m7 10 5 5 5-5"/>', chat: '<path d="M4 5h16v11H10l-4.500 4v-4H4Z"/><path d="M8 9.500h8M8 12.500h5"/>', rt: '<path d="m10 7 5 5-5 5"/>', play: '<path d="M8 5.500v13l10-6.500Z"/>', stop: '<rect x="7" y="7" width="10" height="10"/>', find: '<circle cx="11" cy="11" r="6"/><path d="m20 20-4.500-4.500"/>', sun: '<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.600 5.600 7 7M17 17l1.400 1.400M18.400 5.600 17 7M7 17l-1.400 1.400"/>', moon: '<path d="M19 14.500A7.500 7.500 0 0 1 9.500 5a7.500 7.500 0 1 0 9.500 9.500Z"/>', user: '<circle cx="12" cy="8.500" r="3.500"/><path d="M5 20c.6-4 3.500-6 7-6s6.400 2 7 6"/>', add: '<path d="M12 5v14M5 12h14"/>', down: '<path d="M12 4v11M7.500 11l4.500 4.500L16.500 11M5 20h14"/>', up: '<path d="M12 16V5M7.500 9l4.500-4.500L16.500 9M5 20h14"/>', side: '<path d="m13 7-5 5 5 5M18 7l-5 5 5 5"/>', shield: '<path d="M12 3 20 6v6c0 5-3.500 7.700-8 9-4.500-1.300-8-4-8-9V6Z"/><path d="m8.500 12 2.500 2.500 4.500-5"/>'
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
  ['조치', [['plan', '조치 계획', 'plan'], ['boost', '보안 강화 제안', 'shield'], ['ask', '고객 확인', 'ask'], ['report', '보고서', 'doc']]],
  ['기준과 관리', [['basis', '점검 기준', 'book'], ['env', '점검 환경', 'env'], ['users', '사용자', 'user'], ['system', '시스템', 'up'], ['audit', '감사 기록', 'log']]]];
const NODATA = ['site', 'env', 'audit', 'users', 'system'];
let ME = {}, US = null, SY = null, MD = null;
/* 공격 시뮬레이션: 점검 결과로 계산한 공격 진행을 장면 위에서 움직여 보여 준다. 장비에는 아무것도 보내지 않는다 */
let SM = { k: '', n: 0, t: 0 };
const SMN = { ext: [86, 236, '공격자'], user: [268, 124, '업무망 단말과 계정'], web: [268, 348, '공개 웹 서비스'], vc: [470, 124, 'vCenter'], nsx: [470, 348, '네트워크(NSX)'], esx: [676, 236, 'ESX 호스트'], vm: [836, 110, '업무 VM'], data: [836, 362, 'VM 디스크'], bak: [1012, 124, '백업과 사본'], log: [1012, 348, '로그 서버'] };
const SMZ = [[20, 132, '외부'], [182, 172, '업무 영역'], [384, 172, '관리 영역'], [586, 336, '가상화 영역'], [952, 128, '보호 영역']];
const SMI = { ext: '<circle cx="0" cy="-5" r="6"/><path d="M-11 12c1-7 5-10 11-10s10 3 11 10"/><path d="M-4-6h8"/>', user: '<rect x="-13" y="-10" width="26" height="17" rx="2"/><path d="M-5 12h10M0 7v5"/>', web: '<circle r="12"/><path d="M-12 0h24M0-12c5 4 5 20 0 24M0-12c-5 4-5 20 0 24"/>', vc: '<rect x="-12" y="-12" width="24" height="24" rx="3"/><path d="M-12-4h24M-4-4v16"/>', nsx: '<circle cx="0" cy="-9" r="4"/><circle cx="-10" cy="9" r="4"/><circle cx="10" cy="9" r="4"/><path d="M-2-5.500-8 5.500M2-5.500 8 5.500M-6 9h12"/>', esx: '<rect x="-13" y="-12" width="26" height="10" rx="2"/><rect x="-13" y="2" width="26" height="10" rx="2"/><path d="M-8-7h.5M-8 7h.5"/>', vm: '<rect x="-12" y="-9" width="24" height="18" rx="2"/><path d="M-6 3l3-6 3 6 3-6 3 6"/>', data: '<ellipse cx="0" cy="-8" rx="12" ry="4.500"/><path d="M-12-8v16c0 2.500 5.400 4.500 12 4.500s12-2 12-4.500V-8M-12 0c0 2.500 5.400 4.500 12 4.500S12 2.500 12 0"/>', bak: '<path d="M-12-6 0-12 12-6v9c0 6-5 9-12 11-7-2-12-5-12-11Z"/><path d="M-5 0l4 4 7-7"/>', log: '<rect x="-10" y="-13" width="20" height="26" rx="2"/><path d="M-5-6h10M-5 0h10M-5 6h6"/>' };
const SMV = { open: ['fail', '끝까지 진행됨'], part: ['review', '진행될 수 있음'], block: ['pass', '중간에 차단됨'] };
function smPath(a, b, i) { const [x1, y1] = SMN[a], [x2, y2] = SMN[b]; if (a === b) return `M${x1 + 40} ${y1}a40 40 0 1 1-80 0a40 40 0 1 1 80 0`; const dx = x2 - x1, dy = y2 - y1, l = Math.hypot(dx, dy), k = (i % 2 ? -1 : 1) * Math.min(46, l * .16), mx = (x1 + x2) / 2 - dy / l * k, my = (y1 + y2) / 2 + dx / l * k, r = 37; return `M${(x1 + dx / l * r).toFixed(1)} ${(y1 + dy / l * r).toFixed(1)}Q${mx.toFixed(1)} ${my.toFixed(1)} ${(x2 - dx / l * r).toFixed(1)} ${(y2 - dy / l * r).toFixed(1)}`; }
function simHtml() {
  const M = D.sim, c = M.list.find(x => x.k === SM.k) || M.list[0], R = c.runs.find(x => x.n === SM.n) || c.runs[0], use = new Set(c.steps.flatMap(x => [x.a, x.b])); SM.k = c.k; SM.n = R.n;
  const sv = `<svg id="smv" viewBox="0 0 1100 470" role="img" aria-label="${X(c.t)} 공격 진행 장면"><defs><radialGradient id="smg" cx="50%" cy="38%" r="75%"><stop offset="0" stop-color="#16303d"/><stop offset="1" stop-color="#0b161c"/></radialGradient><pattern id="smd" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#ffffff" fill-opacity=".05"/></pattern><filter id="smf" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>` +
    `<rect width="1100" height="470" rx="6" fill="url(#smg)"/><rect width="1100" height="470" rx="6" fill="url(#smd)"/>` +
    SMZ.map(([x, w, t]) => `<rect x="${x}" y="34" width="${w}" height="416" rx="5" fill="#ffffff" fill-opacity=".025" stroke="#8fb4cc" stroke-opacity=".22" stroke-dasharray="3 5"/><text x="${x + w / 2}" y="24" class="smz">${t}</text>`).join('') +
    c.steps.map((x, i) => `<path class="sme" id="sme${i}" d="${smPath(x.a, x.b, i)}"/>`).join('') +
    Object.entries(SMN).map(([k, [x, y, t]]) => `<g class="smn ${use.has(k) ? '' : 'off'} ${k === 'ext' ? 'atk' : ''}" id="smn-${k}" transform="translate(${x} ${y})"><circle class="pl" r="34"/><rect class="bx" x="-30" y="-30" width="60" height="60" rx="11"/><g class="ic">${SMI[k]}</g><g class="bd2" transform="translate(22 -22)"><circle r="10"/><path class="b-x" d="M-4-4 4 4M4-4-4 4"/><path class="b-ok" d="M-4.500 0 -1 3.500 5-3.500"/><path class="b-pt" d="M0-4.500v5M0 4v.500"/></g><text y="50">${t}</text></g>`).join('') +
    `<g id="smt" style="display:none"><circle r="13" fill="#ff5d5d" fill-opacity=".25"/><circle r="6.500" fill="#ff6b6b" filter="url(#smf)"/></g><g id="smsh" style="display:none"><path d="M0-17 14-11v10c0 9-6 15-14 19-8-4-14-10-14-19v-10Z" fill="#1f9d6b" stroke="#bff3da" stroke-width="1.500" filter="url(#smf)"/><path d="M-6 0l4.500 4.500 8-9" fill="none" stroke="#fff" stroke-width="2.600" stroke-linecap="round" stroke-linejoin="round"/></g></svg>`;
  const ck = q => `<button class="smc" ${q.kind === 'item' ? `data-d="i:${X(q.id)}"` : q.kind === 'patch' ? 'data-go="vuln" data-fs="fail"' : 'data-go="ask"'}>${st(q.s === 'fail' && q.st && q.st <= R.n ? 'pass' : q.s, q.s === 'fail' && q.st && q.st <= R.n ? '조치 뒤 충족' : '')}<b>${X(q.t)}</b><span class="m">${X(q.v)}</span></button>`;
  return `<div class="smk">${M.list.map(x => `<button data-smk="${x.k}" class="${x.k === c.k ? 'on' : ''}" aria-pressed="${x.k === c.k}"><span class="m">${X(x.who)}</span><b>${X(x.t)}</b>${st(SMV[x.v][0], SMV[x.v][1])}</button>`).join('')}</div>` +
    `<section class="card smw"><header><h2>${X(c.t)}</h2><p>${X(c.d)}</p></header><div class="smb"><div class="sg" role="group" aria-label="조치 가정">${c.runs.map(x => `<button data-smn="${x.n}" class="${x.n === R.n ? 'on' : ''}" aria-pressed="${x.n === R.n}">${X(x.t)}</button>`).join('')}</div><span class="m">공격 목표: ${X(c.goal)}</span><span style="flex:1"></span><button class="bt g s" data-smr>${ic('play')}다시 재생</button></div>` +
    `<div class="smg"><div class="sms">${sv}</div><div class="smv" id="smvd" hidden></div><ol class="sml" id="sml">${c.steps.map((x, i) => `<li class="w" id="sml${i}"><div class="h"><em>${x.no}</em><b>${X(x.t)}</b><span class="smt" title="${X(x.tn)}">${X(x.tid)}</span><span class="r"></span></div><p>${X(x.d)}</p><div class="cks">${x.checks.length ? '<span class="m">이 단계를 막는 설정</span>' + x.checks.map(ck).join('') : '<span class="m">이 환경에서 읽은 값이 없습니다.</span>'}</div></li>`).join('')}</ol></div>` +
    `<div class="fn">공격 기법 번호는 MITRE ATT&CK의 기법 번호입니다. 단계마다 막는 설정이 모두 충족이면 차단, 모두 미충족이면 열려 있음, 섞여 있으면 일부 막음으로 계산합니다.<br>조치 뒤의 결과는 조치 계획의 해당 단계까지 적용했다고 가정한 값입니다. 고객 확인 항목은 답변한 뒤에 결과에 반영됩니다.</div></section>`;
}
async function simPlay() {
  const my = SM.t, M = D.sim, c = M.list.find(x => x.k === SM.k), R = c.runs.find(x => x.n === SM.n), tk = $('smt'), sh = $('smsh'), slow = !matchMedia('(prefers-reduced-motion: reduce)').matches, zz = ms => new Promise(r => setTimeout(r, slow ? ms : 0)), ok = () => my === SM.t && $('smv');
  const mark = (k, s) => { const n = $('smn-' + k); if (n) { n.classList.remove('s-fail', 's-review', 's-pass', 'now'); n.classList.add('s-' + s); } };
  const fly = (p, to, dur) => new Promise(r => { const L = p.getTotalLength(), t0 = performance.now(); p.style.strokeDasharray = L; const f = t => { if (!ok()) return r(); const k = dur ? Math.min(1, (t - t0) / dur) : 1, e = (1 - Math.cos(Math.PI * k)) / 2 * to, q = p.getPointAtLength(L * e); p.style.strokeDashoffset = L * (1 - e); tk.setAttribute('transform', `translate(${q.x} ${q.y})`); k < 1 ? requestAnimationFrame(f) : r(); }; requestAnimationFrame(f); });
  $('smn-ext').classList.add('s-fail'); await zz(500);
  for (let i = 0; i < c.steps.length; i++) {
    if (!ok()) return; const x = c.steps[i], s = R.s[i], p = $('sme' + i), li = $('sml' + i), cls = s === 'na' ? 'review' : s;
    li.classList.remove('w'); li.classList.add('now'); $('smn-' + x.b).classList.add('now'); p.classList.add('on', 'e-' + cls); tk.style.display = '';
    await fly(p, s === 'pass' ? .8 : 1, slow ? 1150 : 0); if (!ok()) return; tk.style.display = 'none'; li.classList.remove('now'); li.classList.add('d', 'r-' + cls); li.querySelector('.r').innerHTML = st(cls, PN[s]);
    if (s === 'pass') { const q = p.getPointAtLength(p.getTotalLength() * .8); sh.setAttribute('transform', `translate(${q.x} ${q.y})`); sh.style.display = ''; $('smn-' + x.b).classList.remove('now'); mark(x.b, 'pass'); break; }
    mark(x.b, cls); await zz(650);
  }
  if (!ok()) return; const v = $('smvd'), last = c.steps[c.steps.length - 1];
  v.className = 'smv v-' + R.v; v.hidden = false;
  v.innerHTML = `<b>${R.v === 'block' ? `${R.stop + 1}단계에서 차단됩니다` : R.v === 'open' ? '공격이 마지막 단계까지 진행됩니다' : '공격이 마지막 단계까지 진행될 수 있습니다'}</b><span>${R.v === 'block' ? X(c.steps[R.stop].t) + ' 단계를 막는 설정이 모두 충족 상태입니다.' : R.v === 'open' ? '모든 단계에 막는 설정이 없습니다. ' + X(last.t) + '까지 이어집니다.' : '일부 단계는 막는 설정이 일부만 적용되어 있어 조건에 따라 통과됩니다.'}</span>` + (R.v !== 'block' && c.fix !== null && c.fix > R.n ? `<button class="bt s" data-smn="${c.fix}">${c.fix}단계 조치 뒤의 결과 보기</button>` : R.v !== 'block' ? '<button class="bt s" data-go="boost" data-gs="sol">제품별 제안 보기</button>' : R.n ? '<button class="bt g s" data-go="plan">조치 계획 보기</button>' : '');
}
/* 주소에 화면, 검색 조건, 열어 둔 상세 항목을 담는다. 주소를 그대로 전달하거나 뒤로 가기로 돌아올 수 있다 */
const hp = () => { const [t, q] = location.hash.slice(1).split('?'), u = new URLSearchParams(q || ''); return { t, has: !!q, F: { q: u.get('q') || '', s: u.get('s') || '', a: u.get('a') || '', c: u.get('c') || '' }, sub: u.get('sub') || '', d: u.get('d') || '' }; };
const hs = () => { const u = new URLSearchParams(); for (const k of ['q', 's', 'a', 'c']) if (F[k]) u.set(k, F[k]); if (sub) u.set('sub', sub); if (DR) u.set('d', DR); const q = u.toString(); return '#' + tab + (q ? '?' + q : ''); };
function go(t, f) { reset(); Object.assign(F, f || {}); tab = t; if (location.hash !== hs()) history.pushState(null, '', hs()); if (t === 'audit') AU = null; if (t === 'users') US = null; if (t === 'system') SY = null; draw(); scrollTo(0, 0); }
addEventListener('popstate', () => { const h = hp(), t = h.t, same = t === tab, y = scrollY; reset(); tab = MENU.some(g => g[1].some(m => m[0] === t)) ? t : 'home'; Object.assign(F, h.F); sub = h.sub; draw(); if (h.d && D) { try { openDr(h.d, 1); } catch { } } if (same) return scrollTo(0, y);  scrollTo(0, 0); });

/* ── 공통 조각 ── */
const head = (t, p, act = '', tb = '') => `<div class="ph ${tb ? 'tb' : ''}"><div><h1>${t}</h1><p>${p}</p></div>${act ? `<div class="act">${act}</div>` : ''}</div>${tb}`;
const tabs = (l, on) => `<div class="tabs" role="tablist">${l.map(([k, n, c]) => `<button role="tab" data-sub="${k}" class="${k === on ? 'on' : ''}" aria-selected="${k === on}">${n}${c !== undefined ? `<small>${c}</small>` : ''}</button>`).join('')}</div>`;
const card = (t, p, body, rt = '') => `<section class="card"><header><h2>${t}</h2>${p ? `<p>${p}</p>` : ''}${rt ? `<div class="rt">${rt}</div>` : ''}</header>${body}</section>`;
const find = ph => `<label class="sr">${ic('find')}<input type="search" id="q" placeholder="${ph}" aria-label="검색" value="${X(F.q)}"></label>`;
const pick = (k, all, l) => `<select class="sel" data-k="${k}" aria-label="${all}"><option value="">${all}</option>${l.map(c => `<option ${c === F[k] ? 'selected' : ''}>${X(c)}</option>`).join('')}</select>`;
const seg = l => `<div class="sg" role="group" aria-label="결과 거르기">${l.map(([k, n, c]) => `<button data-f="${k}" class="${F.s === k ? 'on' : ''}" aria-pressed="${F.s === k}">${n}<b>${c}</b></button>`).join('')}</div>`;
/* 표: 열마다 {t 제목, h 내용, s 정렬값, w 너비, c 클래스}. 제목을 누르면 정렬한다 */
const NOCSV = new Set(['rf', 'en', 'prod', 'bc', 'us']);      /* 설명용 표와 계정 표에는 내려받기를 두지 않는다 */
function table(id, cols, rows, none, open) {
  const so = SO[id]; if (so) { const f = cols[so[0]].s; rows = [...rows].sort((a, b) => { const x = f(a), y = f(b); return (typeof x === 'number' ? x - y : String(x).localeCompare(String(y), 'ko', { numeric: true })) * so[1]; }); }
  return `<div class="tw">${rows.length && !NOCSV.has(id) ? `<div class="tt"><button class="tdl" data-csv title="이 표를 CSV 파일로 내려받기" aria-label="이 표를 CSV 파일로 내려받기">${ic('down')}CSV</button></div>` : ''}<table><thead><tr>${cols.map((c, i) => `<th class="${c.c || ''}" ${c.w ? `style="width:${c.w}"` : ''} ${so && so[0] === i ? `aria-sort="${so[1] > 0 ? 'ascending' : 'descending'}"` : ''}>${c.s ? `<button data-so="${id}:${i}">${c.t}</button>` : c.t}</th>`).join('')}</tr></thead><tbody>${rows.map(r => { const o = open && open(r); return `<tr ${o ? `class="x ${DR === o ? 'on' : ''}" data-d="${X(o)}" tabindex="0"` : ''}>${cols.map(c => `<td class="${c.c || ''}">${c.h(r)}</td>`).join('')}</tr>`; }).join('') || `<tr><td colspan="${cols.length}" class="empty">${none || '조건에 맞는 항목이 없습니다.'}</td></tr>`}</tbody></table></div>`;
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
    return head('종합 현황', `vCenter ${X(D.version)} · ESX ${D.hosts}대 · VM ${D.vms}대${D.nsx ? ' · NSX' : ''}. 마지막 점검 ${when(D.at)}`, `<button class="bt g" data-go="report">${ic('doc')}보고서 만들기</button>`) + `<div class="bd">${baseOld()}
    <section class="card vd ${cls}">${ic(cls === 'ok' ? 'shield' : 'bug')}<div><b>${v.kev ? '실제 공격에 쓰인 취약점이 남아 있습니다. 보안 패치를 가장 먼저 적용해야 합니다.' : v.fail ? '적용하지 않은 보안 패치가 있습니다.' : c.fail ? '미적용 보안 권고는 없습니다. 보안 설정을 보완해야 합니다.' : '확인한 범위에서 미충족 항목이 없습니다.'}</b><p>${v.kev ? `미적용 보안 권고 ${v.fail}건 가운데 ${v.kev}건은 미국 CISA가 실제 악용을 확인했습니다. ` : ''}${o ? `공격 시나리오 ${D.path.length}단계 가운데 ${o}단계는 막는 설정이 없습니다.` : ''}</p></div><button class="bt" data-go="plan">조치 계획</button></section>
    ${scoreView()}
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
      <section class="card wr">${table('si', [{ t: '환경', s: e => (e.grp || '~') + e.name, h: e => `<b>${X(e.name)}</b>${e.grp ? `<div class="m">${X(e.grp)}</div>` : ''}` }, { t: 'vCenter 버전', s: e => e.last.version || '', h: e => X(e.last.version || '-') }, { t: 'ESX', c: 'num', h: e => e.last.hosts ?? '-' }, { t: 'VM', c: 'num', h: e => e.last.vms ?? '-' }, { t: '보안 점수', c: 'num', s: e => e.last.score ? e.last.score.s : -1, h: e => e.last.score ? `<b class="g${e.last.score.g}">${n1(e.last.score.s)}</b> <span class="m">${e.last.score.g}</span>` : '-' }, { t: '미적용 보안 권고', c: 'num', s: e => e.last.vcnt ? e.last.vcnt.fail : -1, h: e => e.last.vcnt ? `<b>${e.last.vcnt.fail}</b>` : '-' }, { t: '설정 미충족', c: 'num', s: e => e.last.cnt ? e.last.cnt.fail : -1, h: e => e.last.cnt ? e.last.cnt.fail : '-' }, { t: '설정 충족률', c: 'num', h: e => e.last.cnt ? P2(e.last.cnt) : '-' }, { t: 'KISA 미충족', c: 'num', h: e => e.last.kcnt ? e.last.kcnt.fail : '-' }, { t: '마지막 점검', s: e => e.at, h: e => e.at ? when(e.at) : '점검 전' }, { t: '', w: '90px', c: 'num', h: e => `<button class="bt t s" data-open="${e.key}">열기</button>` }], L)}</section></div>`.replace(/<tr>(?=(?:(?!<\/tr>).)*data-open="([^"]+)")/gs, '<tr class="x" data-open="$1" tabindex="0">');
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
      b = (n > 1 ? card('미충족 변화', '조치한 뒤 다시 점검하면 줄어드는지 확인합니다.', `<figure class="p pfig" style="margin:0">${trend()}<button class="tdl" data-fgd title="이 그림을 PNG 파일로 내려받기" aria-label="이 그림을 PNG 파일로 내려받기">${ic('down')}PNG</button></figure>`) : '<div class="card empty">점검을 한 번 더 하면 두 결과의 차이를 보여 줍니다. 조치가 끝난 뒤 다시 점검하십시오.</div>') + c +
        card('점검 목록', '최근 20번까지 보관합니다.'+(n > 1 ? ' 줄을 누르면 그 점검을 기준으로 최근 점검과 달라진 항목을 보여 줍니다.' : ''), table('hs', [{ t: '점검 시각', s: x => x.at, h: x => `<b>${when(x.at)}</b>` }, { t: 'vCenter 버전', h: x => X(x.version) }, { t: 'ESX', c: 'num', h: x => x.hosts }, { t: 'VM', c: 'num', h: x => x.vms }, { t: '보안 점수', c: 'num', h: x => x.score ? `<b class="g${x.score.g}">${n1(x.score.s)}</b> <span class="m">${x.score.g}</span>` : '-' }, { t: '미적용 보안 권고', c: 'num', h: x => x.vcnt.fail }, { t: '설정 미충족', c: 'num', h: x => x.cnt.fail }, { t: '설정 충족률', c: 'num', h: x => pct(x.cnt.pass, x.cnt.pass + x.cnt.fail) + '%' }, { t: 'KISA 미충족', c: 'num', h: x => x.kcnt.fail }], [...H].reverse(), '', x => x !== N && 'b:' + x.at));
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
    const M = D.sim, PT2 = tabs([['', '공격 시뮬레이션', M ? M.n : 0], ['chain', '단계별 점검', D.path.length]], sub === 'chain' ? 'chain' : '');
    if (M && M.n && sub !== 'chain') return head('공격 시나리오', '점검에서 읽은 설정값으로 공격이 어느 단계까지 진행되는지 계산해 보여 줍니다. 장비에는 아무것도 보내지 않으며 실제 공격은 하지 않습니다.', '', PT2) + `<div class="bd">${simHtml()}</div>`;
    if (phase === null) phase = Math.max(0, D.path.findIndex(p => p.s === 'fail')); const p = D.path[phase];
    return head('공격 시나리오', '관리자 계정 탈취에서 전체 암호화까지 이어지는 대표적인 공격을 7단계로 나누어 단계마다 막는 설정을 확인합니다. 설정값으로 판정하며 실제 공격은 하지 않습니다.', '', M && M.n ? PT2 : '') + `<div class="bd"><section class="card">${chain(phase)}</section>${card(`${phase + 1}단계. ${X(p.t)}`, X(p.d), table('pc', [{ t: '결과', w: '118px', h: c => st(c.s) }, { t: '이 단계를 막는 설정', h: c => `<b>${X(c.t)}</b>` }, { t: '현재 상태', w: '50%', h: c => X(c.v) }], p.checks, '이 환경에서 읽은 값이 없습니다. 고객 확인에서 답변합니다.', c => D.items.some(i => i.id === c.id) ? 'i:' + c.id : '') + (p.note ? `<div class="fn">${X(p.note)}</div>` : ''), st(p.s === 'na' ? 'ask' : p.s, PN[p.s]))}</div>`;
  },
  asset() {
    const A = assets(), G = ['ESX 호스트', 'VM', 'NSX', '클러스터와 네트워크'], g = sub || G[0], b = A.filter(a => a.k === g && hit(F.q, a.n)).sort((x, y) => y.fail + y.vf - x.fail - x.vf || x.n.localeCompare(y.n)), h = g === G[0];
    return head('대상별 보기', '장비나 VM 하나에 걸린 문제를 모아서 봅니다. 담당자별로 조치를 나눌 때 사용합니다.', '', tabs(G.map(k => [k, k, A.filter(a => a.k === k).length]), g)) + `<div class="bd"><section class="card"><div class="fl">${find('이름 검색')}<span class="m">문제가 하나라도 있거나 값을 읽은 대상 ${b.length}개</span></div>` +
      table('as' + g, [{ t: '이름', s: a => a.n, h: a => `<b>${X(a.n)}</b>` }, ...(h ? [{ t: '버전', w: '190px', s: a => a.p ? a.p.ver : '', h: a => X(a.p ? a.p.ver : '-') }, { t: '미적용 보안 권고', w: '150px', c: 'num', s: a => a.vf, h: a => a.vf ? st('fail', a.vf + '건') : '0' }] : []), { t: '설정 미충족', w: '130px', c: 'num', s: a => a.fail, h: a => a.fail ? st('fail', a.fail + '개') : '0' }, { t: '확인 필요', w: '120px', c: 'num', s: a => a.review, h: a => a.review || 0 }, ...(h ? [{ t: '충족', w: '100px', c: 'num', s: a => a.pass, h: a => a.pass }] : []), { t: '주요 항목', w: '34%', h: a => X(a.l.filter(x => x.s === 'fail').sort((x, y) => (x.i.prio || 'P1').localeCompare(y.i.prio || 'P1')).slice(0, 3).map(x => x.i.title).join(', ') || '-') }], b, '', a => 'o:' + a.id) + '</section></div>';
  },
  plan() {
    const I = D.items.filter(i => i.stage === stage).sort((a, b) => (a.prio || 'P1').localeCompare(b.prio || 'P1')), n = k => k === 1 ? D.patch.length : D.items.filter(i => i.stage === k).length, s = D.stage[stage - 1];
    return head('조치 계획', '급하고 업무 영향이 적은 것부터 4단계로 나눴습니다. 기간은 제안이며 업무 일정에 맞춰 조정합니다. 이 제품은 조치를 실행하지 않습니다.', `<button class="bt g" data-go="report">보고서 화면에서 조치 목록 Excel 만들기</button>`) + `<div class="bd"><div class="stg">${D.stage.map((x, i) => `<button class="${stage === i + 1 ? 'on' : ''}" data-s="${i + 1}" aria-pressed="${stage === i + 1}"><span>${x.no} · ${x.when}</span><b>${x.t}</b><span>${i ? '설정' : '제품'} ${n(i + 1)}개</span></button>`).join('')}</div>` +
      card(s.t, X(s.d), stage > 1 ? items('pl' + stage, I, '이 단계에서 할 조치가 없습니다.') : table('pt', [{ t: '제품', h: p => `<b>${X(p.comp)}</b> <span class="m">${p.n}대</span>` }, { t: '현재 버전', h: p => X(p.ver) }, { t: '올릴 버전', h: p => `<b>${X(p.fix)}</b> 이상` }, { t: '해결되는 보안 권고', h: p => (p.fail ? `미적용 ${p.fail}건` : `확인 필요 ${p.review}건`) + (p.kev ? ` <span class="st s-kev">${ic('fire')}실제 악용 ${p.kev}건</span>` : '') }], D.patch, '적용할 패치가 없습니다.', p => 'p:' + p.comp + '|' + p.ver)) +
      (stage === 1 && D.bridge.length ? card('패치 전까지 쓸 수 있는 수단', '제품 소개 자료의 조건으로 판정했습니다. 도입 전에 공식 문서로 다시 확인합니다.', table('br', [{ t: '수단', w: '28%', h: b => `<b>${X(b.t)}</b>` }, { t: '조건과 현재 상태', h: b => b.need.map(q => `<div style="margin-bottom:6px">${st(q[1])} ${X(q[0])} <span class="m">${X(q[2])}</span></div>`).join('') }, { t: '유의 사항', w: '34%', h: b => X(b.note) }], D.bridge)) : '') + '</div>';
  },
  boost() {
    const O = D.boost, G = D.figs || {}, B = D.propose, W = { use: 'pass', go: 'ask', chk: 'review', up: 'na' }, bd = b => `<span class="st s-${W[b.s]}">${ic({ use: 'ok', go: 'play', chk: 'ex', up: 'dash' }[b.s])}${X(b.st)}</span>`;
    const cs = (s, n) => `<span class="cs cs-${s}">${X(n)}</span>`, SO2 = ['on', 'part', 'ready', 'prep', 'lic', 'unk', 'na'], nm = k => (O.caps.find(c => c.s === k) || {}).st || '', fg = (k, cap) => `<figure class="fg">${G[k] || ''}<figcaption>${cap}${G[k] ? `<button class="tdl" data-fgd title="이 그림을 PNG 파일로 내려받기" aria-label="이 그림을 PNG 파일로 내려받기">${ic('down')}PNG</button>` : ''}</figcaption></figure>`;
    const mt = c => `<div class="mt">${SO2.map(k => c[k] ? `<i class="cs-${k}" style="flex:${c[k]}" title="${X(nm(k))} ${c[k]}"></i>` : '').join('')}</div>`;
    const SL = D.offer || [], T = [['', '개요'], ['sol', '제품별 제안', SL.length], ['pqc', '양자내성암호 준비', (D.pqc || {}).todo || 0], ['cfg', '권장 구성', O.bps.length], ['cap', '기능 목록', O.n], ['road', '진행 순서', B.length], ['poc', '실행 계획', D.engage.plans.length]], h = head('보안 강화 제안', '점검에서 나온 문제를 고치는 데 그치지 않고, 공격을 더 어렵게 만드는 권장 구성입니다. 점검 결과의 충족, 미충족 개수에는 포함하지 않습니다.', `<button class="bt g" data-go="report">${ic('doc')}보고서 만들기</button>`, tabs(T, sub.split(':')[0]));
    const capCols = [{ t: '번호', w: '64px', s: c => c.bp + String(c.n).padStart(2, '0'), h: c => `<b>${c.bp}-${c.n}</b>` }, { t: '기능', w: '22%', s: c => c.t, h: c => `<b>${X(c.t)}</b><div class="m">${X(c.ver)}</div>` }, { t: '하는 일', h: c => X(c.what) }, { t: '라이선스', w: '112px', s: c => c.lt, h: c => X(c.lt) }, { t: '이 환경의 상태', w: '26%', s: c => SO2.indexOf(c.s), h: c => `${cs(c.s, c.st)}<div class="m" style="margin-top:4px">${X(c.ev)}</div>` }];
    let b = '';
    if (sub.startsWith('cfg')) {
      const id = sub.split(':')[1] || 'A', p = O.bps.find(x => x.id === id), l = O.caps.filter(c => c.bp === id), ms = B.filter(x => p.m.includes(x.id));
      b = `<div class="bps">${O.bps.map(x => `<button data-sub="cfg:${x.id}" class="${x.id === id ? 'on' : ''}" aria-pressed="${x.id === id}"><em>${x.id}</em><b>${X(x.t)}</b>${mt(x.cnt)}</button>`).join('')}</div>` +
        card(`${p.id}. ${X(p.t)}`, X(p.lead), fg(id, '번호는 아래 표의 기능 번호이며, 번호의 색은 이 환경의 적용 상태입니다.')) +
        card('이 구성의 기능', '줄을 누르면 근거와 공식 문서를 볼 수 있습니다.', table('cp', capCols, l, '', c => 'c:' + c.id)) +
        (ms.length ? card('실행할 강화 방안', '이 구성을 실제로 진행할 때의 실행 단위입니다.', table('cm', [{ t: 'No', w: '56px', h: x => x.no }, { t: '강화 방안', h: x => `<b>${X(x.t)}</b><div class="m">${X(x.what)}</div>` }, { t: '제안 시기', w: '110px', h: x => x.wt }, { t: '라이선스', w: '130px', h: x => X(x.lt) }, { t: '적용 판단', w: '150px', h: x => bd(x) }], ms, '', x => 'm:' + x.id)) : '');
    } else if (sub === 'pqc') {
      const Q = D.pqc || { rows: [], cnt: {}, steps: [], src: [] }, pc = { ready: 'pass', part: 'review', todo: 'fail', wait: 'ask', na: 'na' };
      b = `<div class="pqh"><div class="pqi">${ic('shield')}</div><div><h2>양자컴퓨터에 대비한 암호 전환</h2><p>${X(Q.why || '')}</p></div></div>
        <div class="son pqn">${[['ready', '적용'], ['part', '일부 적용'], ['todo', '조치 가능'], ['wait', '제품 지원 대기']].map(([k, n]) => `<div class="k-${pc[k]}"><b>${Q.cnt[k] || 0}</b><span>${n}</span></div>`).join('')}</div>
        ${card('암호 사용 현황과 전환 준비', '읽어 온 TLS 설정과 인증서로 만든 목록입니다.', table('pq', [{ t: '영역', w: '130px', h: x => X(x.area) }, { t: '대상', w: '22%', h: x => `<b>${X(x.what)}</b>` }, { t: '현재', w: '24%', h: x => X(x.now) + (x.rows.length ? `<details class="pqd"><summary>대상 ${x.rows.length}개 보기</summary>${x.rows.slice(0, 50).map(q => `<div>${X(q)}</div>`).join('')}</details>` : '') }, { t: '준비 상태', w: '128px', h: x => `<span class="pqs ${x.st}">${X(x.stn)}</span>` }, { t: '지금 할 일', h: x => X(x.todo) + (x.link ? ` <button class="lk" data-d="${x.link}">점검 항목 보기</button>` : '') }], Q.rows, '읽어 온 TLS 설정이 없습니다. vCenter와 Avi Controller를 등록하고 점검하면 표시됩니다.'))}
        ${card('전환 순서', '', `<div class="stp so4">${Q.steps.map(([t, x]) => `<div><b>${X(t)}</b><p>${X(x)}</p></div>`).join('')}</div>`)}
        ${card('근거 문서', '', `<ul class="sl">${Q.src.map(([t, u]) => `<li>${X(t)} — <span class="mono">${X(u)}</span></li>`).join('')}</ul><p class="mut">제품별 지원 범위는 Broadcom 공개 문서에 있는 내용만 적었습니다. vCenter와 ESX의 양자내성 키 교환처럼 공개 문서에 없는 기능은 제품 지원 대기로 표시합니다.</p>`)}`;
    } else if (sub.startsWith('sol')) {
      const s = SL.find(x => x.k === sub.split(':')[1]) || SL[0], ul = l => `<ul class="sl">${l.map(q => `<li>${X(q)}</li>`).join('')}</ul>`, pcs = s && O.caps.filter(c => s.caps.some(q => q.id === c.id));
      b = !s ? '<div class="empty">제안할 제품이 없습니다.</div>' : `<div class="bps sol">${SL.map(x => `<button data-sub="sol:${x.k}" class="${x.k === s.k ? 'on' : ''}" aria-pressed="${x.k === s.k}"><span class="m">${X(x.prod)}</span><b>${X(x.t)}</b><span class="cs cs-${x.use ? 'on' : x.pri ? 'lic' : 'unk'}">${x.use ? '사용 중' : x.pri ? '우선 제안' : '검토 제안'}</span></button>`).join('')}</div>` +
        card(`${X(s.t)}`, X(s.prod), `<div class="sow"><p>${X(s.why)}</p><div class="son"><div><b>${s.cov.length}</b><span>방어가 더해지는 공격 단계</span></div><div><b>${s.on} / ${s.n}</b><span>이 제품의 기능 중 사용 중</span></div><div><b>${s.nev}</b><span>이 환경에서 확인된 근거</span></div><div><b>${s.wk ? s.wk + '주' : '-'}</b><span>검증(PoC) 기간</span></div></div></div>`, s.plan ? `<button class="bt g s" data-d="e:${s.plan}">검증 계획 보기</button>` : '') +
        (s.ev.length ? card('이 환경에서 확인된 근거', '이 제품이 필요한 이유를 점검 결과에서 가져왔습니다.', `<div class="soe">${s.ev.map(q => `<div>${st(q.s)} <b>${X(q.t)}</b> <span class="m">${X(q.v)}</span></div>`).join('')}</div>`) : '') +
        card('도입하면 달라지는 것', '공격 단계마다 지금의 방어 상태와, 이 제품을 도입한 뒤 더해지는 방어 기능입니다.', fg(({ ha: '1', dfw: '2', atp: '3', avi: '4', rec: '5' })[s.k], '') + table('sg', [{ t: '지금', w: '50%', h: x => X(x.a) }, { t: '도입한 뒤', h: x => `<b>${X(x.b)}</b>` }], s.gain) +
          (s.fsc.length ? `<p class="m sop">관련된 금융권 점검 구분: ${s.fsc.map(f => `<button class="lk" data-d="f:${X(f.no)}">${X(f.t)} (${f.score === null ? '-' : f.score + '%'})</button>`).join(' ')}</p>` : '')) +
        card('도입 과정', '검증에서 시작해 결과 확인까지의 순서입니다. 기간과 범위는 워크숍에서 확정합니다.', `<div class="stp so4"><div><em>1</em><b>검증(PoC)</b><small>${s.wk ? s.wk + '주' : '기간 협의'}</small>${s.scope ? `<p>${X(s.scope)}</p>` : ''}<span class="m">성공 기준</span>${ul(s.crit)}</div><div><em>2</em><b>구축</b><small>구성요소 설치와 연결</small>${ul(s.build)}</div><div><em>3</em><b>적용 확대</b><small>관찰에서 차단으로</small>${ul(s.roll)}</div><div><em>4</em><b>결과 확인</b><small>도입 효과의 측정</small>${ul(s.kpi)}</div></div>`) +
        card('결과를 확인하는 곳', '도입한 뒤 보안이 강화되었는지 확인하는 화면과 지표입니다.', table('sw', [{ t: '확인 위치', w: '34%', h: x => `<b>${X(x.w)}</b>` }, { t: '확인하는 내용', h: x => X(x.m) }], s.see) + `<p class="m sop">${X(s.re)}</p>`) +
        card('이 제품의 기능과 이 환경의 상태', '줄을 누르면 근거와 공식 문서를 볼 수 있습니다.', table('sc', capCols, pcs, '', c => 'c:' + c.id)) +
        card('전제 조건과 유의 사항', '', `<div class="sow">${ul(s.need)}<p>${X(s.note)}</p><p class="m">제품 기능과 화면 이름은 Broadcom 공개 문서를 따랐습니다. <a href="${X(s.src)}" target="_blank" rel="noopener">공식 문서</a></p></div>`);
    } else if (sub === 'cap') {
      const l = O.caps.filter(c => (!F.c || c.bp + '. ' + O.bps.find(x => x.id === c.bp).t === F.c) && (!F.a || c.lt === F.a) && (!F.s || c.s === F.s) && hit(F.q, c.t, c.what, c.ev));
      b = `<section class="card"><div class="fl">${find('기능 이름, 내용 검색')}${pick('c', '전체 권장 구성', O.bps.map(x => x.id + '. ' + x.t))}${pick('a', '전체 라이선스', uniq(O.caps.map(c => c.lt)))}${seg([['', '전체', O.n], ...SO2.filter(k => O.cnt[k]).map(k => [k, nm(k), O.cnt[k]])])}</div>${table('ca', capCols, l, '조건에 맞는 기능이 없습니다.', c => 'c:' + c.id)}</section>`;
    } else if (sub === 'poc') {
      const E = D.engage;
      b = card('도입 검토 절차', '점검 결과를 조치와 도입으로 연결하는 순서입니다. 기간은 제안이며 워크숍에서 확정합니다.', `<div class="stp">${E.steps.map(x => `<div><em>${x.no}</em><b>${X(x.t)}</b><small>${X(x.when)}</small><p>${X(x.what)}</p><span class="m">결과물: ${X(x.out)}</span></div>`).join('')}</div>`) +
        card('검증(PoC) 계획', '이 환경에서 확인된 미충족 근거가 많은 순서입니다. 줄을 누르면 목적, 성공 기준, 준비 사항을 볼 수 있습니다.', table('pc', [{ t: 'No', w: '56px', s: x => x.no, h: x => x.no }, { t: '검증 과제', s: x => x.t, h: x => `<b>${X(x.t)}</b><div class="m">${X(x.goal)}</div>` }, { t: '제품', w: '20%', s: x => x.prod, h: x => X(x.prod) }, { t: '기간', w: '76px', s: x => x.wk, h: x => `${x.wk}주` }, { t: '관련 영역의 준수율', w: '18%', h: x => x.dom.map(d => `<div>${X(d.t)} ${spc(d.score)}</div>`).join('') }, { t: '확인된 근거', w: '96px', s: x => x.nev, h: x => x.nev }, { t: '구분', w: '104px', s: x => x.pri ? 0 : 1, h: x => `<span class="cs cs-${x.pri ? 'on' : 'unk'}">${x.pri ? '우선 과제' : '검토 과제'}</span>` }], E.plans, '검증할 과제가 없습니다.', x => 'e:' + x.k)) +
        card('전문 서비스', '점검 결과의 해석, 설계, 구축을 전문 인력이 수행해야 하는 경우입니다. 범위와 조건은 Broadcom 담당자와 협의합니다.', table('sv', [{ t: '서비스', w: '24%', h: x => `<b>${X(x.t)}</b>` }, { t: '필요한 경우', h: x => X(x.who) }, { t: '진행 단계', w: '24%', h: x => X(x.steps) }, { t: '기간', w: '90px', h: x => X(x.time) }, { t: '결과물', w: '22%', h: x => X(x.out) }], E.svc));
    } else if (sub === 'road') {
      b = card('진행 순서', '권장 구성을 실행 단위인 강화 방안으로 나누고 시기별로 배치했습니다. 기간은 제안이며 업무 일정에 맞춰 조정합니다.', fg('R', '왼쪽 막대의 색은 라이선스 구분입니다.')) +
        card('강화 방안', '줄을 누르면 근거, 먼저 갖출 조건, 진행 방법을 볼 수 있습니다.', table('rm', [{ t: 'No', w: '56px', s: x => x.no, h: x => x.no }, { t: '강화 방안', s: x => x.t, h: x => `<b>${X(x.t)}</b><div class="m">${X(x.what)}</div>` }, { t: '영역', w: '120px', s: x => x.area, h: x => X(x.area) }, { t: '제안 시기', w: '104px', s: x => x.when, h: x => x.wt }, { t: '라이선스', w: '130px', s: x => x.lt, h: x => X(x.lt) }, { t: '적용 판단', w: '150px', s: x => x.s, h: x => bd(x) }], B, '', x => 'm:' + x.id));
    } else {
      const u = O.cnt.on + O.cnt.part;
      b = `<div class="g4">${[[u, '사용 중인 기능', '사용 중이거나 일부 사용', 'on'], [O.cnt.ready, '바로 쓸 수 있는 기능', '현재 버전과 라이선스로 적용 가능', 'ready'], [O.cnt.prep, '준비가 필요한 기능', '버전이나 하드웨어 조건을 먼저 갖춤', 'prep'], [O.cnt.lic, '별도 라이선스 기능', '추가 제품이나 서비스가 필요', 'lic']].map(([n, t, d, k]) => `<button class="kc" data-sub="cap" data-fs2="${k}"><h2>${t} ${ic('rt')}</h2><div class="big">${n}<small> / ${O.n}</small></div><div class="m">${d}</div></button>`).join('')}</div>` +
        (SL.length ? card('제품별 제안', '별도 라이선스 제품을 도입했을 때 달라지는 것과 도입 과정입니다. 줄을 누르면 제품별 제안이 열립니다.', `<div class="zl sol">${SL.map(x => `<button data-sub="sol:${x.k}"><b>${x.no}. ${X(x.t)} <span class="m">${X(x.prod)}</span></b><span class="m">${x.use ? '모든 기능을 사용 중입니다.' : `방어가 더해지는 공격 단계 ${x.cov.length}개 · 확인된 근거 ${x.nev}건`}</span></button>`).join('')}</div>`) : '') +
        card('전체 방어 구성', '권장 구성 6가지가 어디를 지키는지, 지금 얼마나 적용되어 있는지 보여 줍니다.', fg('O', '막대는 구성마다 기능의 적용 상태 분포입니다.')) +
        `<div class="bpg">${O.bps.map(x => `<button data-sub="cfg:${x.id}"><header><em>${x.id}</em><b>${X(x.t)}</b>${ic('rt')}</header><p>${X(x.lead)}</p>${mt(x.cnt)}<div class="bpn"><span>사용 중 ${x.cnt.on + x.cnt.part} / ${x.n}</span><span>바로 사용 가능 ${x.cnt.ready}</span></div></button>`).join('')}</div>` +
        card('공격 단계별 방어', '공격 7단계마다 지금의 상태와, 그 단계를 막는 권장 구성입니다.', fg('K', ''));
    }
    return h + `<div class="bd">${b}<p class="m">지원 버전과 라이선스는 2026년 12월 기준 Broadcom 공개 문서를 따랐습니다. 도입 전에 계약 내용과 버전을 다시 확인합니다.</p></div>`;
  },
  ask() {
    const q = [...D.items.filter(i => i.auto || ['ask', 'review', 'unread'].includes(i.status)).map(i => ({ id: i.id, g: i.comp, t: i.title, w: i.why, v: i.seen || (i.status === 'review' ? i.value : ''), want: i.want, loc: i.where, a: i.ans })), ...D.kisa.filter(k => k.open).map(k => ({ id: k.code, g: '국내 기준(KISA)', t: k.code + ' ' + k.title, w: k.note, v: k.seen || k.v, want: k.want, loc: '', a: k.ans })), ...D.checklist.filter(c => c.open).map(c => ({ id: c.id, g: '운영 절차 자가 점검', t: c.t, w: c.area, v: c.s === 'review' ? c.v : '', want: '', loc: '', a: c.ans }))];
    const dn = q.filter(x => x.a && x.a.s).length, b = q.filter(x => (!F.c || x.g === F.c) && hit(F.q, x.t, x.id) && (!F.s || (F.s === 'done') === !!(x.a && x.a.s)));
    return head('고객 확인', '장비에서 읽을 수 없거나 용도를 알아야 판정할 수 있는 항목입니다. 담당자와 답을 고르면 바로 저장되고 결과와 보고서에 반영됩니다.') + `<div class="bd"><section class="card"><header><h2>답변 ${dn} / ${q.length}</h2><div class="pg" style="flex:1"><i style="width:${pct(dn, q.length)}%"></i></div><span class="m">${pct(dn, q.length)}%</span><button class="bt s" data-qdl title="화면에 보이는 질문과 답변을 CSV 파일로 내려받기">${ic('down')}질문 목록 내려받기</button><button class="bt g s" data-qup title="내려받은 CSV 파일에 답변과 메모를 채워 올리기">답변 파일 올리기</button><input type="file" id="qupf" accept=".csv,text/csv" hidden></header><div class="fl">${find('항목 검색')}${pick('c', '전체 구분', uniq(q.map(x => x.g)))}${seg([['', '전체', q.length], ['wait', '답변 대기', q.length - dn], ['done', '답변 완료', dn]])}</div>` +
      (uniq(b.map(x => x.g)).map(g => `<div class="gh">${X(g)}</div>` + b.filter(x => x.g === g).map(x => `<div class="q" data-q="${X(x.id)}"><div><b>${X(x.t)}</b><div class="m">${X(x.w)}</div></div><div>${x.v ? `<div>점검에서 읽은 값: ${X(x.v)}</div>` : ''}${x.want ? `<div>권장: ${X(x.want)}</div>` : ''}${x.loc && x.loc !== 'N/A' ? `<div class="m">확인 위치: ${X(x.loc)}</div>` : ''}</div><div><div class="sg" role="group" aria-label="답변">${[['pass', '충족'], ['fail', '미충족'], ['na', '해당 없음'], ['', '미정']].map(([k, n]) => `<button data-an="${k}" class="${((x.a && x.a.s) || '') === k ? 'on' : ''}" aria-pressed="${((x.a && x.a.s) || '') === k}">${n}</button>`).join('')}</div><textarea rows="1" placeholder="메모 (근거, 담당자, 예정일)" aria-label="메모">${X(x.a && x.a.note)}</textarea></div></div>`).join('')).join('') || '<div class="empty">조건에 맞는 항목이 없습니다.</div>') + '</section></div>';
  },
  report() {
    const f = D.form || {}, d = new Date(), t = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
    const R = [['customer', '고객사'], ['target', '점검 대상'], ['org', '작성 기관'], ['date', '작성일']];
    return head('보고서', '점검 결과를 고객에게 전달할 파일로 만듭니다. 화면과 같은 값을 사용하며 고객 확인 답변도 함께 들어갑니다.') + `<div class="bd">${D.open ? `<section class="card vd wa">${ic('ask')}<div><b>답변하지 않은 확인 항목이 ${D.open}건 있습니다.</b><p>지금 만들면 표지에 중간본으로 표시되고 남은 항목은 8장에 목록으로 들어갑니다.</p></div><button class="bt g" data-go="ask" data-fs="wait">답변하기</button></section>` : ''}
    <div class="g2">${card('표지 내용', '', `<div class="p"><div class="form">${R.map(([k, n]) => `<label for="f-${k}">${n}</label><input id="f-${k}" data-cv="${k}" ${k === 'date' ? 'type="date"' : ''} maxlength="80" value="${X(k === 'date' ? t : f[k] || '')}">`).join('')}<label for="f-lang">보고서 언어</label><select id="f-lang"><option value="en" ${LG0 === 'en' ? 'selected' : ''}>English</option><option value="ko" ${LG0 === 'ko' ? 'selected' : ''}>한국어</option></select>${stySel('f-style', f.style)}</div></div>
      ${table('rf', [{ t: '파일', w: '210px', h: r => `<b>${r[0]}</b><div class="m">${r[1]}</div>` }, { t: '들어가는 내용', h: r => r[2] }, { t: '', w: '130px', h: r => `<button class="bt" data-rp="${r[3]}">${ic('down')}만들기</button>` }], [['PDF 보고서', '의사 결정자와 담당자용', '결과 요약, 점검 개요, 보안 취약점, 보안 설정, 국내 기준, 공격 시나리오, 조치 계획, 확인이 필요한 항목. 부록에 통제 전체 결과와 권고 전체 대조 결과', 'pdf'], ['조치 목록 Excel', '조치 담당자용', `조치 목록(명령, 담당자, 목표일, 진행 상태), 고칠 대상 목록, 보안 취약점, 고객 확인 답변 칸, 국내 기준 25개, 통제 ${D.official + D.own}개, 권고 ${D.vcnt.total}건`, 'xlsx']])}<div class="fn" id="rm" role="status">두 파일에는 장비 이름, 버전, 미적용 취약점이 들어 있습니다. 고객이 정한 보안 경로로만 전달합니다.</div>`)}
    ${card('표지 미리 보기', '', `<div class="p"><div class="cv sty-${f.style || 'navy'}" id="cvp"><span class="m">${D.open ? '중간본' : '최종본'}</span><b>VMware 가상화<br>보안점검 보고서</b><span id="c-target" style="font-size:13px">${X(f.target || '점검 대상')}</span><dl><dt>고객사</dt><dd id="c-customer">${X(f.customer || '-')}</dd><dt>점검일</dt><dd>${D.at.slice(0, 10)}</dd><dt>작성일</dt><dd id="c-date">${t}</dd><dt>작성</dt><dd id="c-org">${X(f.org || '-')}</dd></dl></div></div>`)}</div></div>`;
  },
  basis() {
    const B = D.basis, T = [['', '기준 자료', B.src.length], ['ctl', '보안 통제', D.items.length], ['adv', '보안 권고', D.advs.length], ['rule', '판정 방법과 한계']], h = head('점검 기준', '무엇을 근거로 점검했고 무엇을 점검하지 못했는지 보여 줍니다.', '', tabs(T, sub)); let b;
    if (sub === 'ctl') { const l = D.items.filter(i => (!F.c || i.comp === F.c) && hit(F.q, i.id, i.title, i.otitle)); b = `<section class="card"><div class="fl">${find('통제 번호, 항목 이름 검색')}${pick('c', '전체 제품', uniq(D.items.map(i => i.comp)))}<span class="m">${l.length}개</span></div>` + table('bc', [{ t: '통제 번호', w: '24%', s: i => i.no, h: i => `<span class="mono">${X(i.no)}</span>` }, { t: '점검 항목', s: i => i.title, h: i => `<b>${X(i.title)}</b><div class="m">${X(i.otitle)}</div>` }, { t: '권장값', w: '22%', h: i => X(i.want || '자체 기준') }, { t: '중요도', w: '90px', s: i => i.prio || 'P9', h: i => PR[i.prio] || '-' }, { t: '출처', w: '80px', s: i => i.origin, h: i => i.origin }, { t: '결과', w: '118px', s: i => rank(i.status), h: i => st(i.status) }], l, '', i => 'i:' + i.id) + '</section>'; }
    else if (sub === 'adv') { const l = D.advs.filter(a => hit(F.q, a.id, a.what, a.prods.join(' ')) && (!F.s || a.s === F.s)); b = `<section class="card"><div class="fl">${find('권고 번호, 제품, 내용 검색')}${seg([['', '전체', D.advs.length], ...['fail', 'review', 'pass', 'na'].map(k => [k, RN[k], D.advs.filter(a => a.s === k).length])])}</div>` + table('ba', [{ t: '권고 번호', w: '150px', s: a => a.id, h: a => `<b class="nw">${X(a.id)}</b>` }, { t: '발표일', w: '110px', s: a => a.date, h: a => a.date }, { t: '내용', h: a => `${X(a.what)} ${kev(a)}` }, { t: '제품', w: '24%', h: a => X(a.prods.join(', ')) }, { t: '이번 결과', w: '150px', s: a => rank(a.s), h: a => st(a.s, RN[a.s]) + (a.s === 'na' ? `<div class="m">${X(a.r)}</div>` : '') }], l, '', a => 'a:' + a.id) + '</section>'; }
    else if (sub === 'rule') b = `<div class="g2 e">${card('결과 구분', '', table('ru', [{ t: '결과', w: '120px', h: r => st(r[0], r[1]) }, { t: '뜻', h: r => X(r[2]) }], B.rule))}${card('점검하지 못한 것과 한계', '', `<div class="p"><ul>${B.limits.map(x => `<li>${X(x)}</li>`).join('')}</ul></div>`)}</div>`;
    else b = baseCard() + card('기준 자료', '판정에 사용한 원문과 판입니다. 장비에서 읽은 값은 이 자료와만 비교합니다.', table('sr', [{ t: '자료', w: '30%', h: s => s.url ? `<a href="${X(s.url)}" target="_blank" rel="noopener">${X(s.name)}</a>` : `<b>${X(s.name)}</b>` }, { t: '발행', w: '150px', h: s => X(s.org) }, { t: '사용한 내용', h: s => X(s.what) }, { t: '판', w: '160px', h: s => X(s.ver) }], B.src));
    return h + `<div class="bd">${b}</div>`;
  },
  env() {
    if (!L.length) return head('점검 환경', '점검할 vCenter와 NSX Manager를 등록합니다.') + `<div class="bd">${card('시작하기', '', `<div class="st3"><div>${ic('env')}<b>1. 환경 등록</b>vCenter와 NSX Manager 주소를 넣고 인증서 지문을 확인합니다. 장비 암호는 저장하지 않습니다.</div><div>${ic('play')}<b>2. 점검 실행</b>점검할 때만 암호를 입력합니다. 설정을 읽기만 하며 장비를 변경하지 않습니다.</div><div>${ic('doc')}<b>3. 확인과 보고서</b>담당자 확인 항목에 답하고 PDF 보고서와 조치 목록 Excel을 만듭니다.</div></div><div class="p" style="padding-top:0"><button class="bt g" data-vcf>${ic('add')}VCF 등록</button> <button class="bt" data-ev="">${ic('add')}환경 등록</button></div>`)}${need}</div>`;
    return head('점검 환경', '점검할 vCenter와 NSX Manager를 등록합니다. 장비 암호는 저장하지 않으며 점검할 때마다 입력합니다.', `<button class="bt g" data-vcf>${ic('add')}VCF 등록</button><button class="bt" data-ev="">${ic('add')}환경 등록</button>`) + `<div class="bd"><section class="card">${table('en', [{ t: '환경 이름', s: e => e.name, h: e => `<b>${X(e.name)}</b>${e.grp ? `<div class="m">${X(e.grp)}</div>` : ''}` }, { t: 'vCenter', h: e => `${X(e.vc)}<div class="m">${X(e.user)}</div>` }, { t: 'NSX Manager', h: e => e.nsx ? `${X(e.nsx)}<div class="m">${X(e.nsxuser)}</div>` : '<span class="m">등록하지 않음</span>' }, { t: '관리 제품', h: e => e.mg.length ? e.mg.map(m => `<div>${X(MK[m.k][0])} <span class="m">${X(m.host)}</span></div>`).join('') : '<span class="m">등록하지 않음</span>' }, { t: '마지막 점검', s: e => e.at || '', h: e => e.at ? when(e.at) : e.done ? '완료' : '점검 전' }, { t: '', w: '150px', c: 'num nw', h: e => `<button class="bt t s" data-ev="${e.key}">수정</button><button class="bt t s" data-del="${e.key}">삭제</button>` }], L)}</section>${need}</div>`;
  },
  system() {
    if (!ME.admin) return head('시스템', '관리자만 볼 수 있습니다.');
    if (!SY) { Promise.all([get('/api/upgrade').then(r => r.json()), get('/api/model').then(r => r.json())]).then(a => { SY = a[0]; MD = a[1]; if (tab === 'system') draw(); }); return head('시스템', '불러오는 중입니다.'); }
    const l = SY.last, st = SY.pending || (l && l.ok === null) ? '<span class="t ask">적용 중</span>' : !l ? '<span class="m">기록 없음</span>' : l.ok ? `<span class="t pass">완료</span> ${X(l.frm)} → ${X(l.to)} <span class="m">${X(l.at)}</span>` : `<span class="t fail">실패</span> ${X(l.msg)} <span class="m">${X(l.at)}</span>`;
    return head('시스템', '제품 버전, 점검 기준, AI Assistant 모델을 관리합니다. 모두 파일을 올리는 방식이며 인터넷 연결은 필요 없습니다.') + `<div class="bd">${card('제품 업그레이드', '프로그램을 새 버전으로 바꿉니다. 등록한 환경, 점검 결과, 계정은 그대로 남습니다.', `<div class="bs"><dl><dt>현재 버전</dt><dd><b>${X(SY.ver)}</b></dd><dt>마지막 업그레이드</dt><dd>${st}</dd></dl><div class="ba"><button class="bt s" data-up="1" ${SY.can ? '' : 'disabled'}>${ic('up')}업그레이드 파일 올리기</button><input type="file" id="upf" accept=".vup" hidden></div></div><div class="fn">${SY.can ? '업그레이드 파일(.vup)은 제품을 받은 곳에서 함께 제공합니다. 적용하는 동안 서비스가 1분쯤 멈추고, 새 버전이 시작되지 않으면 이전 버전으로 되돌립니다. 운영체제 보안 패치는 새 OVA로 제공합니다.' : '이 실행 환경에서는 제품 업그레이드를 할 수 없습니다. 어플라이언스에서만 할 수 있습니다.'}</div>`)}${baseCard()}${aiCard()}</div>`;
  },
  users() {
    if (!ME.admin) return head('사용자', '관리자만 볼 수 있습니다.');
    if (!US) { get('/api/users').then(r => r.json()).then(a => { US = a; if (tab === 'users') draw(); }); return head('사용자', '불러오는 중입니다.'); }
    const b = (k, u, t) => `<button class="bt t s" data-ua="${k}" data-un="${X(u.name)}">${t}</button>`;
    return head('사용자', '기본 계정은 관리자(admin) 하나입니다. 필요할 때만 로컬 사용자를 추가합니다. 모든 계정은 암호와 인증 앱의 코드로 로그인합니다.', `<button class="bt" data-ua="add">${ic('add')}사용자 추가</button>`) + `<div class="bd"><section class="card">${table('us', [{ t: '아이디', s: u => u.name, h: u => `<b>${X(u.name)}</b>` }, { t: '역할', w: '200px', h: u => u.admin ? '관리자' : '점검 담당자' }, { t: '2단계 인증', w: '150px', h: u => !ME.mfa ? '<span class="m">사용 안 함</span>' : u.mfa ? st('pass', '등록됨') : st('ask', '등록 전') }, { t: '상태', w: '150px', h: u => u.off ? st('na', '사용 중지') : u.must ? st('ask', '암호 변경 전') : st('pass', '사용 중') }, { t: '마지막 로그인', w: '180px', s: u => u.last, h: u => u.last ? X(u.last) : '<span class="m">없음</span>' }, { t: '', w: '380px', c: 'num nw', h: u => u.admin ? '<span class="m">오른쪽 위 계정 메뉴에서 변경</span>' : b('pw', u, '암호 초기화') + b('mfa', u, '2단계 인증 초기화') + b(u.off ? 'on' : 'off', u, u.off ? '사용 재개' : '사용 중지') + b('del', u, '삭제') }], US, '')}</section><p class="m">점검 담당자는 환경 등록, 점검 실행, 보고서 작성을 할 수 있고 사용자 관리는 할 수 없습니다. 관리자가 휴대폰을 잃은 경우에는 어플라이언스 콘솔에서 2단계 인증을 초기화합니다. 방법은 사용 설명서에 있습니다.</p></div>`;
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
const n1 = n => String(Math.round(n * 10) / 10), scc = s => s == null ? 'sx' : s >= 90 ? 'sg' : s >= 60 ? 'sw' : 'sb';
const sbar = s => `<div class="sbr"><i class="${scc(s)}" style="width:${s || 0}%"></i><u></u></div>`, spc = s => `<b class="spc ${scc(s)}">${s == null ? '-' : Math.round(s) + '%'}</b>`;
function gauge(S) {
  const r = 52, c = 2 * Math.PI * r, a = c * Math.min(100, S.score) / 100, t = (S.target * 3.6 - 90) * Math.PI / 180, q = (d, f) => (70 + d * f(t)).toFixed(1);
  return `<svg class="gauge g${S.grade}" viewBox="0 0 140 140" role="img" aria-label="보안 점수 ${n1(S.score)}"><circle cx="70" cy="70" r="52" stroke="var(--track)"/><circle class="v" cx="70" cy="70" r="52" stroke-dasharray="${a.toFixed(1)} ${(c - a).toFixed(1)}" transform="rotate(-90 70 70)"/><line x1="${q(44, Math.cos)}" y1="${q(44, Math.sin)}" x2="${q(61, Math.cos)}" y2="${q(61, Math.sin)}"/><text x="70" y="69" font-size="30" font-weight="600">${n1(S.score)}</text><text x="70" y="87" font-size="10" class="u">/ 100</text></svg>`;
}
function scoreView() {
  const S = D.score; if (!S) return ''; const p = S.pc, v = D.vcnt;
  const kc = [['p0', '최우선 미충족', p.P0.fail, `즉시 조치 · 판정 ${p.P0.n}`], ['p1', '권장 미충족', p.P1.fail, `조기 조치 · 판정 ${p.P1.n}`], ['p2', '선택 미충족', p.P2.fail, `기본값이 바뀐 설정 · 판정 ${p.P2.n}`], ['rv', '확인 필요', S.out, '담당자 확인 뒤 점수에 반영'], ['ok', '충족', S.np, '권장값과 같음'], ['kv', '실제 악용 취약점', v.kev, `미적용 보안 권고 ${v.fail}`]];
  const go = { p0: 'data-go="items" data-fs="fail"', p1: 'data-go="items" data-fs="fail"', p2: 'data-go="items" data-fs="fail"', rv: 'data-go="ask"', ok: 'data-go="items" data-fs="pass"', kv: 'data-go="vuln" data-fs="fail"' };
  return `<section class="card scv"><div class="scg">${gauge(S)}<b>${S.grade} · ${X(S.gt)}</b><span class="m">목표 ${S.target}</span></div><div class="scr"><h2>보안 점수</h2><p>${S.gap > 0 ? `목표까지 부족한 점수 ${n1(S.gap)}` : '목표 점수에 도달했습니다.'} · 자동으로 판정한 항목 ${S.n} · 가중치: 최우선 5, 권장 3, 선택 1</p><div class="scc">${kc.map(([k, t, n, d]) => `<button class="${k}" ${go[k]}><span>${t}</span><b>${n}</b><small>${d}</small></button>`).join('')}</div></div></section>` +
    (S.eol.length ? `<section class="card eol"><b>일반 지원이 종료된 제품이 있습니다.</b><p>${S.eol.map(e => `${X(e.comp)} ${X(e.ver)} (${e.end})`).join(', ')}</p><p class="m">지원이 종료되면 새 취약점의 보안 패치가 제공되지 않습니다.</p></section>` : '') +
    (S.soon.length ? `<section class="card eol w"><b>1년 안에 일반 지원이 종료되는 제품이 있습니다.</b><p>${S.soon.map(e => `${X(e.comp)} ${X(e.ver)} (${e.end})`).join(', ')}</p></section>` : '') +
    (D.sim && D.sim.n ? card('공격 시뮬레이션 결과', `점검에서 읽은 설정값으로 계산한 공격 시나리오 ${D.sim.n}가지의 진행 결과입니다. 줄을 누르면 공격이 진행되는 과정을 볼 수 있습니다.`, `<div class="smh">${D.sim.list.map(x => `<button data-smk="${x.k}"><span><b>${X(x.t)}</b><small>${X(x.who)}</small></span><span class="trk" aria-hidden="true">${x.runs[0].s.map((q, i) => `<i class="k-${x.runs[0].stop !== null && i > x.runs[0].stop ? 'off' : q}"></i>`).join('')}</span><span class="rr">${st(SMV[x.v][0], SMV[x.v][1])}</span>${ic('rt')}</button>`).join('')}</div>`, `<span class="m">끝까지 진행됨 ${D.sim.cnt.open} · 진행될 수 있음 ${D.sim.cnt.part} · 중간에 차단됨 ${D.sim.cnt.block}</span>`) : '') +
    `${card('영역별 준수율', '줄을 누르면 그 영역의 미충족 항목을 볼 수 있습니다. 검은 눈금은 목표입니다.', `<div class="sdm">${S.dom.map(d => `<button data-d="z:${d.k}"><span><b>${X(d.t)}</b><small>${X(d.what)}</small></span>${spc(d.score)}${sbar(d.score)}<em>미충족 ${d.fail} / ${d.n}${d.p0 ? ` · 최우선 ${d.p0}` : ''}</em></button>`).join('')}</div>`)}
    ${card('금융위원회 혁신방안의 점검 구분 대응', `${X(S.fscsrc.org)}, ${X(S.fscsrc.date)}`, `<div class="tw"><table class="fsc"><thead><tr><th>구분</th><th>혁신방안의 주요 내용</th><th>준수율</th><th>미충족</th><th>최우선 미충족</th></tr></thead><tbody>${S.fsc.map(f => `<tr class="x" data-d="f:${X(f.no)}"><td><b>${X(f.no)}. ${X(f.t)}</b></td><td>${X(f.src)}<div class="m">${X(f.map)}</div></td><td>${spc(f.score)}${sbar(f.score)}</td><td>${f.fail} / ${f.n}</td><td>${f.p0}</td></tr>`).join('')}</tbody></table></div><div class="fn">${X(S.fscsrc.name)} · ${link(S.fscsrc.url, '원문')}<br>줄을 누르면 그 구분에 대응시킨 영역과 미충족 항목을 볼 수 있습니다.<br>혁신방안의 구분은 금융회사의 전체 정보 시스템이 대상이며, 이 표는 그 가운데 VMware 가상화 영역만 확인한 결과입니다.<br>구분별 대응은 이 제품이 항목의 성격에 따라 정한 것이며, 혁신방안이 항목 단위로 정한 것이 아닙니다.<br>준수율은 항목의 우선순위에 가중치를 두어 계산하므로 항목 수의 비율과 다를 수 있습니다.</div>`)}` +
    card('조치 단계별 예상 점수', '조치 계획을 단계별로 마쳤을 때의 점수입니다. 담당자 확인이 필요한 조치와 확인 대기 항목은 포함하지 않았습니다. 단계를 누르면 그 단계의 조치 목록이 열립니다.', `<div class="spj">${S.proj.map((x, i) => i ? `<button data-go="plan" data-st="${i}"><span>${X(x.t)} ${ic('rt')}</span><b class="g${x.g}">${n1(x.s)}</b><small>${x.g} · +${n1(x.s - S.proj[0].s)}</small></button>` : `<div><span>${X(x.t)}</span><b class="g${x.g}">${n1(x.s)}</b><small>${x.g}</small></div>`).join('')}</div>`);
}
const DV = {
  b(at) { base = at; F.s = ''; draw(); document.querySelector('#base')?.closest('.card')?.scrollIntoView({ block: 'start', behavior: 'smooth' }); },
  f(no) {
    const f = (D.score.fsc || []).find(x => x.no === no); if (!f) return; const L = (f.ids || []).map(id => D.items.find(i => i.id === id)).filter(Boolean), dm = (f.ks || []).map(k => (D.score.dom || []).find(x => x.k === k)).filter(Boolean);
    return [`<span class="spc ${scc(f.score)}">${f.score == null ? '-' : Math.round(f.score) + '%'}</span>`, `${f.no}. ${f.t}`, `미충족 ${f.fail} / ${f.n} · 최우선 ${f.p0}`, sec('혁신방안의 주요 내용', X(f.src)) + sec('이 점검에서 대응시킨 영역', `<p>${X(f.map)}</p><div class="zl">${dm.map(d => `<button data-d="z:${d.k}"><b>${X(d.t)}</b><span class="m">${X(d.what)} · 미충족 ${d.fail} / ${d.n}</span></button>`).join('')}</div><p class="m">구분별 대응은 이 제품이 항목의 성격에 따라 정한 것이며, 혁신방안이 항목 단위로 정한 것이 아닙니다.</p>`) + sec('미충족 항목', L.length ? `<div class="zl">${L.map(i => `<button data-d="i:${X(i.id)}"><b>${X(i.title)}</b><span class="m">${X(i.comp)}${i.prio ? ' · ' + X(i.prio) : ''} · ${X(i.value)}</span></button>`).join('')}</div>` : '이 구분에는 미충족 설정 항목이 없습니다.') + (f.fail > L.length ? sec('보안 패치와 지원 기간', `<button class="bt" data-go="vuln" data-fs="fail">보안 취약점 보기</button>`) : '')];
  },
  z(k) {
    const d = (D.score.dom || []).find(x => x.k === k); if (!d) return; const L = d.ids.map(id => D.items.find(i => i.id === id)).filter(Boolean);
    return [`<span class="spc ${scc(d.score)}">${d.score == null ? '-' : Math.round(d.score) + '%'}</span>`, d.t, `${X(d.what)} · 미충족 ${d.fail} / ${d.n}`, sec('미충족 항목', L.length ? `<div class="zl">${L.map(i => `<button data-d="i:${X(i.id)}"><b>${X(i.title)}</b><span class="m">${X(i.comp)}${i.prio ? ' · ' + X(i.prio) : ''} · ${X(i.value)}</span></button>`).join('')}</div>` : '이 영역에는 미충족 설정 항목이 없습니다.') + (d.fail > L.length ? sec('보안 패치와 지원 기간', `<button class="bt" data-go="vuln" data-fs="fail">보안 취약점 보기</button>`) : '')];
  },
  e(k) {
    const p = D.engage.plans.find(x => x.k === k); if (!p) return; const ol = l => `<ol class="pl">${l.map(q => `<li>${X(q)}</li>`).join('')}</ol>`;
    return [`<span class="cs cs-${p.pri ? 'on' : 'unk'}">${p.pri ? '우선 과제' : '검토 과제'}</span>`, p.t, `${X(p.prod)} · ${X(p.lic)} · ${p.wk}주`, sec('목적', X(p.goal)) + sec('이 환경에서 확인된 근거', p.ev.map(q => `<div style="margin-bottom:6px">${st(q.s)} ${X(q.t)} <span class="m">${X(q.v)}</span></div>`).join('')) + sec('범위', X(p.scope)) + sec('성공 기준', ol(p.crit)) + sec('고객 준비 사항', ol(p.prep)) + sec('자주 확인하는 사항', p.qa.map(q => `<p><b>${X(q.q)}</b><br>${X(q.a)}</p>`).join('')) + sec('검증 뒤 결정', X(p.next)) + sec('관련 강화 방안', p.nos.map(n => (m => m ? `<button class="bt g" data-d="m:${m.id}" style="margin:0 6px 6px 0">${m.no}. ${X(m.t)}</button>` : '')(D.propose.find(x => x.no === n))).join(''))];
  },
  c(id) {
    const c = D.boost.caps.find(x => x.id === id); if (!c) return; const p = D.boost.bps.find(x => x.id === c.bp), m = D.propose.find(x => x.id === c.m), ph = c.step.map(n => `${n}. ${X(D.path[n - 1].t)}`).join('<br>');
    return [`<span class="cs cs-${c.s}">${X(c.st)}</span>`, c.t, `${p.id}. ${X(p.t)} · ${X(c.lt)}`, sec('하는 일', X(c.what)) + sec('이 환경의 상태', X(c.ev)) + sec('지원 버전', X(c.ver)) + sec('막는 공격 단계', ph) +
      (m ? sec('연결된 강화 방안', `<button class="bt g" data-d="m:${m.id}">${m.no}. ${X(m.t)}</button>`) : '') + sec('공식 문서', link(c.src, 'Broadcom 공식 문서') + '<div class="m">지원 버전과 라이선스는 도입 전에 다시 확인합니다.</div>')];
  },
  m(id) {
    const b = D.propose.find(x => x.id === id); if (!b) return; const W = { use: 'pass', go: 'ask', chk: 'review', up: 'na' }, li = l => `<ul class="ev">${l.map(q => `<li>${st(q.s)}<div>${X(q.t)}<div class="m">${X(q.v)}</div></div></li>`).join('')}</ul>`;
    return [st(W[b.s], b.st), `${b.no}. ${b.t}`, `${X(b.area)} · ${X(b.lt)} · ${b.wt}`, `<div class="bo" style="padding:0">` + sec('목적', X(b.what)) + sec('이 환경에서 확인된 근거', b.why.length ? li(b.why) : '<span class="m">확인된 부족한 점이 없습니다. 예방을 위한 제안입니다.</span>') + sec('먼저 갖출 조건', b.need.length ? li(b.need) : '<span class="m">별도 조건 없이 시작합니다.</span>') + sec('진행 방법', `<ol>${b.do.map(q => `<li>${X(q)}</li>`).join('')}</ol>`) + sec('유의 사항', X(b.note)) + '</div>'];
  },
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
    const a = assets().find(x => x.id === id); if (!a) return; const l = [...a.l].sort((x, y) => rank(x.s) - rank(y.s) || (x.i.prio || 'P1').localeCompare(y.i.prio || 'P1')), v = a.p ? D.vuln.filter(q => q.comp === a.p.comp && a.p.ver === q.cur && q.status === 'fail') : [];
    return [a.fail || a.vf ? st('fail', `미충족 ${a.fail}개`) : st('pass', '미충족 없음'), a.n, `${a.k}${a.p ? ' · ' + X(a.p.comp) + ' ' + X(a.p.ver) : ''}`, (v.length ? sec(`미적용 보안 권고 ${uniq(v.map(x => x.id)).length}건`, `<div class="sc"><table><tbody>${v.map(q => `<tr class="x" data-d="v:${D.vuln.indexOf(q)}" tabindex="0"><td class="nw"><b>${X(q.id)}</b></td><td>${X(q.what)} ${kev(q)}</td><td class="nw">${X(q.fix)}</td></tr>`).join('')}</tbody></table></div>`) : '') + sec(`설정 ${l.length}개`, `<div class="sc" style="max-height:none"><table><thead><tr><th>결과</th><th>항목</th><th>현재 값</th></tr></thead><tbody>${l.map(x => `<tr class="x" data-d="i:${X(x.i.id)}" tabindex="0"><td>${st(x.s)}</td><td><b>${X(x.i.title)}</b></td><td>${X(x.v || '-')}</td></tr>`).join('')}</tbody></table></div>`)];
  },
  p(id) {
    const [c, vv] = id.split('|'), p = D.products.find(x => x.comp === c && (!vv || x.ver === vv)); if (!p) return; const l = D.vuln.filter(v => v.comp === c && p.ver === v.cur && ['fail', 'review'].includes(v.status)).sort((x, y) => rank(x.status) - rank(y.status) || y.cvss - x.cvss);
    return [p.fail ? st('fail', `미적용 보안 권고 ${p.fail}건`) : p.review ? st('review', `확인 필요 ${p.review}건`) : st('pass', '미적용 없음'), c, `${p.n}대${p.end ? ' · 일반 지원 종료 ' + p.end : ''}`, cmpv(X(p.ver), p.fix ? X(p.fix) + ' 이상' : '올릴 필요 없음', '현재 버전', '올릴 버전') + (l.length ? sec('보안 권고', `<div class="sc"><table><thead><tr><th>결과</th><th>권고</th><th>내용</th><th>수정 버전</th></tr></thead><tbody>${l.map(v => `<tr class="x" data-d="v:${D.vuln.indexOf(v)}" tabindex="0"><td>${st(v.status, VN[v.status])}</td><td class="nw"><b>${X(v.id)}</b></td><td>${X(v.what)} ${kev(v)}</td><td class="nw">${X(v.fix || '-')}</td></tr>`).join('')}</tbody></table></div>`) : '') + (p.sn ? sec('보안 설정', `판정한 ${p.sn}개 가운데 ${p.sf}개 미충족. <button class="bt t s" data-go="items" data-co="${X(c)}">설정 보기</button>`) : '') + tgt(p.names.map(x => [x]))];
  }
};
function openDr(d, quiet) {
  const j = d.indexOf(':'), v = DV[d.slice(0, j)](d.slice(j + 1)); if (!v) return; const was = DR; DR = d; if (!quiet && !was && !POP && location.hash !== hs()) { try { history.pushState(null, '', hs()); } catch { } } const e = $('dr'), fresh = e.dataset.d !== d, y = !fresh ? e.querySelector('.in')?.scrollTop : 0;
  e.dataset.d = d; e.innerHTML = `<header><div>${v[0]}<h2>${X(v[1])}</h2><div class="m">${v[2]}</div></div><div class="dh"><span class="dpos"></span><button class="x0" data-dnv="-1" title="이전 항목 (←)" aria-label="이전 항목"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M10 3 5 8l5 5"/></svg></button><button class="x0" data-dnv="1" title="다음 항목 (→)" aria-label="다음 항목"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="m6 3 5 5-5 5"/></svg></button><button class="x0" data-ddl title="이 내용을 파일로 내려받기" aria-label="이 내용을 파일로 내려받기">${ic('down')}</button><button class="x0" data-dmx title="넓게 보기 / 원래 크기" aria-label="넓게 보기 / 원래 크기" aria-pressed="${DW.max}"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path d="M9.5 2.500H13.500V6.500M13.500 2.500 9 7M6.500 13.500H2.500V9.500M2.500 13.500 7 9"/></svg></button><button class="x0" data-x0 aria-label="닫기">${ic('no')}</button></div></header><div class="in"><div style="height:14px"></div>${v[3]}</div><div class="drz" title="끌어서 폭 조절"></div>`; e.hidden = false; drW(); { const R = drRows(), i = R.indexOf(d); e.querySelectorAll('[data-dnv]').forEach(b => { b.disabled = i < 0 || !R[i + +b.dataset.dnv]; }); e.querySelector('.dpos').textContent = i < 0 ? '' : `${i + 1} / ${R.length}`; if (fresh && (document.activeElement === document.body || document.activeElement.matches('tr.x') || e.contains(document.activeElement))) e.focus({ preventScroll: true }); }
  e.querySelectorAll('.in table').forEach(t => { if (t.closest('.tw') || t.rows.length < 2) return; const d = document.createElement('div'); d.className = 'tt'; d.innerHTML = `<button class="tdl" data-csv title="이 표를 CSV 파일로 내려받기" aria-label="이 표를 CSV 파일로 내려받기">${ic('down')}CSV</button>`; t.parentNode.insertBefore(d, t); }); e.querySelector('.in').scrollTop = y || 0;
  document.querySelectorAll('#body tr.on').forEach(t => t.classList.remove('on')); document.querySelectorAll('#body tr.x').forEach(t => t.dataset.d === d && t.classList.add('on'));
  keep();
}
function after() {      /* 모든 화면에 공통으로 붙이는 것: 탭 제목, 필터 지우기와 표시 건수, 메모 칸 높이 */
  const h = document.querySelector('#body h1'); document.title = (h ? h.innerText + ' · ' : '') + TITLE; SM.t++; if ($('smv')) simPlay();
  const on = !!(F.q || F.s || F.a || F.c);
  document.querySelectorAll('#body .fl').forEach(f => { const c = f.closest('.card') || $('body'), n = c.querySelectorAll('tbody tr.x, .q').length; f.insertAdjacentHTML('beforeend', `<span class="fc" aria-live="polite">${n}건 표시</span>${on ? `<button class="bt t s" data-fx>${ic('no')}필터 지우기</button>` : ''}`); });
  if (on) document.querySelectorAll('#body .empty').forEach(e => { if (!e.querySelector('[data-fx]')) e.insertAdjacentHTML('beforeend', '<div><button class="bt g s" data-fx>필터 지우기</button></div>'); });
  document.querySelectorAll('#body .q textarea').forEach(t => t.value && grow(t)); fitTw();
}
/* 표가 카드보다 넓으면 가로로 밀 수 있게 하고, 아니면 머리글을 화면 위에 고정한다 */
function fitTw() { document.querySelectorAll('#body .tw').forEach(w => { w.classList.remove('wide'); const t = w.querySelector('table'); if (t && t.offsetWidth > w.clientWidth + 1) w.classList.add('wide'); }); }
$('logo').onclick = () => go('home');
const TITLE = document.title; $('topb').onclick = () => scrollTo({ top: 0, behavior: 'smooth' }); try { if (localStorage.getItem('vmsec-side')) $('lay').classList.add('min'); } catch { }
addEventListener('scroll', () => { $('topb').hidden = scrollY < 900; }, { passive: true });
/* 내려받기: 화면에 보이는 표, 질문 목록, 상세 내용, 대화, 그림 */
const stamp = () => { const t = new Date(), z = n => String(n).padStart(2, '0'); return `${t.getFullYear()}${z(t.getMonth() + 1)}${z(t.getDate())}-${z(t.getHours())}${z(t.getMinutes())}`; };
const fname = s => s.replace(/[\\/:*?"<>|\s]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 80) || 'export';
function dl(name, text, type) { const a = document.createElement('a'); a.href = URL.createObjectURL(text instanceof Blob ? text : new Blob([text], { type })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); toast(name + ' ' + '파일을 다운로드했습니다.'); }
const cell = v => { v = String(v == null ? '' : v).replace(/\s*\n\s*/g, ' / ').trim(); if (/^[=+\-@]/.test(v)) v = "'" + v; return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };      /* =, +, -, @로 시작하는 값은 Excel이 수식으로 읽지 않게 한다 */
const csv = R => '\ufeff' + R.map(r => r.map(cell).join(',')).join('\r\n') + '\r\n';
function csvOf(t, b) {
  const idc = [...t.rows].some(r => /^[ivkc]:/.test(r.dataset.d || '')), R = [...t.rows].filter(r => !r.querySelector('td.empty')).map((r, i) => [...(idc ? [i ? (r.dataset.d || '').replace(/^[a-z]+:/, '') : 'ID'] : []), ...[...r.cells].map(c => c.innerText)]), h = b.closest('.card')?.querySelector('header h2')?.innerText || '', top = (b.closest('#dr') ? $('dr').querySelector('h2') : document.querySelector('#body h1'))?.innerText || '';
  dl(fname([top, h].filter(Boolean).join('-')) + '-' + stamp() + '.csv', csv(R), 'text/csv');
}
function qCsv() {
  const R = [['ID', '구분', '항목', '설명', '점검에서 읽은 값', '권장', '확인 위치', '답변', '메모']]; let g = '';
  document.querySelectorAll('#body .gh, #body .q').forEach(e => { if (e.className === 'gh') { g = e.innerText; return; } const c = e.children, t = [...c[1].children].map(x => x.innerText), pick = k => (t.find(x => x.startsWith(k)) || '').slice(k.length).trim();
    R.push([e.dataset.q, g, c[0].querySelector('b').innerText, c[0].querySelector('.m').innerText, pick('점검에서 읽은 값:'), pick('권장:'), pick('확인 위치:'), e.querySelector('.sg .on')?.innerText || '', e.querySelector('textarea').value]); });
  dl(fname('고객 확인') + '-' + stamp() + '.csv', csv(R), 'text/csv');
}
/* 고객이 채워 준 CSV를 읽어 답변과 메모를 한꺼번에 저장한다. 첫 열의 ID로 항목을 찾고, 끝의 두 열(답변, 메모)만 읽는다 */
function csvRows(t) { const R = []; let r = [], v = '', q = false; t = t.replace(/^\ufeff/, ''); for (let i = 0; i < t.length; i++) { const c = t[i]; if (q) { if (c === '"') { if (t[i + 1] === '"') { v += '"'; i++; } else q = false; } else v += c; } else if (c === '"') q = true; else if (c === ',') { r.push(v); v = ''; } else if (c === '\n' || c === '\r') { if (c === '\r' && t[i + 1] === '\n') i++; r.push(v); v = ''; R.push(r); r = []; } else v += c; } if (v || r.length) { r.push(v); R.push(r); } return R; }
async function qUp(f) {
  const R = csvRows(await f.text()).slice(1), W = { pass: ['\ucda9\uc871', 'pass', 'passed', 'yes', 'y', 'o'], fail: ['\ubbf8\ucda9\uc871', 'fail', 'failed', 'no', 'n', 'x'], na: ['\ud574\ub2f9 \uc5c6\uc74c', '\ud574\ub2f9\uc5c6\uc74c', 'n/a', 'na', 'not applicable'], '': ['\ubbf8\uc815', '', 'undecided', 'pending'] };      /* 한국어와 영어 답을 모두 받는다 */
  const key = t => { t = t.trim().toLowerCase(); return Object.keys(W).find(k => W[k].includes(t)); }, st = { ok: 0, same: 0, bad: [] }; let last = null;
  const now = {}; [...D.items, ...D.kisa.map(k => ({ id: k.code, ans: k.ans })), ...D.checklist].forEach(x => { now[x.id] = x.ans || {}; });
  for (const r of R) { if (r.length < 3 || !r[0]) continue; const id = r[0].trim(), a = key(r[r.length - 2] || ''), n = (r[r.length - 1] || '').replace(/^'(?=[=+\-@])/, '').trim().slice(0, 500);
    if (!(id in now) || a === undefined) { st.bad.push(id || '?'); continue; } if ((now[id].s || '') === a && (now[id].note || '') === n) { st.same++; continue; }
    const q = await post('/api/answer/', { id, s: a, note: n }); if (q.ok) { st.ok++; last = await q.json(); } else st.bad.push(id); }
  if (last) { const f0 = D.form; D = last; D.form = f0; draw(); }
  toast(`${st.ok}건 저장, ${st.same}건 변경 없음` + (st.bad.length ? `, ${st.bad.length}건 읽지 못함` + ': ' + st.bad.slice(0, 5).join(', ') : ''), st.bad.length);
}
function drSave() { const e = $('dr'), h = e.querySelector('header'); dl(fname(h.querySelector('h2').innerText) + '-' + stamp() + '.txt', h.querySelector('h2').innerText + '\n' + (h.querySelector('.m')?.innerText || '') + '\n\n' + e.querySelector('.in').innerText.replace(/\n{3,}/g, '\n\n') + '\n', 'text/plain'); }
function asSave2() {
  const T = AS.map(a => '## ' + a.q + '\n\n' + (a.b || []).map(b => b.ai ? b.ai : [b.h ? '**' + b.h + '**' : '', ...(b.p || []), ...(b.rows ? [b.rows.map(r => '- ' + r.join(' | ')).join('\n')] : [])].filter(Boolean).join('\n\n')).join('\n\n') + (a.note ? '\n\n' + a.note : '')).join('\n\n');
  dl('Assistant-' + stamp() + '.md', '# Assistant\n\n' + T + '\n', 'text/markdown');
}
function figPng(f) {      /* 화면의 색(CSS 변수)을 값으로 바꿔 그림 파일로 만든다 */
  const v = f.querySelector('svg'); if (!v) return; const c = v.cloneNode(true), cs = getComputedStyle(v), r = v.getBoundingClientRect(), k = 2;
  const P = ['fill', 'stroke', 'stroke-width', 'stroke-dasharray', 'opacity', 'font-family', 'font-size', 'font-weight', 'text-anchor', 'dominant-baseline', 'letter-spacing'], A = [v, ...v.querySelectorAll('*')], B = [c, ...c.querySelectorAll('*')];
  A.forEach((x, i) => { const s = getComputedStyle(x); B[i].setAttribute('style', P.map(p => p + ':' + s.getPropertyValue(p)).join(';')); });
  c.setAttribute('xmlns', 'http://www.w3.org/2000/svg'); c.setAttribute('width', r.width); c.setAttribute('height', r.height);
  const im = new Image(), n = fname(f.closest('.card')?.querySelector('h2')?.innerText || 'figure') + '-' + stamp() + '.png';
  im.onload = () => { const cv = document.createElement('canvas'); cv.width = r.width * k; cv.height = r.height * k; const x = cv.getContext('2d'); x.fillStyle = getComputedStyle(f.closest('.card') || document.body).backgroundColor; x.fillRect(0, 0, cv.width, cv.height); x.drawImage(im, 0, 0, cv.width, cv.height); cv.toBlob(b => dl(n, b)); };
  im.onerror = () => toast('그림을 만들지 못했습니다.', 1); im.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(c));
}
/* 상세 창의 폭: 왼쪽 변을 끌어 조절하고 브라우저에 기억한다 */
let DW = { w: 720, max: false }; try { Object.assign(DW, JSON.parse(localStorage.getItem('vmsec-dw') || '{}')); } catch { }
const sideW = () => innerWidth <= 900 ? 0 : (document.querySelector('.side')?.getBoundingClientRect().width || 0), dockW = k => parseFloat(getComputedStyle(document.documentElement).getPropertyValue(k)) || 0;
function drW() { const e = $('dr'), room = innerWidth - sideW() - dockW('--al') - dockW('--ar'); e.style.width = DW.max ? '' : Math.max(Math.min(420, room), Math.min(DW.w, room)) + 'px'; e.classList.toggle('max', !!DW.max); }
function drSet() { try { localStorage.setItem('vmsec-dw', JSON.stringify(DW)); } catch { } drW(); }
$('dr').addEventListener('dblclick', e => { if (e.target.closest('.drz')) { DW.w = 720; DW.max = false; drSet(); } });
$('dr').addEventListener('pointerdown', e => {
  if (!e.target.closest('.drz') || e.button) return; e.preventDefault(); const el = $('dr'), x0 = e.clientX, w0 = el.getBoundingClientRect().width; DW.max = false; el.querySelector('[data-dmx]')?.setAttribute('aria-pressed', false); document.body.classList.add('asd'); document.body.style.cursor = 'ew-resize';
  const mv = ev => { DW.w = w0 + x0 - ev.clientX; drW(); }, up = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); removeEventListener('pointercancel', up); document.body.classList.remove('asd'); document.body.style.cursor = ''; DW.w = $('dr').getBoundingClientRect().width; drSet(); };
  addEventListener('pointermove', mv); addEventListener('pointerup', up); addEventListener('pointercancel', up);
});
const grow = t => { t.style.height = 'auto'; t.style.height = Math.max(32, t.scrollHeight + 2) + 'px'; };
/* 상세 창에서 목록의 이전, 다음 항목으로 이동 */
const drRows = () => [...document.querySelectorAll('#body tr.x')].map(t => t.dataset.d);
function drNav(k) { const R = drRows(), n = R[R.indexOf(DR) + k]; if (!n) return; openDr(n); document.querySelector('#body tr.x.on')?.scrollIntoView({ block: 'nearest' }); }
/* 새로 고침 뒤에도 보던 화면의 검색 조건, 정렬, 열어 둔 상세 창을 되살린다 */
const keep = () => { try { sessionStorage.setItem('vmsec-st', JSON.stringify({ tab, cur, F, sub, SO, DR, stage })); if (!POP && !$('app').hidden && location.hash !== hs()) history.replaceState(null, '', hs()); } catch { } };
document.addEventListener('click', () => setTimeout(keep, 0)); document.addEventListener('keyup', () => setTimeout(keep, 0));
function closeDr() { if (DR) { setTimeout(keep, 0); if ($('dr').contains(document.activeElement)) { const d0 = DR; setTimeout(() => [...document.querySelectorAll('#body tr.x')].find(t => t.dataset.d === d0)?.focus({ preventScroll: true }), 0); } } DR = null; const e = $('dr'); e.hidden = true; e.innerHTML = ''; e.dataset.d = ''; document.querySelectorAll('#body tr.on').forEach(t => t.classList.remove('on')); }

/* ── 그리기 ── */
function draw() {
  const n = D ? { vuln: [D.vcnt.fail, 1], items: [D.cnt.fail, 1], kisa: [D.kcnt.fail, 1], ask: [D.open, 0] } : {}, e = env();
  $('nav').innerHTML = MENU.map(g => `<h3>${g[0]}</h3>` + g[1].filter(x => (x[0] !== 'users' && x[0] !== 'system') || ME.admin).map(([k, t, i]) => `<button data-t="${k}" class="${k === tab ? 'on' : ''}" title="${t}" ${k === tab ? 'aria-current="page"' : ''}>${ic(i)}<span>${t}</span>${n[k] && n[k][0] ? `<em class="${n[k][1] ? 'f' : ''}">${n[k][0]}</em>` : ''}</button>`).join('')).join('') + `<div class="ft"><p>장비의 설정을 읽기만 하며<br>변경하지 않습니다.</p><button class="cl" data-side aria-label="메뉴 접기와 펼치기">${ic('side')}</button></div>`;
  $('envb').innerHTML = `${ic('env')}<div><b>${X(e ? e.name : '등록한 환경 없음')}</b><span>${e ? X(e.vc) + (e.at ? ' · 점검 ' + when(e.at).slice(5) : ' · 점검 전') : '환경을 먼저 등록하십시오'}</span></div>${ic('dn')}`;
  const run = J.run ? `<section class="card" style="margin:20px 28px 0"><header>${'<h2>점검하고 있습니다</h2>'}<p>${X(J.msg)}</p><div class="rt"><button class="bt g" data-stop>${ic('stop')}중지</button></div></header><div class="steps">${J.steps.map((s, i) => `<div class="${i < J.no ? 'dn' : i === J.no ? 'now' : ''}">${i < J.no ? ic('ok') : i === J.no ? '<i class="spin"></i>' : '<u></u>'}${s}</div>`).join('')}</div></section>` : '';
  const no = J.run ? '' : `<div class="bd"><section class="card empty"><b style="display:block;font-size:17px;font-weight:500;color:var(--fg);margin-bottom:6px">점검 결과가 없습니다</b>점검을 실행하면 이 화면에 결과가 표시됩니다.<div style="margin-top:16px"><button class="bt" data-scan>${ic('play')}점검 실행</button></div></section></div>`;
  $('body').innerHTML = run + (tab === 'site' && !e ? V.env() : NODATA.includes(tab) ? V[tab]() : !e ? V.env() : D ? V[tab]() : no); after();
  $('go').innerHTML = J.run ? `<i class="spin"></i>점검 중` : `${ic('play')}점검 실행`; $('go').hidden = !e; $('go').disabled = !!J.run;
  $('stat').textContent = J.run ? `${J.no + 1} / ${J.steps.length} 단계` : ''; if (DR && D) openDr(DR);
}
let TT = 0; function toast(t, bad) { const e = $('toast'); e.classList.toggle('bad', !!bad); e.textContent = t; e.hidden = !t; clearTimeout(TT); TT = setTimeout(() => { e.hidden = true; }, 3500); }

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
  if ('fx' in d) { F = { q: '', s: '', a: '', c: '' }; return draw(); } if ('top' in d) return scrollTo({ top: 0, behavior: 'smooth' });
  if ('qup' in d) { const f = $('qupf'); f.value = ''; f.onchange = () => f.files[0] && qUp(f.files[0]); return f.click(); }
  if (d.dnv) return drNav(+d.dnv);
  if ('csv' in d) return csvOf(b.closest('.tw')?.querySelector('table') || b.parentNode.nextElementSibling, b); if ('qdl' in d) return qCsv(); if ('ddl' in d) return drSave(); if ('dmx' in d) { DW.max = !DW.max; drSet(); b.setAttribute('aria-pressed', DW.max); return; } if ('asdl' in d) return asSave2(); if ('fgd' in d) return figPng(b.closest('figure'));
  if ('asx' in d) return asHide(); if (d.dk) return asDock(d.dk); if ('x0' in d) return closeDr(); if ('t' in d) return go(d.t); if ('side' in d) { const m = $('lay').classList.toggle('min'); try { localStorage.setItem('vmsec-side', m ? '1' : ''); } catch { } if (!$('as').hidden) asPos(); return; }
  if ('scan' in d || b.id === 'go') return scanDlg(); if ('stop' in d) { toast('중지하는 중입니다.'); return post('/api/stop/'); }
  if ('vcf' in d) return vcfDlg(); if ('site' in d) return siteDlg(); if (d.open) { await list(d.open); go('home'); return load(); }
  if (d.ua) return userDlg(d.ua, d.un);
  if (d.bs) return baseDlg(d.bs);
  if (d.md) return mdAct(d.md);
  if (d.as) return d.as === 'cfg' ? asCfg() : asAsk(d.aq);
  if (d.ag) { const q = d.aq; closeDr(); return go(d.ag, { q }); }
  if (d.up) return upDlg();
  if ('ev' in d) return envDlg(L.find(x => x.key === d.ev)); if (d.del) return delDlg(L.find(x => x.key === d.del));
  if ('ph' in d) { if (tab !== 'path') go('path'); phase = +d.ph; return draw(); }
  if (d.smk) { SM.k = d.smk; SM.n = 0; return tab !== 'path' ? go('path') : draw(); }
  if ('smn' in d) { SM.n = +d.smn; return draw(); }
  if ('smr' in d) return draw();
  if (d.go) { if (d.st) stage = +d.st; go(d.go, { a: d.ar || '', c: d.co || '', s: d.fs || '' }); if (d.gs) { sub = d.gs; draw(); } return; }
  if ('d' in d) return openDr(d.d);
  if (d.so) { const [i, c] = d.so.split(':'), o = SO[i]; SO[i] = o && o[0] === +c ? (o[1] > 0 ? [+c, -1] : null) : [+c, 1]; return draw(); }
  if ('cp' in d) { const t = b.previousElementSibling.textContent; try { await navigator.clipboard.writeText(t); } catch { const r = document.createRange(); r.selectNodeContents(b.previousElementSibling); getSelection().removeAllRanges(); getSelection().addRange(r); document.execCommand('copy'); } b.textContent = '복사됨'; setTimeout(() => { b.textContent = '복사'; }, 1500); return; }
  if ('sub' in d) { const s = d.sub; F = { q: '', s: d.fs2 || '', a: '', c: '' }; closeDr(); sub = s; draw(); if (d.fs2 !== undefined || s.includes(':')) scrollTo(0, 0); return; }
  if ('f' in d) { F.s = d.f; return draw(); } if (d.s) { stage = +d.s; closeDr(); return draw(); }
  if ('an' in d) { const q = b.closest('[data-q]'), n = q.querySelector('input,textarea').value.trim(); if (d.an === 'exc' && !n) { q.querySelector('input').focus(); return toast('예외 사유를 입력하십시오.'); } return ans(q.dataset.q, d.an, d.an === '' && q.className === 'ex' ? '' : n); }
  if (d.rp) {
    const v = { kind: d.rp, lang: $('f-lang').value, style: $('f-style').value }; for (const k of ['customer', 'target', 'org', 'date']) v[k] = $('f-' + k).value.trim(); { const bad = ['customer', 'target', 'org', 'date'].filter(k => !v[k]); ['customer', 'target', 'org', 'date'].forEach(k => $('f-' + k).classList.toggle('bad', bad.includes(k))); if (bad.length) { $('rm').textContent = '표지 내용을 모두 입력하십시오.'; $('f-' + bad[0]).focus(); return; } }
    b.disabled = true; $('rm').textContent = '파일을 만드는 중입니다.'; const r = await post('/api/report/', v); b.disabled = false; if (!r.ok) { $('rm').textContent = await err(r); return; }
    const n = decodeURIComponent(r.headers.get('X-Name')), a = document.createElement('a'); a.href = URL.createObjectURL(await r.blob()); a.download = n; a.click(); D.form = v; $('rm').textContent = n + ' 파일을 다운로드했습니다.';
  }
});
document.addEventListener('keydown', e => { if (DR && (e.key === 'ArrowLeft' || e.key === 'ArrowRight') && !e.altKey && !e.metaKey && !e.ctrlKey && !e.target.matches('input,textarea,select,[contenteditable]') && !$('dg').open) { e.preventDefault(); drNav(e.key === 'ArrowLeft' ? -1 : 1); } if ((e.key === 'Enter' || e.key === ' ') && e.target.matches('tr.x')) { e.preventDefault(); e.target.click(); } if (e.key === 'Escape' && !$('dg').open) { if (!$('pop').hidden) $('pop').hidden = true; else if (DR) closeDr(); else if (!POP && !$('as').hidden && $('as').contains(document.activeElement)) { asHide(); $('ask').focus(); } } });
const find2 = () => { draw(); const q = $('q'); q.focus(); q.setSelectionRange(F.q.length, F.q.length); };
$('body').addEventListener('input', e => { if (e.target.id === 'q') { F.q = e.target.value; if (!e.isComposing) find2(); } if (e.target.dataset.cv) $('c-' + e.target.dataset.cv).textContent = e.target.value || '-'; if (e.target.matches('.q textarea')) grow(e.target); });
$('body').addEventListener('click', e => { const b = e.target.closest('[data-sty]'); if (!b) return; const id = b.dataset.sty; $(id).value = b.dataset.v; b.parentNode.querySelectorAll('[data-sty]').forEach(x => x.setAttribute('aria-checked', x === b)); if (id === 'f-style' && $('cvp')) $('cvp').className = 'cv sty-' + b.dataset.v; });
$('body').addEventListener('compositionend', e => { if (e.target.id === 'q') { F.q = e.target.value; find2(); } });
$('body').addEventListener('change', e => { const k = e.target.dataset.k; if (k) { F[k] = e.target.value; return draw(); } if (e.target.id === 'base') { base = e.target.value; return draw(); } const q = e.target.closest('.q'); if (q) ans(q.dataset.q, q.querySelector('.sg .on')?.dataset.an || '', e.target.value.trim()); });

/* ── 대화상자 ── */
function dlg(t, p, b, ok, fn, red) {
  const g = $('dg'); g.innerHTML = `<form><h2 id="dt">${t}</h2><p>${p}</p>${b}<div class="err" id="de" role="alert"></div><div class="act">${fn ? '<button type="button" class="bt t" id="dc">취소</button>' : ''}<button class="bt ${red ? 'r' : ''}" id="dk">${ok}</button></div></form>`; if (fn) $('dc').onclick = () => g.close();
  g.querySelector('form').onsubmit = async e => { e.preventDefault(); if (!fn) return g.close(); $('dk').disabled = true; $('de').textContent = ''; let m; try { m = await fn(); } catch { m = '서버에 연결하지 못했습니다.'; } if ($('dk')) $('dk').disabled = false; if (m) $('de').textContent = m; else if (m !== null) { g.close(); g.innerHTML = ''; } }; if (!g.open) g.showModal();
}
const fld = (id, n, v, a = '') => `<label for="${id}">${n}</label><input id="${id}" value="${X(v || '')}" maxlength="200" ${a}>`, fpt = s => s.toUpperCase().match(/../g).join(':');
const MK = { avi: ['Avi Load Balancer', 'admin'], sddc: ['SDDC Manager', 'admin@local'], ops: ['VCF Operations(vROps)', 'admin'], logs: ['Operations for Logs(vRLI)', 'admin'], networks: ['Operations for Networks(vRNI)', 'admin@local'], vr: ['vSphere Replication', 'admin'], srm: ['Site Recovery Manager', 'admin'] };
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
  dlg('통합 보고서', `점검한 환경 ${n}개의 결과를 PDF 하나로 만듭니다. 환경별 근거와 조치 방법은 환경별 보고서에 있습니다.`, `<div class="form">${fld('g-customer', '고객사', f.customer, 'required')}${fld('g-target', '점검 대상', '', 'required placeholder="예: 전체 가상화 환경"')}${fld('g-org', '작성 기관', f.org, 'required')}${fld('g-date', '작성일', new Date().toLocaleDateString('sv'), 'type="date" required')}<label for="g-lang">보고서 언어</label><select id="g-lang"><option value="en" ${LG0 === 'en' ? 'selected' : ''}>English</option><option value="ko" ${LG0 === 'ko' ? 'selected' : ''}>한국어</option></select>${stySel('g-style', f.style)}</div>`, 'PDF 만들기', async () => { const r = await post2('/api/sitereport', Object.fromEntries(['customer', 'target', 'org', 'date', 'lang', 'style'].map(k => [k, $('g-' + k).value.trim()]))); if (!r.ok) return err(r); toast(await save(r) + ' 파일을 다운로드했습니다.'); });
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
function pwDlg() { dlg('암호 변경', '10자 이상이며 영문, 숫자, 특수문자를 모두 사용합니다. 변경하면 이 계정의 모든 접속이 로그아웃됩니다.', `<div class="form">${fld('p-o', '현재 암호', '', 'type="password" required autocomplete="current-password"')}${fld('p-n', '새 암호', '', 'type="password" required autocomplete="new-password"')}${fld('p-c', '새 암호 확인', '', 'type="password" required autocomplete="new-password"')}</div>`, '변경', async () => { if ($('p-n').value !== $('p-c').value) return '새 암호가 서로 다릅니다.'; const r = await post2('/api/password', { old: $('p-o').value, pw: $('p-n').value }); if (!r.ok) return err(r); gate(); }); }

const PWF = (a, b) => fld(a, '새 암호', '', 'type="password" required autocomplete="new-password"') + fld(b, '새 암호 확인', '', 'type="password" required autocomplete="new-password"');
const baseOld = () => { const B = ME.base; return B && B.old ? `<div class="bo">${ic('bug')}<span><b>점검 기준이 ${B.age}일 전 판입니다.</b> 이후 발표된 보안 권고는 결과에 반영되지 않습니다. 점검 기준 화면에서 갱신 파일을 올리십시오.</span><button class="bt t s" data-go="basis">점검 기준</button></div>` : ''; };
function baseCard() {
  const B = ME.base; if (!B) return '';
  const act = ME.admin ? `<button class="bt s" data-bs="put">${ic('up')}갱신 파일 올리기</button>${B.updated ? '<button class="bt t s" data-bs="drop">제품에 포함된 판으로 되돌리기</button>' : ''}` : '';
  return card('점검 기준 갱신', '보안 권고와 실제 악용 목록은 계속 추가됩니다. 서명된 갱신 파일을 올리면 저장된 점검 결과도 새 기준으로 다시 판정합니다.', `<div class="bs"><dl><dt>보안 권고 기준일</dt><dd><b>${B.made}</b> <span class="t ${B.old ? 'review' : 'pass'}">${B.old ? `${B.age}일 지남` : '최신 범위'}</span></dd><dt>보안 권고</dt><dd>${B.n}건</dd><dt>CISA 악용 목록</dt><dd>${X(B.kev)}판</dd><dt>사용 중인 판</dt><dd>${B.updated ? `갱신 파일 적용. 제품에 포함된 판은 ${B.builtin}` : '제품에 포함된 판'}</dd></dl><div class="ba">${act}<input type="file" id="bsf" accept=".vsb" hidden></div></div><div class="fn">갱신 파일(.vsb)은 제품을 받은 곳에서 함께 제공합니다. 기준일에서 ${B.limit}일이 지나면 갱신을 권합니다. 보안 설정 통제(Security Configuration Guide, KISA)는 제품을 새 버전으로 올릴 때 바뀝니다.${ME.admin ? '' : ' 갱신은 관리자(admin)만 할 수 있습니다.'}</div>`);
}
/* Assistant: 질문하면 어플라이언스 안의 자료로 답한다. 대화는 화면을 닫으면 사라진다 */
let AS = [], ASON = false, ASL = false; let JSV = 0;
const POP = location.hash === '#aswin'; let APW = null;      /* POP: 이 창이 따로 떼어 낸 Assistant 창인가. APW: 본 화면에서 떼어 낸 창 */
/* Assistant 창의 위치와 크기. m = right, left, top, bottom(화면 가장자리에 붙임) 또는 float(떼어서 띄움). 브라우저에 기억한다 */
const DKS = [['left', '왼쪽에 붙이기'], ['top', '위에 붙이기'], ['bottom', '아래에 붙이기'], ['right', '오른쪽에 붙이기'], ['float', '떼어서 띄우기'], ['pop', '별도 창으로 분리']];
const dkIc = m => `<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3" aria-hidden="true"><rect x="1.5" y="2.5" width="13" height="11" rx="1"/>${{ left: '<rect x="1.5" y="2.5" width="5" height="11" fill="currentColor"/>', right: '<rect x="9.5" y="2.5" width="5" height="11" fill="currentColor"/>', top: '<rect x="1.5" y="2.5" width="13" height="4.5" fill="currentColor"/>', bottom: '<rect x="1.5" y="9" width="13" height="4.5" fill="currentColor"/>', float: '<rect x="5" y="5.5" width="7" height="5.5" fill="currentColor"/>' }[m] || ''}</svg>`.replace(m === 'pop' ? /<rect[^>]*\/>/ : /^$/, '<path d="M9 2.5h4.5V7M13.5 2.5 8 8M6 4.5H2.5v9h9V10"/>');
let AP = { m: 'right', w: 560, h: 340, fx: null, fy: null, fw: 520, fh: 560 };
try { Object.assign(AP, JSON.parse(localStorage.getItem('vmsec-as') || '{}')); } catch { }
if (!DKS.some(x => x[0] === AP.m) || AP.m === 'pop') AP.m = 'right';
const HD = 56, asSave = () => { try { localStorage.setItem('vmsec-as', JSON.stringify(AP)); } catch { } }, cl = (v, a, b) => Math.max(a, Math.min(b, v));
function asBox(m) {      /* 그 위치에 놓았을 때의 자리(x, y, w, h). 화면 크기에 맞춰 줄인다 */
  if (POP) return [0, 0, innerWidth, innerHeight];
  const W = innerWidth, H = innerHeight, w = cl(AP.w, 320, Math.max(320, W - sideW() - 600)), h = cl(AP.h, 200, Math.max(200, H - HD - 160));
  if (m === 'right') return [W - w, HD, w, H - HD]; if (m === 'left') return [0, HD, w, H - HD]; if (m === 'top') return [0, HD, W, h]; if (m === 'bottom') return [0, H - h, W, h];
  const fw = cl(AP.fw, 320, W), fh = cl(AP.fh, 260, H - HD); return [cl(AP.fx ?? W - fw - 32, 0, Math.max(0, W - 80)), cl(AP.fy ?? HD + 24, HD, H - 48), fw, fh];
}
function asPos() {
  const e = $('as'), R = document.documentElement.style, on = !e.hidden && !POP, [x, y, w, h] = asBox(AP.m); e.dataset.m = POP ? 'pop' : AP.m; if (!POP && on && (AP.m === 'left' || AP.m === 'right') && innerWidth - sideW() - 600 < 320) { AP.m = 'float'; return asPos(); }      /* 화면이 좁아 본문 자리가 없으면 띄운다 */
  Object.assign(e.style, { left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px' });
  if (!$('dr').hidden) setTimeout(drW, 0); setTimeout(fitTw, 0);
  R.setProperty('--ar', on && AP.m === 'right' ? w + 'px' : '0px'); R.setProperty('--al', on && AP.m === 'left' ? w + 'px' : '0px'); R.setProperty('--at', on && AP.m === 'top' ? h + 'px' : '0px'); R.setProperty('--ab', on && AP.m === 'bottom' ? h + 'px' : '0px');
  e.querySelectorAll('.asz').forEach(z => z.remove());      /* 크기 조절 손잡이: 붙였으면 안쪽 변 하나, 띄웠으면 네 변과 네 모서리 */
  if (!POP) ({ right: ['w'], left: ['e'], top: ['s'], bottom: ['n'], float: ['n', 's', 'e', 'w', 'nw', 'ne', 'sw', 'se'] })[AP.m].forEach(z => { const d = document.createElement('div'); d.className = 'asz'; d.dataset.z = z; e.appendChild(d); });
}
function asHide() { if (POP) return close(); $('as').hidden = true; asPos(); asKeep(); }
const asKeep = () => { if (POP) return; try { sessionStorage.setItem('vmsec-ass', JSON.stringify({ on: !$('as').hidden, AS })); } catch { } };
/* 대화를 창 사이에 넘긴다. 답을 기다리던 질문은 넘겨받은 창이 이어서 기다린다 */
const asPut = () => { try { localStorage.setItem('vmsec-asc', JSON.stringify(AS)); } catch { } };
function asTake(v) { try { AS = v || JSON.parse(localStorage.getItem('vmsec-asc') || '[]'); } catch { AS = []; } AS.forEach(a => { if (a.busy) { a.busy = 0; a.note = '창을 옮기는 동안 답을 받지 못했습니다. 다시 질문하십시오.'; } else if (a.wait && a.job) asWait(a, a.job, 'ready'); }); }
function asOut() {      /* 브라우저의 별도 창으로 떼어 낸다 */
  asPut(); try { localStorage.setItem('vmsec-ask', cur); } catch { } const w = open(location.pathname + '#aswin', 'vmsec-assistant', `popup,width=${Math.max(420, AP.fw)},height=${Math.max(520, AP.fh)}`);
  if (!w) return toast('브라우저가 새 창을 막았습니다. 이 사이트의 팝업을 허용하십시오.', 1); APW = w; AS.forEach(a => { a.gone = 1; }); AS = []; $('as').hidden = true; asPos();
}
async function asIn() {      /* 떼어 낸 창이 닫히면 본 화면으로 다시 합친다 */
  APW = null; asTake(); try { const j = await (await get('/api/assist')).json(); ASON = j.on; ASL = !!j.local; } catch { } asDraw();
}
addEventListener('storage', e => { if (e.key === 'vmsec-asb' && APW && !POP) setTimeout(() => { if (APW && APW.closed) asIn(); }, 400); });
if (POP) addEventListener('pagehide', () => { asPut(); try { localStorage.setItem('vmsec-asb', String(Date.now())); } catch { } });
function asDock(m) { if (m === 'pop') return asOut(); if (POP) return close(); AP.m = m; asSave(); if (!$('as').hidden) { const v = $('asq') ? $('asq').value : ''; asDraw(); if ($('asq')) $('asq').value = v; } }
addEventListener('resize', () => { if (!$('as').hidden) asPos(); if (!$('dr').hidden) drW(); fitTw(); });
$('as').addEventListener('pointerdown', e => {
  if (POP) return; const z = e.target.closest('.asz'), hd = !z && e.target.closest('#as>header') && !e.target.closest('button,a,input'); if ((!z && !hd) || e.button) return; e.preventDefault();
  const el = $('as'), x0 = e.clientX, y0 = e.clientY, [bx, by, bw, bh] = asBox(AP.m), pv = $('asp'); let moved = false, to = null;
  document.body.classList.add('asd'); if (z) { z.classList.add('on'); document.body.style.cursor = getComputedStyle(z).cursor; }
  const mv = ev => {
    const dx = ev.clientX - x0, dy = ev.clientY - y0, W = innerWidth, H = innerHeight;
    if (z) {      /* 크기 조절 */
      const k = z.dataset.z;
      if (AP.m === 'right') AP.w = bw - dx; else if (AP.m === 'left') AP.w = bw + dx; else if (AP.m === 'top') AP.h = bh + dy; else if (AP.m === 'bottom') AP.h = bh - dy;
      else { let x = bx, y = by, w = bw, h = bh; if (k.includes('e')) w = bw + dx; if (k.includes('s')) h = bh + dy; if (k.includes('w')) { w = bw - dx; x = bx + dx; } if (k.includes('n')) { h = bh - dy; y = by + dy; }
        if (w < 320) { if (k.includes('w')) x -= 320 - w; w = 320; } if (h < 260) { if (k.includes('n')) y -= 260 - h; h = 260; } if (y < HD) { h -= HD - y; y = HD; } if (x < 0) { w += x; x = 0; } AP.fx = x; AP.fy = y; AP.fw = Math.min(w, W - x); AP.fh = Math.min(h, H - y); }
      return asPos();
    }
    if (!moved && Math.abs(dx) + Math.abs(dy) < 6) return; /* 제목 줄을 끌면 떼어 낸다. 화면 가장자리 가까이 가져가면 그쪽에 붙는다 */
    if (!moved) { moved = true; if (AP.m !== 'float') { AP.fw = cl(AP.fw, 320, W); AP.fh = cl(AP.fh, 260, H - HD); AP.gx = Math.min(x0 - bx, AP.fw - 80); AP.gy = y0 - by; AP.m = 'float'; el.querySelectorAll('.adk button').forEach(b => b.setAttribute('aria-pressed', b.dataset.dk === 'float')); } else { AP.gx = x0 - bx; AP.gy = y0 - by; } }
    AP.fx = cl(ev.clientX - AP.gx, 0, W - 80); AP.fy = cl(ev.clientY - AP.gy, HD, H - 48); asPos();
    const G = 36; to = ev.clientX < G ? 'left' : ev.clientX > W - G ? 'right' : ev.clientY < HD + G ? 'top' : ev.clientY > H - G ? 'bottom' : null;
    if (to) { const [px, py, pw, ph] = asBox(to); Object.assign(pv.style, { left: px + 'px', top: py + 'px', width: pw + 'px', height: ph + 'px' }); } pv.hidden = !to;
  };
  const up = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); removeEventListener('pointercancel', up); document.body.classList.remove('asd'); document.body.style.cursor = ''; pv.hidden = true; if (z) z.classList.remove('on'); delete AP.gx; delete AP.gy; if (to) return asDock(to); asSave(); if (moved) asDock('float'); };
  addEventListener('pointermove', mv); addEventListener('pointerup', up); addEventListener('pointercancel', up);
});
const asBlk = b => b.ai ? `<div class="ai">${ic('chat')}<div>${X(b.ai).replace(/\n/g, '<br>')}${b.talk ? '' : '<small>AI가 정리한 답입니다. 조치 전에 아래 근거를 확인하십시오.</small>'}</div></div>` : `<div class="ab">${b.h ? `<h3>${X(b.h)}</h3>` : ''}${(b.p || []).map(x => `<p>${X(x)}</p>`).join('')}${b.rows ? `<div class="aw"><table><thead><tr>${b.head.map(x => `<th>${X(x)}</th>`).join('')}</tr></thead><tbody>${b.rows.map(r => `<tr>${r.map(x => `<td>${X(x)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>` : ''}${(b.go || []).map(g => `<button class="bt t s" data-ag="${X(g[1])}" data-aq="${X(g[2] || '')}">${X(g[0])} ${ic('rt')}</button>`).join('')}${(b.url || []).map(u => `<a class="bt t s" href="${X(u[1])}" target="_blank" rel="noopener">${X(u[0])}</a>`).join('')}</div>`;
function asDraw(busy) {
  const e = $('as'); e.hidden = false; asKeep();
  e.innerHTML = `<header><div><h2>Assistant</h2><div class="m">${ASL ? '내장 AI 사용 중. 점검 결과, 화면 설명, 일반 질문 모두 물어볼 수 있습니다. 질문은 이 어플라이언스 밖으로 나가지 않습니다.' : ASON ? 'AI 모델 연결 사용 중. 질문과 근거 자료가 등록된 AI 서버로 전송됩니다.' : '이 어플라이언스 안의 보안 권고와 점검 결과만으로 답합니다. 외부로 전송하지 않습니다.'}</div></div><div class="adk" role="group" aria-label="창 위치">${POP ? `<button data-dk="back" class="w" title="본 화면에 다시 붙이기" aria-label="본 화면에 다시 붙이기">${dkIc('right')}<span>다시 붙이기</span></button>` : DKS.map(([m, t]) => `<button data-dk="${m}" title="${t}" aria-label="${t}" aria-pressed="${AP.m === m}">${dkIc(m)}</button>`).join('')}</div>${AS.length ? `<button class="x0" data-asdl title="대화를 파일로 내려받기" aria-label="대화를 파일로 내려받기">${ic('down')}</button>` : ''}${ME.admin && !POP ? `<button class="bt t s" data-t="system">AI 설정</button>` : ''}<button class="x0" data-asx aria-label="닫기">${ic('no')}</button></header><div class="in as" id="asl">${AS.length ? '' : `<div class="ab"><p>권고 번호, CVE 번호, 제품 이름, 호스트 이름, 설정 이름으로 물어볼 수 있습니다.</p>${['무엇부터 조치해야 해?', '랜섬웨어에 쓰인 취약점이 남아 있어?', 'vCenter에 적용하지 않은 보안 권고 알려 줘', '도움말'].map(x => `<button class="bt t s" data-as="q" data-aq="${x}">${x}</button>`).join('')}</div>`}${AS.map(a => `<div class="aq">${X(a.q)}</div>${a.note ? `<div class="m an">${X(a.note)}</div>` : ''}${a.wait ? `<div class="ai w">${ic('chat')}<div>${a.wait}</div></div>` : ''}${a.b.map(asBlk).join('')}`).join('')}${busy ? '<div class="m an">답을 만드는 중입니다.</div>' : ''}</div><form class="af" id="asf"><input id="asq" maxlength="500" placeholder="예: VMSA-2026-0006이 우리 환경에 해당돼?" aria-label="질문" autocomplete="off"><button class="bt" ${busy ? 'disabled' : ''}>질문</button></form>`;
  asPos(); const l = $('asl'); l.scrollTop = l.scrollHeight; $('asf').onsubmit = ev => { ev.preventDefault(); asAsk($('asq').value); }; if (!busy) $('asq').focus();
}
async function asAsk(q) {
  q = (q || '').trim(); if (!q) return; const a = { q, b: [], note: '', busy: 1 }; AS.push(a); asDraw(true); if (POP) try { tab = opener.location.hash.slice(1).split('?')[0] || tab; } catch { }
  try { const r = await post('/api/ask/', { q, tab, h: AS.slice(0, -1).slice(-3).map(x => ({ q: x.q, a: ((x.b || []).find(b => b.ai) || {}).ai || '' })) }); if (r.ok) { const j = await r.json(); a.b = j.blocks; a.note = j.note; a.talk = j.talk; if (j.job) { a.job = j.job; if (j.talk) { a.hold = a.b; a.b = []; } a.busy = 0; asWait(a, j.job, j.state); } } else a.note = await err(r); } catch { a.note = '서버에 연결하지 못했습니다.'; }
  a.busy = 0; if (a.gone) return asPut(); if (!$('as').hidden) asDraw();
}
async function asWait(a, id, st) {
  /* 내장 AI의 답은 늦게 온다. 내장 자료의 답을 먼저 보여 주고 AI가 정리한 답은 오는 대로 위에 붙인다 */
  const t0 = Date.now(), say = s => `${s === 'ready' ? 'AI가 답을 정리하는 중입니다.' : 'AI 모델을 불러오는 중입니다.'} ${Math.round((Date.now() - t0) / 1000)}초 지남. CPU에서는 1~3분 걸릴 수 있습니다.${a.talk ? '' : ' ' + '아래 내용은 내장 자료의 답입니다.'}`;
  const paint = () => { if (!a.gone && !$('as').hidden) { const l = $('asl'), y = l.scrollTop, v = $('asq').value; asDraw(); $('asl').scrollTop = y; $('asq').value = v; } };
  a.wait = say(st); paint();
  for (let i = 0; i < 400; i++) {
    await new Promise(z => setTimeout(z, 2000)); if (a.gone) return;
    try { const r = await fetch('/api/askjob/' + id); if (!r.ok) break; const j = await r.json(); if (j.done) { a.wait = ''; if (j.ai) a.b = a.talk ? [{ ai: j.ai, talk: 1 }] : [{ ai: j.ai }].concat(a.b); else { a.note = j.note; if (a.hold) a.b = a.hold; } return paint(); } a.wait = say(j.state); paint(); } catch { break; }
  }
  a.wait = ''; a.note = '내장 AI에서 답을 받지 못해 내장 자료의 답만 표시합니다.'; if (a.hold && !a.b.length) a.b = a.hold; paint();
}
function aiCard() {
  const M = MD || {}, gb = n => (n / 1073741824).toFixed(2) + ' GB', low = M.addcpu || M.addgb;
  const run = { ready: '실행 중', starting: '모델을 불러오는 중', stopped: '멈춤(다음 질문에서 시작)' }[M.state] || '';
  const st = !M.can ? '<span class="m">사용할 수 없음</span>' : !M.installed ? '<span class="t na">모델 팩 없음</span>' : M.on ? `<span class="t pass">사용 중</span> <span class="m">실행기 ${run}</span>` : '<span class="t ask">사용 안 함</span>';
  const act = !M.can ? '' : `<button class="bt s" data-md="put">${ic('up')}모델 팩 올리기</button>${M.installed ? (M.on ? '<button class="bt t s" data-md="off">내장 AI 끄기</button>' : '<button class="bt s" data-md="on">내장 AI 켜기</button>') + '<button class="bt t s" data-md="drop">모델 팩 삭제</button>' : ''}`;
  return card('AI Assistant <span class="t ask">Preview</span>', '모델 팩을 올리면 이 어플라이언스 안에서 AI 모델이 실행되어 Assistant가 근거 자료를 문장으로 정리해 답합니다. 질문과 자료는 밖으로 나가지 않습니다.', `<div class="bs"><dl><dt>내장 AI</dt><dd>${st}</dd><dt>모델</dt><dd>${M.installed ? `<b>${X(M.name)}</b> ${X(M.version)} <span class="m">${gb(M.size)}, ${X(M.at)} 설치</span>` : '<span class="m">없음</span>'}</dd>${M.installed ? `<dt>라이선스</dt><dd>${X(M.license || '표시 없음')} <span class="m">${M.licfile ? '라이선스 원문 포함' : '라이선스 원문 없음'}</span></dd><dt>출처</dt><dd>${X(M.source || '표시 없음')}</dd><dt>SHA-256</dt><dd class="mono">${X(M.sha256)}</dd>` : ''}<dt>이 VM의 자원</dt><dd>vCPU ${M.cpu}개, 메모리 ${M.gb} GB${low ? ` <span class="t fail">부족</span> vCPU ${M.addcpu}개, 메모리 ${M.addgb} GB를 더해야 합니다.` : ''}</dd></dl><div class="ba">${act}<button class="bt t s" data-as="cfg">외부 AI 서버 연결</button><input type="file" id="mdf" accept=".tar,.gguf" hidden></div></div><div class="mdp" id="mdp" hidden><div><i id="mdb"></i></div><span id="mdt"></span></div><div class="fn">${M.can ? `모델 팩은 제품과 따로 제공합니다. 모델 파일(.gguf), model.json, LICENSE.txt를 .tar 하나로 묶은 파일이며 8 GB 이하여야 합니다. 권장 모델(약 5.7 GB)은 이 VM에 vCPU 10개, 메모리 14 GB가 있어야 합니다. 질문이 ${M.idle}분 동안 없으면 실행기를 멈춰 메모리를 돌려줍니다. 모델 팩이 없어도 Assistant는 내장 자료로 답합니다.` : '이 실행 환경에는 내장 AI 실행기가 없습니다. 외부 AI 서버 연결은 사용할 수 있습니다.'}</div>`);
}
function mdAct(k) {
  const done = async r => { if (!r.ok) return err(r); MD = await r.json(); ASL = MD.on; draw(); };
  if (k === 'on') return dlg('내장 AI 켜기', `Assistant가 <b>${X(MD.name)}</b> 모델로 답을 정리합니다. 답변은 미리 보기(Preview) 기능이며 CPU만 있는 VM에서는 1~3분 걸릴 수 있습니다. AI가 쓴 답은 조치 전에 아래 근거와 함께 확인하십시오. 외부 AI 서버 연결은 꺼집니다.`, '', '켜기', async () => done(await post2('/api/model', { do: 'on' })));
  if (k === 'off') return dlg('내장 AI 끄기', '실행기를 멈추고 Assistant가 내장 자료로만 답합니다. 모델 팩은 그대로 둡니다.', '', '끄기', async () => done(await post2('/api/model', { do: 'off' })));
  if (k === 'drop') return dlg('모델 팩 삭제', `<b>${X(MD.name)}</b> 모델 파일을 지웁니다. 다시 쓰려면 모델 팩을 다시 올려야 합니다.`, '', '삭제', async () => done(await post2('/api/model', { do: 'drop' })), true);
  const f = $('mdf'); f.value = ''; f.onchange = () => {
    const x = f.files[0]; if (!x) return; if (x.size > 8.1 * 1073741824) return dlg('모델 팩 올리기', '모델 팩은 8 GB 이하여야 합니다.', '', '확인');
    dlg('모델 팩 올리기', `<b>${X(x.name)}</b> (${(x.size / 1073741824).toFixed(2)} GB) 파일을 올립니다. 올리는 동안 이 화면을 닫지 마십시오.${MD.installed ? ' 지금 설치된 모델은 새 모델로 바뀝니다.' : ''}`, '', '올리기', async () => {
      setTimeout(() => { const p = $('mdp'); if (!p) return; p.hidden = false; document.querySelectorAll('[data-md]').forEach(b => b.disabled = true);
        const q = new XMLHttpRequest(); q.open('PUT', '/api/model'); q.setRequestHeader('X-Scan', '1'); q.setRequestHeader('Content-Type', 'application/octet-stream');
        q.upload.onprogress = e => { if (!$('mdb')) return; const r = e.loaded / e.total; $('mdb').style.width = (r * 100).toFixed(1) + '%'; $('mdt').textContent = r < 1 ? `${(e.loaded / 1073741824).toFixed(2)} / ${(e.total / 1073741824).toFixed(2)} GB` : '파일을 확인하는 중입니다.'; };
        q.onload = () => { let j = {}; try { j = JSON.parse(q.responseText); } catch { /* 본문 없음 */ } if (q.status === 200) { MD = j; toast('모델 팩을 설치했습니다.'); draw(); } else { draw(); dlg('모델 팩 올리기', X(j.msg || '모델 팩을 올리지 못했습니다.'), '', '확인'); } };
        q.onerror = () => { draw(); dlg('모델 팩 올리기', '올리는 중에 연결이 끊겼습니다. 다시 시도하십시오.', '', '확인'); }; q.send(x); }, 0);
    });
  }; f.click();
}
async function asCfg() {
  const c = await (await get('/api/assist')).json();
  dlg('AI 모델 연결', '선택 사항입니다. OpenAI 호환 API를 제공하는 사내 AI 서버를 등록하면 Assistant가 근거 자료를 문장으로 정리해 답합니다. 사용하면 질문과 근거 자료(장비 이름, 버전, 미적용 취약점 포함)가 그 서버로 전송되므로, 고객이 관리하는 서버만 등록하십시오.', `<div class="form">${fld('a-url', '서버 주소', c.url, 'placeholder="https://ai.example.com/v1" spellcheck="false" autocomplete="off"')}${fld('a-model', '모델 이름', c.model, 'autocomplete="off"')}<label for="a-key">API 키</label><input id="a-key" type="password" maxlength="400" autocomplete="off" placeholder="${c.key ? '저장된 키 유지' : '필요한 경우에만 입력'}"><label for="a-ver">인증서 확인</label><select id="a-ver"><option value="1" ${c.verify ? 'selected' : ''}>확인</option><option value="0" ${c.verify ? '' : 'selected'}>확인하지 않음</option></select><label for="a-on">사용</label><select id="a-on"><option value="1" ${c.on ? 'selected' : ''}>사용</option><option value="0" ${c.on ? '' : 'selected'}>사용 안 함</option></select></div>`, '저장', async () => { const r = await post2('/api/assist', { url: $('a-url').value.trim(), model: $('a-model').value.trim(), key: $('a-key').value, keep: true, verify: $('a-ver').value === '1', on: $('a-on').value === '1' }); if (!r.ok) return err(r); ASON = $('a-on').value === '1' && !!$('a-url').value.trim(); if (ASON) ASL = false; if ($('dr').dataset.d === 'ask') asDraw(); if (tab === 'system') { SY = null; draw(); } });
}
function upDlg() {
  const f = $('upf'); f.value = ''; f.onchange = async () => {
    const x = f.files[0]; if (!x) return; if (x.size > 64e6) return dlg('업그레이드 파일 올리기', '파일이 너무 큽니다. 제품 업그레이드 파일(.vup)인지 확인하십시오.', '', '확인');
    const t = await x.text(); dlg('업그레이드 파일 올리기', `<b>${X(x.name)}</b> 파일의 서명을 확인한 뒤 제품을 업그레이드합니다. 서비스가 1분쯤 멈추며, 끝나면 다시 로그인해야 합니다.`, '', '업그레이드', async () => {
      const r = await post2('/api/upgrade', { file: t }); if (!r.ok) return err(r); const m = await r.json(); $('dg').innerHTML = `<form><h2>제품 업그레이드</h2><p>버전 ${X(m.version)}(으)로 올리고 있습니다. 이 창을 닫지 마십시오.</p><div class="m" id="upw">적용 중</div></form>`;
      for (let i = 0; i < 90; i++) { await new Promise(z => setTimeout(z, 3000)); try { const j = await (await fetch('/api/me')).json(); if (j.ver === m.version) return location.reload(); const u = await fetch('/api/upgrade'); if (u.ok) { const s = await u.json(); if (!s.pending && s.last && s.last.ok === false) { $('upw').textContent = '업그레이드하지 못했습니다. 이전 버전으로 계속 사용합니다. ' + s.last.msg; SY = null; return null; } } } catch { /* 서비스가 다시 시작되는 중 */ } }
      $('upw').textContent = '시간 안에 끝나지 않았습니다. 잠시 뒤 화면을 새로 고쳐 버전을 확인하십시오.'; return null; });
  }; f.click();
}
function baseDlg(k) {
  const done = async r => { if (!r.ok) return err(r); ME.base = await r.json(); toast('점검 기준을 바꿨습니다. 저장된 결과를 새 기준으로 다시 판정합니다.'); if (cur) await load(); else draw(); };
  if (k === 'drop') return dlg('제품에 포함된 판으로 되돌리기', `갱신 파일을 치우고 제품에 포함된 판(${ME.base.builtin})으로 판정합니다. 저장된 점검 결과도 그 판으로 다시 판정합니다.`, '', '되돌리기', async () => done(await post2('/api/baseline', { do: 'drop' })));
  const f = $('bsf'); f.value = ''; f.onchange = async () => {
    const x = f.files[0]; if (!x) return; if (x.size > 1500000) return dlg('갱신 파일 올리기', '파일이 너무 큽니다. 점검 기준 갱신 파일(.vsb)인지 확인하십시오.', '', '확인');
    const t = await x.text(); dlg('갱신 파일 올리기', `<b>${X(x.name)}</b> 파일의 서명을 확인한 뒤 점검 기준을 바꿉니다. 지금 쓰는 기준일은 ${ME.base.made}입니다.`, '', '올리기', async () => done(await post2('/api/baseline', { do: 'put', file: t })));
  }; f.click();
}
const STY = [['navy', 'Classic Navy', '남색 머리띠 표지'], ['slate', 'Executive Slate', '짙은 회색 전면 표지'], ['teal', 'Modern Teal', '청록 세로 띠'], ['mono', 'Minimal Mono', '흑백 인쇄용'], ['burgundy', 'Burgundy', '자주색 머리띠 표지']];
const stySel = (id, v) => `<span class="lb" id="${id}-l">보고서 스타일</span><div class="stp" role="radiogroup" aria-labelledby="${id}-l"><input type="hidden" id="${id}" value="${v || 'navy'}">${STY.map(s => `<button type="button" role="radio" data-sty="${id}" data-v="${s[0]}" aria-checked="${s[0] === (v || 'navy')}" title="${s[2]}"><i class="sty-${s[0]}"><u></u><u></u><u></u></i><span>${s[1]}</span><small>${s[2]}</small></button>`).join('')}</div>`;
function userDlg(k, n) {
  const send = async q => { const r = await post2('/api/users', q); if (!r.ok) return err(r); US = null; draw(); };
  if (k === 'add') return dlg('사용자 추가', '처음 암호를 정해 사용자에게 전달합니다. 사용자는 처음 로그인할 때 암호를 바꾸고 2단계 인증을 등록합니다.', `<div class="form">${fld('u-n', '아이디', '', 'required autocapitalize="none" spellcheck="false" maxlength="32" autocomplete="off"')}${PWF('u-p', 'u-c')}</div>`, '추가', async () => $('u-p').value !== $('u-c').value ? '새 암호가 서로 다릅니다.' : send({ do: 'add', name: $('u-n').value.trim(), pw: $('u-p').value }));
  if (k === 'pw') return dlg('암호 초기화', `<b>${X(n)}</b> 사용자의 암호를 새로 정합니다. 사용자는 다음 로그인에서 암호를 바꿔야 합니다.`, `<div class="form">${PWF('u-p', 'u-c')}</div>`, '초기화', async () => $('u-p').value !== $('u-c').value ? '새 암호가 서로 다릅니다.' : send({ do: 'pw', name: n, pw: $('u-p').value }));
  const M = { mfa: ['2단계 인증 초기화', '사용자의 2단계 인증 등록을 지웁니다. 사용자는 다음 로그인에서 다시 등록합니다.', '초기화'], off: ['사용 중지', '사용자가 로그인할 수 없게 합니다. 열려 있는 접속도 끊습니다.', '사용 중지'], on: ['사용 재개', '사용자가 다시 로그인할 수 있게 합니다.', '사용 재개'], del: ['사용자 삭제', '사용자 계정을 삭제합니다. 감사 기록은 남습니다.', '삭제'] }[k];
  dlg(M[0], `<b>${X(n)}</b> ${M[1]}`, '', M[2], () => send({ do: k, name: n }), k === 'del');
}
const mfaBody = k => `<div class="mfa"><div class="qr" id="m-q" role="img" aria-label="인증 앱 등록용 QR 코드"></div><div><p>1. 휴대폰의 인증 앱(Google Authenticator, Microsoft Authenticator 등)으로 QR 코드를 스캔합니다. 스캔할 수 없으면 아래 키를 직접 입력합니다.</p><code class="key">${k.secret.replace(/(.{4})/g, '$1 ').trim()}</code><p>2. 앱에 표시된 6자리 코드를 입력합니다.</p><input id="m-c" type="text" inputmode="numeric" autocomplete="one-time-code" maxlength="7" placeholder="123456" aria-label="인증 코드" required></div></div>`;
const mfaQR = k => { try { $('m-q').replaceChildren(LQR.svg(k.uri, 184)); } catch { $('m-q').hidden = true; } $('m-c').focus(); };
const mfaSend = async () => { const r = await post2('/api/mfa', { do: 'confirm', code: $('m-c').value }); return r.ok ? '' : err(r); };
function mfaDlg() {
  dlg('2단계 인증 다시 등록', '휴대폰을 바꿀 때 사용합니다. 지금 인증 앱에 표시된 코드를 입력하면 새 키를 발급합니다. 새 키를 등록하면 이전 키는 쓸 수 없습니다.', `<div class="form">${fld('m-o', '현재 인증 코드', '', 'inputmode="numeric" autocomplete="one-time-code" maxlength="7" required')}</div>`, '다음', async () => {
    const r = await post2('/api/mfa', { do: 'begin', code: $('m-o').value }); if (!r.ok) return err(r); const k = await r.json();
    dlg('2단계 인증 다시 등록', '새 키를 인증 앱에 등록합니다.', mfaBody(k), '등록', async () => { const m = await mfaSend(); if (m) return m; toast('2단계 인증을 다시 등록했습니다.'); }); mfaQR(k); return null;
  });
}
/* 처음 로그인: 암호 변경과 2단계 인증 등록을 마쳐야 다음 화면으로 간다 */
async function needForm(m) {
  const f = $('nf'), out = '<button type="button" class="lk" id="n-x">로그아웃</button>'; $('lf').hidden = true; f.hidden = false;
  if (m.need === 'pw') {
    f.innerHTML = `<h1>암호 변경</h1><p>처음 로그인했습니다. 관리자가 정한 암호를 새 암호로 바꾸십시오. 10자 이상이며 영문, 숫자, 특수문자를 모두 사용합니다. 바꾼 뒤 새 암호로 다시 로그인합니다.</p><label for="n-o">현재 암호</label><input id="n-o" type="password" autocomplete="current-password" required><label for="n-p">새 암호</label><input id="n-p" type="password" autocomplete="new-password" required><label for="n-c">새 암호 확인</label><input id="n-c" type="password" autocomplete="new-password" required><button class="bt">변경</button><div class="err" id="n-e" role="alert"></div>${out}`;
    f.onsubmit = async e => { e.preventDefault(); if ($('n-p').value !== $('n-c').value) { $('n-e').textContent = '새 암호가 서로 다릅니다.'; return; } const r = await post2('/api/password', { old: $('n-o').value, pw: $('n-p').value }); if (!r.ok) { $('n-e').textContent = await err(r); return; } gate(); }; $('n-o').focus();
  } else {
    f.innerHTML = `<h1>2단계 인증 등록</h1><p>이 도구는 암호와 함께 휴대폰 인증 앱의 6자리 코드로 로그인합니다. 암호가 유출되어도 코드 없이는 로그인할 수 없습니다.</p><div id="n-b"></div><button class="bt">등록</button><div class="err" id="n-e" role="alert"></div>${out}`;
    const r = await post2('/api/mfa', { do: 'begin' }); if (!r.ok) { $('n-e').textContent = await err(r); } else { const k = await r.json(); $('n-b').innerHTML = mfaBody(k); mfaQR(k); }
    f.onsubmit = async e => { e.preventDefault(); const x = await mfaSend(); if (x) { $('n-e').textContent = x; $('m-c').value = ''; $('m-c').focus(); return; } gate(); };
  }
  $('n-x').onclick = async () => { await post2('/api/logout'); gate(); };
}

/* ── 머리띠 메뉴 ── */
function pop(at, h, fn) { const p = $('pop'), r = at.getBoundingClientRect(); if (!p.hidden && p.at === at) { p.hidden = true; return; } p.at = at; p.innerHTML = h; p.hidden = false; p.style.top = r.bottom + 'px'; p.style.left = Math.min(r.left, innerWidth - p.offsetWidth - 8) + 'px'; p.onclick = e => { const b = e.target.closest('button'); if (b) { p.hidden = true; at.focus(); fn(b.dataset.p); } }; p.setAttribute('role', 'menu'); const B = [...p.querySelectorAll('button')]; B.forEach(b => b.setAttribute('role', 'menuitem')); (B.find(b => b.classList.contains('on')) || B[0])?.focus();
  p.onkeydown = e => { const i = B.indexOf(document.activeElement); if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); B[(i + (e.key === 'ArrowDown' ? 1 : B.length - 1)) % B.length].focus(); } else if (e.key === 'Home' || e.key === 'End') { e.preventDefault(); B[e.key === 'Home' ? 0 : B.length - 1].focus(); } else if (e.key === 'Tab') { p.hidden = true; at.focus(); } else if (e.key === 'Escape') { e.stopPropagation(); p.hidden = true; at.focus(); } }; }
$('envb').onclick = e => { e.stopPropagation(); pop($('envb'), L.map(l => `<button data-p="${l.key}" class="${l.key === cur ? 'on' : ''}"><b>${X(l.name)}</b><span>${X(l.vc)}${l.at ? ' · 점검 ' + when(l.at) : ' · 점검 전'}</span></button>`).join('') + `${L.length ? '<hr>' : ''}<button data-p="+">환경 등록</button>`, k => { if (k === '+') return envDlg(); cur = k; load(); }); };
$('me').onclick = e => { e.stopPropagation(); pop($('me'), `<button data-p="pw">암호 변경</button>${ME.mfa ? '<button data-p="mf">2단계 인증 다시 등록</button>' : ''}<button data-p="ab">제품 정보</button><button data-p="lg">${LG0 === 'en' ? '한국어로 보기' : '영어로 보기'}</button><hr><button data-p="out">로그아웃</button>`, async k => { if (k === 'pw') pwDlg(); else if (k === 'mf') mfaDlg(); else if (k === 'ab') about(); else if (k === 'lg') lang(LG0 === 'en' ? 'ko' : 'en'); else { await post2('/api/logout'); gate(); } }); };
$('ask').onclick = async () => { if (APW && !APW.closed) return APW.focus(); if (APW) return asIn(); if (!$('as').hidden) return asHide(); try { const j = await (await get('/api/assist')).json(); ASON = j.on; ASL = !!j.local; } catch { ASON = false; ASL = false; } asDraw(); };
const paint = () => { $('ask').innerHTML = ic('chat') + '<span>Assistant</span>'; $('theme').innerHTML = ic(document.documentElement.dataset.theme === 'dark' ? 'sun' : 'moon'); }; $('theme').onclick = () => { const t = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'; document.documentElement.dataset.theme = t; localStorage.setItem('theme', t); paint(); };

/* ── 로그인 ── */
const LG0 = document.documentElement.lang === 'ko' ? 'ko' : 'en';
const lang = v => { document.cookie = 'lang=' + v + '; Path=/; Max-Age=31536000; SameSite=Strict'; location.reload(); };
$('lang').value = LG0; $('lang').onchange = e => lang(e.target.value);
const feats = n => { $('lf4').innerHTML = [['bug', '보안 취약점 대조', '2020년 이후 발표된 VMware 보안 권고 #건과 미국 CISA의 실제 악용 목록을 현재 버전과 비교합니다.', n[0]], ['gear', '보안 설정 점검', 'Broadcom 공식 보안 기준과 KISA 가상화 장비 기준의 #개 항목을 확인합니다.', n[1] + n[2]], ['ok', '읽기 전용', '장비를 변경하지 않으며 장비 암호를 저장하지 않습니다. 인터넷 연결 없이 동작합니다.'], ['plan', '조치 계획과 보고서', '조치할 항목을 급한 순서로 정리하고 PDF 보고서와 Excel 조치 목록을 만듭니다.']].map(f => `<li>${ic(f[0])}<div><b>${f[1]}</b><p>${f[2].replace('#', f[3])}</p></div></li>`).join(''); };
async function gate() {
  const m = await (await fetch('/api/me')).json(); if (JSV && m.js !== JSV) return location.reload(); JSV = m.js; ver = m.ver; feats(m.n); $('ver').textContent = '버전 ' + m.ver; $('app').hidden = !m.ok; $('login').hidden = m.ok; $('pop').hidden = true; if ($('dg').open) $('dg').close(); clearTimeout(PT); paint(); ME = m; $('me').innerHTML = ic('user') + `<span>${X(m.name || 'admin')}</span>` + ic('dn'); $('lf').hidden = false; $('nf').hidden = true; $('nf').innerHTML = ''; $('l3w').hidden = true; $('l3').value = '';
  if (m.ok && m.need) { $('app').hidden = true; $('login').hidden = false; return needForm(m); }
  if (m.ok) { const HP = hp(), t = HP.t; tab = MENU.some(g => g[1].some(x => x[0] === t)) && ((t !== 'users' && t !== 'system') || m.admin) ? t : 'home'; let K = null; try { K = JSON.parse(sessionStorage.getItem('vmsec-st')); } catch { } if (POP) { document.body.classList.add('aspop'); document.title = 'Assistant'; await list(localStorage.getItem('vmsec-ask') || ''); asTake(); try { const j = await (await get('/api/assist')).json(); ASON = j.on; ASL = !!j.local; } catch { } return asDraw(); } reset(); await list(); if (K && K.tab === tab && K.cur === cur) { Object.assign(F, K.F || {}); sub = K.sub || ''; SO = K.SO || {}; stage = K.stage || 1; } if (HP.has) { Object.assign(F, HP.F); sub = HP.sub; } await load(); { const d0 = HP.has ? HP.d : K && K.tab === tab && K.cur === cur ? K.DR : ''; if (d0 && D) { try { openDr(d0, 1); } catch { } } } try { const a = JSON.parse(sessionStorage.getItem('vmsec-ass') || 'null'); if (a && a.AS && a.AS.length && !AS.length) { asTake(a.AS); if (a.on) { try { const j = await (await get('/api/assist')).json(); ASON = j.on; ASL = !!j.local; } catch { } asDraw(true); } } } catch { } return; }
  D = null; L = []; cur = ''; J = {}; $('body').innerHTML = ''; closeDr(); if (POP) return close(); AS = []; $('as').innerHTML = ''; asHide(); try { sessionStorage.removeItem('vmsec-ass'); sessionStorage.removeItem('vmsec-st'); } catch { } if (APW) { try { APW.close(); } catch { } APW = null; } setup = m.setup; $('lp').textContent = setup ? '처음 접속했습니다. 관리자 아이디는 admin입니다. 사용할 암호를 정하십시오. 10자 이상이며 영문, 숫자, 특수문자를 모두 사용합니다.' : '취약점과 보안 설정을 점검하고 조치할 순서를 정리합니다.'; $('l2w').hidden = !setup; $('l0').value = setup ? 'admin' : ''; $('l0').readOnly = setup; $('l1').value = $('l2').value = ''; $('le').textContent = ''; $(setup ? 'l1' : 'l0').focus();
}
$('lf').onsubmit = async e => { e.preventDefault(); if (setup && $('l1').value !== $('l2').value) { $('le').textContent = '암호가 서로 다릅니다.'; return; } const r = await post2(setup ? '/api/setup' : '/api/login', { id: $('l0').value.trim(), pw: $('l1').value, otp: $('l3w').hidden ? '' : $('l3').value }); if (!r.ok) { const j = await r.json().catch(() => ({})); if (j.mfa) { $('l3w').hidden = false; $('l3').value = ''; $('l3').focus(); $('le').textContent = j.msg || ''; return; } $('le').textContent = j.msg || '처리하지 못했습니다.'; return; } $('l1').value = $('l2').value = ''; gate(); };
gate();
