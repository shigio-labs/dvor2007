#include "DvorAnimal.h"
#include "DvorAudio.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/BoxComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/Pawn.h"

namespace
{
 // stage 37c: the same animals with their fur as a texture and one welded skin (the stage 37b ones carried the colour in
 // the vertices: every triangle corner was its own vertex, the surface looked like shards and split when it moved)
 const TCHAR* AnFurPath(uint8 Kind)
 {
  switch(Kind)
  {
   case ADvorAnimal::CatWalk:return TEXT("/Game/Dvor2007/Environment/S37C/Animals/SK_S37C_cat_walk.SK_S37C_cat_walk");
   case ADvorAnimal::Dog:return TEXT("/Game/Dvor2007/Environment/S37C/Animals/SK_S37C_dog.SK_S37C_dog");
   default:return TEXT("/Game/Dvor2007/Environment/S37C/Animals/SK_S37C_cat_sit.SK_S37C_cat_sit");
  }
 }
 const FName AnPet[5]={TEXT("pet0"),TEXT("pet1"),TEXT("pet2"),TEXT("pet3"),TEXT("pet4")};
 const FName AnPetOut[5]={TEXT("pet0n"),TEXT("pet1n"),TEXT("pet2n"),TEXT("pet3n"),TEXT("pet4n")};
 const TCHAR* AnMeshPath(uint8 Kind)
 {
  switch(Kind)
  {
   case ADvorAnimal::CatWalk:return TEXT("/Game/Dvor2007/Environment/S37/Animals/Rigged/SK_S37_cat_walk.SK_S37_cat_walk");
   case ADvorAnimal::Dog:return TEXT("/Game/Dvor2007/Environment/S37/Animals/Rigged/SK_S37_dog.SK_S37_dog");
   default:return TEXT("/Game/Dvor2007/Environment/S37/Animals/Rigged/SK_S37_cat_sit.SK_S37_cat_sit");
  }
 }
 float AnSm(float X){X=FMath::Clamp(X,0.f,1.f);return X*X*(3.f-2.f*X);}
 /** Signed angle (degrees) that FQuat(Axis, angle) needs to carry From onto To. */
 float AnAngle(const FVector& From,const FVector& To,const FVector& Axis){return FMath::RadiansToDegrees(FMath::Atan2(float((From^To)|Axis),float(From|To)));}
 float AnBump(float T,float At,float Width){const float X=(T-At)/Width;return FMath::Exp(-X*X);}
}

ADvorAnimal::ADvorAnimal()
{
 PrimaryActorTick.bCanEverTick=true;
 Body=CreateDefaultSubobject<UPoseableMeshComponent>(TEXT("Body"));
 RootComponent=Body;
 Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
 Body->SetBoundsScale(2.5f);
 Body->SetCanEverAffectNavigation(false);
 Touch=CreateDefaultSubobject<UBoxComponent>(TEXT("Touch"));
 Touch->SetupAttachment(Body);
 Touch->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
 Touch->SetCollisionObjectType(ECC_WorldDynamic);
 Touch->SetCollisionResponseToAllChannels(ECR_Ignore);
 Touch->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
 Touch->SetCanEverAffectNavigation(false);
 Touch->SetHiddenInGame(true);
}

