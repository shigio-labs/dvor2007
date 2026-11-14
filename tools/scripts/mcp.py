# Stage 37: a tiny client for the Unreal editor's MCP server (streamable HTTP, JSON-RPC).
# The chat session has no "unreal-mcp" connection of its own, so the scripts talk to the editor directly:
#   python mcp.py toolsets                       list_toolsets
#   python mcp.py describe <Toolset>             describe_toolset
#   python mcp.py call <Toolset> <tool> <json>   call_tool (json = arguments object, or @file.json)
#   python mcp.py py <file.py>                   run a python file in the editor through the python toolset
# The editor must run with -ModelContextProtocolStartServer (default http://127.0.0.1:8000/mcp).
import json, sys, os, urllib.request, urllib.error

URL = os.environ.get('DVOR_MCP_URL', 'http://127.0.0.1:8000/mcp')


class Mcp:
    def __init__(self, timeout=900):
        self.sid = None
        self.n = 0
        self.timeout = timeout
        self.info = self.rpc('initialize', {'protocolVersion': '2025-06-18', 'capabilities': {},
                                           'clientInfo': {'name': 'dvor-s37', 'version': '1.0'}})
        self.post({'jsonrpc': '2.0', 'method': 'notifications/initialized'})

    def post(self, body):
        req = urllib.request.Request(URL, data=json.dumps(body).encode('utf-8'),
                                     headers={'Content-Type': 'application/json',
                                              'Accept': 'application/json, text/event-stream'})
        if self.sid:
            req.add_header('Mcp-Session-Id', self.sid)
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            sid = r.headers.get('Mcp-Session-Id')
            if sid:
                self.sid = sid
            ctype = r.headers.get('Content-Type', '')
            raw = r.read().decode('utf-8', 'replace')
        if not raw.strip():
            return None
        if 'event-stream' in ctype:
            out = None
            for line in raw.splitlines():
                if line.startswith('data:'):
                    try:
                        d = json.loads(line[5:].strip())
                    except Exception:
                        continue
                    if 'result' in d or 'error' in d:
                        out = d
            return out
        return json.loads(raw)

    def rpc(self, method, params=None):
        self.n += 1
        body = {'jsonrpc': '2.0', 'id': self.n, 'method': method}
        if params is not None:
            body['params'] = params
        d = self.post(body)
        if d is None:
            raise RuntimeError('no reply to ' + method)
        if 'error' in d:
            raise RuntimeError('%s: %s' % (method, json.dumps(d['error'], ensure_ascii=False)[:2000]))
        return d.get('result')

    def tool(self, name, arguments=None):
        r = self.rpc('tools/call', {'name': name, 'arguments': arguments or {}})
        text = '\n'.join(c.get('text', '') for c in (r.get('content') or []) if c.get('type') == 'text')
        if r.get('isError'):
            raise RuntimeError('tool %s failed: %s' % (name, text[:4000]))
        if 'structuredContent' in r and not text:
            return r['structuredContent']
        try:
            return json.loads(text)
        except Exception:
            return text

    def call(self, toolset, tool, arguments=None):
        return self.tool('call_tool', {'toolset_name': toolset, 'tool_name': tool, 'arguments': arguments or {}})


def show(x):
    s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, indent=1)
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    print(s)


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__ or 'usage')
    m = Mcp()
    if a[0] == 'info':
        show(m.info)
    elif a[0] == 'tools':
        show(m.rpc('tools/list'))
    elif a[0] == 'toolsets':
        show(m.tool('list_toolsets'))
    elif a[0] == 'describe':
        show(m.tool('describe_toolset', {'toolset_name': a[1]}))
    elif a[0] == 'py':
        r = m.call('dvor_agent_tools.DvorPyTools', 'run_python_file', {'path': os.path.abspath(a[1])})
        if isinstance(r, dict) and 'returnValue' in r:
            r = r['returnValue']
        if isinstance(r, str):
            try:
                r = json.loads(r)
            except Exception:
                pass
        if isinstance(r, dict):
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
            print('ok=%s sec=%s' % (r.get('ok'), r.get('sec')))
            if r.get('out'):
                print(str(r['out'])[-6000:])
            if r.get('result') is not None:
                print('result:', json.dumps(r['result'], ensure_ascii=False)[:6000])
            if not r.get('ok'):
                sys.exit(1)
        else:
            show(r)
    elif a[0] == 'call':
        arg = a[3] if len(a) > 3 else '{}'
        if arg.startswith('@'):
            arg = open(arg[1:], encoding='utf-8').read()
        show(m.call(a[1], a[2], json.loads(arg)))
    else:
        sys.exit('unknown command ' + a[0])
