"""Local, single-user codeLabs launcher. Python 3.9+."""
import json
import os
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler

PAGE = Path(__file__).with_name("index.html")
PORT = 8080
HOSTS = {f"{h}:{PORT}" for h in ("localhost", "127.0.0.1")}
COMMANDS = {
    "claude": ["claude", "-p", "--output-format", "text", "--tools", "",
               "--strict-mcp-config", "--no-session-persistence"],
    "codex": ["codex", "exec", "--ignore-user-config", "--ephemeral",
              "--skip-git-repo-check", "--sandbox", "read-only",
              "-c", "features.shell_tool=false", "-"],
}


class LocalOnly(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def summarize(provider, prompt):
    if provider == "ollama":
        model = os.getenv("CODELABS_MODEL", "qwen2.5-coder:7b")
        if "cloud" in model.lower():
            raise ValueError("Choose a local Ollama model.")
        payload = json.dumps(dict(model=model, prompt=prompt, stream=False)).encode()
        client = build_opener(ProxyHandler({}), LocalOnly())
        req = Request("http://127.0.0.1:11434/api/generate", payload,
                      {"Content-Type": "application/json"})
        with client.open(req, timeout=150) as response:
            return json.load(response)["response"].strip()
    env = os.environ.copy()
    for key in ("OPENAI_API_KEY", "CODEX_API_KEY", "ANTHROPIC_API_KEY"):
        env.pop(key, None)
    with tempfile.TemporaryDirectory() as cwd:
        result = subprocess.run(COMMANDS[provider], cwd=cwd, env=env, input=prompt,
                                capture_output=True, text=True, timeout=150, check=True)
        return result.stdout.strip()


class Studio(BaseHTTPRequestHandler):
    def reply(self, status, data, mime="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") not in HOSTS:
            return self.reply(403, {})
        if self.path in ("/", "/index.html"):
            return self.reply(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        if self.path == "/api/ready":
            return self.reply(200, {"studio": True})
        self.reply(404, {})

    def reject(self, reason, status=400):
        self.log_message("Summary rejected: %s", reason)
        self.reply(status, {"error": reason})

    def do_POST(self):
        host = self.headers.get("Host")
        if (host not in HOSTS or self.headers.get("Origin") != "http://" + host
                or self.path != "/api/summary" or self.headers.get("Content-Type") != "application/json"):
            return self.reply(403, {})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if n > 160000:
                return self.reject("Request exceeds 160000 bytes. Refresh codeLabs and retry.", 413)
            if n <= 0:
                return self.reject("Missing request body.")
            data = json.loads(self.rfile.read(n))
            provider, prompt = data["provider"], data["prompt"]
        except (KeyError, TypeError, ValueError):
            return self.reject("Invalid JSON or missing provider or prompt.")
        if provider not in (*COMMANDS, "ollama"):
            return self.reject("Unknown provider. Choose Claude, Codex or Ollama.")
        if not isinstance(prompt, str) or not prompt.strip():
            return self.reject("Empty prompt. Select some code.")
        if len(prompt) > 24000:
            return self.reject(f"Prompt has {len(prompt)} characters. Limit is 24000. Refresh codeLabs and retry.", 413)
        try:
            text = summarize(provider, prompt)
            if not text:
                raise ValueError
        except (OSError, ValueError, KeyError, subprocess.SubprocessError):
            return self.reply(502, {"error": f"Check {provider} installation, sign-in or model availability. No fallback was used."})
        self.reply(200, {"text": text})


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", PORT), Studio) as http:
        print(f"Open http://localhost:{PORT} · Ctrl+C to stop", flush=True)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
