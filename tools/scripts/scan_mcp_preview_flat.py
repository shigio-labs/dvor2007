# Scan trial: previews of the bedroom only, with a suffix in the file names (set SCAN_SUFFIX before running).
SCAN_VIEWS = {
    'f_room' + globals().get('SCAN_SUFFIX', '_x'):  ((480, -4570, 840), (780, -4900, 720), 70),
    'f_wall' + globals().get('SCAN_SUFFIX', '_x'):  ((610, -4850, 800), (610, -4919, 800), 60),
    'f_floor' + globals().get('SCAN_SUFFIX', '_x'): ((610, -4640, 745), (690, -4560, 681), 55),
}
exec(compile(open(r'D:\dvor2007_work\scripts\scan_mcp_preview.py', encoding='utf-8').read(), 'scan_mcp_preview.py', 'exec'))
