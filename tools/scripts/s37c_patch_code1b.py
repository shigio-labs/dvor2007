# Stage 37c: the two edits of DvorHands.cpp that the first patch script did not carry (console variables of the smoke hand).
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub
sub('DvorHands.cpp', [
    ('static TAutoConsoleVariable<float> CVarThumbOpp(TEXT("dvor.hands.thumbopp"), 1.f, TEXT("Thumb opposition scale (0 = the old side-out thumb)."));\n',
     'static TAutoConsoleVariable<float> CVarThumbOpp(TEXT("dvor.hands.thumbopp"), 1.f, TEXT("Thumb opposition scale (0 = the old side-out thumb)."));\n'
     '// Stage 37c: the resting hand of a smoke can be tuned without a rebuild (read when a cigarette is taken out)\n'
     'static TAutoConsoleVariable<FString> HandsSmokeHold(TEXT("dvor.smoke.hold"), TEXT(""), TEXT("Resting hand with a cigarette: x y z px py pz - the filter in camera space (cm) and where the palm faces. Empty = built in."));\n'
     'static TAutoConsoleVariable<FString> HandsSmokeCurl(TEXT("dvor.smoke.curl"), TEXT(""), TEXT("Finger curls with a cigarette: index_middle ring_pinky thumb (0..1). Empty = built in."));\n'),
    ('\tAct = 1; ActT = 0.f; ActLen = S_End; bAway = false; bLit = false; bFlame = false;',
     '\tBuildTimelines();   // stage 37c: the poses may have been tuned from the console\n\tAct = 1; ActT = 0.f; ActLen = S_End; bAway = false; bLit = false; bFlame = false;'),
])
