# Stage 38, source patch (run once): the staked furry stays under its notice for certain.
# A rag doll started from the kneeling pose came apart violently (its folded legs lie inside each other) and went down the
# stairs every time. Now, when the hero lets go of the leg, the body sags against the wall by the scene's own hand and is
# fixed there at once as the corpse it is (FreezeCorpse: the persistent corpse of the gore system; a later blow or kick
# wakes it like any other).
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub

sub('DvorStake.h', [
    (' float FlyLen=.62f,FlyUp=0.f,Fold=0.f,TugNow=0.f,Shake=0.f;\n',
     ' float FlyLen=.62f,FlyUp=0.f,Fold=0.f,TugNow=0.f,Sag=0.f,Shake=0.f;\n'),
])
sub('DvorStake.cpp', [
    (' const float Deg=8.f*Fold-4.f*TugNow;\n', ' const float Deg=8.f*Fold-4.f*TugNow+19.f*Sag;       // let go, it sags forward till the forehead is on the wall\n'),
    (' const float Paws=(1.f-.5f*Slide)*(Phase>=Tug?1.f-StSm(PhaseT/1.1f):1.f);\n',
     ' const float Paws=(1.f-.5f*Slide)*(Phase>Tug?0.f:(Phase==Tug?1.f-StSm(PhaseT/1.1f):1.f));\n'),
    (' E->SetActorLocation(VictimAt+FVector(0.f,-3.f*Fold,93.f-45.f*Fold+5.f*TugNow),false,nullptr,ETeleportType::TeleportPhysics);\n',
     ' E->SetActorLocation(VictimAt+FVector(0.f,-3.f*Fold-3.f*Sag,93.f-45.f*Fold+5.f*TugNow-5.f*Sag),false,nullptr,ETeleportType::TeleportPhysics);\n'),
    (' if(auto* Sk=Cast<USkeletalMeshComponent>(E->GetBodyComp()))\n'
     ' {\n'
     '  // it knelt against the wall and on the floor: the rag doll comes apart from them slowly (it must not be thrown down\n'
     '  // the stairs) and sinks where it is\n'
     '  for(FBodyInstance* BI:Sk->Bodies)if(BI&&BI->IsValidBodyInstance())BI->SetMaxDepenetrationVelocity(40.f);\n'
     '  Sk->SetAllPhysicsLinearVelocity(FVector(0.f,-30.f,-20.f),false);\n'
     '  Sk->SetAllPhysicsAngularVelocityInDegrees(FVector(35.f,0.f,0.f),false);\n'
     ' }\n',
     ' // it has already sagged against the wall: it stays exactly so (a rag doll started from this folded pose bursts apart\n'
     ' // and goes down the stairs). A later blow or kick wakes it like any other corpse.\n'
     ' if(bVictimDown)E->FreezeCorpse();\n'),
    ('  else if(Phase==Tug&&PhaseT>=TTug){EyeFrom=EyeNow;RotFrom=RotNow;Kill();SetPhase(Rise);}\n',
     '  else if(Phase==Tug&&PhaseT>=TTug){EyeFrom=EyeNow;RotFrom=RotNow;Sag=0.f;SetPhase(Rise);}\n'),
    ('  // up on his feet behind the body, without the leg: the eyes stay on it\n',
     '  // up on his feet beside the body, without the leg: the eyes stay on it. Let go, the furry sags against the wall and\n'
     '  // is a corpse from then on.\n'
     '  Sag=StSm(PhaseT/.55f);\n'
     '  if(Cue(0,.6f))Kill();\n'),
])
