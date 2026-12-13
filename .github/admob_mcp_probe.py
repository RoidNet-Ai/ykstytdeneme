
# Probe official AdMob MCP server (read-write endpoint) with existing OAuth token.
import json, os, sys, urllib.error, urllib.parse, urllib.request

def http(method,url,data=None,headers=None,form=False):
    body=None
    if data is not None:
        body=urllib.parse.urlencode(data).encode() if form else json.dumps(data).encode()
    req=urllib.request.Request(url,data=body,method=method,headers=headers or {})
    try:
        with urllib.request.urlopen(req,timeout=60) as resp:
            return resp.status, resp.headers.get("Content-Type",""), resp.read().decode(errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type",""), e.read().decode(errors="replace")

status,ct,raw=http("POST","https://oauth2.googleapis.com/token",data={
 "client_id":os.environ["ADMOB_CLIENT_ID"].strip(),
 "client_secret":os.environ["ADMOB_CLIENT_SECRET"].strip(),
 "refresh_token":os.environ["ADMOB_REFRESH_TOKEN"].strip(),
 "grant_type":"refresh_token"},form=True)
print("TOKEN_EXCHANGE",status)
token=json.loads(raw)["access_token"]
headers={"Authorization":f"Bearer {token}","Content-Type":"application/json",
         "Accept":"application/json, text/event-stream"}
def rpc(i,method,params=None,extra=None):
    h=dict(headers); h.update(extra or {})
    st,ct,raw=http("POST","https://admob.googleapis.com/mcp/all",
        data={"jsonrpc":"2.0","id":i,"method":method,"params":params or {}},headers=h)
    print("RPC",method,st,ct)
    print(raw[:6000])
    return st,raw

rpc(1,"initialize",{"protocolVersion":"2025-03-26","capabilities":{},
    "clientInfo":{"name":"roidnet-admob","version":"1.0"}})
rpc(2,"tools/list")
print("RESULT probe_done")
