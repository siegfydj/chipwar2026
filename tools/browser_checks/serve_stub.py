"""Local stand-in for Pyodide: serves the built page and answers api calls with CPython chipwar.webapi.

Usage: python tools/browser_checks/serve_stub.py <repo> <dist/chipwar.html> <port> [config_override.json]
The optional 4th argument is a JSON file deep-merged into chipwar/data/config.json (for features that are off by default).
Limits: CPython replaces Pyodide, so this does not exercise the real Pyodide runtime or the CDN."""
import json, sys, importlib
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
repo, html_path, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
sys.path.insert(0, repo)
if len(sys.argv) > 4:
    import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from config_override import install
    install(sys.argv[4])
webapi = importlib.import_module("chipwar.webapi")
HTML = open(html_path, "rb").read()
FAKE = b"""window.loadPyodide = async function(){
  const api = new Proxy({}, {get(_, fn){ if (typeof fn !== 'string' || fn === 'then') return undefined;
    return (...args) => { const x = new XMLHttpRequest(); x.open('POST', '/call', false);
      x.send(JSON.stringify({fn, args})); if (x.status !== 200) throw new Error('call failed '+fn+': '+x.responseText); return x.responseText; }; }});
  return {FS:{mkdirTree(){}, writeFile(){}}, runPython(){}, pyimport(){ return api; }};
};"""
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, body, ctype):
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path.split("?")[0].endswith("pyodide.js"): return self._send(200, FAKE, "text/javascript")
        p = self.path.split("?")[0]
        if p.startswith("/art/") or p.startswith("/data/"):
            import os, mimetypes
            f = os.path.join(os.path.dirname(html_path), p.lstrip("/"))
            if os.path.isfile(f):
                return self._send(200, open(f, "rb").read(), mimetypes.guess_type(f)[0] or "application/octet-stream")
            return self._send(404, b"not found", "text/plain")
        return self._send(200, HTML, "text/html; charset=utf-8")
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0)); req = json.loads(self.rfile.read(n))
        try:
            out = getattr(webapi, req["fn"])(*req["args"])
            if out is None: out = "null"
            self._send(200, out.encode("utf-8"), "application/json")
        except Exception as e:
            import traceback; self._send(500, traceback.format_exc().encode(), "text/plain")
ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
