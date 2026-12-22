# -*- coding: utf-8 -*-
"""내장 AI. 어플라이언스 안에서 llama.cpp llama-server가 모델을 실행하고 Assistant가 근거 자료를 문장으로 정리할 때 쓴다.
실행 파일은 OVA에 들어 있고 모델은 들어 있지 않다. 관리자가 모델 팩(.tar 또는 .gguf)을 올려야 쓸 수 있다. 외부로 보내는 자료는 없다.
모델 팩 = 모델 파일(.gguf) 하나 + model.json(name, version, license, source_url, sha256) + LICENSE.txt 를 .tar 하나로 묶은 것.
올린 파일은 조각마다 디스크에 쓰면서 SHA-256을 계산하고, model.json의 값과 다르면 설치하지 않는다.
실행기는 질문이 있을 때만 시작하고 IDLE 초 동안 질문이 없으면 멈춘다(메모리를 돌려준다)."""
import hashlib, http.client, json, os, re, shutil, subprocess, tarfile, threading, time
LIMIT, FREE, IDLE, PORT = 8 << 30, 2 << 30, 600, int(os.environ.get('SC_LLM_PORT', '8081'))
BIN, UNIT, UNITFILE = os.environ.get('SC_LLM_BIN', ''), 'vmsec-llm.service', os.environ.get('SC_LLM_UNIT', '/etc/systemd/system/vmsec-llm.service')
BASE_GB, OVER_GB, CPU = 4, 4, 6      # 점검 기능 몫 4 GB, 모델 파일 크기에 더하는 실행 여유 4 GB, 최소 vCPU
FILE, META, LIC = 'current.gguf', 'model.json', 'LICENSE.txt'
class Bad(Exception): pass
LK = threading.Lock(); ST = dict(proc=None, last=0.0, state='stopped', busy=0)
def folder(data): return os.environ.get('SC_MODELS') or os.path.join(data, 'models')
def can(): return bool(BIN and os.path.exists(BIN)) or os.path.exists(UNITFILE)
def host():
    try: m = os.sysconf('SC_PHYS_PAGES') * os.sysconf('SC_PAGE_SIZE')
    except (ValueError, OSError, AttributeError): m = 0
    return os.cpu_count() or 1, m
