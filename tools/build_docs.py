"""소개서, 설치 · 구성 가이드, 사용 설명서, 점검 기준서를 PDF와 Word로 만든다. 원고는 docs/*.md, 결과는 dist/docs/. 사용: python tools/build_docs.py"""
import base64, html, os, re, sys
from PIL import Image
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); V = open(R + '/VERSION').read().strip(); OUT = R + '/dist/docs'; os.makedirs(OUT, exist_ok=True); D = {'ko': '2026년 12월', 'en': 'December 2026'}
LB = {'ko': ('목차', '고지', '버전', '그림'), 'en': ('Contents', 'Notice', 'Version', 'Figure')}
lg = lambda f: 'ko' if re.search('[가-힣]', f) else 'en'
DISC_KO = '이 도구는 Broadcom 기술 지원 엔지니어가 현장 보안점검을 돕기 위해 제공합니다. Broadcom 정식 제품이 아니며, 표준 지원 프로그램의 지원 대상이 아닙니다. 어떠한 보증도 없이 있는 그대로(AS IS) 제공됩니다.'
DISC_EN = 'This tool is provided by Broadcom technical support engineers for field security assessment. It is not a Broadcom product and is not supported under any Broadcom standard support program or service. It is provided AS IS without warranty of any kind.'
def parse(f):
    _cur[0] = f
    L, o, i = open(R + '/docs/%s.md' % f).read().replace('@@V@@', V).split('\n'), [], 0
    while i < len(L):
        l = L[i]
        if m := re.match(r'(#+) (.*)', l): o.append(('h', len(m[1]), m[2]))
        elif m := re.match(r'!\[(.*)\]\((.*)\)', l):
            if not os.path.isfile(R + '/docs/' + m[2]): sys.exit('그림 파일이 없습니다: docs/%s (%s.md %d행)' % (m[2], f, i + 1))
            o.append(('img', m[1], R + '/docs/' + m[2]))
        elif l.startswith('```'):
            j = i + 1
            while not L[j].startswith('```'): j += 1
            o.append(('code', L[i + 1:j])); i = j
        elif l.startswith('|'):
            t = []
            while i < len(L) and L[i].startswith('|'):
                c = [x.strip() for x in re.split(r'(?<!\\)\|', L[i].strip().strip('|').replace('||', '\0\0'))]; c = [x.replace('\0\0', '||').replace('\\|', '|') for x in c]      # \| = 칸 안의 | 글자
                if not all(set(x) <= set('-:') for x in c): t.append(c)
                i += 1
            o.append(('tab', t)); continue
        elif m := re.match(r'(\d+)\. (.*)', l): o.append(('n', m[1], m[2]))
        elif l.startswith('- '): o.append(('li', l[2:]))
        elif l.strip(): o.append(('p', l))
        i += 1
    return o
SUB = {}
def head(o):
    """(제목, 부제, 본문 시작 위치). 원고 둘째 줄이 문단이면 부제, 아니면(바로 ## 1. …) 부제 없이 둘째 줄부터 본문"""
    if len(o) > 1 and o[1][0] == 'p': return o[0][2], o[1][1], 2
    return o[0][2], SUB.get(_cur[0], ''), 1