void ADvorAnimal::ReadRig()
{
 const USkinnedAsset* Mesh=Body->GetSkinnedAsset();if(!Mesh)return;
 const FReferenceSkeleton& Ref=Mesh->GetRefSkeleton();
 RefLocal=Ref.GetRefBonePose();
 const int32 Count=RefLocal.Num();RefCS.SetNum(Count);
 for(int32 I=0;I<Count;++I){const int32 Parent=Ref.GetParentIndex(I);RefCS[I]=Parent>=0?RefLocal[I]*RefCS[Parent]:RefLocal[I];}
 auto Find=[&Ref](const TCHAR* Name){return Ref.FindBoneIndex(FName(Name));};
 BRoot=Find(TEXT("root"));BPelvis=Find(TEXT("pelvis"));BSpine=Find(TEXT("spine"));BChest=Find(TEXT("chest"));
 BNeck=Find(TEXT("neck"));BHead=Find(TEXT("head"));BNose=Find(TEXT("nose"));
 bHasPath=true;
 for(int32 I=0;I<5;++I)if(Ref.FindBoneIndex(AnPet[I])==INDEX_NONE||Ref.FindBoneIndex(AnPetOut[I])==INDEX_NONE)bHasPath=false;
 BEar[0]=Find(TEXT("earL"));if(BEar[0]==INDEX_NONE)BEar[0]=Find(TEXT("earA"));
 BEar[1]=Find(TEXT("earR"));if(BEar[1]==INDEX_NONE)BEar[1]=Find(TEXT("earB"));
 BTail.Reset();
 for(int32 I=1;I<=5;++I){const int32 B=Ref.FindBoneIndex(FName(*FString::Printf(TEXT("tail%d"),I)));if(B!=INDEX_NONE)BTail.Add(B);}
 Legs.Reset();
 struct FLegName{const TCHAR* Pre;float Walk,Trot;bool bFront;};
 // a walk goes hind-left, fore-left, hind-right, fore-right; a trot moves the diagonals together
 for(const FLegName& Leg:{FLegName{TEXT("hl"),0.f,0.f,false},FLegName{TEXT("fl"),.25f,.5f,true},FLegName{TEXT("hr"),.5f,.5f,false},FLegName{TEXT("fr"),.75f,0.f,true}})
 {
  FLeg L;L.Walk=Leg.Walk;L.Trot=Leg.Trot;L.bFront=Leg.bFront;
  for(int32 K=0;K<3;++K)L.B[K]=Ref.FindBoneIndex(FName(*FString::Printf(TEXT("%s%d"),Leg.Pre,K+1)));
  if(L.B[0]!=INDEX_NONE)Legs.Add(L);
 }
 if(BHead==INDEX_NONE||BPelvis==INDEX_NONE)return;
 FVector Along=RefCS[BHead].GetLocation()-RefCS[BPelvis].GetLocation();Along.Z=0.;
 Fwd=Along.GetSafeNormal();if(Fwd.IsNearlyZero())Fwd=FVector::ForwardVector;
 // about this axis a positive turn lifts the nose and swings a hanging leg forward
 PitchAxis=(Fwd^FVector::UpVector).GetSafeNormal();
 HeadFwd=BNose!=INDEX_NONE?(RefCS[BNose].GetLocation()-RefCS[BHead].GetLocation()).GetSafeNormal():Fwd;
 FVector Flat=HeadFwd;Flat.Z=0.;Flat=Flat.GetSafeNormal();if(Flat.IsNearlyZero())Flat=Fwd;
 HeadSide=(Flat^FVector::UpVector).GetSafeNormal();
 FwdYaw=FMath::RadiansToDegrees(FMath::Atan2(float(Fwd.Y),float(Fwd.X)));
}

bool ADvorAnimal::Setup(uint8 InKind,AActor* StandIn,float NearDistance,bool bHasFlee,const FVector& FleeTo)
{
 Kind=InKind;Near=NearDistance;
 USkeletalMesh* Mesh=LoadObject<USkeletalMesh>(nullptr,AnFurPath(Kind));
 const bool bFur=Mesh!=nullptr;
 if(!Mesh)Mesh=LoadObject<USkeletalMesh>(nullptr,AnMeshPath(Kind));
 if(!Mesh||!StandIn)return false;
 Body->SetSkinnedAssetAndUpdate(Mesh);
 ReadRig();
 if(BHead==INDEX_NONE||BPelvis==INDEX_NONE)return false;
 // the colours of the rigged meshes came through FBX as sRGB bytes: the vertex-colour material has to linearise them
 if(!bFur)
 {
  float Gamma=2.2f;FParse::Value(FCommandLine::Get(),TEXT("DvorFurGamma="),Gamma);
  UMaterialInterface* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/Environment/S37/M_S37_VertexColor.M_S37_VertexColor"));
  UMaterialInstanceDynamic* Fur=Base?UMaterialInstanceDynamic::Create(Base,this):nullptr;
  if(Fur){Fur->SetScalarParameterValue(TEXT("Gamma"),Gamma);for(int32 Slot=0;Slot<Body->GetNumMaterials();++Slot)Body->SetMaterial(Slot,Fur);}
  UE_LOG(LogTemp,Display,TEXT("DVOR_ANIMAL fur slots=%d was=%s mid=%d gamma=%.2f"),Body->GetNumMaterials(),*GetNameSafe(Mesh->GetMaterials().Num()>0?Mesh->GetMaterials()[0].MaterialInterface.Get():nullptr),Fur?1:0,Gamma);
 }
 Home=StandIn->GetActorLocation();
 HomeYaw=float(StandIn->GetActorRotation().Yaw)+90.f;   // the static stand-ins look along their own +Y
 SetActorLocation(Home);Face(HomeYaw);
 bHasAway=bHasFlee&&Kind==CatWalk&&Near>0.f;Away=FleeTo;
 const FBoxSphereBounds Box=Mesh->GetBounds();
 Touch->SetRelativeLocation(Box.Origin);Touch->SetBoxExtent(Box.BoxExtent+FVector(2.f));
 if(Kind!=CatWalk)Touch->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);   // nobody walks through a dog
 HeadTopUp=Kind==Dog?8.f:4.5f;
 MeowT=FMath::FRandRange(4.f,16.f);EarNext=FMath::FRandRange(1.f,5.f);TailPhase=FMath::FRandRange(0.f,6.f);
 Tags.AddUnique(TEXT("S37Live"));Tags.AddUnique(TEXT("S37Owned"));
 StandIn->SetActorHiddenInGame(true);StandIn->SetActorEnableCollision(false);
 UE_LOG(LogTemp,Display,TEXT("DVOR_ANIMAL %s kind=%d bones=%d legs=%d tail=%d ears=%d/%d nose=%d at %s yaw=%.0f near=%.0f away=%d"),*StandIn->GetActorNameOrLabel(),int32(Kind),
  RefLocal.Num(),Legs.Num(),BTail.Num(),BEar[0],BEar[1],BNose,*Home.ToCompactString(),HomeYaw,Near,bHasAway?1:0);
 UE_LOG(LogTemp,Display,TEXT("DVOR_ANIMAL %s fur=%d stroke_path=%d mesh=%s"),*StandIn->GetActorNameOrLabel(),bFur?1:0,bHasPath?1:0,*Mesh->GetName());
 return true;
}

