# -*- coding: utf-8 -*-
"""'자료에게 묻기'의 자연어 처리를 Claude Code CLI(내 Claude 구독)로 하는 작은 다리 서버.
Anthropic API 키를 쓰지 않는다. 브라우저(ask.js) → 이 서버(127.0.0.1) → `claude -p` → 답.

  GET  /health → {"ok": true, "model": "haiku", "cli": "2.1.x (Claude Code)"}
  POST /ask    {"system": "…", "prompt": "…"} → {"text": "…"}

- 이 컴퓨터에서만 받는다(127.0.0.1). 브라우저 요청은 Omeka 사이트 주소(Origin)에서 온 것만 받는다.
- claude 는 도구·MCP·설정 파일·세션 저장 없이, 빈 작업 폴더에서 한 번씩 실행한다(글만 주고받음).
- 한 번에 하나씩 처리한다(구독 사용량을 아끼고 순서를 지킨다).
- 내 구독으로 도는 것이라 공개 서버에 두지 않는다. 다른 사람이 쓰는 사이트에는 연결하지 않는다.

먼저: claude auth login (한 번)
사용: py claude_bridge.py [--port 8787] [--model haiku] [--origin http://localhost:8000]
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path

MAX_SYSTEM, MAX_PROMPT = 20000, 8000      # 글자 수 상한(엉뚱하게 큰 요청 막기)
TIMEOUT = 120                             # 초


def find_claude():
    """claude 실행 파일. Windows 의 npm 설치는 claude.cmd 가 아니라 안의 claude.exe 를 직접 부른다
    (cmd 를 거치면 한글·줄바꿈·따옴표가 든 인자가 깨지거나 해석된다)."""
    if os.environ.get("CLAUDE_BIN"):
        return os.environ["CLAUDE_BIN"]
    if os.name == "nt":
        exe = Path(os.environ.get("APPDATA", "")) / "npm/node_modules/@anthropic-ai/claude-code/bin/claude.exe"
        if exe.is_file():
            return str(exe)
    found = shutil.which("claude")
    if not found or found.lower().endswith((".cmd", ".bat", ".ps1")):
        sys.exit("claude 실행 파일을 찾지 못했습니다. npm install -g @anthropic-ai/claude-code 뒤 CLAUDE_BIN 으로 경로를 주세요.")
    return found


class Bridge:
    def __init__(self, model):
        self.bin = find_claude()
        self.model = model
        self.lock = threading.Lock()
        self.workdir = tempfile.mkdtemp(prefix="ask-bridge-")   # CLAUDE.md 나 프로젝트 설정을 읽지 않게 빈 폴더에서 실행
        self.version = subprocess.run([self.bin, "--version"], capture_output=True, text=True, timeout=30).stdout.strip()

    def ask(self, system, prompt):
        cmd = [self.bin, "-p", "--model", self.model, "--output-format", "json",
               "--tools", "", "--strict-mcp-config", "--setting-sources", "",
               "--no-session-persistence", "--disable-slash-commands",
               "--system-prompt", system]
        with self.lock:
            r = subprocess.run(cmd, input=prompt.encode("utf-8"), capture_output=True, cwd=self.workdir, timeout=TIMEOUT)
        out = r.stdout.decode("utf-8", "replace").strip()
        try:
            j = json.loads(out)
        except ValueError:
            raise RuntimeError((r.stderr.decode("utf-8", "replace") or out or f"종료 코드 {r.returncode}")[:300])
        if j.get("is_error") or r.returncode != 0:
            raise RuntimeError(str(j.get("result") or j)[:300])
        return j.get("result", "")


def make_handler(bridge, origins):
    class Handler(BaseHTTPRequestHandler):
        def _cors(self):
            origin = self.headers.get("Origin")
            if origin in origins:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Vary", "Origin")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.send_header("Access-Control-Allow-Private-Network", "true")

        def _json(self, code, data):
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self._cors()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _origin_ok(self):  # 브라우저가 보낸 요청은 사이트 주소에서 온 것만(Origin 이 없으면 이 컴퓨터의 스크립트)
            origin = self.headers.get("Origin")
            return origin is None or origin in origins

        def do_OPTIONS(self):
            self.send_response(204 if self._origin_ok() else 403)
            self._cors()
            self.end_headers()

        def do_GET(self):
            if self.path != "/health":
                return self._json(404, {"error": "없는 주소"})
            if not self._origin_ok():
                return self._json(403, {"error": "허용하지 않은 사이트"})
            self._json(200, {"ok": True, "model": bridge.model, "cli": bridge.version})

        def do_POST(self):
            if self.path != "/ask":
                return self._json(404, {"error": "없는 주소"})
            if not self._origin_ok():
                return self._json(403, {"error": "허용하지 않은 사이트"})
            try:
                n = int(self.headers.get("Content-Length") or 0)
                req = json.loads(self.rfile.read(min(n, 200000)).decode("utf-8"))
                system, prompt = str(req.get("system", "")), str(req.get("prompt", ""))
            except (ValueError, UnicodeDecodeError):
                return self._json(400, {"error": "JSON 이 아닙니다"})
            if not prompt or len(system) > MAX_SYSTEM or len(prompt) > MAX_PROMPT:
                return self._json(400, {"error": "질문이 비었거나 너무 깁니다"})
            try:
                self._json(200, {"text": bridge.ask(system, prompt)})
            except subprocess.TimeoutExpired:
                self._json(504, {"error": f"Claude 가 {TIMEOUT}초 안에 답하지 않았습니다"})
            except RuntimeError as e:
                self._json(502, {"error": str(e)})

        def log_message(self, fmt, *args):  # 질문 내용은 남기지 않고 요청 줄만
            sys.stderr.write("%s %s\n" % (self.log_date_time_string(), fmt % args))

    return Handler


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--model", default="haiku", help="claude --model 값(haiku, sonnet …)")
    ap.add_argument("--origin", action="append", help="받을 사이트 주소(여러 번 줄 수 있음)")
    a = ap.parse_args()
    origins = set(a.origin or ["http://localhost:8000", "http://127.0.0.1:8000"])
    bridge = Bridge(a.model)
    server = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(bridge, origins))
    print(f"Claude 다리 서버: http://127.0.0.1:{a.port} · {bridge.version} · 모델 {a.model} · 받는 사이트 {', '.join(sorted(origins))}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
