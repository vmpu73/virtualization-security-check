# -*- coding: utf-8 -*-
"""고객 전달용 보고서. PDF(HTML → Chrome 인쇄)와 조치 관리용 Excel을 만든다. 화면과 같은 계산 결과(rules.evaluate)를 쓴다."""
import html, io, os, re, shutil, subprocess, tempfile
import adopt, figs, dash
H = os.path.dirname(os.path.abspath(__file__))
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
SN = {'fail': '미충족', 'review': '확인 필요', 'pass': '충족', 'na': '해당 없음', 'ask': '고객 확인', 'unread': '미수집'}
VN = {'fail': '미적용', 'review': '확인 필요', 'pass': '적용됨', 'na': '해당 없음'}
ORDER = ['fail', 'review', 'ask', 'unread', 'pass', 'na']
DS = lambda s: s.replace(' — ', ': ') if isinstance(s, str) else s
X = lambda s: html.escape(DS(str('' if s is None else s)))
PR = {'P0': '최우선', 'P1': '권장', 'P2': '선택'}.get
def tag(s, n=None): return '<span class="t %s">%s</span>' % (s, X(n or SN[s]))
def table(head, rows, w=None, cls=''):
    c = '<colgroup>%s</colgroup>' % ''.join('<col style="width:%s%%">' % x for x in w) if w else ''
    return '<table class="%s">%s<thead><tr>%s</tr></thead><tbody>%s</tbody></table>' % (cls, c, ''.join('<th>%s</th>' % X(h) for h in head), ''.join('<tr>%s</tr>' % ''.join('<td>%s</td>' % v for v in r) for r in rows) or '<tr><td colspan="%d">해당 없음</td></tr>' % len(head))