void ADvorAnimal::Face(float WorldYaw)
{
 FaceYaw=WorldYaw;
 SetActorRotation(FRotator(BodyPitch,WorldYaw-FwdYaw,0.f));
}

void ADvorAnimal::Turn(int32 Bone,const FQuat& ModelDelta)
{
 if(Bone==INDEX_NONE||!Body->BoneSpaceTransforms.IsValidIndex(Bone))return;
 // a turn given in model space about the bone's own joint, written into the bone's local rotation
 const FQuat Ref=RefCS[Bone].GetRotation();
 FTransform& Local=Body->BoneSpaceTransforms[Bone];
 Local.SetRotation((Local.GetRotation()*(Ref.Inverse()*ModelDelta*Ref)).GetNormalized());
}

USoundBase* ADvorAnimal::Keep(const TCHAR* Name)
{
 const FName Key(Name);
 if(const TObjectPtr<USoundBase>* Have=KeepSounds.Find(Key))return Have->Get();
 USoundBase* Sound=DvorAudio::Load(Name);
 KeepSounds.Add(Key,Sound);
 return Sound;
}

void ADvorAnimal::Say(const TCHAR* Name,float Volume,float PitchMul,float Fall)
{
 USoundBase* Sound=Keep(Name);if(!Sound)return;
 UAudioComponent* Shot=DvorAudio::Make(this,Sound,GetActorLocation()+FVector(0.f,0.f,25.f),Volume*(bHeroInside?.45f:1.f),200.f,Fall,false);
 if(!Shot)return;
 Shot->bAutoDestroy=true;Shot->SetPitchMultiplier(PitchMul);Shot->Play();++Sounds;
}

FVector ADvorAnimal::HeadTop()
{
 if(BHead==INDEX_NONE)return GetActorLocation();
 return Body->GetBoneLocationByName(TEXT("head"),EBoneSpaces::WorldSpace)+FVector(0.f,0.f,HeadTopUp);
}

FVector ADvorAnimal::BackDir()
{
 if(BHead==INDEX_NONE||BSpine==INDEX_NONE)return -GetActorForwardVector();
 const FVector Dir=Body->GetBoneLocationByName(TEXT("spine"),EBoneSpaces::WorldSpace)-Body->GetBoneLocationByName(TEXT("head"),EBoneSpaces::WorldSpace);
 return Dir.GetSafeNormal();
}

