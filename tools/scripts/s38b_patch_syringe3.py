# Stage 38b, source patch (run once): the fitted values of the doctor's stand and lean become the defaults
# (found with dvor.syringe.stand / dvor.syringe.lean in the syringe scenario: from 82 cm and 20 degrees the point of the
# needle stopped 16 cm from the neck; from 72 cm and 24 degrees it is 8 cm away 0.7 s before the shot and still closing).
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub
sub('DvorPrologue.cpp', [
    (' static TAutoConsoleVariable<float> CvSyrLean(TEXT("dvor.syringe.lean"),20.f,',
     ' static TAutoConsoleVariable<float> CvSyrLean(TEXT("dvor.syringe.lean"),24.f,'),
    (' static TAutoConsoleVariable<float> CvSyrStand(TEXT("dvor.syringe.stand"),82.f,',
     ' static TAutoConsoleVariable<float> CvSyrStand(TEXT("dvor.syringe.stand"),72.f,'),
    ('   // Walk in on the fox\'s word and stop by the tied man\'s knees (stage 38b: near enough for the needle to reach his neck;\n'
     '   // from 95 cm the arm fell 30 cm short).\n',
     '   // Walk in on the fox\'s word and stop by the tied man\'s knees (stage 38b: near enough for the needle to reach his neck;\n'
     '   // from 95 cm the arm fell 30 cm short, from 82 cm 16).\n'),
])
