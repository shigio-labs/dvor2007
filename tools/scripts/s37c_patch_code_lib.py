# Stage 37c: replace everything between two markers of a source file (keeps BOM and CRLF).
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import SRC
def between(name, start, end, new):
    path = SRC + name
    raw = open(path, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    text = (raw[3:] if bom else raw).decode('utf-8')
    crlf = '\r\n' in text
    text = text.replace('\r\n', '\n')
    a = text.index(start); b = text.index(end, a)
    text = text[:a] + new + text[b:]
    if crlf: text = text.replace('\n', '\r\n')
    open(path, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + text.encode('utf-8'))
    print('rewrote %s between markers' % name)