def need(size):
    """이 VM에서 이 크기의 모델을 돌릴 수 있는지. 모자라면 더해야 할 양을 돌려준다(vCPU, GB). 넉넉하면 (0, 0)"""
    c, m = host(); want = (BASE_GB + OVER_GB) * (1 << 30) + size
    return max(0, CPU - c), (max(0, -(-(want - m) // (1 << 30))) if m else 0)
def meta(data):
    try: return json.load(open(os.path.join(folder(data), META), encoding='utf-8'))
    except (OSError, ValueError): return None
def info(data):
    m = meta(data); ok = bool(m) and os.path.exists(os.path.join(folder(data), FILE)); c, g = need(m['size']) if ok else (0, 0); hc, hm = host()
    return dict(can=can(), installed=ok, name=m['name'] if ok else '', version=m.get('version', '') if ok else '', license=m.get('license', '') if ok else '', source=m.get('source_url', '') if ok else '',
                sha256=m['sha256'] if ok else '', size=m['size'] if ok else 0, licfile=bool(ok and m.get('licfile')), at=m.get('at', '') if ok else '', state=state(), addcpu=c, addgb=g, cpu=hc, gb=round(hm / (1 << 30)), idle=IDLE // 60)
class _In:
    """요청 본문을 길이만큼만 읽는다. 앞의 몇 바이트를 먼저 본 뒤 다시 읽게 할 수 있다."""
    def __init__(s, f, n): s.f, s.n, s.b = f, n, b''
    def peek(s, k): s.b = s.read(k); return s.b
    def read(s, k=-1):
        if s.b: b, s.b = s.b[:k] if k >= 0 else s.b, s.b[k:] if k >= 0 else b''; return b
        k = s.n if k < 0 else min(k, s.n)
        if k <= 0: return b''
        b = s.f.read(k); s.n -= len(b); return b
def _copy(src, dst, left, head=b''):
    """src를 dst에 쓰면서 SHA-256과 크기를 잰다. left보다 크면 Bad. head = 이미 읽은 앞부분"""
    h = hashlib.sha256(head); n = len(head); dst.write(head)
    while True:
        b = src.read(1 << 20)
        if not b: break
        n += len(b)
        if n > left: raise Bad('모델 파일이 8 GB보다 큽니다.')
        h.update(b); dst.write(b)
    return h.hexdigest(), n
def install(data, f, n, now):
    """요청 본문 f(길이 n)에서 모델 팩을 읽어 설치한다. 설치한 모델 정보를 돌려준다."""
    d = folder(data); os.makedirs(d, exist_ok=True)
    if not 0 < n <= LIMIT + (64 << 20): raise Bad('모델 팩은 8 GB 이하여야 합니다.')      # 이 경우에는 본문을 읽지 않고 연결을 끊는다
    r = _In(f, n); t = os.path.join(d, 'upload.new'); m = {}; lic = b''; sha = size = None
    try:
        if shutil.disk_usage(d).free - n < FREE: raise Bad('디스크 여유 공간이 모자랍니다. 모델 팩을 올린 뒤에도 2 GB 이상 남아야 합니다.')
        if r.peek(4) == b'GGUF':
            with open(t, 'wb') as o: sha, size = _copy(r, o, LIMIT)      # peek로 본 4바이트는 r이 다시 내준다
        else:
            try:
                with tarfile.open(fileobj=r, mode='r|') as z:
                    for x in z:
                        b = os.path.basename(x.name)
                        if not x.isfile() or b.startswith('._'): continue
                        if b.lower().endswith('.gguf'):
                            if sha: raise Bad('모델 팩에는 .gguf 파일이 하나만 있어야 합니다.')
                            g = z.extractfile(x)
                            if g.read(4) != b'GGUF': raise Bad('모델 파일이 GGUF 형식이 아닙니다.')
                            with open(t, 'wb') as o: sha, size = _copy(g, o, LIMIT, b'GGUF')
                        elif b == META and x.size <= 65536: m = json.loads(z.extractfile(x).read().decode('utf-8-sig'))
                        elif b == LIC and x.size <= (1 << 20): lic = z.extractfile(x).read()
            except (tarfile.TarError, ValueError, EOFError): raise Bad('모델 팩을 읽지 못했습니다. .tar로 묶은 모델 팩이나 .gguf 파일을 올리십시오.')
            if not sha: raise Bad('모델 팩에 .gguf 파일이 없습니다.')
        if size < 1 << 20: raise Bad('모델 파일이 너무 작습니다.')
        if not isinstance(m, dict): m = {}
        if m.get('sha256') and str(m['sha256']).lower() != sha: raise Bad('모델 파일의 SHA-256이 model.json에 적힌 값과 다릅니다. 파일이 손상되었거나 바뀌었습니다.')
        S = lambda k, n=120: re.sub(r'[\x00-\x1f<>]', ' ', str(m.get(k) or ''))[:n].strip()
        o = dict(name=S('name') or 'GGUF model', version=S('version'), license=S('license'), source_url=S('source_url', 300), sha256=sha, size=size, licfile=bool(lic), checked=bool(m.get('sha256')), at=now)
        stop(); os.chmod(t, 0o640); os.replace(t, os.path.join(d, FILE))
        if lic: open(os.path.join(d, LIC), 'wb').write(lic)
        elif os.path.exists(os.path.join(d, LIC)): os.remove(os.path.join(d, LIC))
        json.dump(o, open(os.path.join(d, META), 'w', encoding='utf-8'), ensure_ascii=False)
        for x in (LIC, META):
            if os.path.exists(os.path.join(d, x)): os.chmod(os.path.join(d, x), 0o640)
        return o
    finally:
        if os.path.exists(t): os.remove(t)
        while r.read(1 << 20): pass      # 거부할 때도 본문을 끝까지 읽어야 브라우저가 거부 사유를 받는다
def drop(data):
    """모델을 지운다."""
    stop(); d = folder(data)
    for x in (FILE, META):
        p = os.path.join(d, x)
        if os.path.exists(p): os.remove(p)
def _alive():
    c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=3)
    try: c.request('GET', '/health'); return c.getresponse().status == 200
    except OSError: return False
    finally: c.close()
def state():
    """stopped, starting, ready"""
    return ST['state']
def start(data, wait=300):
    """실행기를 시작하고 모델을 다 읽을 때까지 기다린다. 이미 떠 있으면 바로 돌아온다."""
    with LK:
        ST['last'] = time.time()
        if _alive(): ST['state'] = 'ready'; return
        if not can(): raise Bad('이 실행 환경에는 내장 AI 실행기가 없습니다.')
        ST['state'] = 'starting'
        try:
            if BIN:
                if not (ST['proc'] and ST['proc'].poll() is None):
                    n = max(1, min(16, (os.cpu_count() or 2) - 2))
                    ST['proc'] = subprocess.Popen([BIN, '-m', os.path.join(folder(data), FILE), '--alias', 'vmsec', '--host', '127.0.0.1', '--port', str(PORT), '--jinja', '--reasoning-budget', '0', '-c', '8192', '-np', '1', '--cache-ram', '1024', '--threads', str(n), '--threads-batch', str(n), '--no-webui'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else: subprocess.run(['systemctl', 'start', '--no-block', UNIT], check=True, timeout=30, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            t = time.time()
            while time.time() - t < wait:
                if _alive(): ST['state'] = 'ready'; ST['last'] = time.time(); return
                if BIN and ST['proc'].poll() is not None: break
                time.sleep(1)
        except (OSError, subprocess.SubprocessError): pass
        ST['state'] = 'stopped'; _stop(); raise Bad('내장 AI 실행기를 시작하지 못했습니다. 메모리가 모자라거나 모델 파일을 읽을 수 없습니다.')
def _stop():
    try:
        if BIN:
            p = ST['proc']; ST['proc'] = None
            if p and p.poll() is None:
                p.terminate()
                try: p.wait(10)
                except subprocess.TimeoutExpired: p.kill()
        elif os.path.exists(UNITFILE): subprocess.run(['systemctl', 'stop', UNIT], timeout=30, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError): pass
    ST['state'] = 'stopped'
def stop():
    with LK: _stop()
def busy(d):
    """질문을 처리하는 동안에는 유휴 중지를 하지 않는다. d = +1 시작, -1 끝"""
    ST['busy'] += d; ST['last'] = time.time()
def _idle():
    while True:
        time.sleep(30)
        if ST['state'] == 'ready' and not ST['busy'] and time.time() - ST['last'] > IDLE and LK.acquire(False):
            try:
                if not ST['busy'] and time.time() - ST['last'] > IDLE: _stop()
            finally: LK.release()
def watch(): threading.Thread(target=_idle, daemon=True).start()
def cfg(): return dict(url='http://127.0.0.1:%d/v1' % PORT, model='vmsec', key='', verify=True)
