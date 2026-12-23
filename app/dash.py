# -*- coding: utf-8 -*-
"""보고서의 보안진단 요약(점수, 영역별 준수율, 금융위원회 점검 구분 대응)과 제안 실행 계획의 HTML. WeasyPrint와 Chrome에서 같게 보이도록 표와 flex, SVG만 쓴다."""
import html, math
X = lambda s: html.escape(str('' if s is None else s).replace(' — ', ': '))
GC = {'A': '#1f7a55', 'B': '#3f8f3a', 'C': '#b07a00', 'D': '#c2571a', 'E': '#b3261e'}
def col(s): return '#8a96a0' if s is None else '#2f8f68' if s >= 90 else '#d19a00' if s >= 60 else '#c4312b'
CSS = '''.sc{display:flex;margin:0 0 5mm;break-inside:avoid}.sc .g{width:56mm;border:.3mm solid #b9c3cc;padding:3mm 3mm 2mm;text-align:center;margin-right:4mm}.sc .g svg{width:40mm;height:40mm}.sc .g p{margin:0;font-size:8.5pt;color:#52616e;line-height:1.5}.sc .g .gr{font-size:11pt;font-weight:700;color:#1d2a35}
.sc .r{flex:1 1 0}.sc .r .v{margin:0 0 3mm;padding:3mm 4mm}.vc{display:flex;flex-wrap:wrap;margin:0 -1mm}.vc div{width:31.3%;margin:0 1% 2mm;border:.3mm solid #b9c3cc;border-left:1.4mm solid #8a96a0;padding:1.2mm 2.5mm}.vc b{display:block;font-size:14pt;line-height:1.2}.vc span{font-size:8.5pt;font-weight:700}.vc small{display:block;font-size:7.5pt;color:#52616e;line-height:1.4}
.vc .p0{border-left-color:#b3261e}.vc .p1{border-left-color:#c2571a}.vc .p2{border-left-color:#d19a00}.vc .ok{border-left-color:#2f8f68}.vc .rv{border-left-color:#3b6ea5}
.eol{border:.3mm solid #b3261e;border-left:1.4mm solid #b3261e;background:#fbf1f0;padding:2.5mm 4mm;margin:0 0 4mm;font-size:9pt;break-inside:avoid}.eol.w{border-color:#b07a00;background:#fdf7e7}
.pb{display:flex;align-items:center}.pb .pc{width:11mm}.br{position:relative;height:3.2mm;background:#e6eaee;flex:1 1 0}.br i{position:absolute;left:0;top:0;bottom:0;display:block}.br u{position:absolute;left:90%;top:-1mm;bottom:-1mm;width:.35mm;background:#1d2a35}.pc{font-weight:700;font-size:10.5pt;white-space:nowrap}
.pj{display:flex;margin:0 0 4mm;break-inside:avoid}.pj div{flex:1 1 0;margin-right:2mm;border:.3mm solid #b9c3cc;padding:2mm 3mm}.pj div:last-child{margin-right:0}.pj b{display:block;font-size:15pt;line-height:1.3}.pj span{font-size:8.5pt;font-weight:700}.pj small{font-size:8pt;color:#52616e}
.st{display:flex;margin:2mm 0 4mm;break-inside:avoid}.st div{flex:1 1 0;margin-right:1.5mm;border:.3mm solid #b9c3cc;border-top:1.2mm solid #1B3A5C;padding:2mm 2mm 2.5mm;font-size:8pt;line-height:1.5}.st div:last-child{margin-right:0}.st b{display:block;font-size:9pt}.st em{display:inline-block;font-style:normal;font-weight:700;color:#fff;background:#1B3A5C;width:5mm;height:5mm;line-height:5mm;text-align:center;border-radius:50%;margin-bottom:1mm}.st small{display:block;color:#52616e;font-size:7.5pt}
.pri{background:#1B3A5C;color:#fff}'''
def gauge(s, g, target):
    r, c = 52, 2 * math.pi * 52; a = c * min(100, max(0, s)) / 100; t = math.radians(target * 3.6 - 90)
    x1, y1, x2, y2 = 70 + 44 * math.cos(t), 70 + 44 * math.sin(t), 70 + 61 * math.cos(t), 70 + 61 * math.sin(t)
    return ('<svg viewBox="0 0 140 140" xmlns="http://www.w3.org/2000/svg"><circle cx="70" cy="70" r="52" fill="none" stroke="#e6eaee" stroke-width="13"/>'
        '<circle cx="70" cy="70" r="52" fill="none" stroke="%s" stroke-width="13" stroke-dasharray="%.1f %.1f" transform="rotate(-90 70 70)"/>'
        '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#1d2a35" stroke-width="1.6"/>'
        '<text x="70" y="68" text-anchor="middle" font-size="30" font-weight="700" fill="#1d2a35" font-family="Arial,sans-serif">%s</text>'
        '<text x="70" y="86" text-anchor="middle" font-size="10" fill="#52616e" font-family="Arial,sans-serif">/ 100</text></svg>') % (GC[g], a, c - a, x1, y1, x2, y2, ('%.1f' % s).rstrip('0').rstrip('.'))
