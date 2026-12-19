import json, os
from http.server import BaseHTTPRequestHandler, HTTPServer
from langgraph_mcp_demo import graph

PORT = 8780
HTML = """<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8"><title>Yeshivá U4 — LangGraph + MCP</title>
<style>body{font-family:'Segoe UI',Arial,sans-serif;background:#f6f8fa;padding:20px}.card{max-width:820px;margin:auto;background:#fff;border:1px solid #d0d7de;border-radius:10px;overflow:hidden}.hdr{background:#1a365d;color:#fff;padding:18px 24px}.hdr h2{margin:0;font-size:20px}.body{padding:20px 24px}.row{display:flex;gap:10px;margin-bottom:12px}input{flex:1;padding:10px;border:1px solid #d0d7de;border-radius:6px}button{padding:10px 18px;background:#1a365d;color:#fff;border:none;border-radius:6px;cursor:pointer;font-weight:600}.out{background:#f6f8fa;border:1px solid #d0d7de;border-radius:6px;padding:14px;white-space:pre-wrap;font-size:13px}</style></head>
<body><div class="card"><div class="hdr"><h2>Yeshivá Virtual — U4 LangGraph + DeepWiki MCP</h2></div><div class="body">
<div class="row"><input id="q" value="Consulta estructura de langchain-ai/langgraph vía DeepWiki MCP"><button onclick="run()">Ejecutar Grafo</button></div>
<div class="out" id="out">Listo para ejecutar LangGraph...</div></div></div>
<script>async function run(){document.getElementById('out').innerText='Ejecutando grafo...';const r=await fetch('/api/u4',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({pregunta:document.getElementById('q').value})});document.getElementById('out').innerText=JSON.stringify(await r.json(),null,2);}</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, c, d, t="application/json; charset=utf-8"):
        b = d.encode("utf-8") if isinstance(d, str) else d
        self.send_response(c); self.send_header("Content-Type", t); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path in ("/", "/index.html"): return self._send(200, HTML, "text/html; charset=utf-8")
        return self._send(404, '{"error":"not_found"}')
    def do_POST(self):
        if self.path != "/api/u4": return self._send(404, '{"error":"not_found"}')
        tam = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(tam) or b"{}")
        out = graph.invoke({"pregunta": body.get("pregunta", ""), "usar_mcp": False, "mcp_tool": "read_wiki_structure", "mcp_repo": "langchain-ai/langgraph", "mcp_resultado": "", "latencia_mcp_s": 0.0, "respuesta_final": ""})
        return self._send(200, json.dumps(out, ensure_ascii=False))

if __name__ == "__main__":
    print(f"UI U4 LangGraph+MCP en http://127.0.0.1:{PORT}", flush=True)
    HTTPServer(("127.0.0.1", PORT), H).serve_forever()
