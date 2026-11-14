# Stage 38, source patch (run once): the body of the staked furry stays under its notice.
# The hero's capsule rode on top of the furry through the scene and came to stand on its legs: the moment the body became
# a rag doll the capsule shoved it down the stairs. Now the capsule touches nothing while the scene runs, and the hero gets
# up beside the body (on the free side of the landing), not on it.
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub

sub('DvorStake.cpp', [
    (' StandLoc=FVector(VictimAt.X+4.f,VictimAt.Y+45.f,StLowZ+C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+2.f);\n',
     ' // he gets up beside the body, on the free side of the landing (the well of the stairs is on the other side)\n'
     ' StandLoc=FVector(VictimAt.X-55.f,VictimAt.Y+40.f,StLowZ+C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+2.f);\n'),
    ('    EyeFrom=EyeNow;RotFrom=RotNow;\n    SetPhase(Run);\n',
     '    EyeFrom=EyeNow;RotFrom=RotNow;\n'
     '    C->SetActorEnableCollision(false);          // over the railing and onto the furry: the capsule touches nothing till he stands again\n'
     '    SetPhase(Run);\n'),
    (' C->SetActorLocation(StandLoc,false,nullptr,ETeleportType::TeleportPhysics);\n const FRotator Last=RotNow.Rotator();\n',
     ' C->SetActorLocation(StandLoc,false,nullptr,ETeleportType::TeleportPhysics);\n C->SetActorEnableCollision(true);\n const FRotator Last=RotNow.Rotator();\n'),
    ('  EyeNow=HeadNow+(ImpactEye-HeadAtHit)+FVector(13.f*Fold,10.f*Fold+3.f*TugNow,2.f*Fold+3.5f*TugNow);\n',
     '  EyeNow=HeadNow+(ImpactEye-HeadAtHit)+FVector(-13.f*Fold,10.f*Fold+3.f*TugNow,2.f*Fold+3.5f*TugNow);\n'),
    ('  RotNow=FQuat(FVector::UpVector,FMath::DegreesToRadians(-15.f*Fold))*RotFrom*',
     '  RotNow=FQuat(FVector::UpVector,FMath::DegreesToRadians(15.f*Fold))*RotFrom*'),
    ('  // he comes down behind it and a little to its right: the head and the leg in it are seen past the ears\n',
     '  // he comes down behind it and a little to its left: the head and the leg in it are seen past the ears\n'),
])
