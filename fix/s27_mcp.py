"""Local client for the existing UE 5.8 MCP server; not part of the game."""
import argparse,json,requests,sys
p=argparse.ArgumentParser();p.add_argument('--file');p.add_argument('--code');a=p.parse_args()
s=requests.Session();s.headers['Accept']='application/json, text/event-stream'
url='http://127.0.0.1:8000/mcp'
r=s.post(url,json={'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2024-11-05','capabilities':{},'clientInfo':{'name':'dvor-stage27','version':'1'}}},timeout=20)
r.raise_for_status();session=r.headers.get('Mcp-Session-Id')
if session:s.headers['Mcp-Session-Id']=session
name='run_python_file' if a.file else 'run_python'
args={'path':a.file} if a.file else {'code':a.code}
r=s.post(url,json={'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':'call_tool','arguments':{'toolset_name':'dvor_agent_tools.DvorPyTools','tool_name':name,'arguments':args}}},timeout=480)
r.raise_for_status();payload=r.json()
for c in payload.get('result',{}).get('content',[]):
 if c.get('type')=='text':
  try:
   obj=json.loads(c['text'])
   if 'returnValue' in obj:obj=json.loads(obj['returnValue'])
   print(json.dumps(obj,ensure_ascii=False))
   if obj.get('ok') is False:sys.exit(1)
  except json.JSONDecodeError:print(c['text'])
if 'error' in payload:print(payload);sys.exit(1)