bool ADvorAnimal::StrokeAt(float S,FVector& OnFur,FVector& Normal)
{
 if(!bHasPath)
 {
  OnFur=HeadTop()+BackDir()*double(14.f*FMath::Clamp(S,0.f,1.f));Normal=FVector::UpVector;
  return false;
 }
 FVector Pt[5],Out[5];
 for(int32 I=0;I<5;++I)
 {
  Pt[I]=Body->GetBoneLocationByName(AnPet[I],EBoneSpaces::WorldSpace);
  Out[I]=(Body->GetBoneLocationByName(AnPetOut[I],EBoneSpaces::WorldSpace)-Pt[I]).GetSafeNormal();
 }
 // a smooth line through the five marks
 const float X=FMath::Clamp(S,0.f,1.f)*4.f;const int32 K=FMath::Min(3,int32(X));const double T=double(X-float(K));
 const FVector& P0=Pt[FMath::Max(0,K-1)];const FVector& P1=Pt[K];const FVector& P2=Pt[K+1];const FVector& P3=Pt[FMath::Min(4,K+2)];
 OnFur=.5*((2.*P1)+(P2-P0)*T+(2.*P0-5.*P1+4.*P2-P3)*(T*T)+(3.*P1-P0-3.*P2+P3)*(T*T*T));
 Normal=FMath::Lerp(Out[K],Out[K+1],T).GetSafeNormal();
 if(Normal.IsNearlyZero())Normal=FVector::UpVector;
 return true;
}

bool ADvorAnimal::CanPet(const FVector& HeroAt,float HeroSpeed)
{
 if(bGone||IsHidden()||bPetting||BHead==INDEX_NONE)return false;
 if(Kind==CatWalk&&Mode!=0&&Mode!=3)return false;
 const FVector Head=HeadTop();
 const float Rise=float(Head.Z-(HeroAt.Z+70.));   // the head against the hero's eyes: not on a roof, not in a pit
 // stage 37c: from a step away, not from across the path (the prompt came too early)
 return FVector::Dist2D(Head,HeroAt)<(Kind==Dog?190.f:165.f)&&HeroSpeed<270.f&&Rise>-165.f&&Rise<40.f;
}

void ADvorAnimal::BeginPet()
{
 bPetting=true;++PetCount;StrokePhase=0.f;
 if(Kind==Dog){bFriend=true;BarkT=-1.f;Say(TEXT("S37_DogWhine1"),.55f,FMath::FRandRange(.96f,1.05f));}
 else Say(FMath::RandBool()?TEXT("S37_CatTrill1"):TEXT("S37_CatTrill2"),.6f,FMath::FRandRange(.95f,1.08f));
 EarT[0]=EarT[1]=.22f;
}

void ADvorAnimal::EndPet()
{
 if(!bPetting)return;
 bPetting=false;bFriend=true;MeowT=FMath::FRandRange(5.f,9.f);
 if(Kind==Dog)BarkNext=3.f;
}

void ADvorAnimal::SetHand(const FVector& PalmWorld,float Stroke){Palm=PalmWorld;StrokePhase=Stroke;}

void ADvorAnimal::EndCalm()
{
 bGone=true;bPetting=false;
 SetActorHiddenInGame(true);SetActorEnableCollision(false);SetActorTickEnabled(false);
 if(Voice)Voice->Stop();
}

void ADvorAnimal::StartMove(const FVector& To,bool bRun,int32 NextMode)
{
 MoveFrom=GetActorLocation();MoveTo=To;bTrot=bRun;Mode=NextMode;ModeT=0.f;
}

void ADvorAnimal::Senses(float Dt,const FVector& Hero,float Dist,float HeroSpeed,bool bBusy)
{
 // what a cat does with somebody in its yard: watches, looks away, says something now and then
 const bool Sees=Dist<650.f&&!bHeroInside;
 NoticeT=Sees?NoticeT+Dt:0.f;
 GlanceT-=Dt;
 if(GlanceT<=0.f){GlanceT=FMath::FRandRange(2.5f,6.f);GlanceYaw=FMath::FRandRange(-45.f,45.f);GlancePitch=FMath::FRandRange(-8.f,10.f);}
 MeowT-=Dt;HissCool-=Dt;
 if(bBusy||bPetting||!Sees)return;
 if(!bGreeted&&Near>0.f&&Dist<Near&&HeroSpeed<235.f)
 {
  bGreeted=true;EarT[0]=EarT[1]=.22f;
  Say(FMath::RandBool()?TEXT("S37_CatTrill1"):TEXT("S37_CatTrill2"),.5f,FMath::FRandRange(.95f,1.08f));
 }
 else if(Dist<750.f&&MeowT<=0.f)
 {
  MeowT=FMath::FRandRange(16.f,34.f);
  const TCHAR* Take[]={TEXT("S37_CatMeow1"),TEXT("S37_CatMeow2"),TEXT("S37_CatMeow3")};
  Say(Take[FMath::RandRange(0,2)],.42f,FMath::FRandRange(.95f,1.1f),2200.f);
 }
 if(HeroSpeed>300.f&&Dist<240.f&&HissCool<=0.f&&!bFriend){HissCool=7.f;EarsBackT=1.6f;Say(TEXT("S37_CatHiss"),.5f);}
}

