import json, os, time, urllib.request
from typing import TypedDict
from langgraph.graph import StateGraph, END

class AgentState(TypedDict):
    pregunta: str
    usar_mcp: bool
    mcp_tool: str
    mcp_repo: str
    mcp_resultado: str
    latencia_mcp_s: float
    respuesta_final: str

def nodo_enrutador(state: AgentState) -> AgentState:
    q = state["pregunta"].lower()
    state["usar_mcp"] = ("langgraph" in q or "deepwiki" in q or "mcp" in q)
    return state

def nodo_deepwiki_mcp(state: AgentState) -> AgentState:
    url = "https://mcp.deepwiki.com/mcp"
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    def rpc(method, params, rid):
        body = json.dumps({"jsonrpc": "2.0", "id": rid, "method": method, "params": params}).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=15) as r:
            raw = r.read().decode("utf-8", errors="replace")
            for ln in raw.splitlines():
                if ln.startswith("data: "):
                    return json.loads(ln[6:])
            return json.loads(raw)
    t0 = time.perf_counter()
    try:
        rpc("initialize", {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "yeshiva-langgraph", "version": "1.0"}}, 1)
        res = rpc("tools/call", {"name": "read_wiki_structure", "arguments": {"repoName": state["mcp_repo"]}}, 2)
        state["mcp_resultado"] = json.dumps(res, ensure_ascii=False)[:350]
    except Exception as e:
        state["mcp_resultado"] = f"Error controlado MCP: {type(e).__name__}: {e}"
    state["latencia_mcp_s"] = round(time.perf_counter() - t0, 3)
    return state

def nodo_respuesta(state: AgentState) -> AgentState:
    if state["usar_mcp"]:
        state["respuesta_final"] = f"[LangGraph+MCP] Herramienta {state['mcp_tool']} sobre {state['mcp_repo']} ({state['latencia_mcp_s']}s): {state['mcp_resultado']}"
    else:
        state["respuesta_final"] = "[LangGraph] Consulta atendida por catálogo local."
    return state

builder = StateGraph(AgentState)
builder.add_node("enrutador", nodo_enrutador)
builder.add_node("deepwiki_mcp", nodo_deepwiki_mcp)
builder.add_node("respuesta", nodo_respuesta)
builder.set_entry_point("enrutador")
builder.add_conditional_edges("enrutador", lambda s: "deepwiki_mcp" if s["usar_mcp"] else "respuesta")
builder.add_edge("deepwiki_mcp", "respuesta")
builder.add_edge("respuesta", END)
graph = builder.compile()

if __name__ == "__main__":
    out = graph.invoke({
        "pregunta": "Consulta estructura de langchain-ai/langgraph vía DeepWiki MCP",
        "usar_mcp": False,
        "mcp_tool": "read_wiki_structure",
        "mcp_repo": "langchain-ai/langgraph",
        "mcp_resultado": "",
        "latencia_mcp_s": 0.0,
        "respuesta_final": ""
    })
    print(out["respuesta_final"])
