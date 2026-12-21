#!/usr/bin/env python3
"""엑셀 산출물 칸 맞춤 · 검사 (스킬 5 · 12절).

규칙
  1. 정렬은 열 단위로 하나: 한 열 안에서 가운데와 왼쪽이 섞이지 않는다(머리글은 모두 가운데).
  2. 글자가 칸에 다 보인다: 머리글은 필터 단추 자리까지 비워 두고, 값은 줄바꿈 뒤 행 높이 안에 모두 들어간다.
  3. 원문을 글자 수로 자르지 않는다(검사기는 '…' 없이 낱말 중간에서 끝나는 긴 글을 의심 목록으로 낸다).

사용
  생성기:  from xlsx_fit import fit_sheet;  fit_sheet(ws, head_row=3)   # 저장 직전
  검사:    python3 ~/work/tools/xlsx_fit.py 파일.xlsx [...]          # FAIL 0 이어야 넘긴다
"""
import re, sys
from openpyxl.styles import Alignment

FILTER = 3.2          # 자동 필터 단추가 차지하는 폭(열 너비 단위)
PAD = 1.6             # 칸 안 좌우 여백


def disp(s, size=10):
    """열 너비 단위로 본 글자 폭. 맑은 고딕 기준 어림(한글 1.9, 대문자 1.2, 그 밖 1.0, 공백 0.55)."""
    w = 0.0
    for ch in str(s):
        o = ord(ch)
        if o > 0x2E80: w += 1.9
        elif ch.isupper() or ch in 'MW@%&': w += 1.2
        elif ch in ' .,:;|!il\'`()[]{}': w += 0.55
        else: w += 1.0
    return w * size / 11