_cur = ['']
NW = lambda c: len(c) <= 7 or bool(re.match(r'\[?VMSA-\d+-\d+(\]|$)|\d{4}-\d\d-\d\d$', c))
def inl(s): s = html.escape(s, False); s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s); s = re.sub(r'\[([^\]]+)\]\((http[^)]+)\)', r'<a href="\2">\1</a>', s); return re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
CSS = '''@page{size:A4;margin:17mm 16mm 18mm}*{box-sizing:border-box}body{font:10.5pt/1.65 Pretendard,"Malgun Gothic",sans-serif;color:#1b1d36;word-break:keep-all;margin:0}.cv{height:255mm;display:flex;flex-direction:column;break-after:page;padding-top:58mm}.cv i{display:block;width:26mm;height:2.2mm;background:#2f7a5c;margin-bottom:9mm}.cv h1{font-size:30pt;margin:0;color:#1b3a5c;line-height:1.3}.cv p{font-size:14pt;color:#56616b;margin:5mm 0 0}.cv aside{margin-top:auto;font-size:9pt;line-height:1.6;color:#46525e;border:1px solid #c5ccd3;background:#f5f7f9;padding:3mm 4mm}.cv aside b{color:#1b3a5c}.cv aside span{display:block;margin-top:1.5mm;color:#66717c}.cv div{margin-top:6mm;font-size:11pt;color:#56616b;border-top:1px solid #c5ccd3;padding-top:4mm}.toc{break-after:page}.toc h2{border:0}.toc a{display:flex;color:inherit;text-decoration:none;padding:.4mm 0;line-height:1.32}.toc a.s{padding-left:7mm;font-size:10pt;color:#46525e}.toc a.m{font-weight:700;margin-top:1mm}.toc a span{flex:1;border-bottom:1px dotted #b5bec7;margin:0 3mm 1.2mm}h2{font-size:17pt;color:#1b3a5c;border-bottom:2px solid #1b3a5c;margin:9mm 0 3mm;padding-bottom:1mm;break-after:avoid}h3{font-size:12.5pt;margin:6mm 0 1.5mm;break-after:avoid;color:#1b3a5c}p{margin:1.8mm 0;orphans:2}.n{padding-left:8mm;text-indent:-8mm}.n span{display:inline-block;width:8mm;text-indent:0;color:#2f7a5c;font-weight:700}.li{padding-left:5mm;text-indent:-5mm}.li span{display:inline-block;width:5mm;text-indent:0}.k{break-after:avoid}figure{margin:3mm 0 5mm;break-inside:avoid;text-align:center}img{max-width:100%;max-height:92mm;border:1px solid #c5ccd3}img.t{max-height:226mm}figcaption{font-size:9pt;color:#56616b;margin-top:1mm}table{border-collapse:collapse;width:100%;font-size:9.6pt;margin:3mm 0 5mm;line-height:1.5}tr{break-inside:avoid}thead{display:table-header-group}th{background:#eef1f4;color:#1b3a5c;text-align:left}td,th{border:1px solid #b9c2cb;padding:1.4mm 2.4mm;vertical-align:middle}.w{white-space:nowrap}table.c td:not(:first-child),table.c th:not(:first-child){text-align:center}code{font-family:Menlo,Consolas,monospace;font-size:.88em;background:#eef1f4;padding:0 3px;word-break:break-all}pre{background:#f5f5f5;border:1px solid #d5dbe1;padding:3mm;font:9pt/1.6 Menlo,Consolas,monospace;break-inside:avoid;white-space:pre-wrap}'''
def pdf(f, name, b):
    o = parse(f); t, sub, s0 = head(o); body, toc, fg, k, AP = [], [], 0, 0, False
    for i, x in enumerate(o[s0:], s0):
        nx = o[i + 1] if i + 1 < len(o) else ('',); kp = ' k' if nx[0] in ('img', 'tab', 'code') else ''
        if x[0] == 'h': k += 1; AP = x[2].startswith('부록') if x[1] == 2 else AP; toc += [] if AP and x[1] > 2 else [(x[1], x[2], 'h%d' % k)]; body.append('<h%d id="h%d">%s</h%d>' % (x[1], k, inl(x[2]), x[1]))
        elif x[0] == 'p': body.append('<p class="%s">%s</p>' % (kp, inl(x[1])))
        elif x[0] == 'n': body.append('<p class="n%s"><span>%s.</span>%s</p>' % (kp, x[1], inl(x[2])))
        elif x[0] == 'li': body.append('<p class="li"><span>•</span>%s</p>' % inl(x[1]))
        elif x[0] == 'code': body.append('<pre>%s</pre>' % html.escape('\n'.join(x[1])))
        elif x[0] == 'img': fg += 1; _w, _h = Image.open(x[2]).size; body.append('<figure><img%s src="data:image/png;base64,%s"><figcaption>%s %d. %s</figcaption></figure>' % (' class="t"' if _w >= 1400 and _h / _w >= 1.3 else '', base64.b64encode(open(x[2], 'rb').read()).decode(), LB[lg(f)][3], fg, x[1]))
        else: body.append('<table class="%s"><thead><tr>%s</tr></thead>%s</table>' % ('c' if 'Tiny' in x[1][0] else '', ''.join('<th class=w>%s</th>' % inl(c) for c in x[1][0]), ''.join('<tr>%s</tr>' % ''.join('<td%s>%s</td>' % (' class=w' if NW(c) else '', inl(c)) for c in r) for r in x[1][1:])))
    path = '%s/VMware-Security-Assessment-%s-%s.pdf' % (OUT, V, name); pg = b.new_page(); nums = {}
    for _ in (0, 1):
        T = '<div class="toc"><h2>%s</h2>%s</div>' % (LB[lg(f)][0], ''.join('<a class="%s" href="#%s">%s<span></span>%s</a>' % ('m' if l == 2 else 's', i, inl(h), nums.get(i, '')) for l, h, i in toc))
        pg.set_content('<meta charset=utf-8><title>%s</title><style>%s</style><div class="cv"><i></i><h1>%s</h1><p>%s</p><aside><b>%s</b> %s<br><span>%s</span></aside><div>%s %s&nbsp;&nbsp;|&nbsp;&nbsp;%s</div></div>%s%s' % (t, CSS, t, sub, LB[lg(f)][1], *((html.escape(DISC_KO), html.escape(DISC_EN)) if lg(f) == 'ko' else (html.escape(DISC_EN), '')), LB[lg(f)][2], V, D[lg(f)], T, ''.join(body))); pg.wait_for_timeout(1500)
        pg.pdf(path=path, prefer_css_page_size=True, print_background=True, display_header_footer=True, header_template='<i></i>', footer_template='<div style="font-size:8pt;width:100%%;padding:0 16mm;display:flex;justify-content:space-between;color:#66717c;font-family:Pretendard"><span>%s</span><span><span class=pageNumber></span> / <span class=totalPages></span></span></div>' % t)
        import pymupdf; d = pymupdf.open(path); p0 = 2
        for l, h, i in toc:
            h2 = re.sub(r'\s', '', h)
            for n in range(p0 - 1, len(d)):
                if n >= 1 and h2 in re.sub(r'\s', '', d[n].get_text()) and not (d[n].get_text().strip().startswith(('목차', 'Contents')) or n < TOCP(d)): nums[i] = n + 1; p0 = n + 1; break
    pg.close(); print(path, len(d), '쪽', os.path.getsize(path) >> 10, 'KB', '목차 미확인', [h for l, h, i in toc if i not in nums])