CSS = '''@page{size:A4;margin:19mm 16mm 18mm;@bottom-left{content:"%s";font:8pt "Malgun Gothic","NanumGothic","Noto Sans CJK KR";color:#6b7884}@bottom-right{content:counter(page) " / " counter(pages);font:8pt "Malgun Gothic","NanumGothic","Noto Sans CJK KR";color:#6b7884}}@page:first{margin:0;@bottom-left{content:""}@bottom-right{content:""}}
*{box-sizing:border-box}body{margin:0;font:10pt/1.7 "Malgun Gothic","Apple SD Gothic Neo","NanumGothic","Noto Sans CJK KR",sans-serif;color:#1d2a35;word-break:keep-all;overflow-wrap:break-word;-webkit-print-color-adjust:exact}
.cover{height:297mm;padding:0 24mm;break-after:page;position:relative}.cover:before{content:"";position:absolute;top:0;left:0;right:0;height:118mm;background:#1B3A5C}.cover .o{position:absolute;top:26mm;color:#c7d5e2;font-size:11pt}.cover h1{position:absolute;top:58mm;margin:0;color:#fff;font-size:29pt;line-height:1.4;border:0;padding:0}.cover table{position:absolute;top:142mm;left:24mm;width:162mm;font-size:11pt}.cover td{padding:3.4mm 3mm}.cover td:first-child{width:38mm;color:#52616e;background:#f5f7f9}.cover .c{position:absolute;bottom:24mm;left:24mm;right:24mm;font-size:9pt;color:#52616e;border-top:.4mm solid #1B3A5C;padding-top:4mm}
h1{font-size:17pt;color:#1B3A5C;border-bottom:.6mm solid #1B3A5C;padding-bottom:2mm;margin:0 0 5mm;break-before:page;break-after:avoid}h2{font-size:12.5pt;color:#1B3A5C;margin:8mm 0 2mm;break-after:avoid}h2+p{break-after:avoid}p{margin:0 0 3mm}
table{border-collapse:collapse;width:100%%;font-size:9pt;line-height:1.55;table-layout:fixed;margin:0 0 4mm}th{background:#EEF1F4;font-weight:700;text-align:left}td,th{border:.2mm solid #b9c3cc;padding:1.6mm 2.2mm;vertical-align:top;overflow-wrap:anywhere}tr{break-inside:avoid}thead{display:table-header-group}.s{font-size:8pt}.s td,.s th{padding:1mm 1.8mm}
.t{display:inline-block;font-size:8pt;font-weight:700;border-radius:1mm;padding:0 1.6mm;white-space:nowrap}.fail{background:#fbe6e4;color:#a4211a}.pass{background:#e2f1ea;color:#1f5c43}.review{background:#fdf0d5;color:#7a4f00}.ask,.unread{background:#e4edf6;color:#28507c}.na{background:#edf0f2;color:#54626d}.kev{background:#a4211a;color:#fff}
.k{display:flex;margin:4mm 0 6mm}.k div{flex:1 1 0;margin-right:3mm;border:.3mm solid #b9c3cc;border-top:1mm solid #1B3A5C;padding:3mm 3.5mm}.k div:last-child{margin-right:0}.k b{display:block;font-size:19pt;line-height:1.3}.k div>span{font-size:9pt;font-weight:700}.k small{display:block;font-size:8pt;color:#52616e;line-height:1.5}
.v{border-left:1.4mm solid #a4211a;background:#faf5f4;padding:4mm 5mm;margin-bottom:5mm;break-inside:avoid}.v b{font-size:12pt}.v.g{border-color:#2F7A5C;background:#f3f8f5}
.b{display:flex;height:4mm;gap:.4mm;margin-top:1mm}.b i{display:block}.b .f{background:#c4312b}.b .r{background:#e0a100}.b .p{background:#2f8f68}.b .a{background:#3b6ea5}.b .n{background:#ccd3d9}.lg{font-size:8.5pt;margin-bottom:2mm}.lg i{display:inline-block;width:3mm;height:3mm;margin:0 1mm 0 4mm;vertical-align:-.4mm}
td .id{white-space:nowrap;font-size:8.5pt}table.one{break-inside:avoid}.toc{list-style:none;padding:0}.toc li{border-bottom:.2mm solid #dfe5e9;padding:2.4mm 1mm;font-size:11pt}.m{color:#52616e;font-size:8.5pt}.fig{margin:2mm 0 1mm;break-inside:avoid}.fig svg{width:100%%;height:auto;display:block}.fc{font-size:8.5pt;color:#52616e;text-align:center;margin:0 0 4mm}.np{break-before:page;margin-top:0}.c-on{background:#2F7A5C;color:#fff}.c-part{background:#e2f1ea;color:#1f5c43}.c-ready{background:#e4edf6;color:#1B6EA8}.c-prep{background:#fdf0d5;color:#7a4f00}.c-lic{background:#f1ecf7;color:#553a78}.c-unk,.c-na{background:#edf0f2;color:#54626d}ul{margin:0 0 4mm;padding-left:5mm}'''
SEC = ['보안진단 요약', '점검 개요', '보안 취약점 점검 결과', '보안 설정 점검 결과', '국내 기준(KISA) 점검 결과', '공격 시나리오별 방어 상태', '조치 계획', '확인이 필요한 항목', '보안 강화 제안']
APX = ['부록 A. 보안 통제 전체 결과', '부록 B. 보안 권고(VMSA) 전체 대조 결과', '부록 C. 점검 기준과 한계']
def kv(v): return tag('kev', '랜섬웨어 악용') if v['kev']['ransom'] else tag('kev', '실제 악용') if v['kev']['on'] else ''
def page(r, m):
    c, v, I = r['cnt'], r['vcnt'], r['items']; o = []; h = lambda i: '<h1>%d. %s</h1>' % (i + 1, SEC[i]); srt = lambda x: sorted(x, key=lambda i: (ORDER.index(i['status']), i['prio'] or 'P1'))
    o.append('<section class="cover"><div class="o">%s</div><h1>VMware 가상화 환경<br>보안점검 결과 보고서</h1><table>%s</table><div class="c">이 보고서에는 장비 이름, 버전, 미적용 취약점이 들어 있습니다. 대외비로 관리하고 조치 담당자에게만 전달하십시오.</div></section>' % (X(m['org']),
        ''.join('<tr><td>%s</td><td>%s</td></tr>' % (a, X(b)) for a, b in [('고객사', m['customer']), ('점검 대상', m['target']), ('점검 일시', r['at'].replace('T', ' ')[:16]), ('작성일', m['date']), ('작성', m['org']), ('상태', '확인 대기 %d건을 포함한 중간본' % r['open'] if r['open'] else '최종본')])))
    o.append('<h1 style="break-before:auto">목차</h1><ul class="toc">%s</ul>' % ''.join('<li>%s</li>' % X(x) for x in ['%d. %s' % (i + 1, s) for i, s in enumerate(SEC)] + APX))
    # 1 요약
    op = sum(p['s'] == 'fail' for p in r['path']); bad = v['fail'] or c['fail']
    o.append(h(0) + dash.summary(r, table, tag) + '<h2 class="np">취약점과 설정 요약</h2><div class="v%s"><b>%s</b><br>%s</div>' % ('' if bad else ' g', ('이미 실제 공격에 쓰인 취약점이 남아 있어 보안 패치가 가장 급합니다.' if v['kev'] else '보안 권고 %d건을 적용해야 합니다.' % v['fail'] if v['fail'] else '확인한 범위에서 미적용 보안 권고는 없습니다. 설정 보완이 필요합니다.' if bad else '확인한 범위에서 미충족 항목이 없습니다.'),
        '미적용 보안 권고 %d건 가운데 %d건은 미국 CISA가 실제 공격에 쓰인 것으로 확인했습니다. 설정은 판정한 %d개 가운데 %d개가 권장값과 다릅니다.%s' % (v['fail'], v['kev'], c['pass'] + c['fail'], c['fail'], ' 공격 시나리오 %d단계 가운데 %d단계는 막는 설정이 없습니다.' % (len(r['path']), op) if op else '')))
    o.append('<div class="k"><div><span>미적용 보안 권고</span><b>%d건</b><small>실제 악용 %d건, 랜섬웨어 악용 %d건</small></div><div><span>설정 미충족</span><b>%d개</b><small>충족 %d개</small></div><div><span>확인 대기</span><b>%d건</b><small>담당자 확인이 필요한 항목</small></div><div><span>점검한 기준</span><b>%d개</b><small>공식 통제 %d · 자체 %d, 권고 %d건 별도</small></div></div>' % (v['fail'], v['kev'], v['ransom'], c['fail'], c['pass'], r['open'], r['official'] + r['own'], r['official'], r['own'], v['total']))
    o.append('<h2>먼저 조치할 항목</h2>' + table(['No', '구분', '항목', '현재 상태', '올릴 버전 · 이유'], [[i, t['kind'], '<b>%s</b>' % X(t['t']), X(t['v']), X(t['to'])] for i, t in enumerate(r['top'], 1)], [6, 13, 21, 26, 34]))
    o.append('<h2>제품별 상태</h2>' + prod(r))
    # 2 개요
    o.append(h(1) + '<h2>목적</h2><p>VMware 가상화 환경이 알려진 보안 위협에 얼마나 대비되어 있는지 확인하고, 조치할 내용과 순서를 정하기 위한 점검입니다.</p><h2>대상 환경</h2>' + table(['구분', '내용'], [['vCenter', X('%s — %s (빌드 %s)' % (r['server'], r['version'], r['build']))], ['ESX 호스트', X(', '.join('%s %d대' % a for a in r['hostver'].items()) + ('' if r['read'] == r['hosts'] else ' (이 중 %d대만 설정을 읽음)' % r['read']))], ['가상 머신', '%d대' % r['vms']], ['NSX', '포함' if r['nsx'] else '포함하지 않음']], [22, 78]))
    o.append('<h2>방법</h2><p>vCenter, ESX, NSX에 접속해 설정값과 버전을 읽기만 했습니다. 설정을 바꾸거나 장비에 프로그램을 설치하지 않았습니다. 읽은 값을 아래 기준과 비교해 자동으로 판정하고, 장비에서 읽을 수 없는 항목은 담당자 확인으로 채웁니다.</p><h2>점검 기준</h2>' + table(['기준 자료', '발행', '사용한 내용', '판'], [[X(s['name']), X(s['org']), X(s['what']), X(s['ver'])] for s in r['basis']['src']], [31, 20, 33, 16]) + '<h2>결과 구분</h2>' + table(['표시', '뜻'], [[tag(a, b), X(d)] for a, b, d in r['basis']['rule']], [18, 82], 'one'))
    # 3 취약점
    vb = [x for x in r['vuln'] if x['status'] == 'fail']; vr = [x for x in r['vuln'] if x['status'] == 'review']
    vt = lambda L: table(['권고 번호', '제품', '내용', '현재 → 수정 버전', '점수 · 악용'], [['<span class="id">%s</span><br><span class="m">%s</span>' % (X(x['id']), x['date']), X('%s (%s)' % (x['comp'], x['n'])), X(x['what']) + '<br><span class="m">%s</span>' % X(', '.join(x['cves'])), X(x['cur']) + ' → <b>%s</b>' % X(x['fix']), '%s %s' % (x['cvss'], kv(x))] for x in L], [17, 14, 33, 20, 16])
    o.append(h(2) + '<p>2020년 이후 VMware 보안 권고 %d건을 모두 대조했습니다. 미적용 %d건, 확인 필요 %d건, 적용됨 또는 영향 없음 %d건이며, 나머지 %d건은 이 환경에 없는 제품 · 버전의 권고입니다.</p><h2>미적용 권고</h2>' % (v['total'], v['fail'], v['review'], v['pas'], v['na']) + vt(vb) + '<h2>확인이 필요한 권고</h2><p>권고가 수정 버전 대신 문서로 안내하거나, 버전만으로 적용 여부를 단정할 수 없는 경우입니다.</p>' + vt(vr))
    # 4 설정
    K = [('fail', 'f'), ('review', 'r'), ('pass', 'p'), ('ask', 'a'), ('unread', 'a'), ('na', 'n')]
    o.append(h(3) + '<h2>영역별 결과</h2><div class="lg"><i style="background:#c4312b"></i>미충족<i style="background:#e0a100"></i>확인 필요<i style="background:#2f8f68"></i>충족<i style="background:#3b6ea5"></i>고객 확인 · 미수집<i style="background:#ccd3d9"></i>해당 없음</div>' + table(['영역', '분포', '미충족', '확인 필요', '충족', '고객 확인', '해당 없음'], [[X(a['area']), '<div class="b">%s</div>' % ''.join('<i class="%s" style="flex:%d"></i>' % (k, a[s]) for s, k in K if a[s]), a['fail'], a['review'], a['pass'], a['ask'] + a['unread'], a['na']] for a in r['areas']], [19, 23, 10, 10, 11, 14, 13]))
    o.append('<h2>미충족 항목</h2>')
    for a in r['areas']:
        L = [i for i in srt(I) if i['area'] == a['area'] and i['status'] == 'fail']
        if L: o.append('<h2 style="font-size:10.5pt;margin-top:5mm">%s (%d개)</h2>' % (X(a['area']), len(L)) + table(['항목', '현재 상태', '권장값', '위험'], [['<b>%s</b><br><span class="m">%s</span>' % (X(i['title']), X(i['no'])) + ('<br>' + tag('na', '예외') + ' ' + X(i['ans'].get('note')) if i.get('ans', {}).get('s') == 'exc' else ''), X(i['value']), X(i['want'] or '자체 기준'), X(i['why'])] for i in L], [27, 23, 18, 32]))
    # 5 KISA
    k = r['kcnt']; o.append(h(4) + '<p>한국인터넷진흥원의 주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드 2026판에서 가상화 장비 25개 항목을 판정했습니다. 미충족 %d개, 충족 %d개, 담당자 확인 %d개, 해당 없음 %d개입니다. 가이드에 따라 최종 판단은 기관의 정책과 운영 상황을 함께 고려합니다.</p>' % (k['fail'], k['pass'], k['review'] + k['unread'], k['na']) + table(['코드', '점검 항목', '양호 기준', '현재 상태', '결과'], [[q['code'] + '<br><span class="m">%s</span>' % q['sev'], '<b>%s</b>' % X(q['title']), X(q['want']), X(q['v']) + ('<br><span class="m">%s</span>' % X(q['note']) if q['note'] else ''), tag(q['s'])] for q in r['kisa']], [9, 21, 22, 32, 16], 's'))
    # 6 시나리오
    o.append(h(5) + '<p>관리자 계정 탈취에서 전체 암호화까지 이어지는 공격을 7단계로 나누고, 단계마다 막는 설정이 있는지 본 결과입니다. 설정값으로 판정했으며 실제로 공격해 본 것은 아닙니다.</p>' + table(['단계', '공격 내용', '막는 설정과 현재 상태', '판정'], [[i, '<b>%s</b><br>%s' % (X(p['t']), X(p['d'])), '<br>'.join('%s %s' % (tag(q['s']), X(q['t'] + ' — ' + q['v'])) for q in p['checks']) + ('<br><span class="m">%s</span>' % X(p['note']) if p['note'] else ''), tag(p['s'], pw(p))] for i, p in enumerate(r['path'], 1)], [9, 30, 41, 20]))
    SM = r.get('sim') or {}; SV = {'open': ('fail', '끝까지 진행됨'), 'part': ('review', '진행될 수 있음'), 'block': ('pass', '중간에 차단됨')}
    if SM.get('n'):
        o.append('<h2 class="np">시나리오별 공격 시뮬레이션</h2><p>점검에서 읽은 설정값으로 공격 시나리오 %d가지가 어느 단계까지 진행되는지 계산한 결과입니다. 장비에는 아무것도 보내지 않았으며 실제로 공격해 본 것은 아닙니다. 단계마다 막는 설정이 모두 충족이면 차단, 모두 미충족이면 열려 있음, 섞여 있으면 일부 막음으로 계산했습니다.</p>' % SM['n']
            + table(['No', '시나리오', '공격 목표', '현재 결과', '진행 단계', '차단되는 조치 단계'], [[x['no'], '<b>%s</b><br><span class="m">%s</span>' % (X(x['t']), X(x['who'])), X(x['goal']), tag(*SV[x['v']]), '%d / %d' % (x['reach'], x['n']), X('현재 차단됨' if x['v'] == 'block' else '%d단계 조치 뒤' % x['fix'] if x['fix'] else '조치 계획만으로는 차단되지 않음')] for x in SM['list']], [6, 25, 23, 19, 10, 17], 's'))
        for x in [q for q in SM['list'] if q['v'] != 'block'][:4]:
            o.append('<h2 style="font-size:10.5pt;margin-top:6mm">%d. %s</h2><p>%s</p>' % (x['no'], X(x['t']), X(x['d'])) + table(['단계', '공격 내용', '공격 기법', '막는 설정과 현재 상태', '판정'], [[q['no'], '<b>%s</b><br>%s' % (X(q['t']), X(q['d'])), X(q['tid']), '<br>'.join('%s %s' % (tag(c['s']), X(c['t'] + (' — ' + c['v'] if c['v'] else ''))) for c in q['checks']) or X('읽은 값 없음'), tag({'na': 'ask'}.get(x['runs'][0]['s'][i], x['runs'][0]['s'][i]), {'fail': '막지 못함', 'review': '일부만 막음', 'pass': '막음', 'na': '고객 확인'}[x['runs'][0]['s'][i]])] for i, q in enumerate(x['steps'])], [7, 28, 11, 39, 15], 's'))
        o.append('<p class="m">공격 기법 번호는 MITRE ATT&amp;CK의 기법 번호입니다. 나머지 시나리오의 단계별 내용은 프로그램의 공격 시나리오 화면에서 확인합니다.</p>')
    # 7 조치
    o.append(h(6) + '<p>기간은 일반적인 제안이며, 업무 일정과 변경 절차에 맞춰 조정합니다. 담당자와 목표일은 함께 전달하는 Excel 파일에서 관리합니다.</p>')
    for n, s in enumerate(r['stage'], 1):
        o.append('<h2>%s. %s (%s)</h2><p>%s</p>' % (s['no'], X(s['t']), s['when'], X(s['d'])))
        if n == 1: o.append(table(['제품', '현재 버전', '올릴 버전', '해결되는 내용'], [[X(p['comp']) + ' (%d대)' % p['n'], X(p['ver']), '<b>%s</b>' % X(p['fix']) + ' 이상', ('미적용 권고 %d건 (실제 악용 %d건)' % (p['fail'], p['kev'])) if p['fail'] else '확인 필요 권고 %d건' % p['review']] for p in r['patch']], [22, 27, 25, 26]))
        else: o.append(table(['No', '항목', '현재 상태', '조치할 때 확인할 점'], [[k, '<b>%s</b>' % X(i['title']), X(i['value']), X(i['how'])] for k, i in enumerate([i for i in srt(I) if i.get('stage') == n and i.get('ans', {}).get('s') != 'exc'], 1)], [6, 30, 28, 36]))
    if r['bridge']: o.append('<h2>패치 전까지 쓸 수 있는 수단</h2><p>패치 일정이 늦어질 때 검토할 수 있습니다. 지원 조건은 도입 전에 공식 문서로 다시 확인해야 합니다.</p>' + table(['수단', '조건과 현재 상태', '알아 둘 점'], [['<b>%s</b>' % X(b['t']), '<br>'.join('%s %s' % (tag(q[1]), X(q[0] + ' — ' + q[2])) for q in b['need']), X(b['note'])] for b in r['bridge']], [26, 42, 32]))
    # 8 확인
    L = [i for i in srt(I) if i['status'] in ('ask', 'review', 'unread')]; C = [q for q in r['checklist'] if q['s'] in ('ask', 'review')]
    KQ = [q for q in r['kisa'] if q['s'] in ('review', 'unread')]
    o.append(h(7) + ('<p>담당자 확인이 끝나면 결과가 바뀔 수 있는 항목입니다. 확인 결과는 Excel 파일의 고객 확인 시트에 적습니다.</p><h2>설정과 운영</h2>' + table(['항목', '구분', '왜 확인하는가', '권장값', '점검에서 읽은 값'], [['<b>%s</b>' % X(i['title']), tag(i['status']), X(i['why']), X(i['want'] or '자체 기준'), X(i['value']) if i['status'] == 'review' else '-'] for i in L], [23, 18, 26, 17, 16], 's') + '<h2>국내 기준(KISA)</h2>' + table(['코드', '항목', '구분', '양호 기준', '점검에서 읽은 값'], [[q['code'], X(q['title']), tag(q['s']), X(q['want']), X(q['v'])] for q in KQ], [9, 23, 18, 23, 27], 's') + '<h2>자가 점검표</h2>' + table(['영역', '점검 항목', '구분', '점검에서 읽은 값'], [[X(q['area']), X(q['t']), tag(q['s']), X(q['v']) if q['s'] == 'review' else '-'] for q in C], [16, 43, 18, 23], 's') if L or C or KQ else '<p>남은 확인 항목이 없습니다.</p>'))
    # 9 강화 방안
    B = r['propose']; bt = lambda b: tag({'use': 'pass', 'go': 'ask', 'chk': 'review', 'up': 'na'}[b['s']], b['st'])
    BO = r['boost']; ct = lambda s_, n=None: '<span class="t c-%s">%s</span>' % (s_, X(n or adopt.STN[s_])); fig = lambda k, cap: '<div class="fig"><!--FIG:%s--></div><p class="fc">%s</p>' % (k, X(cap))
    o.append(h(8) + '<p>앞 장의 조치가 확인된 문제를 고치는 것이라면, 이 장은 공격을 더 어렵게 만들고 피해를 줄이기 위한 권장 구성입니다. VMware 플랫폼과 보안 제품이 제공하는 기능 %d개를 권장 구성 6가지로 묶고, 이 환경에서 읽은 값으로 기능마다 적용 상태를 표시했습니다. 점검 결과의 충족, 미충족 개수에는 포함하지 않았습니다.</p><p>지금 가진 기능과 운영 절차로 할 수 있는 것을 먼저 표시하고, 별도 라이선스가 필요한 기능은 따로 구분했습니다. 도입 여부는 업무 위험과 비용을 함께 검토해 결정합니다.</p><h2>전체 방어 구성</h2>' % BO['n'] + fig('O', '그림 9-1. 권장 구성 6가지의 위치와 현재 적용 수준')
        + table(['기호', '권장 구성', '목적', '기능 수', '사용 중 · 일부 사용', '바로 사용 가능', '준비 · 라이선스 · 확인'], [[b['id'], '<b>%s</b>' % X(b['t']), X(b['lead']), b['n'], b['cnt']['on'] + b['cnt']['part'], b['cnt']['ready'], b['cnt']['prep'] + b['cnt']['lic'] + b['cnt']['unk']] for b in BO['bps']], [6, 18, 32, 10, 11, 10, 13], 's')
        + '<p class="m">적용 상태의 뜻: 사용 중(모든 대상에 적용), 일부 사용(일부 대상에만 적용), 바로 사용 가능(현재 버전과 라이선스로 적용할 수 있음), 준비 필요(버전이나 하드웨어 조건을 먼저 갖춰야 함), 별도 라이선스(추가 제품이나 서비스가 필요함), 확인 필요(장비에서 읽을 수 없어 담당자 확인이 필요함).</p>'
        + '<h2>공격 단계별 방어</h2><p>6장의 공격 7단계마다 지금의 방어 상태와, 그 단계를 막는 권장 구성을 나란히 표시했습니다.</p>' + fig('K', '그림 9-2. 공격 단계별 현재 상태와 권장 구성'))
    for n, b in enumerate(BO['bps'], 3):
        o.append('<h2 class="np">권장 구성 %s. %s</h2><p>%s</p>' % (b['id'], X(b['t']), X(b['lead'])) + fig(b['id'], '그림 9-%d. %s 권장 구성. 번호는 아래 표의 기능 번호이며, 번호의 색은 이 환경의 적용 상태입니다.' % (n, b['t']))
            + table(['번호', '기능', '하는 일', '지원 버전', '라이선스', '이 환경의 상태'], [[c['n'], '<b>%s</b>' % X(c['t']), X(c['what']), X(c['ver']), X(c['lt']), '%s<br><span class="m">%s</span>' % (ct(c['s']), X(c['ev']))] for c in BO['caps'] if c['bp'] == b['id']], [6, 17, 29, 13, 12, 23], 's'))
    OF = r.get('offer') or []; ul = lambda L: '<br>'.join('%d) %s' % (k, X(q)) for k, q in enumerate(L, 1)); FK = {'ha': '1', 'dfw': '2', 'atp': '3', 'avi': '4', 'rec': '5'}
    if OF:
        o.append('<h2 class="np">제품별 제안</h2><p>별도 라이선스 제품을 도입했을 때 이 환경에서 달라지는 것과 도입 과정입니다. 도입 전의 상태는 이 점검의 판정이며, 도입 뒤의 내용은 해당 제품의 기능을 모두 적용했을 때를 기준으로 했습니다. 제품 기능과 화면 이름은 Broadcom 공개 문서를 따랐습니다.</p>'
            + table(['No', '제안', '제품', '방어가 더해지는 공격 단계', '확인된 근거', '검증 기간', '구분'], [[x['no'], '<b>%s</b>' % X(x['t']), X(x['prod']), X(', '.join('%d단계' % n for n in x['cov']) or '-'), '%d건' % x['nev'], '%d주' % x['wk'] if x['wk'] else '-', X('사용 중' if x['use'] else '우선 제안' if x['pri'] else '검토 제안')] for x in OF], [6, 20, 26, 18, 10, 9, 11], 's'))
        for n, x in enumerate(OF, 1):
            o.append('<h2 class="np">제안 %d. %s</h2><p><b>%s</b></p><p>%s</p>' % (x['no'], X(x['t']), X(x['prod']), X(x['why'])) + (table(['이 환경에서 확인된 근거', '현재 상태'], [['%s %s' % (tag(q['s']), X(q['t'])), X(q['v'])] for q in x['ev']], [62, 38], 's') if x['ev'] else '')
                + '<h2 style="font-size:10.5pt;margin-top:5mm">도입하면 달라지는 것</h2>' + fig(FK[x['k']], '그림 9-%d. %s 도입 전과 후의 공격 단계별 방어' % (9 + n, x['prod'])) + table(['지금', '도입한 뒤'], [[X(g['a']), '<b>%s</b>' % X(g['b'])] for g in x['gain']], [50, 50], 's')
                + '<h2 style="font-size:10.5pt;margin-top:5mm">도입 과정</h2>' + table(['순서', '하는 일'], [['<b>1. 검증(PoC)</b><br>%s' % X('%d주' % x['wk'] if x['wk'] else '기간 협의'), (X(x['scope']) + '<br>' if x['scope'] else '') + (X('성공 기준') + '<br>' + ul(x['crit']) if x['crit'] else '')], ['<b>2. 구축</b>', ul(x['build'])], ['<b>3. 적용 확대</b>', ul(x['roll'])], ['<b>4. 결과 확인</b>', ul(x['kpi'])]], [20, 80])
                + '<h2 style="font-size:10.5pt;margin-top:5mm">결과를 확인하는 곳</h2>' + table(['확인 위치', '확인하는 내용'], [['<b>%s</b>' % X(q['w']), X(q['m'])] for q in x['see']], [38, 62], 's')
                + '<p>%s</p>' % X(x['re']) + table(['구분', '내용'], [['전제 조건', '<br>'.join(X(q) for q in x['need'])], ['유의 사항', X(x['note'])], ['공식 문서', '<span class="m">%s</span>' % X(x['src'])]], [18, 82]))
    PQ = r.get('pqc') or {}
    if PQ.get('rows'):
        o.append('<h2 class="np">양자내성암호 전환 준비</h2><p>%s</p>' % X(PQ['why']) + table(['영역', '대상', '현재', '준비 상태', '지금 할 일'], [[X(x['area']), '<b>%s</b>' % X(x['what']), X(x['now']), '<b>%s</b>' % X(x['stn']), X(x['todo'])] for x in PQ['rows']], [13, 22, 22, 11, 32], 's')
            + '<h2 style="font-size:10.5pt;margin-top:5mm">전환 순서</h2>' + table(['순서', '하는 일'], [['<b>%s</b>' % X(a), X(b)] for a, b in PQ['steps']], [24, 76], 's')
            + '<p class="m">근거 문서: %s. 제품별 지원 범위는 Broadcom 공개 문서에 있는 내용만 적었으며, 공개 문서에 없는 기능은 제품 지원 대기로 표시했습니다.</p>' % X(', '.join(a for a, _ in PQ['src'])))
    o.append('<p class="m">지원 버전과 라이선스는 2026년 12월 기준 Broadcom 공개 문서를 따랐습니다. 계약 확인으로 표시한 기능은 공개 문서마다 포함 범위가 다르게 적혀 있어, 도입 전에 계약 내용과 버전을 Broadcom 담당자와 확인해야 합니다.</p>')
    o.append('<h2 class="np">진행 순서</h2><p>권장 구성을 실행 단위인 강화 방안 %d개로 나누고 시기별로 배치했습니다. 기간은 제안이며 업무 일정에 맞춰 조정합니다.</p>' % len(B) + fig('R', '그림 9-9. 강화 방안의 시기별 배치')
        + table(['No', '강화 방안', '영역', '제안 시기', '라이선스', '적용 판단'], [[b['no'], '<b>%s</b>' % X(b['t']), X(b['area']), b['wt'], X(b['lt']), bt(b)] for b in B], [6, 34, 15, 13, 15, 17], 's'))
    li = lambda L: '<br>'.join('%s %s' % (tag(q['s']), X(q['t'] + ' — ' + q['v'])) for q in L)
    for w in (1, 2, 3):
        L = [b for b in B if b['when'] == w]
        if L: o.append('<h2>%s</h2>' % X({1: '0~3개월에 시작할 방안', 2: '3~6개월에 검토할 방안', 3: '6~12개월에 검토할 방안'}[w]))
        for b in L:
            o.append('<h2 style="font-size:10.5pt;margin-top:6mm">%d. %s</h2><p>%s</p>' % (b['no'], X(b['t']), X(b['what'])) + table(['구분', '내용'], [['라이선스와 판단', X(b['lt']) + ' ' + bt(b)], ['확인된 근거', li(b['why']) or X('확인된 부족한 점이 없습니다. 예방을 위한 제안입니다.')], ['먼저 갖출 조건', li(b['need']) or X('별도 조건 없이 시작합니다.')], ['진행 방법', '<br>'.join('%d) %s' % (k, X(q)) for k, q in enumerate(b['do'], 1))], ['유의 사항', X(b['note'])]], [18, 82]))
    o.append('<p class="m">%s</p>' % X('제품 기능과 지원 버전은 바뀔 수 있습니다. 도입 전에 공식 문서와 라이선스를 다시 확인합니다.'))
    o.append(dash.plan(r, table, tag))
    # 부록
    o.append('<h1>%s</h1><p>공식 통제 %d개와 자체 점검 %d개의 결과입니다. 번호는 Broadcom 보안 구성 가이드의 통제 번호이며, RW로 시작하는 것은 자체 점검입니다.</p>' % (APX[0], r['official'], r['own']) + table(['통제 번호', '항목', '중요도', '결과', '현재 상태'], [[X(i['no']), X(i['title']), PR(i['prio'], '-'), tag(i['status']), X(i['value'])] for i in I], [25, 25, 14, 17, 19], 's'))
    o.append('<h1>%s</h1>' % APX[1] + table(['권고 번호', '발표일', '내용', '제품', '악용', '결과'], [[X(a['id']), a['date'], X(a['what']), X(', '.join(a['prods'])), kv(a), tag(a['s'], {'fail': '미적용', 'review': '확인 필요', 'pass': '이상 없음', 'na': '해당 없음'}[a['s']])] for a in r['advs']], [16, 11, 26, 16, 14, 17], 's'))
    o.append('<h1>%s</h1><h2>기준 자료</h2><ul>%s</ul><h2>한계</h2><ul>%s</ul>' % (APX[2], ''.join('<li>%s, %s (%s)%s</li>' % (X(s['org']), X(s['name']), X(s['ver']), '<br><span class="m">%s</span>' % X(s['url']) if s['url'] else '') for s in r['basis']['src']), ''.join('<li>%s</li>' % X(x) for x in r['basis']['limits'])))
    return '<!doctype html><html lang="ko"><meta charset="utf-8"><title>VMware 가상화 환경 보안점검 결과 보고서</title><style>%s</style><body>%s</body></html>' % (css(m, 'VMware 가상화 환경 보안점검 결과 보고서'), ''.join(o))
