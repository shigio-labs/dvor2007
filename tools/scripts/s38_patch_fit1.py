# Stage 38, source patch (run once): the pose of the tied hero as fitted by looking (he is slumped against the chair back,
# the eyes are a little in front of the collar), and he keeps his head down on his tied hands for the first seconds.
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub

sub('DvorCaptiveRig.cpp', [
    ('TEXT("dvor.captive.hipback"),2.f,', 'TEXT("dvor.captive.hipback"),-2.f,'),
    ('TEXT("dvor.captive.lean"),-5.f,', 'TEXT("dvor.captive.lean"),-12.f,'),
    ('TEXT("dvor.captive.eyeback"),2.f,TEXT("Captive: the eye point behind the body\'s eye, cm (more of the own chest in the frame)."));',
     'TEXT("dvor.captive.eyeback"),-5.f,TEXT("Captive: the eye point behind the body\'s eye, cm (negative = in front of it: the collar of the jacket stays out of the frame)."));'),
    ('TEXT("dvor.captive.thighf"),10.f,', 'TEXT("dvor.captive.thighf"),15.f,'),
])
sub('DvorPrologue.cpp', [
    ('TEXT("dvor.captive.pitchmin"),-62.f,', 'TEXT("dvor.captive.pitchmin"),-66.f,'),
    ('  const float Wake=CaptiveTries>0?0.f:1.f-Ease((T-1.5f)/1.7f);\n',
     '  const float Wake=CaptiveTries>0?0.f:1.f-Ease((T-2.7f)/1.9f);\n'),
    ('  if(Wake>0.f){Pi=FMath::Lerp(-6.f,-56.f,Wake);Y*=1.f-Wake;}\n',
     '  if(Wake>0.f){Pi=FMath::Lerp(-6.f,CvPitchMin.GetValueOnGameThread()+2.f,Wake);Y*=1.f-Wake;}\n'),
    (' if(auto* C=PC())C->SetControlRotation(FRotator(-56,ChairFacing,0));\n',
     ' if(auto* C=PC())C->SetControlRotation(FRotator(CaptiveTries>0?-6.f:CvPitchMin.GetValueOnGameThread()+2.f,ChairFacing,0));\n'),
])