void ADvorAnimal::TickWalker(float Dt,const FVector& Hero,float Dist,float HeroSpeed)
{
 const FVector At=GetActorLocation();
 const bool Rushed=HeroSpeed>235.f&&!bFriend&&!bHeroInside;
 bool bMoving=false;
 auto Leave=[&](const FVector& Target,int32 WalkMode)
 {
  ++WalkAways;
  const bool Run=HeroSpeed>300.f;
  Say(Run?TEXT("S37_CatHiss"):TEXT("S37_CatMeow2"),.5f,FMath::FRandRange(.96f,1.06f));
  if(Run)EarsBackT=1.2f;
  StartMove(Target,Run,WalkMode);
 };
 switch(Mode)
 {
 case 0:
  if(bHasAway&&!bPetting&&Rushed&&Dist<Near)
  {
   if(Home.Z>Away.Z+20.)
   {
    // off the bench first: a hop to the ground in the direction it is going
    HopGround=Home+(Away-Home).GetSafeNormal2D()*55.;HopGround.Z=Away.Z;
    Leave(HopGround,1);
   }
   else{HopGround=Home;Leave(Away,2);}
  }
  break;
 case 1:case 5:
 {
  const float Sec=Mode==1?.42f:.5f;ModeT+=Dt;
  const float U=FMath::Clamp(ModeT/Sec,0.f,1.f);
  FVector Pos=FMath::Lerp(MoveFrom,MoveTo,double(AnSm(U)));
  // going down the fall speeds up, going up the leap slows at the top
  Pos.Z=FMath::Lerp(MoveFrom.Z,MoveTo.Z,double(Mode==1?U*U:1.f-(1.f-U)*(1.f-U)))+(Mode==1?9.f:13.f)*FMath::Sin(PI*U);
  Hop=FMath::Sin(PI*U);BodyPitch=(Mode==1?-22.f:24.f)*FMath::Cos(PI*U);
  SetActorLocation(Pos);Face(float((MoveTo-MoveFrom).Rotation().Yaw));bMoving=true;
  if(U>=1.f)
  {
   Hop=0.f;BodyPitch=0.f;
   if(Mode==1)StartMove(Away,bTrot,2);
   else{Mode=0;ModeT=0.f;SetActorLocation(Home);Face(HomeYaw);}
  }
  break;
 }
 case 2:case 4:
 {
  const FVector To=MoveTo;
  const float Left=float(FVector::Dist2D(At,To));
  Speed=FMath::FInterpTo(Speed,Left<30.f?45.f:(bTrot?175.f:62.f),Dt,5.f);
  const FVector Dir=(To-At).GetSafeNormal2D();
  FVector Pos=At+Dir*double(FMath::Min(Speed*Dt,Left));Pos.Z=To.Z;
  SetActorLocation(Pos);
  Face(FMath::FixedTurn(FaceYaw,float(Dir.Rotation().Yaw),420.f*Dt));
  Gait+=Speed*Dt/(bTrot?42.f:24.f);GaitTravel+=Speed*Dt;bMoving=true;
  if(Left<6.f)
  {
   Speed=0.f;
   if(Mode==2){Mode=3;ModeT=0.f;FarT=0.f;}
   else if(Home.Z>MoveTo.Z+20.){MoveFrom=GetActorLocation();MoveTo=Home;Mode=5;ModeT=0.f;}
   else{Mode=0;ModeT=0.f;Face(HomeYaw);}
  }
  break;
 }
 case 3:
  ModeT+=Dt;
  // looks back at whoever chased it away
  Face(FMath::FixedTurn(FaceYaw,float((Hero-At).Rotation().Yaw),90.f*Dt));
  FarT=Dist>900.f?FarT+Dt:0.f;
  if(!bPetting)
  {
   const FVector Back=Home.Z>Away.Z+20.?HopGround:Home;
   if(Rushed&&Dist<230.f&&ModeT>1.f)Leave(Back,4);
   else if(FarT>5.f)StartMove(Back,false,4);
  }
  break;
 }
 GaitW=FMath::FInterpTo(GaitW,bMoving&&Mode!=1&&Mode!=5?1.f:0.f,Dt,7.f);
 Senses(Dt,Hero,Dist,HeroSpeed,bMoving);
 PurrWant=bPetting?1.f:0.f;
 const bool Watch=!bMoving&&(bPetting||(NoticeT>.6f&&(Dist<260.f||FMath::Fmod(Clock,9.f)<5.5f)));
 Pose(Dt,bPetting?Palm:Hero,Watch);
}

