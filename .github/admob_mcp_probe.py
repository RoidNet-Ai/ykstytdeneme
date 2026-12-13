
import json, os, urllib.error, urllib.parse, urllib.request
def http(method,url,data=None,headers=None,form=False):
    body=None
    if data is not None:
        body=urllib.parse.urlencode(data).encode() if form else json.dumps(data).encode()
    req=urllib.request.Request(url,data=body,method=method,headers=headers or {})
    try:
        with urllib.request.urlopen(req,timeout=60) as resp:
            return resp.status, resp.read().decode(errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")
st,raw=http("POST","https://oauth2.googleapis.com/token",data={
 "client_id":os.environ["ADMOB_CLIENT_ID"].strip(),
 "client_secret":os.environ["ADMOB_CLIENT_SECRET"].strip(),
 "refresh_token":os.environ["ADMOB_REFRESH_TOKEN"].strip(),
 "grant_type":"refresh_token"},form=True)
print("TOKEN_EXCHANGE",st)
token=json.loads(raw)["access_token"]
headers={"Authorization":f"Bearer {token}","Content-Type":"application/json",
         "Accept":"application/json, text/event-stream"}
def rpc(i,method,params=None):
    st,raw=http("POST","https://admob.googleapis.com/mcp/all",
        data={"jsonrpc":"2.0","id":i,"method":method,"params":params or {}},headers=headers)
    print("RPC",method,st)
    return json.loads(raw)
rpc(1,"initialize",{"protocolVersion":"2025-03-26","capabilities":{},
    "clientInfo":{"name":"roidnet-admob","version":"1.0"}})
res=rpc(2,"tools/list")
tools=res.get("result",{}).get("tools",[])
print("TOOLS_COUNT",len(tools))
for t in tools:
    props=list((t.get("inputSchema") or {}).get("properties",{}).keys())
    print("TOOL",t.get("name"),"props="+",".join(props))
    if "create" in t.get("name","") or "app" in t.get("name",""):
        print("SCHEMA",t.get("name"),json.dumps(t.get("inputSchema"))[:3000])
print("RESULT probe_done")
