"""Local API: GET /recommend?liked=1,7&k=5; no private user IDs."""
import json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse,parse_qs
from recommender import ingest,Engine

def main():
    data,cat,_=ingest()
    engine=Engine(data,cat)
    alpha=json.load(open("outputs/report.json"))["selected_alpha"]
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            route=urlparse(self.path)
            status=200
            try:
                if route.path=="/health": payload={"status":"ready","items":len(engine.ids)}
                elif route.path=="/recommend":
                    q=parse_qs(route.query)
                    liked=[int(x) for x in q["liked"][0].split(",")] if "liked" in q else []
                    k=int(q.get("k",["10"])[0])
                    if len(liked)>50 or not 1<=k<=50: raise ValueError("at most 50 liked IDs; K between 1 and 50")
                    if any(i not in engine.ix for i in liked): raise ValueError("unknown movie ID")
                    payload={"mode":"hybrid" if liked else "cold_start_popularity","items":[{"id":i,"title":engine.title[i]} for i in engine.rank(liked,k=k,alpha=alpha)]}
                elif route.path=="/search":
                    query=parse_qs(route.query).get("q",[""])[0].casefold().strip()
                    if not 2<=len(query)<=80: raise ValueError("search query length must be 2–80")
                    payload=[{"id":i,"title":t} for i,t in engine.title.items() if query in t.casefold()][:30]
                else: status,payload=404,{"error":"unknown route"}
            except (ValueError,KeyError) as exc: status,payload=400,{"error":str(exc)}
            self.send_response(status)
            self.send_header("Content-Type","application/json")
            self.end_headers()
            self.wfile.write(json.dumps(payload).encode())
    ThreadingHTTPServer(("127.0.0.1",8001),Handler).serve_forever()
if __name__=="__main__": main()