def TOCP(d):
    n = 1
    while n < len(d) and len(re.findall(r'\n\d+\s*$', d[n].get_text(), re.M)) >= 0 and any(x['kind'] == 1 for x in d[n].get_links()): n += 1
    return n
def F(r, z=10.5, b=False, c=(0x1b, 0x1d, 0x36), m=False):
    r.font.size = Pt(z); r.font.bold = b; r.font.color.rgb = RGBColor(*c); n = 'Consolas' if m else 'Malgun Gothic'; r.font.name = n; rf = r._element.get_or_add_rPr().find(qn('w:rFonts')); rf.set(qn('w:eastAsia'), 'Malgun Gothic'); rf.set(qn('w:hAnsi'), n); rf.set(qn('w:ascii'), n)
def runs(p, s, z=10.5, c=(0x1b, 0x1d, 0x36), b=False):
    s = re.sub(r'\[([^\]]+)\]\((http[^)]+)\)', r'\1', s)
    for q in re.split(r'(\*\*.+?\*\*|`[^`]+`)', s):
        if q.startswith('**'): F(p.add_run(q[2:-2]), z, True, c)
        elif q.startswith('`'): F(p.add_run(q[1:-1]), z - 1, False, c, True)
        elif q: F(p.add_run(q), z, b, c)
def fld(p, ins, txt, z=10):
    for k, v in (('begin', 0), ('i', ins), ('separate', 0), ('t', txt), ('end', 0)):
        r = p.add_run(); F(r, z)
        if k == 'i': e = OxmlElement('w:instrText'); e.set(qn('xml:space'), 'preserve'); e.text = v
        elif k == 't': e = OxmlElement('w:t'); e.text = v
        else: e = OxmlElement('w:fldChar'); e.set(qn('w:fldCharType'), k)
        r._r.append(e)
