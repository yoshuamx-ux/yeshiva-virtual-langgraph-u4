"""Adaptador de Unidad 4 para el mismo catálogo. Usa sólo preguntas sintéticas."""
from pathlib import Path
from typing import TypedDict
import argparse, json, uuid
from motor import analizar, clasificar, FUENTES, cargar_openvino
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.store.memory import InMemoryStore
from langgraph.types import interrupt,Command

class Estado(TypedDict,total=False):
    pregunta: str
    tema: str | None
    respuesta:dict
    aprobado:bool
    paso:str

def grafo(memoria,modelo=None):
    def consulta(s):
        r=analizar(s.get("pregunta"),s.get("tema"),modelo=modelo)
        return {"pregunta":"","tema":r["tema"] or s.get("tema"),"respuesta":r,"paso":r["estado"]}
    def confirmar(s):
        ok=interrupt({"motivo":"Revisión humana","opciones":[True,False],"objeto":"ficha interna sin texto de consulta"})
        return {"aprobado":ok is True,"paso":"ficha_autorizada" if ok is True else "ficha_cancelada"}
    def salida(s):
        if s.get("aprobado") and s["paso"]=="ficha_autorizada":
            return {"respuesta":{**s["respuesta"],"ficha":"Tema general: ____\nFuentes consultadas: ____\nSin envío automático."}}
        return {}
    g=StateGraph(Estado)
    g.add_node("consultar_catalogo",consulta);g.add_node("confirmar_con_persona",confirmar);g.add_node("responder",salida)
    g.add_edge(START,"consultar_catalogo")
    g.add_conditional_edges("consultar_catalogo",lambda s:"confirmar_con_persona" if s["paso"]=="revision" else "responder",["confirmar_con_persona","responder"])
    g.add_edge("confirmar_con_persona","responder");g.add_edge("responder",END)
    store=InMemoryStore()
    for k,v in FUENTES.items():store.put(("catalogo",),k,{"tema":v["tema"],"titulo":v["titulo"]})
    return g.compile(checkpointer=memoria,store=store)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--pregunta",default="Quiero estudiar Emuná")
    p.add_argument("--sesion",default=str(uuid.uuid4()))
    p.add_argument("--archivo",type=Path,default=Path("datos_locales/sintetico.sqlite"))
    p.add_argument("--reanudar",choices=["si","no"])
    p.add_argument("--modelo",type=Path)
    p.add_argument("--diagrama",action="store_true")
    a=p.parse_args()
    a.archivo.parent.mkdir(exist_ok=True,parents=True)
    modelo=cargar_openvino(a.modelo) if a.modelo else None
    with SqliteSaver.from_conn_string(str(a.archivo)) as memoria:
        app=grafo(memoria,modelo)
        if a.diagrama: print(app.get_graph().draw_mermaid())
        else:
            if not a.reanudar and clasificar(a.pregunta)[0]=="dato_personal":raise SystemExit("Quita datos personales antes de registrar un caso sintético.")
            cfg={"configurable":{"thread_id":a.sesion}}
            data=Command(resume=(a.reanudar=="si")) if a.reanudar else {"pregunta":a.pregunta,"aprobado":False}
            result=app.invoke(data,cfg)
            print(json.dumps({"sesion":a.sesion,"paso":result.get("paso"),"resultado":result.get("respuesta"),"espera":bool(result.get("__interrupt__"))},ensure_ascii=False,indent=2))
