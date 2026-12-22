"""시험용 가짜 내장 AI 실행기. llama-server와 같은 인자를 받아 /health 와 /v1/chat/completions 에 답한다. 모델 파일에 BROKEN이 있으면 바로 끝난다."""
import http.server, json, sys
a = sys.argv; port = int(a[a.index('--port') + 1]); m = a[a.index('-m') + 1]
if b'BROKEN' in open(m, 'rb').read(4096): sys.exit(1)
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *x): pass
    def out(self, o): t = json.dumps(o).encode(); self.send_response(200); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(t))); self.end_headers(); self.wfile.write(t)
    def do_GET(self): self.out(dict(status='ok'))
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers['Content-Length']))); u = b['messages'][1]['content']
        self.out(dict(choices=[dict(message=dict(role='assistant', content='버전 99.99.99로 올리십시오. 근거를 정리한 답입니다.' if 'VMSA-2026-0006' in u else '근거를 정리한 답입니다.'))]))
http.server.ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