def lines_needed(s, width, size=10):
    """너비 width 칸에 줄바꿈해 넣을 때 필요한 줄 수(낱말 단위로 넘김)."""
    cap = max(1.0, width - PAD); n = 0
    for para in str(s).split('\n'):
        cur, k = 0.0, 1
        for word in re.split(r'(\s+)', para):
            if not word: continue
            ww = disp(word, size)
            if cur + ww <= cap or cur == 0:
                if ww > cap and cur == 0: k += int(ww // cap); cur = ww % cap
                else: cur += ww
            else:
                k += 1; cur = 0.0 if word.isspace() else ww
        n += k
    return max(1, n)


def line_h(size): return size * 1.45


def fit_sheet(ws, head_row, center=None, short=14, max_w=80, filt=None):
    """head_row 아래를 표로 보고 열마다 정렬을 하나로 정하고, 머리글 · 값이 다 보이도록 너비와 높이를 맞춘다.
    center: 가운데 정렬할 열 번호 집합. 없으면 값이 모두 짧은(short 이하) 열을 가운데로 둔다."""
    from openpyxl.utils import get_column_letter as L
    filt = bool(ws.auto_filter.ref) if filt is None else filt
    last = ws.max_row; cols = range(1, ws.max_column + 1)
    for c in cols:
        vals = [ws.cell(r, c).value for r in range(head_row + 1, last + 1)]
        vals = [str(v) for v in vals if v not in (None, '')]
        mid = (c in center) if center is not None else (bool(vals) and all('\n' not in v and disp(v) <= short for v in vals)) or not vals
        h = ws.cell(head_row, c); hs = (h.font.sz or 11) if h.font else 11
        hl = str(h.value or '').split('\n'); need_h = max(disp(z, hs) for z in hl) + PAD + (FILTER if filt else 0)
        w = ws.column_dimensions[L(c)].width or 8.43
        if mid: w = max(w, max([disp(v) + PAD + 0.6 for v in vals] or [0]))
        w = min(max(w, need_h), max_w)
        ws.column_dimensions[L(c)].width = round(w, 1)
        h.alignment = Alignment('center', 'center', wrap_text=True)
        for r in range(head_row + 1, last + 1):
            q = ws.cell(r, c); q.alignment = Alignment('center' if mid else 'left', 'center', wrap_text=True)
    # 머리글 높이: 필터 단추를 뺀 폭으로 줄 수를 센다
    hn = max(lines_needed(ws.cell(head_row, c).value or '', (ws.column_dimensions[L(c)].width or 8.43) - (FILTER if filt else 0), (ws.cell(head_row, c).font.sz or 11)) for c in cols)
    ws.row_dimensions[head_row].height = max(26, line_h(11) * hn + 8)
    for r in range(head_row + 1, last + 1):
        hgt = max(line_h(ws.cell(r, c).font.sz or 10) * lines_needed(ws.cell(r, c).value or '', (ws.column_dimensions[L(c)].width or 8.43) * .92, (ws.cell(r, c).font.sz or 10)) for c in cols)
        ws.row_dimensions[r].height = max(20, hgt + 7)          # 칸마다 실제 글자 크기로(10pt 고정이면 11pt 칸이 잘렸다, 2026-12-07)


def find_head(ws):
    for r in range(1, min(ws.max_row, 12) + 1):
        f = ws.cell(r, 1).fill
        if f and f.fgColor and f.fgColor.rgb not in (None, '00000000') and f.fill_type == 'solid' and ws.cell(r, 1).value: return r
    return None


def lint(path):
    import openpyxl
    from openpyxl.utils import get_column_letter as L
    wb = openpyxl.load_workbook(path); bad, sus = [], []
    for ws in wb:
        hr = find_head(ws)
        if not hr: continue
        filt = bool(ws.auto_filter.ref)
        MW = {(m.min_row, m.min_col): sum((ws.column_dimensions[L(k)].width or 8.43) for k in range(m.min_col, m.max_col + 1)) for m in ws.merged_cells.ranges if m.min_row == m.max_row}      # 가로 병합 칸은 합친 폭으로 본다
        for c in range(1, ws.max_column + 1):
            w = ws.column_dimensions[L(c)].width or 8.43; h = ws.cell(hr, c)
            cap_lines = int(((ws.row_dimensions[hr].height or 15) - 6) // line_h(h.font.sz or 11)) or 1
            if lines_needed(h.value or '', w - (FILTER if filt else 0), h.font.sz or 11) > cap_lines: bad.append('%s %s%d 머리글 "%s"가 잘림(너비 %.1f, 높이 %s)' % (ws.title, L(c), hr, h.value, w, ws.row_dimensions[hr].height))
            al = {(ws.cell(r, c).alignment.horizontal or 'general') for r in range(hr + 1, ws.max_row + 1) if ws.cell(r, c).value not in (None, '')}
            if len(al) > 1: bad.append('%s %s열 정렬이 섞임 %s' % (ws.title, L(c), sorted(al)))
        for r in range(hr + 1, ws.max_row + 1):
            ht = ws.row_dimensions[r].height or 15
            for c in range(1, ws.max_column + 1):
                v = ws.cell(r, c).value
                if v in (None, ''): continue
                w = MW.get((r, c)) or ws.column_dimensions[L(c)].width or 8.43; fs = ws.cell(r, c).font.sz or 10
                if not ws.cell(r, c).alignment.wrap_text and disp(v, fs) + PAD > w: bad.append('%s %s%d 줄바꿈 없이 칸보다 김' % (ws.title, L(c), r)); continue
                if line_h(fs) * lines_needed(v, w, fs) > ht - 4: bad.append('%s %s%d 행 높이 부족(필요 %d줄, 높이 %.0f)' % (ws.title, L(c), r, lines_needed(v, w, fs), ht))
                s = str(v)
                if len(s) >= 200 and re.search(r'[A-Za-z]{2}$', s) and not re.search(r'[.!?)\]"]$', s): sus.append('%s %s%d 원문이 낱말 중간에서 끝남: …%s' % (ws.title, L(c), r, s[-30:]))
    return bad, sus


if __name__ == '__main__':
    tot = 0
    for p in sys.argv[1:]:
        b, s = lint(p); tot += len(b)
        for z in b[:60]: print('FAIL', z)
        if len(b) > 60: print('FAIL … 그 밖 %d건' % (len(b) - 60))
        for z in s[:20]: print('CHECK', z)
        print('%s: FAIL %d, CHECK %d' % (p, len(b), len(s)))
    sys.exit(1 if tot else 0)