def pw(p): return {'fail': '막지 못함', 'review': '일부만 막음', 'pass': '막음', 'na': '담당자 확인'}[p['s']]
def prod(r): return table(['제품', '현재 버전', '대수', '미적용 권고', '올릴 버전', '설정 미충족', '지원 종료'], [[X(p['comp']), X(p['ver']), p['n'], ('%d건' % p['fail'] + (' (악용 %d)' % p['kev'] if p['kev'] else '')) if p['fail'] or not p['review'] else '확인 필요 %d건' % p['review'], X(p['fix'] or '-'), '%d / %d' % (p['sf'], p['sn']) if p['sn'] else '공식 기준 없음' if p['comp'] == 'Avi' else '고객 확인', p['end'] or '-'] for p in r['products']], [17, 22, 7, 15, 15, 11, 13], 's')
def site(L, m):
    """사이트 통합 보고서. L = [(환경 이름, VCF 이름, 점검 결과)]"""
    o = []; R = [r for *_, r in L]; n = len(L); vf = sum(r['vcnt']['fail'] for r in R); kv0 = sum(r['vcnt']['kev'] for r in R); cf = sum(r['cnt']['fail'] for r in R); rate = lambda c: '%d%%' % round(c['pass'] * 100 / (c['pass'] + c['fail'])) if c['pass'] + c['fail'] else '-'; op = sum(r['open'] for r in R)
    o.append('<section class="cover"><div class="o">%s</div><h1>VMware 가상화 환경<br>보안점검 통합 보고서</h1><table>%s</table><div class="c">이 보고서에는 장비 이름, 버전, 미적용 취약점이 들어 있습니다. 대외비로 관리하고 조치 담당자에게만 전달하십시오.</div></section>' % (X(m['org']), ''.join('<tr><td>%s</td><td>%s</td></tr>' % (a, X(b)) for a, b in [('고객사', m['customer']), ('점검 대상', m['target']), ('점검 환경', '%d개' % n), ('작성일', m['date']), ('작성', m['org']), ('상태', '확인 대기 %d건을 포함한 중간본' % op if op else '최종본')])))
    o.append('<h1 style="break-before:auto">1. 전체 요약</h1><div class="k"><div><span>점검한 환경</span><b>%d개</b><small>ESX %d대, VM %d대</small></div><div><span>미적용 보안 권고</span><b>%d건</b><small>환경별 합계, 실제 악용 %d건</small></div><div><span>설정 미충족</span><b>%d개</b><small>환경별 합계</small></div><div><span>확인 대기</span><b>%d건</b><small>담당자 확인이 필요한 항목</small></div></div>' % (n, sum(r['hosts'] for r in R), sum(r['vms'] for r in R), vf, kv0, cf, op))
    o.append('<h2>환경별 상태</h2>' + table(['환경', 'vCenter 버전', 'ESX', 'VM', '보안 점수', '미적용 권고', '설정 미충족', '설정 충족률', 'KISA 미충족'], [['<b>%s</b>%s' % (X(a), '<br><span class="m">%s</span>' % X(g) if g else ''), X(r['version']), r['hosts'], r['vms'], '<b>%.1f</b> %s' % (r['score']['score'], X('%s등급' % r['score']['grade'])), '%d건%s' % (r['vcnt']['fail'], ' (악용 %d)' % r['vcnt']['kev'] if r['vcnt']['kev'] else ''), r['cnt']['fail'], rate(r['cnt']), r['kcnt']['fail']] for a, g, r in L], [19, 12, 6, 6, 11, 12, 12, 12, 10]))
    P = {}
    for a, g, r in L:
        for p in r['products']: P.setdefault(p['comp'], []).append((a, p))
    o.append('<h1>2. 제품과 버전</h1><p>같은 제품이라도 환경마다 버전이 다르면 올릴 버전이 다를 수 있습니다.</p>' + table(['제품', '환경', '현재 버전', '대수', '미적용 권고', '올릴 버전'], [['<b>%s</b>' % X(c), X(a), X(p['ver']), p['n'], ('%d건' % p['fail'] + (' (악용 %d)' % p['kev'] if p['kev'] else '')) if p['fail'] or not p['review'] else '확인 필요 %d건' % p['review'], X(p['fix'] or '-')] for c, x in P.items() for a, p in x], [18, 20, 23, 8, 15, 16], 's'))
    V = {}
    for a, g, r in L:
        for v in r['vuln']:
            if v['status'] == 'fail': V.setdefault((v['id'], v['comp']), [v, []])[1].append(a) if a not in V.get((v['id'], v['comp']), [0, []])[1] else None
    Q = sorted(V.items(), key=lambda z: (not z[1][0]['kev']['ransom'], not z[1][0]['kev']['on'], -z[1][0]['cvss']))
    o.append('<h1>3. 먼저 적용할 보안 권고</h1><p>실제 공격에 쓰인 권고를 앞에 두고, 해당하는 환경을 함께 표시했습니다.</p>' + table(['권고 번호', '제품', '내용', '점수 · 악용', '해당 환경'], [[X(i), X(c), X(v['what']), '%s %s' % (v['cvss'], kv(v)), X(', '.join(e))] for (i, c), (v, e) in Q], [17, 15, 30, 15, 23], 's'))
    I = {}
    for k, (a, g, r) in enumerate(L):
        for i in r['items']: I.setdefault(i['id'], [i, {}])[1][k] = i['status']
    W = sorted([z for z in I.values() if 'fail' in z[1].values()], key=lambda z: (-sum(s == 'fail' for s in z[1].values()), z[0]['prio'] or 'P1'))
    for b in range(0, n, 4):
        K = range(b, min(b + 4, n)); w = 60 // len(K); o.append('<h1>%s</h1>' % ('4. 환경별 미충족 설정' if not b else '4. 환경별 미충족 설정 (계속)') + ('' if b else '<p>하나 이상의 환경에서 미충족인 항목입니다. 여러 환경에서 미충족인 항목부터 표시했습니다.</p>') + table(['점검 항목'] + [L[k][0] for k in K], [['<b>%s</b><br><span class="m">%s</span>' % (X(i['title']), X(i['no']))] + [tag(s[k]) if k in s else '-' for k in K] for i, s in W], [100 - w * len(K)] + [w] * len(K), 's'))
    o.append('<h1>5. 다음 단계</h1><ul><li>실제 공격에 쓰인 보안 권고부터 적용합니다. 환경마다 올릴 버전은 2장을 따릅니다.</li><li>여러 환경에서 미충족인 설정은 표준 설정으로 정해 한 번에 적용합니다.</li><li>환경별 근거, 조치 방법, 대상 장비는 환경별 보고서와 조치 목록 Excel에 있습니다.</li><li>조치한 뒤 다시 점검해 결과를 비교합니다.</li></ul>')
    return '<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>%s</title><style>%s</style></head><body>%s</body></html>' % (X('VMware 가상화 보안점검 통합 보고서'), css(m, '%s, VMware 가상화 보안점검 통합 보고서' % m['customer']), ''.join(o))