void ADvorAnimal::TickDog(float Dt,const FVector& Hero,float Dist,float HeroSpeed)
{
 const bool InYard=!bHeroInside&&FMath::Abs(float(Hero.Z-Home.Z))<300.f;
 const bool Close=InYard&&Dist<280.f&&HeroSpeed<270.f;
 const bool Alert=InYard&&!bFriend&&!bPetting&&Dist<950.f&&!Close;
 QuietT=Close?QuietT+Dt:0.f;
 if(Alert)
 {
  BarkNext-=Dt;
  if(BarkNext<=0.f&&BarkT<0.f)
  {
   // a strange step by its corner: three barks with the whole body, the chain rattles
   BarkNext=FMath::FRandRange(1.6f,2.9f);BarkT=0.f;++Barks;
   Say(FMath::RandBool()?TEXT("S37_DogNear"):TEXT("S37_DogNear2"),.9f,FMath::FRandRange(.95f,1.05f),5200.f);
   if(FMath::RandBool())Say(TEXT("S37_Chain"),.5f,1.f,2500.f);
  }
 }
 if(Close&&!bFriend&&!bPetting)
 {
  // it knows the neighbour's smell: sniffs, whines, waits
  if(!bSniffed&&QuietT>.5f){bSniffed=true;Say(TEXT("S37_DogSniff"),.6f);}
  if(!bWhined&&QuietT>2.4f){bWhined=true;Say(TEXT("S37_DogWhine2"),.5f);}
 }
 else if(!Close&&QuietT<=0.f&&Dist>420.f){bSniffed=bWhined=false;}
 if(BarkT>=0.f){BarkT+=Dt;if(BarkT>1.45f)BarkT=-1.f;}
 Wag=FMath::FInterpTo(Wag,bPetting?1.f:(bFriend&&InYard&&Dist<700.f?.75f:(Close?.45f:0.f)),Dt,3.f);
 TailPhase+=Dt*2.f*PI*(Wag>.6f?2.8f:1.3f);
 EarsBackT=bPetting?.3f:(Close&&!bFriend?.3f:EarsBackT);
 PurrWant=bPetting?1.f:(bFriend&&InYard&&Dist<420.f?.45f:0.f);
 Pose(Dt,bPetting?Palm+FVector(0.f,0.f,18.f):Hero,InYard&&Dist<1100.f);
}

