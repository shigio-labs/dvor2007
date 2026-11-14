# Stage 38, source patch (run once): the cat brings the consent form up to the tied man.
# The fox and the doctor stand close in front of the chair, the cat stayed by the door behind the doctor's back: its sheet
# was never seen. On its line the cat now walks up and stops behind their shoulders; the sheet is held out between them,
# at the height of the hero's eyes. Every captor has a "home" (where it stands now): the startle of the crash and the live
# fighter that replaces the puppet start from it, not from the first stand.
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub

sub('DvorPrologue.h', [
    (' struct FPuppet { TWeakObjectPtr<ASkeletalMeshActor> A; FString Species; FVector Stand=FVector::ZeroVector; FRotator Facing=FRotator::ZeroRotator;\n',
     ' struct FPuppet { TWeakObjectPtr<ASkeletalMeshActor> A; FString Species; FVector Stand=FVector::ZeroVector,Home=FVector::ZeroVector; FRotator Facing=FRotator::ZeroRotator;\n'),
])
sub('DvorPrologue.cpp', [
    (' constexpr float NeedleWalk=5.f,NeedleSeconds=11.f;      // the doctor walks in, then the needle rises; the shot lands at the end\n',
     ' constexpr float NeedleWalk=5.f,NeedleSeconds=11.f;      // the doctor walks in, then the needle rises; the shot lands at the end\n'
     ' // the cat with the consent form: how long it walks and where it stops, from the chair along the hero\'s look / to his right\n'
     ' constexpr float CatWalk=1.7f,CatAhead=149.f,CatSide=-13.f;\n'),
    ('  Pp.Stand=FVector(Floor.X,Floor.Y,ChairSpot.Z);\n',
     '  Pp.Stand=FVector(Floor.X,Floor.Y,ChairSpot.Z);Pp.Home=Pp.Stand;\n'),
    ('  const bool Raccoon=Pp.Species==TEXT("raccoon");\n'
     '  const int32 Me=TalkerOfSpecies(Pp.Species);\n',
     '  const bool Raccoon=Pp.Species==TEXT("raccoon"),Cat=Pp.Species.StartsWith(TEXT("cat"));\n'
     '  const int32 Me=TalkerOfSpecies(Pp.Species);\n'
     '  const float CatGo=(Cat&&Captive&&SheetAt>=0.f)?T-SheetAt:-1.f;     // the cat is on its way with the form\n'),
    ('  const bool Moving=Raccoon&&Captive&&RT>19.f&&RT<19.f+NeedleWalk;\n'
     '  if(Moving!=Pp.bWalking){Pp.bWalking=Moving;PlayPuppet(A,Pp.Species,Moving?TEXT("walk"):TEXT("idle"),true,Moving?.55f:0.f);}\n',
     '  const bool Moving=(Raccoon&&Captive&&RT>19.f&&RT<19.f+NeedleWalk)||(CatGo>=0.f&&CatGo<CatWalk);\n'
     '  if(Moving!=Pp.bWalking){Pp.bWalking=Moving;PlayPuppet(A,Pp.Species,Moving?TEXT("walk"):TEXT("idle"),true,Moving?(Cat?.85f:.55f):0.f);}\n'),
    ('  else if(!Raccoon)CaptorDrift=FMath::Max(CaptorDrift,float(FVector::Dist(Base,Pp.Stand)));\n',
     '  else if(CatGo>=0.f)\n'
     '  {\n'
     '   // stage 38: the cat comes up with the consent form and stops behind the fox\'s and the doctor\'s shoulders: the sheet\n'
     '   // is held out between the two, in front of the tied man\'s face\n'
     '   const FVector Fwd=FRotator(0,ChairFacing,0).Vector(),Side=FVector::CrossProduct(FVector::UpVector,Fwd);\n'
     '   const FVector Close=FVector(ChairSpot.X,ChairSpot.Y,Pp.Stand.Z)+Fwd*CatAhead+Side*CatSide;\n'
     '   const float K=Ease(CatGo/CatWalk);\n'
     '   const FVector Want=FMath::Lerp(Pp.Stand,Close,K);\n'
     '   // it turns the way it goes, then to the chair\n'
     '   const float YawGo=(Close-Pp.Stand).Rotation().Yaw-90.f,YawChair=(ChairSpot-Want).Rotation().Yaw-90.f;\n'
     '   float Yaw=Pp.Facing.Yaw+FMath::FindDeltaAngleDegrees(Pp.Facing.Yaw,YawGo)*Ease(K/.2f);\n'
     '   Yaw+=FMath::FindDeltaAngleDegrees(Yaw,YawChair)*Ease((K-.55f)/.45f);\n'
     '   A->SetActorLocationAndRotation(Want,FRotator(0,Yaw,0));Base=Want;Pp.Home=Want;\n'
     '  }\n'
     '  else if(!Raccoon)CaptorDrift=FMath::Max(CaptorDrift,float(FVector::Dist(Base,Pp.Home)));\n'),
    ('  if(Startle>0.f&&!Raccoon){A->SetActorLocation(Pp.Stand-F*14.f*Startle);Base=A->GetActorLocation();}\n',
     '  if(Startle>0.f&&!Raccoon){A->SetActorLocation(Pp.Home-F*14.f*Startle);Base=A->GetActorLocation();}\n'),
    ('  // the cat holds the consent form out to the tied man: arm straight, the sheet upright in front of his face\n'
     '  const bool Cat=Pp.Species.StartsWith(TEXT("cat"));\n'
     '  if(Cat&&Captive&&SheetAt>=0.f)\n'
     '  {\n'
     '   const float Hold=Ease((T-SheetAt)/.8f);\n'
     '   RH=FMath::Lerp(RH,Chest+F*46.f+R*4.f+Up*8.f,Hold);\n',
     '  // the cat holds the consent form out to the tied man: arm straight, the sheet upright at the height of his eyes\n'
     '  if(Cat&&Captive&&SheetAt>=0.f)\n'
     '  {\n'
     '   const float Hold=Ease((T-SheetAt-CatWalk*.5f)/.8f);\n'
     '   const float Lift=FMath::Clamp(float(Eye.Z-17.f-Chest.Z),-28.f,12.f);    // the sheet stands 13 cm above the paw\n'
     '   RH=FMath::Lerp(RH,Chest+F*46.f+R*4.f+Up*Lift,Hold);\n'),
    ('  const FVector Want=Pp.Stand;\n  const FVector Spot=FreeFloorNear(Want,Taken);Taken.Add(Spot);\n',
     '  const FVector Want=Pp.Home;\n  const FVector Spot=FreeFloorNear(Want,Taken);Taken.Add(Spot);\n'),
])