def word(f, name):
    o = parse(f); t, sub, s0 = head(o); d = Document(); s = d.sections[0]; s.page_width, s.page_height = Cm(21), Cm(29.7); s.left_margin = s.right_margin = Cm(1.8); s.top_margin = Cm(1.9); s.bottom_margin = Cm(1.9); W = 17.4; s.different_first_page_header_footer = True
    NV = (0x1b, 0x3a, 0x5c); GR = (0x56, 0x61, 0x6b)
    for k, z in ((1, 16), (2, 12.5)):
        st = d.styles['Heading %d' % k]; st.font.size = Pt(z); st.font.color.rgb = RGBColor(*NV); st.paragraph_format.space_before = Pt(20 if k == 1 else 13); st.paragraph_format.space_after = Pt(5)
    def P(st=None, a=0, b=4): p = d.add_paragraph(style=st); p.paragraph_format.space_before = Pt(a); p.paragraph_format.space_after = Pt(b); p.paragraph_format.line_spacing = 1.4; return p
    p = P(a=190, b=14); F(p.add_run(t), 28, True, NV); p = P(b=200); F(p.add_run(sub), 14, False, GR); p = P(b=3); F(p.add_run(LB[lg(f)][1] + ' '), 9, True, NV); F(p.add_run(DISC_KO if lg(f) == 'ko' else DISC_EN), 9, False, GR); p = P(b=40); F(p.add_run(DISC_EN if lg(f) == 'ko' else ''), 8.5, False, GR); p = P(); F(p.add_run('%s %s  |  %s' % (LB[lg(f)][2], V, D[lg(f)])), 11, False, GR); p.add_run().add_break(WD_BREAK.PAGE)
    H, AP = [], False
    for i, x in enumerate(o):
        if x[0] == 'h' and i:
            if x[1] == 2: AP = x[2].startswith('부록')
            if not (AP and x[1] > 2): H.append((x[1], x[2], 'b%d' % i))
    p = P(b=10); F(p.add_run(LB[lg(f)][0]), 16, True, NV)
    for l, h, i in H:
        p = P(b=1, a=2 if l == 2 else 0); p.paragraph_format.left_indent = Cm(0 if l == 2 else .7); p.paragraph_format.line_spacing = 1.15; a = OxmlElement('w:hyperlink'); a.set(qn('w:anchor'), i); p._p.append(a); r = p.add_run(h); F(r, 10.5 if l == 2 else 10, l == 2); a.append(r._r)
    p.add_run().add_break(WD_BREAK.PAGE); fg = 0; bk = 0
    for i, x in enumerate(o[s0:], s0):
        nx = o[i + 1][0] if i + 1 < len(o) else ''; keep = nx in ('img', 'tab', 'code') or x[0] == 'n' and nx == 'n'
        if x[0] == 'h':
            p = d.add_paragraph(style='Heading %d' % (x[1] - 1)); F(p.add_run(x[2]), 16 if x[1] == 2 else 12.5, True, NV); bk += 1; e = OxmlElement('w:bookmarkStart'); e.set(qn('w:id'), str(bk)); e.set(qn('w:name'), 'b%d' % i); p._p.insert(1, e); z = OxmlElement('w:bookmarkEnd'); z.set(qn('w:id'), str(bk)); p._p.append(z)
        elif x[0] == 'p': p = P(); runs(p, x[1]); p.paragraph_format.keep_with_next = keep
        elif x[0] in ('n', 'li'): p = P(); p.paragraph_format.left_indent = Cm(.75); p.paragraph_format.first_line_indent = Cm(-.75); p.paragraph_format.tab_stops.add_tab_stop(Cm(.75)); F(p.add_run((x[1] + '.' if x[0] == 'n' else '•') + '\t'), 10.5, True, (0x2f, 0x7a, 0x5c)); runs(p, x[-1]); p.paragraph_format.keep_with_next = keep
        elif x[0] == 'code':
            for l in x[1]: p = P(b=0); F(p.add_run(l), 9, m=True); e = OxmlElement('w:shd'); e.set(qn('w:val'), 'clear'); e.set(qn('w:fill'), 'F2F4F6'); p._p.get_or_add_pPr().append(e)
            P(b=2)
        elif x[0] == 'img':
            fg += 1; w, h = Image.open(x[2]).size; cw = min(W, (21.5 if w >= 1400 and h / w >= 1.3 else 8.9) * w / h); p = P(b=2); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True; p.add_run().add_picture(x[2], width=Cm(cw)); q = p._p.find('.//' + qn('wp:docPr')); q.set('descr', x[1])
            sp = p._p.find('.//' + qn('pic:spPr')); ln = OxmlElement('a:ln'); ln.set('w', '6350'); sf = OxmlElement('a:solidFill'); cl = OxmlElement('a:srgbClr'); cl.set('val', 'C5CCD3'); sf.append(cl); ln.append(sf); sp.append(ln); p = P(b=9); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; F(p.add_run('%s %d. %s' % (LB[lg(f)][3], fg, x[1])), 9, False, GR)
        else:
            T = x[1]; n = len(T[0]); ce = 'Tiny' in T[0]; q = d.add_table(rows=len(T), cols=n); q.style = 'Table Grid'; q.autofit = False
            T = [[re.sub(r'\[([^\]]+)\]\(http[^)]+\)', r'\1', v) for v in r] for r in T]; ln = lambda v: sum(1.9 if ord(ch) > 255 else 1 for ch in v); wid = [max(min(max(ln(r[j]) for r in T), 46), 17 if any(NW(r[j]) and len(r[j]) > 9 for r in T[1:]) else ln(T[0][j]) + 4, 9) for j in range(n)]; wid = [W * a / sum(wid) for a in wid]
            for j in range(n): q.columns[j].width = Cm(wid[j])
            for a, r in enumerate(T):
                trp = q.rows[a]._tr.get_or_add_trPr(); e = OxmlElement('w:cantSplit'); trp.append(e)
                if a == 0: e = OxmlElement('w:tblHeader'); trp.append(e)
                for j, v in enumerate(r):
                    c = q.cell(a, j); c.width = Cm(wid[j]); c.vertical_alignment = 1; p = c.paragraphs[0]; p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(2.5); p.paragraph_format.line_spacing = 1.25; runs(p, v, 9.5, NV if a == 0 else (0x1b, 0x1d, 0x36), a == 0); p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ce and j else WD_ALIGN_PARAGRAPH.LEFT; p.paragraph_format.keep_with_next = a < min(2, len(T) - 1)
                    if a == 0: e = OxmlElement('w:shd'); e.set(qn('w:val'), 'clear'); e.set(qn('w:fill'), 'EEF1F4'); c._tc.get_or_add_tcPr().append(e)
            for e in q._tbl.tblPr.findall(qn('w:tblBorders')): q._tbl.tblPr.remove(e)
            B = OxmlElement('w:tblBorders')
            for k in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'): e = OxmlElement('w:' + k); e.set(qn('w:val'), 'single'); e.set(qn('w:sz'), '4'); e.set(qn('w:color'), 'B9C2CB'); B.append(e)
            q._tbl.tblPr.append(B); P(b=4)
    fp = s.footer.paragraphs[0]; F(fp.add_run(t + '\t\t'), 8.5, False, GR); fld(fp, 'PAGE', '1', 8.5); d.core_properties.title = t; d.core_properties.author = ''; d.core_properties.comments = ''
    path = '%s/VMware-Security-Assessment-%s-%s.docx' % (OUT, V, name); d.save(path); print(path, os.path.getsize(path) >> 10, 'KB')
if __name__ == '__main__':
    N = [('소개서', 'Overview-Korean'), ('설치구성가이드', 'Installation-Guide-Korean'), ('운영활용가이드', 'User-Guide-Korean'), ('점검기준서', 'Assessment-Criteria-Korean'), ('Installation-Guide', 'Installation-Guide'), ('User-Guide', 'User-Guide')]
    with sync_playwright() as w:
        b = w.chromium.launch(channel='chrome')
        for f, n in N: pdf(f, n, b)
        b.close()
    for f, n in N: word(f, n)