void ADvorAnimal::Pose(float Dt,const FVector& LookAt,bool bLook)
{
 TArray<FTransform>& Local=Body->BoneSpaceTransforms;
 if(Local.Num()!=RefLocal.Num()||RefLocal.Num()==0)return;
 for(int32 I=0;I<Local.Num();++I)Local[I]=RefLocal[I];
 const bool Excited=Kind==Dog&&(PetBlend>.3f||Wag>.5f);
 const float Breath=FMath::Sin(Clock*(Excited?15.f:(Kind==Dog?2.4f:2.f)));
 if(BChest!=INDEX_NONE)Local[BChest].SetScale3D(RefLocal[BChest].GetScale3D()*(1.f+(Excited?.008f:.014f)*Breath));
 const float Stroke=FMath::Sin(2.f*PI*StrokePhase);
 // ---- the head follows what it watches
 float WantYaw=GlanceYaw,WantPitch=GlancePitch;
 if(bLook&&BHead!=INDEX_NONE)
 {
  const FTransform Xf=Body->GetComponentTransform();
  const FVector Dir=Xf.InverseTransformVectorNoScale(LookAt-Xf.TransformPosition(RefCS[BHead].GetLocation())).GetSafeNormal();
  FVector A=HeadFwd;A.Z=0.;FVector B=Dir;B.Z=0.;
  if(!A.IsNearlyZero()&&!B.IsNearlyZero())WantYaw=AnAngle(A.GetSafeNormal(),B.GetSafeNormal(),FVector::UpVector);
  WantPitch=FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(float(Dir.Z),-1.f,1.f))-FMath::Asin(FMath::Clamp(float(HeadFwd.Z),-1.f,1.f)));
 }
 const float YawLimit=Kind==Dog?70.f:80.f;
 LookYaw=FMath::FInterpTo(LookYaw,FMath::Clamp(WantYaw,-YawLimit,YawLimit),Dt,bLook?5.f:2.f);
 LookPitch=FMath::FInterpTo(LookPitch,FMath::Clamp(WantPitch,-28.f,42.f),Dt,bLook?5.f:2.f);
 MaxLook=FMath::Max(MaxLook,FMath::Abs(LookYaw));
 // a bark throws the head up: three of them in a series
 const float Jolt=BarkT>=0.f?FMath::Max3(AnBump(BarkT,.1f,.07f),AnBump(BarkT,.46f,.07f),AnBump(BarkT,.85f,.07f)):0.f;
 // under a palm the head pushes up into it and rolls from side to side
 const float HeadUp=LookPitch+PetBlend*(9.f+6.f*Stroke)+Jolt*17.f;
 const float HeadRoll=PetBlend*8.f*FMath::Sin(2.f*PI*StrokePhase*.5f+1.2f);
 auto Look=[&](float Share){return Yaw(LookYaw*Share)*FQuat(HeadSide,FMath::DegreesToRadians(HeadUp*Share));};
 Turn(BNeck,Look(.42f));
 Turn(BHead,Look(.58f)*FQuat(HeadFwd,FMath::DegreesToRadians(HeadRoll)));
 // ---- the trunk
 if(PetBlend>.01f)
 {
  Turn(BSpine,Pitch(2.5f*PetBlend*FMath::Sin(2.f*PI*StrokePhase-.8f)));
  Turn(BChest,Pitch(2.f*PetBlend*FMath::Sin(2.f*PI*StrokePhase-.4f)));
 }
 if(Jolt>.01f){Turn(BChest,Pitch(5.f*Jolt));if(BRoot!=INDEX_NONE)Local[BRoot].AddToTranslation(FVector(0.f,0.f,1.4f*Jolt));}
 if(Excited){Turn(BSpine,Yaw(1.6f*Wag*FMath::Sin(TailPhase)));}
 // ---- legs: a walk or a trot, or tucked in a hop
 if(Legs.Num()>0&&(GaitW>.01f||Hop>.01f))
 {
  for(const FLeg& Leg:Legs)
  {
   const float U=FMath::Frac(Gait+(bTrot?Leg.Trot:Leg.Walk));
   const float Stance=bTrot?.5f:.62f;
   float Swing,Lift=0.f;
   if(U<Stance)Swing=1.f-2.f*U/Stance;                                   // on the ground: carried back under the body
   else{const float V=(U-Stance)/(1.f-Stance);Swing=-1.f+2.f*AnSm(V);Lift=FMath::Sin(PI*V);}   // in the air: brought forward, folded
   const float Amp=(bTrot?27.f:20.f)*GaitW,Fold=GaitW*(bTrot?1.25f:1.f);
   float Upper=Amp*Swing,Lower=(Leg.bFront?34.f:-36.f)*Lift*Fold,Paw=(Leg.bFront?-30.f:34.f)*Lift*Fold;
   if(Hop>.01f)
   {
    // in the air all four fold under the body
    Upper=FMath::Lerp(Upper,Leg.bFront?24.f:-18.f,Hop);Lower=FMath::Lerp(Lower,Leg.bFront?42.f:-46.f,Hop);Paw=FMath::Lerp(Paw,Leg.bFront?-30.f:40.f,Hop);
   }
   Turn(Leg.B[0],Pitch(Upper));Turn(Leg.B[1],Pitch(Lower));Turn(Leg.B[2],Pitch(Paw));
   MaxLegTurn=FMath::Max(MaxLegTurn,FMath::Abs(Upper));
  }
  const float Wave=FMath::Sin(2.f*PI*Gait);
  Turn(BSpine,Yaw(3.f*GaitW*Wave));Turn(BChest,Yaw(-4.f*GaitW*Wave));Turn(BNeck,Yaw(2.f*GaitW*Wave));
  if(BRoot!=INDEX_NONE)Local[BRoot].AddToTranslation(FVector(0.f,0.f,.5f*GaitW*FMath::Abs(FMath::Sin(4.f*PI*Gait))));
 }
 // ---- ears: a flick now and then; laid back when it hisses or is stroked
 EarsBack=FMath::FInterpTo(EarsBack,(EarsBackT>0.f||PetBlend>.5f)?1.f:0.f,Dt,7.f);
 for(int32 E=0;E<2;++E)if(BEar[E]!=INDEX_NONE)
 {
  const float Flick=EarT[E]>0.f?FMath::Sin(PI*FMath::Clamp(EarT[E]/.22f,0.f,1.f)):0.f;
  Turn(BEar[E],FQuat(HeadFwd,FMath::DegreesToRadians((E==0?-17.f:17.f)*Flick))*FQuat(HeadSide,FMath::DegreesToRadians((Kind==Dog?26.f:20.f)*EarsBack)));
 }
 // ---- the tail
 if(Kind==Dog)
 {
  // lying on the ground: it sweeps the dust
  for(int32 I=0;I<BTail.Num();++I)Turn(BTail[I],Yaw((15.f-2.5f*I)*Wag*FMath::Sin(TailPhase-.5f*I)));
 }
 else if(BTail.Num()>0)
 {
  const float Calm=1.f-.6f*GaitW;
  for(int32 I=0;I<BTail.Num();++I)
  {
   const float Sway=(4.f+2.5f*I)*Calm*FMath::Sin(TailPhase-.6f*I);
   // a pleased cat carries its tail up
   const float Up=I<2?(I==0?-42.f:-26.f)*FMath::Max(PetBlend,.35f*GaitW):0.f;
   Turn(BTail[I],FQuat(Fwd,FMath::DegreesToRadians(Sway))*Pitch(Up));
  }
 }
 Body->MarkRefreshTransformDirty();
}