def keep(h):
    """WeasyPrint 61은 word-break:keep-all을 모른다. 한글 낱말을 묶어 줄 중간에서 끊기지 않게 한다. 긴 낱말은 칸을 넘칠 수 있어 묶지 않는다"""
    a, b = h.split('<body', 1); w = lambda m: '<span class="w">%s</span>' % m[0] if 1 < len(m[0]) <= 9 and re.search('[가-힣]', m[0]) else m[0]
    return a.replace('</style>', '.w{white-space:nowrap}</style>', 1) + '<body' + re.sub(r'>[^<]+', lambda m: re.sub(r'[^\s<>]+', w, m[0][1:]).join(('>', '')), b)
STYLES = {      # 보고서 표지와 색. 이름: (화면 이름, 설명, 주 색, 표 머리글 바탕, 표지에 더하는 CSS)
    'navy': ('Classic Navy', '남색 머리띠 표지. 기본값', '#1B3A5C', '#EEF1F4', ''),
    'slate': ('Executive Slate', '짙은 회색 전면 표지와 초록 강조선', '#26323B', '#EEF0F1', '.cover:before{height:297mm;background:#26323B}.cover:after{content:"";position:absolute;left:24mm;top:50mm;width:32mm;height:1.2mm;background:#61A60E}.cover .o{color:#b7c3cb}.cover h1{top:64mm}.cover table{top:168mm;color:#fff}.cover td{border-color:#56646e}.cover td:first-child{background:#323f48;color:#c3ced6}.cover .c{color:#c3ced6;border-top-color:#61A60E}'),
    'teal': ('Modern Teal', '흰 바탕에 청록 세로 띠', '#00606E', '#EAF3F4', '.cover{padding-left:38mm}.cover:before{bottom:0;height:auto;right:auto;width:16mm;background:#007B8C}.cover .o{color:#007B8C;font-weight:700}.cover h1{color:#12343b}.cover table{left:38mm;width:148mm}.cover .c{left:38mm;border-top-color:#007B8C}'),
    'mono': ('Minimal Mono', '색을 쓰지 않은 흑백 표지. 흑백 인쇄용', '#1a1a1a', '#F1F1F1', '.cover:before{height:0}.cover .o{color:#555}.cover h1{color:#111;top:52mm;border-top:1.4mm solid #111;padding-top:9mm;width:162mm}.cover td:first-child{background:#fff;color:#444}.cover .c{border-top-color:#111;color:#444}'),
    'burgundy': ('Burgundy', '진한 자주색 머리띠 표지', '#6E1F2D', '#F4EEEF', '.cover .o{color:#e3c9ce}')}
