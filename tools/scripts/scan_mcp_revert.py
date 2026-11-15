# Scan trial: take the scans off again - every slot listed in scripts\scan_apply_record.json gets its old material back.
# (The scan textures and materials stay in /Game/Dvor2007/Scans; only the levels change.)
SCAN_REVERT = True
exec(compile(open(r'D:\dvor2007_work\scripts\scan_mcp_apply.py', encoding='utf-8').read(), 'scan_mcp_apply.py', 'exec'))
