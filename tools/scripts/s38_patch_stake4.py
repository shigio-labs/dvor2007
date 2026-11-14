# Stage 38, source patch (run once): the stake scene, third look.
#  - the body stays where it was struck (the killing blow threw it down the stairs: it is now just let go - straight down);
#  - the head stays nearly upright while the furry sinks on its knees (bent forward, a hare's ears stood in the camera);
#  - the hero comes down a little to the side of it, so the head and the leg are seen past the ears.
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub

sub('DvorStake.cpp', [
    (' const float Deg=20.f*Fold-9.f*TugNow;\n', ' const float Deg=8.f*Fold-4.f*TugNow;\n'),
    ('  EyeNow=HeadNow+(ImpactEye-HeadAtHit)+FVector(0.f,12.f*Fold+3.f*TugNow,-3.f*Fold+3.5f*TugNow);\n'
     '  EyeNow.Y=FMath::Max(EyeNow.Y,double(StWallY+52.f));EyeNow.Z=FMath::Max(EyeNow.Z,double(StLowZ+96.f));\n'
     '  RotNow=RotFrom*FQuat(FVector(0,1,0),FMath::DegreesToRadians(8.f*Fold-2.5f*TugNow));\n',
     '  // he comes down behind it and a little to its right: the head and the leg in it are seen past the ears\n'
     '  EyeNow=HeadNow+(ImpactEye-HeadAtHit)+FVector(13.f*Fold,10.f*Fold+3.f*TugNow,2.f*Fold+3.5f*TugNow);\n'
     '  EyeNow.Y=FMath::Max(EyeNow.Y,double(StWallY+52.f));EyeNow.Z=FMath::Max(EyeNow.Z,double(StLowZ+96.f));\n'
     '  RotNow=FQuat(FVector::UpVector,FMath::DegreesToRadians(-15.f*Fold))*RotFrom*FQuat(FVector(0,1,0),FMath::DegreesToRadians(8.f*Fold-2.5f*TugNow));\n'),
    (' // the body is the game\'s own now: a killing blow at the head, it drops as a corpse that stays (with the leg in it)\n'
     ' E->bHeld=false;\n'
     ' const FVector Head=E->BoneWorld(TEXT("Head"),70.f);\n'
     ' FHitResult H;H.ImpactPoint=Head;H.Location=Head;H.ImpactNormal=FVector(0,0,1);\n'
     ' FDvorDismember::PendingKind=4;\n'
     ' UGameplayStatics::ApplyPointDamage(E,999.f,FVector(0.f,-.3f,-.95f),H,C->GetController(),C,nullptr);\n',
     ' // the body is the game\'s own now: the last of its life goes with a blow straight down at the head - it is not thrown\n'
     ' // anywhere, it drops where it knelt and stays as a corpse (with the leg in it)\n'
     ' E->bHeld=false;E->Health=1.f;\n'
     ' const FVector Head=E->BoneWorld(TEXT("Head"),70.f);\n'
     ' FHitResult H;H.ImpactPoint=Head;H.Location=Head;H.ImpactNormal=FVector(0,0,1);\n'
     ' FDvorDismember::PendingKind=4;\n'
     ' UGameplayStatics::ApplyPointDamage(E,5.f,FVector(0.f,0.f,-1.f),H,C->GetController(),C,nullptr);\n'),
])
