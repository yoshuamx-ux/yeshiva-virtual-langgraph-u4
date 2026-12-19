"""Pruebas opcionales en línea del catálogo. Ninguna envía consultas del público."""
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen, Request
import argparse, asyncio, json
from motor import FUENTES

def comprobar_video(codigo):
    recurso=FUENTES.get(codigo,{})
    video=recurso.get("video_id")
    if not video: raise ValueError("Utiliza un ID de video del catálogo.")
    base="https://www.youtube.com/oembed"
    url=base+"?"+urlencode({"format":"json","url":"https://www.youtube.com/watch?v="+video})
    with urlopen(Request(url,headers={"Accept":"application/json"}),timeout=12) as r:
        val=json.loads(r.read(60000))
    return {"servicio":"YouTube oEmbed","id":codigo,"titulo":val.get("title"),"canal":val.get("author_name")}

async def estructura_mcp():
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client
    async with streamablehttp_client("https://mcp.deepwiki.com/mcp") as (reader,writer,_):
        async with ClientSession(reader,writer) as cl:
            await cl.initialize()
            r=await cl.call_tool("read_wiki_structure",{"repoName":"openvinotoolkit/openvino.genai"})
            return {"servicio":"DeepWiki MCP","herramienta":"read_wiki_structure","error":bool(r.isError),"entradas":len(r.content)}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("servicio",choices=["youtube","mcp"])
    p.add_argument("--id",default="VID-KORAJ")
    a=p.parse_args()
    try: print(json.dumps(comprobar_video(a.id) if a.servicio=="youtube" else asyncio.run(asyncio.wait_for(estructura_mcp(),30)),ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"servicio":a.servicio,"estado":"no_disponible","tipo":type(e).__name__},ensure_ascii=False))
        raise SystemExit(1)
