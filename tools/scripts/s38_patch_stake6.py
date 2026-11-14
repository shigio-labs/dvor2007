# Stage 38, source patch (run once): the staked furry really stays where it knelt.
# Its rag doll started inside the floor (the shins) and the wall (the paws): the physics threw it out - down the stairs.
# Now it kneels a little higher, the paws leave the wall before it is let go, and the rag doll comes apart from what it
# touches slowly.
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub

sub('DvorStake.cpp', [
    (' A->SetHandGoal(0,X.InverseTransformPosition(L),1.f-.5f*Slide);A->SetHandGoal(1,X.InverseTransformPosition(R),1.f-.5f*Slide);\n'
     ' E->SetActorLocation(VictimAt+FVector(0.f,-3.f*Fold,93.f-52.f*Fold+5.f*TugNow),false,nullptr,ETeleportType::TeleportPhysics);\n',
     ' // the paws slide down the wall and drop off it while he pulls at the leg\n'
     ' const float Paws=(1.f-.5f*Slide)*(Phase>=Tug?1.f-StSm(PhaseT/1.1f):1.f);\n'
     ' A->SetHandGoal(0,X.InverseTransformPosition(L),Paws);A->SetHandGoal(1,X.InverseTransformPosition(R),Paws);\n'
     ' E->SetActorLocation(VictimAt+FVector(0.f,-3.f*Fold,93.f-45.f*Fold+5.f*TugNow),false,nullptr,ETeleportType::TeleportPhysics);\n'),
    (' bVictimDown=E->IsDown();\n if(bVictimDown&&C->MeleeKit)++C->MeleeKit->Kills;\n',
     ' bVictimDown=E->IsDown();\n'
     ' if(bVictimDown&&C->MeleeKit)++C->MeleeKit->Kills;\n'
     ' if(auto* Sk=Cast<USkeletalMeshComponent>(E->GetBodyComp()))\n'
     ' {\n'
     '  // it knelt against the wall and on the floor: the rag doll comes apart from them slowly (it must not be thrown down\n'
     '  // the stairs) and sinks where it is\n'
     '  for(FBodyInstance* BI:Sk->Bodies)if(BI&&BI->IsValidBodyInstance())BI->SetMaxDepenetrationVelocity(40.f);\n'
     '  Sk->SetAllPhysicsLinearVelocity(FVector(0.f,-30.f,-20.f),false);\n'
     '  Sk->SetAllPhysicsAngularVelocityInDegrees(FVector(35.f,0.f,0.f),false);\n'
     ' }\n'),
])