void ADvorAnimal::Tick(float Dt)
{
 Super::Tick(Dt);
 if(bGone)return;
 APawn* Pawn=UGameplayStatics::GetPlayerPawn(this,0);if(!Pawn)return;
 const FVector HeroEye=Pawn->GetPawnViewLocation();
 const float HeroSpeed=float(Pawn->GetVelocity().Size2D());
 const float Dist=float(FVector::Dist2D(GetActorLocation(),HeroEye));
 if(Dist>7000.f&&!bPetting&&Mode==0)return;   // nobody is near enough to see it move
 Clock+=Dt;
 PetBlend=FMath::FInterpTo(PetBlend,bPetting?1.f:0.f,Dt,bPetting?4.f:2.f);
 if(bPetting)PetTime+=Dt;
 EarNext-=Dt;
 if(EarNext<=0.f){EarNext=FMath::FRandRange(2.f,7.f);EarT[FMath::RandRange(0,1)]=.22f;}
 for(float& Ear:EarT)Ear=FMath::Max(0.f,Ear-Dt);
 EarsBackT=FMath::Max(0.f,EarsBackT-Dt);
 if(Kind!=Dog)TailPhase+=Dt*(bPetting?1.2f:1.9f);
 if(Kind==Dog)TickDog(Dt,HeroEye,Dist,HeroSpeed);
 else if(Kind==CatWalk)TickWalker(Dt,HeroEye,Dist,HeroSpeed);
 else
 {
  Senses(Dt,HeroEye,Dist,HeroSpeed,false);
  PurrWant=bPetting?1.f:0.f;
  Pose(Dt,bPetting?Palm:HeroEye,bPetting||(NoticeT>.6f&&(Dist<260.f||FMath::Fmod(Clock,9.f)<5.5f)));
 }
 // the purr of a cat / the panting of a dog
 PurrGain=FMath::FInterpTo(PurrGain,PurrWant,Dt,PurrWant>PurrGain?1.6f:.45f);
 if(PurrGain>.012f)
 {
  if(!Voice)Voice=DvorAudio::Make(this,Keep(Kind==Dog?TEXT("S37_DogPant"):TEXT("S37_CatPurr")),GetActorLocation(),.01f,70.f,Kind==Dog?1000.f:700.f,false);
  if(Voice)
  {
   Voice->SetWorldLocation(HeadTop());
   Voice->SetVolumeMultiplier(FMath::Max(.001f,PurrGain*(Kind==Dog?.5f:.9f)*(bHeroInside?.4f:1.f)));
   if(!Voice->IsPlaying())Voice->Play();
  }
 }
 else if(Voice&&Voice->IsPlaying())Voice->Stop();
}