def css(m, foot):
    """표지 내용에서 고른 스타일의 CSS. foot = 쪽 아래에 찍는 문서 이름"""
    _, _, c, th, x = STYLES.get((m or {}).get('style') or 'navy', STYLES['navy'])
    return (CSS % '\x00').replace('#1B3A5C', c).replace('#EEF1F4', th).replace('\x00', re.sub(r'["\\<>\n\r]', ' ', foot)) + x + dash.CSS.replace('#1B3A5C', c)
def pdf(r, m, t=None, doc=None):
    """어플라이언스는 WeasyPrint, 개발 PC는 Chrome으로 만든다"""
    tr = t
    with tempfile.TemporaryDirectory() as t:
        f, out = os.path.join(t, 'r.html'), os.path.join(t, 'r.pdf'); w = shutil.which('weasyprint'); h = tr.html(doc or page(r, m)) if tr else doc or page(r, m); h = keep(h) if w else h
        if r and '<!--FIG:' in h: G = figs.build(r, tr)['svg']; h = re.sub(r'<!--FIG:(\w)-->', lambda q: G.get(q[1], ''), h)
        open(f, 'w', encoding='utf-8').write(h)
        cmd = [w, '--quiet', f, out] if w else [CHROME, '--headless=new', '--disable-gpu', '--no-first-run', '--disable-extensions', '--user-data-dir=' + os.path.join(t, 'p'), '--no-pdf-header-footer', '--print-to-pdf=' + out, 'file://' + f]
        try: subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
        except subprocess.TimeoutExpired: pass
        if not os.path.exists(out): raise RuntimeError('PDF 변환 프로그램이 파일을 만들지 못했습니다.')
        return open(out, 'rb').read()
