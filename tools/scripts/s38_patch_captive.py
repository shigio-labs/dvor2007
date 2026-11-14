# Stage 38, source patch (run once): DvorPrologue.cpp - StartCaptive / TickCaptive are replaced as whole functions
# (the chair faces the captors, the hero's body and the ropes, the rewritten talk on its own clock).
import io, re, sys
P = 'E:/dvor2007/Dvor2007/Source/Dvor2007/DvorPrologue.cpp'
s = io.open(P, encoding='utf-8', newline='').read()
assert '\r\n' not in s
a = s.index('void UDvorPrologue::StartCaptive()\n')
b = s.index('void UDvorPrologue::StartBreakout()\n')
assert s.count('void UDvorPrologue::StartCaptive()\n') == 1 and s.count('void UDvorPrologue::StartBreakout()\n') == 1 and a < b
new = io.open('D:/dvor2007_work/scripts/s38_captive_body.cpp.txt', encoding='utf-8').read().replace('\r\n', '\n')
s = s[:a] + new + s[b:]
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('patched StartCaptive/TickCaptive, file chars', len(s))
