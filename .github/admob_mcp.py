# Probe/call official AdMob MCP (read-write) using org CI secrets. Never prints secrets.
# Usage: admob_mcp.py tools | call <tool> '<json-args>'
import json, os, sys, urllib.error, urllib.parse, urllib.request

def http(method, url, data=None, headers=None, form=False):
    if data is None: body=None
    elif form: body=urllib.parse.urlencode(data).encode()
    else: body=json.dumps(data).encode()
    h=dict(headers or {})
    if body is not None and not form: h["Content-Type"]="application/json"
    req=urllib.request.Request(url,data=body,method=method,headers=h)
    try:
        with urllib.request.urlopen(req,timeout=90) as resp:
            return resp.status, resp.headers.get("Content-Type",""), resp.read().decode(errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers.get("Content-Type",""), exc.read().decode(errors="replace")

def parse_rpc(raw):
    # JSON or SSE (data: lines)
    try: return json.loads(raw)
    except Exception: pass
    out=None
    for line in raw.splitlines():
        if line.startswith("data:"):
            try: out=json.loads(line[5:].strip())
            except Exception: pass
    return out

def main():
    missing=[n for n in ("ADMOB_CLIENT_ID","ADMOB_CLIENT_SECRET","ADMOB_REFRESH_TOKEN") if not os.environ.get(n,"").strip()]
    if missing: print("RESULT missing_secrets",",".join(missing)); return 1
    st,_,raw=http("POST","https://oauth2.googleapis.com/token",data={
        "client_id":os.environ["ADMOB_CLIENT_ID"].strip(),
        "client_secret":os.environ["ADMOB_CLIENT_SECRET"].strip(),
        "refresh_token":os.environ["ADMOB_REFRESH_TOKEN"].strip(),
        "grant_type":"refresh_token"},form=True)
    token=json.loads(raw) if st==200 else {}
    print("TOKEN_EXCHANGE",st)
    if "access_token" not in token: print("RESULT token_failed"); return 1
    headers={"Authorization":"Bearer "+token["access_token"],
             "Accept":"application/json, text/event-stream"}
    url="https://admob.googleapis.com/mcp/all"
    def rpc(method,params,rid):
        st,ct,raw=http("POST",url,data={"jsonrpc":"2.0","id":rid,"method":method,"params":params},headers=headers)
        print("RPC",method,st,ct)
        data=parse_rpc(raw)
        if data is None: print("RAW",raw[:800])
        return st,data
    st,data=rpc("initialize",{"protocolVersion":"2025-03-26","capabilities":{},
        "clientInfo":{"name":"roidnet-admob-provision","version":"1.0"}},1)
    print("INIT",json.dumps(data)[:600] if data else None)
    # notification
    http("POST",url,data={"jsonrpc":"2.0","method":"notifications/initialized"},headers=headers)
    if sys.argv[1]=="tools":
        st,data=rpc("tools/list",{},2)
        tools=((data or {}).get("result") or {}).get("tools") or []
        for t in tools:
            print("TOOL",t.get("name"),"|",str(t.get("description",""))[:160])
            print("SCHEMA",t.get("name"),json.dumps(t.get("inputSchema"))[:900])
        print("TOOLS_COUNT",len(tools))
    elif sys.argv[1]=="call":
        args=json.loads(sys.argv[3]) if len(sys.argv)>3 else {}
        st,data=rpc("tools/call",{"name":sys.argv[2],"arguments":args},3)
        print("CALL_RESULT",json.dumps(data)[:4000] if data else None)
    print("RESULT ok")
    return 0
if __name__=="__main__": sys.exit(main())