def xlsx(r, m, t=None):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.formatting.rule import CellIsRule
    from xlsx_fit import fit_sheet
    W = Workbook(); W.remove(W.active); ln = Side(style='thin', color='A5A5A5'); B = Border(ln, ln, ln, ln); fn = lambda **k: Font(name='맑은 고딕', size=k.pop('size', 10), **k)
    COL = {'fail': ('FBE6E4', 'A4211A'), 'pass': ('E2F1EA', '1F5C43'), 'review': ('FDF0D5', '7A4F00'), 'ask': ('E4EDF6', '28507C')}
    def sheet(name, title, sub, head, rows, width, center, lists={}, fill=()):
        if t: name, title, sub, head, rows, lists = t(name)[:31], t(title), t(sub), t.walk(head), t.walk(rows), t.walk(lists)
        s = W.create_sheet(name); s.sheet_view.showGridLines = False
        s['A1'] = title; s['A1'].font = fn(size=15, bold=True, color=STYLES.get(m.get('style') or 'navy', STYLES['navy'])[2][1:]); s['A2'] = sub; s['A2'].font = fn(color='52616E'); s.row_dimensions[1].height = 28
        for j, x in enumerate(head, 1):
            q = s.cell(4, j, x); q.font = fn(bold=True, color='1D2A35'); q.fill = PatternFill('solid', fgColor='EEF1F4' if j not in fill else 'FFF3CD'); q.border = B
            s.column_dimensions[q.column_letter].width = width[j - 1]
        for i, row in enumerate(rows, 5):
            for j, x in enumerate(map(DS, row), 1):
                q = s.cell(i, j, x if not (isinstance(x, str) and x[:1] in '=+-@' and len(x) > 1) else "'" + x); q.font = fn(); q.border = B
        for j in list(center) + []: pass
        end = max(5, 4 + len(rows)); s.freeze_panes = 'C5'; s.auto_filter.ref = 'A4:%s%d' % (s.cell(4, len(head)).column_letter, end)
        for j, v in lists.items():
            dv = DataValidation(type='list', formula1='"%s"' % ','.join(v), allow_blank=True); s.add_data_validation(dv); L = s.cell(4, j).column_letter; dv.add('%s5:%s%d' % (L, L, end))
        for j in center:
            L = s.cell(4, j).column_letter; g = '%s5:%s%d' % (L, L, end)
            for ws_, k in (('미충족', 'fail'), ('미적용', 'fail'), ('충족', 'pass'), ('완료', 'pass'), ('확인 필요', 'review'), ('진행 중', 'review'), ('고객 확인', 'ask')): s.conditional_formatting.add(g, CellIsRule(operator='equal', formula=['"%s"' % (t(ws_) if t else ws_)], fill=PatternFill('solid', bgColor=COL[k][0]), font=Font(color=COL[k][1], bold=True)))
        fit_sheet(s, 4, center=set(center)); s.page_setup.orientation = 'landscape'; s.page_setup.paperSize = 9; s.page_setup.fitToWidth = 1; s.page_setup.fitToHeight = 0; s.sheet_properties.pageSetUpPr.fitToPage = True; s.print_title_rows = '4:4'
        return s
    I = r['items']; c, v = r['cnt'], r['vcnt']; act = []
    for p in r['patch']: act.append(['1단계', p['comp'], '최우선' if p['kev'] else '권장', p['comp'] + ' 보안 패치', p['ver'], p['fix'] + ' 이상', '실제 악용 취약점 포함' if p['kev'] else '', '', '%d대' % p['n']])
    for n in (2, 3, 4):
        for i in sorted([i for i in I if i.get('stage') == n], key=lambda i: i['prio'] or 'P1'):
            tg = [x for x in i['rows'] if len(x) < 2 or x[1] == 'fail']; act.append(['%d단계' % n, i['comp'], PR(i['prio'], '-'), i['title'], i['value'], i['want'] or '자체 기준', i['how'], i['cmd'], '%d개' % len(tg) if tg else '-'])
    exc = {i['title']: i['ans'].get('note', '') for i in I if i.get('ans', {}).get('s') == 'exc'}
    ST = ['미착수', '진행 중', '완료', '예외']
    sheet('요약', 'VMware 가상화 환경 보안점검 요약', '%s, %s, 점검 일시 %s' % (m['customer'], m['target'], r['at'].replace('T', ' ')[:16]), ['구분', '수', '설명'],
        [['보안 점수', '%.1f' % r['score']['score'], '%s등급(%s)' % (r['score']['grade'], r['score']['gt'])], ['미적용 보안 권고', v['fail'], '실제 악용 %d건, 랜섬웨어 악용 %d건' % (v['kev'], v['ransom'])], ['설정 미충족', c['fail'], '조치 목록 시트에서 관리'], ['설정 충족', c['pass'], ''], ['확인 대기', r['open'], '고객 확인 시트에서 답변'], ['해당 없음', c['na'], '쓰지 않는 제품 · 기능이거나 이 버전에 없는 설정'], ['점검한 보안 통제', r['official'] + r['own'], '공식 %d개, 자체 %d개' % (r['official'], r['own'])], ['국내 기준(KISA)', len(r['kisa']), '미충족 %d개, 충족 %d개, 확인 필요 %d개' % (r['kcnt']['fail'], r['kcnt']['pass'], r['kcnt']['review'] + r['kcnt']['unread'])], ['대조한 보안 권고', v['total'], '2020년 이후 발표된 권고 전부']], [24, 10, 60], [2])
    S = r['score']; E = r['engage']; pt = lambda x: '-' if x is None else '%.1f%%' % x
    sheet('보안 점수', '보안 점수와 영역별 준수율', '보안 점수 %.1f점, %s, 목표 %d점. 자동으로 판정한 %d개 항목을 중요도 가중치(최우선 5, 권장 3, 선택 1)로 계산했습니다.' % (S['score'], '%s등급(%s)' % (S['grade'], S['gt']), S['target'], S['n']), ['구분', '이름', '준수율', '판정 항목', '미충족', '최우선 미충족', '설명 · 먼저 볼 미충족 항목'],
        [['전체', '보안 점수', '%.1f' % S['score'], S['n'], S['n'] - S['np'], S['pc']['P0']['fail'], '%s등급(%s)' % (S['grade'], S['gt'])]] + [['보안 영역', d['t'], pt(d['score']), d['n'], d['fail'], d['p0'], ', '.join(d['bad']) or '-'] for d in S['dom']]
        + [['금융위원회 점검 구분', '%s. %s' % (f['no'], f['t']), pt(f['score']), f['n'], f['fail'], f['p0'], '%s\n대응 영역: %s' % (f['src'], f['map'])] for f in S['fsc']] + [['예상 점수', p['t'], '%.1f' % p['s'], '', '', '', '%s등급' % p['g']] for p in S['proj']]
        + [['지원 종료', '%s %s' % (e['comp'], e['ver']), e['end'], e['n'], '', '', '일반 지원 종료'] for e in S['eol']] + [['지원 종료 예정', '%s %s' % (e['comp'], e['ver']), e['end'], e['n'], '', '', '1년 안에 일반 지원 종료'] for e in S['soon']], [22, 34, 12, 9, 9, 14, 80], [1, 3, 4, 5, 6])
    sheet('조치 목록', '조치 목록', '노란색 머리글의 칸을 채워 진행 상황을 관리합니다. 명령은 공식 가이드 원문이며 시험 환경에서 먼저 확인합니다.', ['No', '단계', '제품', '중요도', '조치 항목', '현재 상태', '권장값', '확인할 점', '조치 명령', '대상 수', '담당자', '목표일', '진행 상태', '조치 결과 · 예외 사유'],
        [[k] + a + ['', '', '예외' if a[3] in exc else '미착수', exc.get(a[3], '')] for k, a in enumerate(act, 1)], [6, 9, 16, 10, 30, 30, 26, 36, 60, 10, 14, 14, 13, 30], [1, 2, 3, 4, 10, 11, 12, 13], {13: ST}, (11, 12, 13, 14))
    sheet('강화 방안', '적극적인 보안 강화 방안', '점검 결과와 별도로 검토할 방안입니다. 노란색 머리글의 칸에 검토 결과를 적습니다.', ['No', '강화 방안', '영역', '제안 시기', '라이선스', '적용 판단', '목적', '이 환경에서 확인된 근거', '먼저 갖출 조건', '진행 방법', '유의 사항', '담당자', '검토 결과'],
        [[b['no'], b['t'], b['area'], b['wt'], b['lt'], b['st'], b['what'], '\n'.join('%s — %s' % (q['t'], q['v']) for q in b['why']) or '-', '\n'.join('%s — %s' % (q['t'], q['v']) for q in b['need']) or '-', '\n'.join('%d) %s' % (k, q) for k, q in enumerate(b['do'], 1)), b['note'], '', '검토 전'] for b in r['propose']], [6, 32, 15, 13, 16, 17, 40, 46, 40, 56, 46, 14, 14], [1, 3, 4, 5, 6, 12, 13], {13: ['검토 전', '도입', '보류', '해당 없음']}, (12, 13))
    sheet('보안 기능', '보안 기능별 적용 상태', '권장 구성 6가지에 속한 VMware 보안 기능과 이 환경의 적용 상태입니다. 노란색 머리글의 칸에 검토 결과를 적습니다.', ['No', '권장 구성', '기능', '하는 일', '지원 버전', '라이선스', '이 환경의 상태', '근거', '공식 문서', '담당자', '검토 결과'],
        [[k, '%s. %s' % (c['bp'], next(b['t'] for b in r['boost']['bps'] if b['id'] == c['bp'])), c['t'], c['what'], c['ver'], c['lt'], c['st'], c['ev'], c['src'], '', '검토 전'] for k, c in enumerate(r['boost']['caps'], 1)], [6, 24, 30, 50, 28, 14, 16, 46, 50, 14, 14], [1, 6, 7, 10, 11], {11: ['검토 전', '도입', '보류', '해당 없음']}, (10, 11))
    sheet('검증 계획', '검증(PoC) 계획', '강화 방안을 도입으로 연결하기 위한 검증 계획입니다. 기간과 성공 기준은 제안이며 워크숍에서 확정합니다. 노란색 머리글의 칸에 협의 결과를 적습니다.', ['No', '검증 과제', '제품', '구분', '기간', '목적', '범위', '성공 기준', '고객 준비 사항', '확인된 근거', '검증 뒤 결정', '담당자', '시작 목표일', '협의 결과'],
        [[p['no'], p['t'], p['prod'], '우선 과제' if p['pri'] else '검토 과제', '%d주' % p['wk'], p['goal'], p['scope'], '\n'.join('%d) %s' % (k, q) for k, q in enumerate(p['crit'], 1)), '\n'.join('%d) %s' % (k, q) for k, q in enumerate(p['prep'], 1)), '\n'.join('%s — %s' % (q['t'], q['v']) for q in p['ev']) or '-', p['next'], '', '', '검토 전'] for p in E['plans']], [6, 28, 28, 12, 8, 44, 34, 56, 44, 46, 40, 14, 14, 14], [1, 4, 5, 12, 13, 14], {14: ['검토 전', '진행', '보류', '해당 없음']}, (12, 13, 14))
    sheet('도입 절차', '도입 검토 절차와 전문 서비스', '점검 결과를 조치와 도입으로 연결하는 순서입니다.', ['구분', '단계 · 서비스', '시기 · 기간', '하는 일 · 필요한 경우', '결과물', '담당자', '일정'],
        [['절차 %d' % s['no'], s['t'], s['when'], s['what'], s['out'], '', ''] for s in E['steps']] + [['전문 서비스', s['t'], s['time'], '%s\n%s' % (s['who'], s['steps']), s['out'], '', ''] for s in E['svc']], [12, 40, 16, 70, 40, 14, 14], [1, 3, 6, 7], {}, (6, 7))
    nl = lambda L: '\n'.join('%d) %s' % (k, q) for k, q in enumerate(L, 1))
    if r.get('offer'):
        sheet('제품별 제안', '제품별 제안', '별도 라이선스 제품을 도입했을 때 달라지는 것과 도입 과정입니다. 도입 뒤의 내용은 해당 제품의 기능을 모두 적용했을 때를 기준으로 했습니다. 노란색 머리글의 칸에 협의 결과를 적습니다.', ['No', '제안', '제품', '구분', '왜 필요한가', '방어가 더해지는 공격 단계', '지금', '도입한 뒤', '검증(PoC)', '구축', '적용 확대', '결과 확인 지표', '결과를 확인하는 곳', '전제 조건', '유의 사항', '공식 문서', '협의 결과'],
            [[x['no'], x['t'], x['prod'], '사용 중' if x['use'] else '우선 제안' if x['pri'] else '검토 제안', x['why'], ', '.join('%d단계' % n for n in x['cov']) or '-', nl([g['a'] for g in x['gain']]), nl([g['b'] for g in x['gain']]), ('%d주\n' % x['wk'] if x['wk'] else '') + nl(x['crit']), nl(x['build']), nl(x['roll']), nl(x['kpi']), '\n'.join('%s: %s' % (q['w'], q['m']) for q in x['see']), '\n'.join(x['need']), x['note'], x['src'], ''] for x in r['offer']], [6, 22, 30, 11, 60, 16, 50, 56, 56, 56, 56, 44, 70, 44, 50, 40, 30], [1, 4, 6], {}, (17,))
    if (r.get('sim') or {}).get('n'):
        VN2 = {'open': '끝까지 진행됨', 'part': '진행될 수 있음', 'block': '중간에 차단됨'}; SN2 = {'fail': '막지 못함', 'review': '일부만 막음', 'pass': '막음', 'na': '고객 확인'}
        sheet('공격 시뮬레이션', '시나리오별 공격 시뮬레이션', '점검에서 읽은 설정값으로 계산한 결과입니다. 장비에는 아무것도 보내지 않았으며 실제로 공격해 본 것은 아닙니다.', ['시나리오', '현재 결과', '차단되는 조치 단계', '단계', '공격 내용', '공격 기법', '설명', '막는 설정과 현재 상태', '판정'],
            [[x['t'], VN2[x['v']], '현재 차단됨' if x['v'] == 'block' else '%d단계 조치 뒤' % x['fix'] if x['fix'] else '조치 계획만으로는 차단되지 않음', q['no'], q['t'], '%s %s' % (q['tid'], q['tn']), q['d'], '\n'.join('%s: %s%s' % (SN.get(c['s'], c['s']), c['t'], ' (%s)' % c['v'] if c['v'] else '') for c in q['checks']), SN2[x['runs'][0]['s'][i]]] for x in r['sim']['list'] for i, q in enumerate(x['steps'])], [34, 16, 22, 7, 26, 40, 60, 70, 13], [2, 3, 4, 9])
        if (r.get('pqc') or {}).get('rows'): sheet('양자내성암호', '양자내성암호 전환 준비', '읽어 온 TLS 설정과 인증서로 만든 목록입니다. 제품별 지원 범위는 Broadcom 공개 문서에 있는 내용만 적었습니다.', ['영역', '대상', '현재', '준비 상태', '지금 할 일', '대상 목록'], [[x['area'], x['what'], x['now'], x['stn'], x['todo'], '\n'.join(x['rows'][:100])] for x in r['pqc']['rows']], [16, 38, 40, 14, 70, 50], [4])
    det = [[i['title'], i['comp'], x[0], x[2] if len(x) > 2 and x[2] else '', SN[x[1]] if len(x) > 1 else ''] for i in I if i['status'] in ('fail', 'review') for x in i['rows'] if len(x) < 2 or x[1] in ('fail', 'review')] + [['%s %s' % (q['code'], q['title']), 'KISA', x[0], x[2], SN[x[1]]] for q in r['kisa'] if q['s'] in ('fail', 'review') for x in q['rows'] if x[1] in ('fail', 'review')] + [['%s (%s)' % (q['what'], q['id']), q['comp'], y, q['cur'], VN[q['status']]] for q in r['vuln'] if q['status'] != 'pass' for y in q['vms']]
    sheet('대상 목록', '항목별 대상 장비', '어느 호스트 · VM · 네트워크를 고쳐야 하는지 보여 줍니다. 필터로 항목을 골라 봅니다.', ['No', '항목', '제품', '대상', '현재 값', '결과'], [[k] + a for k, a in enumerate(det, 1)], [7, 40, 16, 60, 40, 13], [1, 3, 6])
    sheet('보안 취약점', '보안 권고 대조 결과', '이 환경에 해당하는 권고입니다. 전체 권고는 권고 기준 시트에 있습니다.', ['No', '권고 번호', '발표일', '제품', '내용', '취약점 번호', '점수', '실제 악용', '현재 버전', '수정 버전', '결과', '참고'],
        [[k, q['id'], q['date'], q['comp'], q['what'], ', '.join(q['cves']), q['cvss'], '랜섬웨어' if q['kev']['ransom'] else '있음' if q['kev']['on'] else '-', q['cur'], q['fix'] or '-', VN[q['status']], q['note']] for k, q in enumerate(r['vuln'], 1)], [6, 18, 13, 18, 36, 34, 9, 12, 26, 20, 13, 44], [1, 2, 3, 4, 7, 8, 11])
    qs = [[i['comp'], i['title'], i['why'], i['want'] or i['where'] or '-', i.get('seen') or i['value'], {'pass': '충족', 'fail': '미충족', 'na': '해당 없음'}.get(i.get('ans', {}).get('s'), ''), i.get('ans', {}).get('note', '')] for i in I if i.get('auto') or i['status'] in ('ask', 'review', 'unread')]
    qs += [['국내 기준(KISA)', '%s %s' % (q['code'], q['title']), q['note'], q['want'], q.get('seen') or q['v'], {'pass': '충족', 'fail': '미충족', 'na': '해당 없음'}.get((q.get('ans') or {}).get('s'), ''), (q.get('ans') or {}).get('note', '')] for q in r['kisa'] if q['open']]
    qs += [['자가 점검 · ' + q['area'], q['t'], '', '-', q['v'] if not q['ans'] else '-', {'pass': '충족', 'fail': '미충족', 'na': '해당 없음'}.get((q['ans'] or {}).get('s'), ''), (q['ans'] or {}).get('note', '')] for q in r['checklist'] if q['open']]
    sheet('고객 확인', '고객 확인 항목', '노란색 머리글의 칸에 답변을 적습니다.', ['No', '구분', '확인할 내용', '이유', '권장값 · 확인 위치', '점검에서 확인된 내용', '답변', '메모'], [[k] + a for k, a in enumerate(qs, 1)], [6, 22, 40, 44, 34, 34, 13, 36], [1, 2, 7], {7: ['충족', '미충족', '해당 없음']}, (7, 8))
    sheet('국내 기준(KISA)', '국내 기준(KISA) 점검 결과', '주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드 2026판, 가상화 장비 25개 항목입니다.', ['코드', '분류', '중요도', '점검 항목', '양호 기준', '현재 상태', '결과', '조치 방법', '참고', '담당자', '목표일'], [[q['code'], q['group'], q['sev'], q['title'], q['want'], q['v'], SN[q['s']], q['how'], q['note'] or '-', '', ''] for q in r['kisa']], [10, 20, 10, 32, 34, 44, 13, 50, 50, 14, 14], [1, 2, 3, 7, 10, 11], {}, (10, 11))
    sheet('통제 기준', '점검한 보안 통제 전체', 'Broadcom 공식 보안 구성 가이드(%s)의 통제 %d개와 자체 점검 %d개입니다.' % ('vSphere 8, 9.1에 추가된 통제 포함' if r['base'] == '8.0' else 'VCF 9.1', r['official'], r['own']), ['No', '통제 번호', '제품', '영역', '점검 항목', '공식 원문 제목', '중요도', '권장값', '설정 위치', '결과', '현재 상태', '출처'],
        [[k, i['no'], i['comp'], i['area'], i['title'], i['otitle'] or '-', PR(i['prio'], '-'), i['want_en'] or '-', i['where'] or '-', SN[i['status']], i['value'], i['origin']] for k, i in enumerate(I, 1)], [6, 38, 18, 18, 34, 60, 10, 30, 40, 13, 34, 9], [1, 3, 4, 7, 10, 12])
    sheet('권고 기준', '대조한 보안 권고 전체', '2020년 이후 VMware 보안 권고 %d건입니다. %s에 수집했습니다.' % (v['total'], r['vmsadate']), ['No', '권고 번호', '발표일', '내용', '제품', '실제 악용', '결과', '원문'], [[k, a['id'], a['date'], a['what'], ', '.join(a['prods']), '랜섬웨어' if a['kev']['ransom'] else '있음' if a['kev']['on'] else '-', a['r'], a['url']] for k, a in enumerate(r['advs'], 1)], [6, 18, 13, 44, 40, 12, 30, 60], [1, 2, 3, 6, 7])
    f = io.BytesIO(); W.save(f); return f.getvalue()
