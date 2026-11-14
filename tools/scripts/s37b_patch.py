# Stage 37b: exact-match source patching that keeps the file's BOM and line endings.
#   from s37b_patch import sub;  sub('DvorCharacter.cpp', [(old, new), ...])
# Every "old" must occur exactly once (or `count` times when given as a third item); text is matched with LF endings.
import io
import os
import sys

SRC = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'


def sub(name, pairs, base=SRC):
    path = name if os.path.isabs(name) or ':' in name else base + name
    raw = open(path, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    text = raw[3:].decode('utf-8') if bom else raw.decode('utf-8')
    crlf = '\r\n' in text
    text = text.replace('\r\n', '\n')
    for item in pairs:
        old, new = item[0], item[1]
        want = item[2] if len(item) > 2 else 1
        have = text.count(old)
        if have != want:
            raise SystemExit('PATCH FAILED %s: expected %d match(es), found %d for:\n%s' % (name, want, have, old[:300]))
        text = text.replace(old, new)
    if crlf:
        text = text.replace('\n', '\r\n')
    data = text.encode('utf-8')
    open(path, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + data)
    print('patched %s (%d edits)' % (name, len(pairs)))


def crlf_file(name, base=SRC):
    """A new file written with LF endings gets the project's CRLF."""
    path = name if os.path.isabs(name) or ':' in name else base + name
    raw = open(path, 'rb').read().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
    open(path, 'wb').write(raw)
