# Stage 38, source patch (run once): the hands stay on the leg.
# The grip of the blow lay further from the shoulders than the arms reach (66 cm), so after the blow the fists hung in the
# air beside the leg. The leg is now held nearer and less steeply (the head still in the lower part of the picture), and
# the eyes stay close to the head while it sinks, so the arms keep reaching the leg they pull at.
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub

sub('DvorStake.cpp', [
    (' const FVector GripHeld(39.f,18.f,-17.f),GripAway(24.f,34.f,24.f),GripUp(33.f,6.f,33.f),GripHit(44.f,3.f,10.f);\n'
     ' const FRotator RotHeld(55.f,4.f,-14.f),RotAway(74.f,20.f,-20.f),RotUp(-36.f,-4.f,0.f),RotHit(-58.f,0.f,0.f);\n'
     ' constexpr float HitPitch=-50.f;',
     ' const FVector GripHeld(39.f,18.f,-17.f),GripAway(24.f,34.f,24.f),GripUp(30.f,6.f,27.f),GripHit(36.f,3.f,-2.f);\n'
     ' const FRotator RotHeld(55.f,4.f,-14.f),RotAway(74.f,20.f,-20.f),RotUp(-24.f,-4.f,0.f),RotHit(-45.f,0.f,0.f);\n'
     ' constexpr float HitPitch=-55.f;'),
    ('  EyeNow=HeadNow+(ImpactEye-HeadAtHit)+FVector(-13.f*Fold,10.f*Fold+3.f*TugNow,2.f*Fold+3.5f*TugNow);\n',
     '  EyeNow=HeadNow+(ImpactEye-HeadAtHit)+FVector(-8.f*Fold,4.f*Fold+2.f*TugNow,2.f*Fold+3.f*TugNow);\n'),
    ('  RotNow=FQuat(FVector::UpVector,FMath::DegreesToRadians(15.f*Fold))*RotFrom*',
     '  RotNow=FQuat(FVector::UpVector,FMath::DegreesToRadians(9.f*Fold))*RotFrom*'),
])