def bar(s): return '<div class="br"><i style="width:%.1f%%;background:%s"></i><u></u></div>' % (s or 0, col(s))
def pct(s): return '<span class="pc" style="color:%s">%s</span>' % (col(s), '-' if s is None else '%.0f%%' % s)
def summary(r, table, tag):
    S, c, v = r['score'], r['cnt'], r['vcnt']; pc = S['pc']; o = []
    lead = ('목표 %d점에 도달했습니다.' % S['target'] if S['gap'] <= 0 else '목표 %d점까지 %s점이 부족합니다.' % (S['target'], ('%.1f' % S['gap']).rstrip('0').rstrip('.')))
    why = ('최우선 항목 %d개가 미충족이어서 점수가 크게 낮아졌습니다.' % pc['P0']['fail'] if pc['P0']['fail'] else '최우선 항목은 모두 충족했습니다.')
    o.append('<div class="sc"><div class="g">%s<p class="gr">%s</p><p>%s</p></div><div class="r"><div class="v%s"><b>%s</b><br>%s</div><div class="vc">%s</div></div></div>' % (
        gauge(S['score'], S['grade'], S['target']), X('%s등급(%s)' % (S['grade'], S['gt'])), X('목표 %d점 이상. 검은 눈금이 목표입니다.' % S['target']),
        ' g' if S['gap'] <= 0 else '', X(lead), X(why + ' 자동으로 판정한 %d개 항목을 중요도 가중치로 계산했습니다.' % S['n']),
        ''.join('<div class="%s"><span>%s</span><b>%s</b><small>%s</small></div>' % (k, X(a), X(b), X(d)) for k, a, b, d in [
            ('p0', '최우선 미충족', '%d개' % pc['P0']['fail'], '즉시 조치. 판정 %d개' % pc['P0']['n']), ('p1', '권장 미충족', '%d개' % pc['P1']['fail'], '조기 조치. 판정 %d개' % pc['P1']['n']), ('p2', '선택 미충족', '%d개' % pc['P2']['fail'], '기본값이 바뀐 설정. 판정 %d개' % pc['P2']['n']),
            ('rv', '확인 필요', '%d개' % S['out'], '담당자 확인 뒤 점수에 반영'), ('ok', '충족', '%d개' % S['np'], '권장값과 같음'), ('', '실제 악용 취약점', '%d건' % v['kev'], '미적용 보안 권고 %d건 가운데' % v['fail'])])))
    if S['eol']: o.append('<div class="eol"><b>%s</b><br>%s</div>' % (X('일반 지원이 종료된 제품이 있습니다.'), X(', '.join('%s %s (%s)' % (e['comp'], e['ver'], e['end']) for e in S['eol'])) + '<br>' + X('지원이 종료되면 새 취약점의 보안 패치가 제공되지 않습니다. 지원 중인 버전으로 전환하는 일정을 먼저 정합니다.')))
    if S['soon']: o.append('<div class="eol w"><b>%s</b><br>%s</div>' % (X('1년 안에 일반 지원이 종료되는 제품이 있습니다.'), X(', '.join('%s %s (%s)' % (e['comp'], e['ver'], e['end']) for e in S['soon'])) + '<br>' + X('괄호 안은 일반 지원 종료일입니다. 종료 전에 전환할 수 있도록 일정을 정합니다.')))
    o.append('<h2>영역별 준수율</h2><p>점검 항목을 보안 영역 7개로 나눈 결과입니다. 막대의 검은 눈금은 목표 %d%%입니다.</p>' % S['target'] + table(['보안 영역', '준수율', '판정 항목', '미충족', '최우선 미충족', '대표 미충족 항목'],
        [['<b>%s</b>' % X(d['t']), '<div class="pb">%s%s</div>' % (pct(d['score']), bar(d['score'])), d['n'], d['fail'], d['p0'], X(d['bad'][0] if d['bad'] else '-') + (' <span class="m">%s</span>' % X('외 %d개' % (d['fail'] - 1)) if d['fail'] > 1 else '')] for d in S['dom']], [24, 18, 10, 8, 12, 28], 's one'))
    F = S['fscsrc']
    o.append('<h2 class="np">금융위원회 혁신방안의 점검 구분 대응</h2><p>%s</p>' % X('금융위원회가 2026. 11. 5. 발표한 「AI 시대 침해위협에 대응하기 위한 全금융권 보안체계 혁신방안」은 취약점 점검과 보완의 주요 내용을 5개 구분으로 제시합니다. 아래는 그 구분에 이 점검의 가상화 영역 결과를 대응시킨 것입니다. 혁신방안의 구분은 금융회사의 전체 정보 시스템이 대상이며, 이 표는 그 가운데 VMware 가상화 영역만 확인한 결과입니다.')
        + table(['구분', '혁신방안의 주요 내용', '이 점검에서 대응하는 영역', '준수율', '미충족', '최우선 미충족'], [['<b>%s. %s</b>' % (X(f['no']), X(f['t'])), X(f['src']), X(f['map']), '<div class="pb">%s%s</div>' % (pct(f['score']), bar(f['score'])), '%d / %d' % (f['fail'], f['n']), f['p0']] for f in S['fsc']], [14, 22, 24, 18, 10, 12], 's')
        + '<p class="m">%s</p>' % (X('출처: 금융위원회, 「AI 시대 침해위협에 대응하기 위한 全금융권 보안체계 혁신방안」, 2026. 11. 5., 취약점 점검 및 보완 주요내용(예시). 혁신방안은 중요한 취약점을 보완 전까지 서비스 중단 대상으로 보고, 즉시 보완이 어려운 경우 대체 통제를 적용하도록 정하고 있습니다. 최우선 미충족 항목은 이 기준에 따라 먼저 조치합니다. 구분별 대응은 이 제품이 항목의 성격에 따라 정한 것이며, 혁신방안이 항목 단위로 정한 것이 아닙니다. 준수율은 항목의 우선순위에 가중치를 두어 계산하므로 항목 수의 비율과 다를 수 있습니다.') + ' ' + X(F['url'])))
    P = S['proj']
    o.append('<h2>조치 단계별 예상 점수</h2><p>7장의 조치 계획을 단계별로 마쳤을 때의 점수입니다. 4단계(담당자 확인이 필요한 조치)와 확인 대기 항목은 포함하지 않았습니다.</p><div class="pj">%s</div>' % ''.join('<div><span>%s</span><b style="color:%s">%s</b><small>%s</small></div>' % (X(p['t']), GC[p['g']], X(('%.1f' % p['s']).rstrip('0').rstrip('.')), X('%s등급' % p['g']) + ('' if not i else ' · +%s' % ('%.1f' % (p['s'] - P[0]['s'])).rstrip('0').rstrip('.'))) for i, p in enumerate(P)))
    o.append('<p class="m">%s</p>' % X('점수 계산: 충족한 항목의 가중치 합을 판정한 항목의 가중치 합으로 나눈 값입니다. 가중치는 최우선 5, 권장 3, 선택 1이며, 제품별 보안 권고 적용과 지원 기간은 최우선 항목으로 셉니다. 확인 필요, 고객 확인, 미수집, 해당 없음 항목은 계산에 넣지 않습니다. 등급은 90점 이상 A, 80점 이상 B, 60점 이상 C, 40점 이상 D, 40점 미만 E입니다.'))
    return ''.join(o)
