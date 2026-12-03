import argparse, json, random
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
ROADS = [
("silk","Silk Board","Hosur Road",130,430,19),("btm","BTM Layout","Hosur Road",250,350,28),
("hsr","HSR Layout","Outer Ring Road",390,285,34),("bellandur","Bellandur","Outer Ring Road",540,240,22),
("marathahalli","Marathahalli","Outer Ring Road",690,195,25),("krpuram","KR Puram","Old Madras Road",840,155,20),
("hebbal","Hebbal Flyover","Bellary Road",490,100,27),("mg","MG Road","Central Bengaluru",385,205,31),
("indiranagar","Indiranagar","Old Airport Road",590,355,33),("electronic","Electronic City","Hosur Road",100,530,28)]
LINKS=[(0,1),(1,2),(2,3),(3,4),(4,5),(6,7),(7,3),(7,8),(0,9)]

def state(seed,tick,start,include_trend=True):
    rng=random.Random(seed+tick*7919); hour=(start.hour+tick//3)%24
    peak=1.0 if 8<=hour<=10 or 17<=hour<=20 else .45 if 11<=hour<=16 else .2
    rows=[]
    for key,name,corridor,x,y,base in ROADS:
        pinch=.60 if key in ("silk","bellandur","krpuram") else 1.0
        speed=round(max(5,min(55,base*(1-peak*pinch)+rng.uniform(-7,7))),1)
        level="severe" if speed<13 else "heavy" if speed<22 else "moving" if speed<33 else "clear"
        flow=int((1200+base*25)*(.65+peak*.55)+rng.randint(-100,100))
        rows.append({"id":key,"name":name,"corridor":corridor,"x":x,"y":y,"speed":speed,
                     "queue":max(0,int((45-speed)*flow/900)),"flow":flow,"level":level})
    previous = state(seed,tick-1,start,False) if include_trend and tick > 0 else None
    previous_by_id = {r["id"]: r for r in previous["roads"]} if previous else {}
    for r in rows:
        old = previous_by_id.get(r["id"])
        change = round(r["speed"] - old["speed"],1) if old else 0.0
        r["speed_change"] = change
        r["trend"] = "worsening" if change <= -2 else "improving" if change >= 2 else "steady"
    neighbors = {r["id"]: [] for r in rows}
    for a,b in LINKS:
        neighbors[rows[a]["id"]].append(rows[b]["id"])
        neighbors[rows[b]["id"]].append(rows[a]["id"])
    by_id = {r["id"]: r for r in rows}
    worst=sorted(rows,key=lambda r:r["speed"]); actions=[]
    for r in worst:
        if r["level"] not in ("heavy","severe"):
            continue
        nearby = [by_id[key] for key in neighbors[r["id"]]]
        congested_nearby = [n["name"] for n in nearby if n["level"] in ("heavy","severe")]
        impact = ("Potential queue spillback toward " + ", ".join(congested_nearby)
                  if r["queue"] >= 100 and congested_nearby
                  else "Monitor nearby segments: " + ", ".join(n["name"] for n in nearby))
        options = [
            "Review signal timing with downstream capacity before changing a phase",
            "Check incident and lane-blockage reports; verify before dispatching a response",
            "Assess a managed diversion only after checking alternate-corridor capacity",
        ]
        if r["id"] == "krpuram":
            options[0] = "Review merge flow and coordinate the junction with downstream capacity"
        actions.append({"name":r["name"],"corridor":r["corridor"],"speed":r["speed"],
                        "queue":r["queue"],"trend":r["trend"],"speed_change":r["speed_change"],
                        "impact":impact,"options":options})
    return {"mode":"SYNTHETIC DEMO DATA","hour":hour,"tick":tick,
        "updated":(start+timedelta(minutes=tick*5)).isoformat(),"roads":rows,"links":LINKS,
        "average":round(sum(r["speed"] for r in rows)/len(rows),1),
        "pinches":sum(r["level"] in ("heavy","severe") for r in rows),
        "flow":sum(r["flow"] for r in rows),"worst":worst[0]["name"],"actions":actions}

class Handler(BaseHTTPRequestHandler):
    seed,tick,start=7,0,datetime(2026,12,3,8,tzinfo=timezone.utc)
    def reply(self,data,kind="application/json; charset=utf-8"):
        body=data if isinstance(data,bytes) else json.dumps(data).encode()
        self.send_response(200); self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(body))); self.send_header("Cache-Control","no-store")
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path=="/api/state": return self.reply(state(self.seed,self.tick,self.start))
        name="index.html" if self.path=="/" else self.path.lstrip("/")
        target=(ROOT/"static"/name).resolve()
        if (ROOT/"static").resolve() not in target.parents or not target.is_file(): return self.send_error(404)
        kind="text/html; charset=utf-8" if target.suffix==".html" else "text/"+("javascript" if target.suffix==".js" else "css")+"; charset=utf-8"
        self.reply(target.read_text(encoding="utf-8").encode(),kind)
    def do_POST(self):
        if self.path!="/api/advance": return self.send_error(404)
        Handler.tick+=1; self.reply(state(self.seed,self.tick,self.start))
    def log_message(self,fmt,*args): print(fmt%args)

def main():
    p=argparse.ArgumentParser(); p.add_argument("--host",default="127.0.0.1")
    p.add_argument("--port",type=int,default=8002); p.add_argument("--seed",type=int,default=7)
    p.add_argument("--start-hour",type=int,default=8); a=p.parse_args()
    Handler.seed=a.seed; Handler.start=Handler.start.replace(hour=a.start_hour%24)
    server=ThreadingHTTPServer((a.host,a.port),Handler)
    print("Flow Bengaluru at http://%s:%s (synthetic demo data)"%(a.host,a.port))
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
if __name__=="__main__": main()
