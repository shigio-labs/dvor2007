# Stage 38b, source patch (run once): the autotest can wait for a moment of the doctor's own clock.
#   wait_s38;raccoon;A;;timeout   - until the doctor's clock is at A or later (8 = the syringe goes up, 19 = he walks in,
#                                    24 = the needle starts for the neck, 29.5 = it is there, 30 = the shot)
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub

sub('DvorAutoPilot.cpp', [
    ('	 else if(X.S==TEXT("bound")){bDone=(Tie&&Tie->IsBound())==(X.A>.5f);Got=FString::Printf(TEXT("bound=%d"),Tie&&Tie->IsBound()?1:0);}\n',
     '	 else if(X.S==TEXT("bound")){bDone=(Tie&&Tie->IsBound())==(X.A>.5f);Got=FString::Printf(TEXT("bound=%d"),Tie&&Tie->IsBound()?1:0);}\n'
     '	 else if(X.S==TEXT("raccoon")){bDone=S&&S->GetRaccoonT()>=X.A;Got=FString::Printf(TEXT("raccoon_t=%.2f"),S?S->GetRaccoonT():-1.f);}   // stage 38b: the doctor\'s clock\n'),
])