def plan(r, table, tag):
    E, o = r['engage'], []; li = lambda L: '<br>'.join('%d) %s' % (k, X(q)) for k, q in enumerate(L, 1))
    o.append('<h2 class="np">제안 실행 계획</h2><p>앞의 강화 방안을 실제 도입으로 연결하기 위한 절차와 검증 계획입니다. 이 환경의 점검 결과에서 근거가 확인된 순서로 배치했습니다. 기간과 성공 기준은 제안이며, 워크숍에서 고객 환경에 맞게 확정합니다.</p><h2>도입 검토 절차</h2>'
        + '<div class="st">%s</div>' % ''.join('<div><em>%d</em><b>%s</b><small>%s</small></div>' % (s['no'], X(s['t']), X(s['when'])) for s in E['steps'])
        + table(['단계', '시기', '하는 일', '결과물'], [['%d. <b>%s</b>' % (s['no'], X(s['t'])), X(s['when']), X(s['what']), X(s['out'])] for s in E['steps']], [20, 14, 48, 18], 's'))
    if E['plans']:
        o.append('<h2>검증(PoC) 계획 요약</h2><p>우선 과제로 표시한 계획은 이 환경에서 확인된 미충족 근거가 많은 순서로 고른 것입니다.</p>' + table(['No', '검증 과제', '제품', '기간', '관련 영역의 준수율', '확인된 미충족 근거', '구분'],
            [[p['no'], '<b>%s</b>' % X(p['t']), X(p['prod']), '%d주' % p['wk'], '<br>'.join('%s %s' % (X(d['t']), pct(d['score'])) for d in p['dom']) or '-', '%d건' % p['nev'], '<span class="t pri">%s</span>' % X('우선 과제') if p['pri'] else X('검토 과제')] for p in E['plans']], [5, 23, 20, 10, 20, 10, 12], 's'))
        for p in E['plans']:
            o.append('<h2 style="font-size:10.5pt;margin-top:6mm">%s</h2>' % X('검증 %d. %s' % (p['no'], p['t'])) + table(['구분', '내용'], [['목적', X(p['goal'])], ['이 환경에서 확인된 근거', '<br>'.join('%s %s' % (tag(q['s']), X(q['t'] + ' — ' + q['v'])) for q in p['ev']) or X('확인된 미충족 항목은 없습니다. 예방을 위한 검증입니다.')],
                ['범위와 기간', X('%s, 약 %d주' % (p['scope'], p['wk']))], ['성공 기준', li(p['crit'])], ['고객 준비 사항', li(p['prep'])], ['자주 확인하는 사항', '<br>'.join('<b>%s</b><br>%s' % (X(q['q']), X(q['a'])) for q in p['qa'])], ['검증 뒤 결정', X(p['next'])], ['관련 강화 방안', X(', '.join('%d번' % n for n in p['nos']) + ' · ' + p['prod'] + ' · ' + p['lic'])]], [20, 80]))
    o.append('<h2>전문 서비스</h2><p>점검 결과의 해석, 설계, 구축을 전문 인력이 수행해야 하는 경우 Broadcom 전문 서비스를 이용할 수 있습니다. 범위와 조건은 Broadcom 담당자와 협의합니다.</p>' + table(['서비스', '필요한 경우', '진행 단계', '기간', '결과물'], [['<b>%s</b>' % X(s['t']), X(s['who']), X(s['steps']), X(s['time']) + '<br><span class="m">%s</span>' % X(s['note']), X(s['out'])] for s in E['svc']], [22, 22, 22, 16, 18], 's'))
    return ''.join(o)
