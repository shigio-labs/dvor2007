#include "DvorYardLife.h"
#include "DvorAudio.h"
#include "DvorCharacter.h"
#include "DvorPrologue.h"
#include "DvorShop.h"
#include "DvorRain.h"
#include "DvorTrafficCar.h"
#include "DvorPedestrian.h"
#include "DvorAnimal.h"
#include "Components/PointLightComponent.h"
#include "Components/LightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"

namespace
{
 // "Key=value" actor tags
 FString YlTag(const AActor* A,const TCHAR* Key)
 {
  const FString Prefix=FString(Key)+TEXT("=");
  for(const FName& Tag:A->Tags){FString Text=Tag.ToString();if(Text.RemoveFromStart(Prefix))return Text;}
  return FString();
 }
 float YlNum(const AActor* A,const TCHAR* Key,float Default){const FString Text=YlTag(A,Key);return Text.IsEmpty()?Default:FCString::Atof(*Text);}
 void YlMovable(AActor* A){if(USceneComponent* Root=A->GetRootComponent())if(Root->Mobility!=EComponentMobility::Movable)Root->SetMobility(EComponentMobility::Movable);}
 void YlHide(AActor* A){if(A){A->SetActorHiddenInGame(true);A->SetActorEnableCollision(false);}}
 constexpr float YlHouseWallY=-4497.f;   // the yard face of the hero's house: south of it is indoors
}

ADvorYardLife::ADvorYardLife()
{
 PrimaryActorTick.bCanEverTick=true;
 RootComponent=CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

USoundBase* ADvorYardLife::Keep(const FString& Name)
{
 USoundBase* Sound=DvorAudio::Load(Name);
 if(Sound)KeepSounds.AddUnique(Sound);else UE_LOG(LogTemp,Warning,TEXT("DVOR_YARD sound missing: %s"),*Name);
 return Sound;
}

UAudioComponent* ADvorYardLife::OneShot(const TCHAR* Name,const FVector& At,float Volume,float Inner,float Fall,float Pitch)
{
 USoundBase* Sound=Keep(Name);if(!Sound)return nullptr;
 // from inside the flat the yard is heard through the glass
 UAudioComponent* Voice=DvorAudio::Make(this,Sound,At,Volume*(bInside&&At.Y>YlHouseWallY?.45f:1.f),Inner,Fall,false);
 if(Voice){Voice->bAutoDestroy=true;Voice->SetPitchMultiplier(Pitch);Voice->Play();++OneShots;}
 return Voice;
}

void ADvorYardLife::AddVoice(AActor* Point)
{
 FVoice V;V.Name=YlTag(Point,TEXT("Snd"));if(V.Name.IsEmpty())return;
 TArray<FString> Names;V.Name.ParseIntoArray(Names,TEXT("|"),true);
 for(const FString& One:Names)if(USoundBase* Sound=Keep(One))V.Sounds.Add(Sound);
 if(V.Sounds.Num()==0)return;
 V.At=Point->GetActorLocation();
 V.Vol=YlNum(Point,TEXT("Vol"),1.f);V.Inner=YlNum(Point,TEXT("Inner"),200.f);V.Fall=YlNum(Point,TEXT("Fall"),2000.f);
 const FString Every=YlTag(Point,TEXT("Every"));
 if(!Every.IsEmpty())
 {
  FString From,To;
  if(Every.Split(TEXT("-"),&From,&To)){V.EveryMin=FCString::Atof(*From);V.EveryMax=FMath::Max(V.EveryMin,FCString::Atof(*To));}
  else V.EveryMin=V.EveryMax=FCString::Atof(*Every);
  V.bLoop=false;V.Next=YlNum(Point,TEXT("First"),FMath::FRandRange(V.EveryMin*.3f,V.EveryMax*.6f));
 }
 const bool Window=YlNum(Point,TEXT("Window"),0.f)>0.f;
 V.bLpf=YlNum(Point,TEXT("Lpf"),1.f)>0.f;
 // stage 37b: Room=1 - a sound of a room away from the house (fridges and lamps of the shop): it is short-ranged and never
 // treated as a yard sound heard through a wall
 const bool Room=YlNum(Point,TEXT("Room"),0.f)>0.f;
 V.bOutdoor=!Room&&(Window||V.At.Y>YlHouseWallY);
 // what people make: gone when the peaceful chapter ends
 V.bHuman=Window||V.Name.Contains(TEXT("Quarrel"))||V.Name.Contains(TEXT("Stairs"))||V.Name.Contains(TEXT("Football"))||V.Name.Contains(TEXT("Radio"))||V.Name.Contains(TEXT("Music"))||V.Name.Contains(TEXT("DoorSlam"));
 V.Audio=DvorAudio::Make(this,V.Sounds[0],V.At,V.Vol,V.Inner,V.Fall,false);
 Voices.Add(V);++SoundPoints;
}

void ADvorYardLife::Scan()
{
 UWorld* World=GetWorld();if(!World)return;++Scans;
 for(TActorIterator<AActor> It(World);It;++It)
 {
  AActor* A=*It;if(A==this||Seen.Contains(A))continue;
  bool bMine=false;
  if(A->Tags.Num()>0)
  {
   if(A->ActorHasTag(TEXT("S37Snd"))){AddVoice(A);bMine=true;}
   else if(A->ActorHasTag(TEXT("S37Crow")))
   {
    FCrow C;C.Bird=A;C.Grp=int32(YlNum(A,TEXT("Grp"),0.f));C.Home=A->GetActorLocation();C.HomeRot=A->GetActorRotation();
    YlMovable(A);if(!bCalm)YlHide(A);Crows.Add(C);bMine=true;
   }
   else if(A->ActorHasTag(TEXT("S37Cat")))
   {
    FCat C;C.Cat=A;C.Idx=int32(YlNum(A,TEXT("Idx"),0.f));C.Near=YlNum(A,TEXT("Near"),0.f);
    YlMovable(A);if(!bCalm)YlHide(A);Cats.Add(C);bMine=true;
   }
   else if(A->ActorHasTag(TEXT("S37CatFlee"))){FleePts.Add(int32(YlNum(A,TEXT("Idx"),0.f)),A->GetActorLocation());bMine=true;}
   else if(A->ActorHasTag(TEXT("S37Dog")))
   {
    Dog=A;YlMovable(A);if(!bCalm)YlHide(A);bMine=true;
    // a weak bulb over the kennel: the dog lies in the shadow of the house and would not be seen at all
    if(!DogBulb)
    {
     DogBulb=NewObject<UPointLightComponent>(this);DogBulb->SetupAttachment(RootComponent);DogBulb->SetUsingAbsoluteLocation(true);
     DogBulb->SetIntensityUnits(ELightUnits::Candelas);DogBulb->SetLightColor(FLinearColor(1.f,.74f,.42f));DogBulb->SetAttenuationRadius(520.f);
     DogBulb->SetSourceRadius(4.f);DogBulb->SetCastShadows(true);DogBulb->SetIntensity(16.f);DogBulb->RegisterComponent();
     DogBulb->SetWorldLocation(A->GetActorLocation()+FVector(-35.f,70.f,150.f));
    }
   }
   else if(A->ActorHasTag(TEXT("S37Smoker"))){Smoker=A;if(!bCalm)YlHide(A);bMine=true;}
   else if(A->ActorHasTag(TEXT("S37AlarmCar"))){AlarmCar=A;bMine=true;}
   else if(A->ActorHasTag(TEXT("S37AlarmYell"))){AlarmYellAt=A->GetActorLocation();bYell=true;bMine=true;}
   else if(A->ActorHasTag(TEXT("S37Flicker")))
   {
    if(ULightComponent* Light=A->FindComponentByClass<ULightComponent>())
    {
     if(Light->Mobility==EComponentMobility::Static)Light->SetMobility(EComponentMobility::Movable);
     Lamp=Light;LampBase=Light->Intensity;LampAt=A->GetActorLocation();
    }
    bMine=true;
   }
   else if(A->ActorHasTag(TEXT("S37Figure"))){FigurePts.Add(TPair<int32,FVector>(int32(YlNum(A,TEXT("Idx"),0.f)),A->GetActorLocation()));bMine=true;}
   else if(A->ActorHasTag(TEXT("S37Drive")))
   {
    (YlTag(A,TEXT("Path"))==TEXT("B")?PathB:PathA).Add(TPair<int32,FVector>(int32(YlNum(A,TEXT("Idx"),0.f)),A->GetActorLocation()));bMine=true;
   }
   else if(A->ActorHasTag(TEXT("S37Sway")))
   {
    FSway S;S.Cloth=A;S.Home=A->GetActorLocation();S.HomeQ=A->GetActorQuat();S.Phase=FMath::FRandRange(0.f,6.f);
    FVector Origin,Extent;A->GetActorBounds(false,Origin,Extent);
    S.Pivot=FVector(S.Home.X,S.Home.Y,YlNum(A,TEXT("Top"),float(Origin.Z+Extent.Z)));
    S.Axis=Extent.X>=Extent.Y?FVector(1,0,0):FVector(0,1,0);   // the line the cloth hangs on
    YlMovable(A);Sways.Add(S);bMine=true;
   }
  }
  if(!bMine)if(const AStaticMeshActor* Mesh=Cast<AStaticMeshActor>(A))if(UStaticMeshComponent* Comp=Mesh->GetStaticMeshComponent())
  {
   // a TV behind the curtains: the glow of the window jumps with the picture
   for(int32 Slot=0;Slot<Comp->GetNumMaterials();++Slot)
   {
    UMaterialInterface* Mat=Comp->GetMaterial(Slot);
    if(!Mat||!Mat->GetName().Contains(TEXT("WinTV")))continue;
    UMaterialInstanceDynamic* Mid=Comp->CreateDynamicMaterialInstance(Slot,Mat);if(!Mid)continue;
    FGlow G;G.Mid=Mid;G.Phase=FMath::FRandRange(0.f,60.f);
    TArray<FMaterialParameterInfo> Infos;TArray<FGuid> Ids;
    Mid->GetAllScalarParameterInfo(Infos,Ids);
    for(const FMaterialParameterInfo& Info:Infos)
    {
     const FString Nm=Info.Name.ToString();float Value=0.f;
     if((Nm.Contains(TEXT("Emissive"))||Nm.Contains(TEXT("Glow"))||Nm.Contains(TEXT("Intens"))||Nm.Contains(TEXT("Bright"))||Nm.Contains(TEXT("Strength")))
      &&Mid->GetScalarParameterValue(Info,Value)&&Value>0.f){G.Scalar=Info.Name;G.Base=Value;break;}
    }
    if(G.Scalar.IsNone())
    {
     Infos.Reset();Ids.Reset();Mid->GetAllVectorParameterInfo(Infos,Ids);
     for(const FMaterialParameterInfo& Info:Infos)
     {
      const FString Nm=Info.Name.ToString();FLinearColor Value;
      if((Nm.Contains(TEXT("Emissive"))||Nm.Contains(TEXT("Color"))||Nm.Contains(TEXT("Tint")))&&Mid->GetVectorParameterValue(Info,Value)){G.Vector=Info.Name;G.BaseColor=Value;break;}
     }
    }
    if(!G.Scalar.IsNone()||!G.Vector.IsNone()){Glows.Add(G);KeepMids.Add(Mid);++TvWindows;bMine=true;}
   }
  }
  if(bMine)Seen.Add(A);
 }
 // stage 37b: the static cats and the dog are only stand-ins - a living animal takes each one's place
 if(bCalm)
 {
  for(FCat& C:Cats)
  {
   AActor* StandIn=C.Cat.Get();if(!StandIn)continue;
   const FVector* To=FleePts.Find(C.Idx);
   if(!C.bTried)
   {
    C.bTried=true;
    bool bWalker=false;
    if(const AStaticMeshActor* Mesh=Cast<AStaticMeshActor>(StandIn))if(const UStaticMeshComponent* Comp=Mesh->GetStaticMeshComponent())if(Comp->GetStaticMesh())
     bWalker=Comp->GetStaticMesh()->GetName().Contains(TEXT("loaf"));
    if(ADvorAnimal* Cat=World->SpawnActor<ADvorAnimal>(StandIn->GetActorLocation(),FRotator::ZeroRotator))
    {
     if(Cat->Setup(bWalker?ADvorAnimal::CatWalk:ADvorAnimal::CatSit,StandIn,C.Near,To!=nullptr,To?*To:FVector::ZeroVector)){C.Live=Cat;C.bFlee=To!=nullptr;}
     else Cat->Destroy();
    }
   }
   else if(!C.bFlee&&To)if(ADvorAnimal* Cat=C.Live.Get()){Cat->SetAway(*To);C.bFlee=true;}
  }
  if(!bDogTried)if(AActor* StandIn=Dog.Get())
  {
   bDogTried=true;
   if(ADvorAnimal* Hound=World->SpawnActor<ADvorAnimal>(StandIn->GetActorLocation(),FRotator::ZeroRotator))
   {
    if(Hound->Setup(ADvorAnimal::Dog,StandIn,0.f,false,FVector::ZeroVector))DogLive=Hound;else Hound->Destroy();
   }
  }
 }
 auto ByIndex=[](const TPair<int32,FVector>& A,const TPair<int32,FVector>& B){return A.Key<B.Key;};
 FigurePts.Sort(ByIndex);PathA.Sort(ByIndex);PathB.Sort(ByIndex);
 UE_LOG(LogTemp,Display,TEXT("DVOR_YARD scan=%d voices=%d crows=%d cats=%d dog=%d smoker=%d lamp=%d tv_windows=%d sway=%d figure_pts=%d drive=%d/%d alarm_car=%d"),
  Scans,Voices.Num(),Crows.Num(),Cats.Num(),Dog.IsValid()?1:0,Smoker.IsValid()?1:0,Lamp.IsValid()?1:0,Glows.Num(),Sways.Num(),FigurePts.Num(),PathA.Num(),PathB.Num(),AlarmCar.IsValid()?1:0);
}

int32 ADvorYardLife::CountLoops() const
{
 int32 N=0;
 for(const FVoice& V:Voices)if(V.bLoop)if(const UAudioComponent* Voice=V.Audio.Get())if(Voice->IsPlaying())++N;
 return N;
}
int32 ADvorYardLife::CountCats() const
{
 int32 N=0;
 for(const FCat& C:Cats)if(const ADvorAnimal* Cat=C.Live.Get()){if(!Cat->IsHidden())++N;}else if(const AActor* StandIn=C.Cat.Get()){if(!StandIn->IsHidden())++N;}
 return N;
}

int32 ADvorYardLife::CountDogs() const
{
 if(const ADvorAnimal* Hound=DogLive.Get())return Hound->IsHidden()?0:1;
 const AActor* StandIn=Dog.Get();
 return StandIn&&!StandIn->IsHidden()?1:0;
}

ADvorAnimal* ADvorYardLife::FindAnimal(const FString& Label) const
{
 if(Label.Contains(TEXT("Dog")))return DogLive.Get();
 for(const FCat& C:Cats)if(const AActor* StandIn=C.Cat.Get())if(StandIn->GetActorNameOrLabel().Contains(Label))return C.Live.Get();
 return nullptr;
}

int32 ADvorYardLife::CountVisible(FName Tag) const
{
 int32 N=0;
 for(TActorIterator<AActor> It(GetWorld());It;++It)if(It->ActorHasTag(Tag)&&!It->IsHidden())++N;
 return N;
}

void ADvorYardLife::TickVoices(float Dt,const FVector& Hero)
{
 for(FVoice& V:Voices)
 {
  UAudioComponent* Voice=V.Audio.Get();if(!Voice)continue;
  const bool Muffle=V.bOutdoor&&bInside;
  const float Want=((V.bHuman&&!bCalm)?0.f:V.Vol)*(Muffle?.42f:1.f);
  V.Gain=FMath::FInterpTo(V.Gain,Want,Dt,2.2f);
  V.Cut=FMath::FInterpTo(V.Cut,(Muffle&&V.bLpf)?1150.f:20000.f,Dt,4.f);
  Voice->SetVolumeMultiplier(FMath::Max(.001f,V.Gain));
  Voice->SetLowPassFilterEnabled(V.Cut<19000.f);
  if(V.Cut<19000.f)Voice->SetLowPassFilterFrequency(V.Cut);
  if(V.bLoop)
  {
   // a loop nobody can hear does not play
   const bool Audible=V.Gain>.004f&&FVector::DistSquared(Hero,V.At)<FMath::Square(V.Inner+V.Fall+600.f);
   if(Audible&&!Voice->IsPlaying())Voice->Play();
   else if(!Audible&&Voice->IsPlaying())Voice->Stop();
  }
  else
  {
   V.Next-=Dt;
   if(V.Next<=0.f)
   {
    V.Next=FMath::FRandRange(V.EveryMin,V.EveryMax);
    if(Want>.01f)
    {
     Voice->SetSound(V.Sounds[FMath::RandRange(0,V.Sounds.Num()-1)]);
     V.Gain=Want;Voice->SetVolumeMultiplier(Want);Voice->Play();++OneShots;
    }
   }
  }
 }
 // rain: one bed outside, another one heard through the windows
 if(!bRainChecked&&Clock>1.f)
 {
  bRainChecked=true;
  for(TActorIterator<ADvorRain> It(GetWorld());It;++It){bRain=!It->IsHidden();break;}
  if(bRain)
  {
   RainOut=DvorAudio::Make(this,Keep(TEXT("S37_RainOut")),GetActorLocation(),.001f,0.f,0.f,true);
   RainIn=DvorAudio::Make(this,Keep(TEXT("S37_RainIn")),GetActorLocation(),.001f,0.f,0.f,true);
  }
 }
 if(RainOut&&RainIn)
 {
  RainGainOut=FMath::FInterpTo(RainGainOut,bInside?0.f:.5f,Dt,2.f);RainGainIn=FMath::FInterpTo(RainGainIn,bInside?.38f:0.f,Dt,2.f);
  RainOut->SetVolumeMultiplier(FMath::Max(.001f,RainGainOut));RainIn->SetVolumeMultiplier(FMath::Max(.001f,RainGainIn));
 }
}

void ADvorYardLife::TickLights(float Dt)
{
 for(FGlow& G:Glows)if(UMaterialInstanceDynamic* Mid=G.Mid.Get())
 {
  const float T=Clock+G.Phase;
  const float SceneCut=FMath::Frac(T*.37f)<.04f?.55f:1.f;   // a cut to a dark scene now and then
  const float K=FMath::Clamp(.78f+.3f*FMath::PerlinNoise1D(T*2.3f)+.12f*FMath::PerlinNoise1D(T*9.1f),.35f,1.25f)*SceneCut;
  if(!G.Scalar.IsNone())Mid->SetScalarParameterValue(G.Scalar,G.Base*K);
  else Mid->SetVectorParameterValue(G.Vector,G.BaseColor*K);
 }
 if(ULightComponent* Light=Lamp.Get())
 {
  // a street lamp with a bad contact: fine for a few seconds, then it stutters
  LampNext-=Dt;
  if(LampBad<=0.f&&LampNext<=0.f)
  {
   LampBad=FMath::FRandRange(.35f,1.3f);LampNext=FMath::FRandRange(3.5f,10.f);++LampDrops;
   OneShot(TEXT("S37_LampTick"),LampAt,.5f,150.f,1400.f,FMath::FRandRange(.9f,1.15f));
  }
  float K=1.f;
  if(LampBad>0.f){LampBad-=Dt;K=FMath::Frac(Clock*23.f+FMath::Sin(Clock*7.f))<.45f?.12f:.85f;}
  Light->SetIntensity(LampBase*K);
  if(!LampAudio)LampAudio=DvorAudio::Make(this,Keep(TEXT("S37_LampBuzz")),LampAt,.3f,180.f,1500.f,true);
  else LampAudio->SetVolumeMultiplier(bInside?.08f:(LampBad>0.f?.45f:.3f));
 }
 for(FSway& S:Sways)if(AActor* Cloth=S.Cloth.Get())
 {
  const float Ang=FMath::DegreesToRadians(4.5f*FMath::Sin(Clock*1.15f+S.Phase)+2.f*FMath::Sin(Clock*2.6f+S.Phase*1.7f));
  const FQuat Turn(S.Axis,Ang);
  Cloth->SetActorLocationAndRotation(S.Pivot+Turn.RotateVector(S.Home-S.Pivot),Turn*S.HomeQ);
 }
 if(AActor* Man=Smoker.Get())
 {
  // somebody smokes on a far balcony: all you see is the ember - it flares when he drags
  const bool Show=bCalm&&!Man->IsHidden();
  if(Show&&!Ember)
  {
   Ember=NewObject<UStaticMeshComponent>(this);Ember->SetupAttachment(RootComponent);Ember->SetUsingAbsoluteLocation(true);Ember->SetUsingAbsoluteScale(true);
   Ember->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")));
   Ember->SetCollisionEnabled(ECollisionEnabled::NoCollision);Ember->SetCastShadow(false);Ember->SetWorldScale3D(FVector(.035f));
   if(auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/Materials/Instances/MI_Col_CigPaper.MI_Col_CigPaper")))
   {
    EmberMid=UMaterialInstanceDynamic::Create(Base,this);
    EmberMid->SetVectorParameterValue(TEXT("Tint"),FLinearColor(1.f,.45f,.12f));EmberMid->SetVectorParameterValue(TEXT("EmissiveColor"),FLinearColor(1.f,.36f,.08f));
    EmberMid->SetScalarParameterValue(TEXT("EmissiveMask"),1.f);Ember->SetMaterial(0,EmberMid);
   }
   Ember->RegisterComponent();
   EmberLight=NewObject<UPointLightComponent>(this);EmberLight->SetupAttachment(RootComponent);EmberLight->SetUsingAbsoluteLocation(true);
   EmberLight->SetIntensityUnits(ELightUnits::Candelas);EmberLight->SetLightColor(FLinearColor(1.f,.42f,.12f));EmberLight->SetAttenuationRadius(140.f);
   EmberLight->SetCastShadows(false);EmberLight->SetIntensity(0.f);EmberLight->RegisterComponent();
  }
  if(Ember)
  {
   Ember->SetVisibility(Show);EmberLight->SetVisibility(Show);
   const float Cycle=FMath::Fmod(Clock+2.f,7.5f),Drag=Cycle<1.4f?FMath::Sin(PI*Cycle/1.4f):0.f;
   // the hand comes up to the mouth for the drag and hangs at the chest between drags (the model faces its +Y)
   const FVector At=Man->GetActorLocation()+Man->GetActorRightVector()*15.f+Man->GetActorForwardVector()*-9.f*(1.f-Drag)+FVector(0.f,0.f,FMath::Lerp(126.f,160.f,Drag));
   Ember->SetWorldLocation(At);EmberLight->SetWorldLocation(At+Man->GetActorRightVector()*4.f);
   if(EmberMid)EmberMid->SetScalarParameterValue(TEXT("EmissiveStrength"),30.f+150.f*Drag);
   EmberLight->SetIntensity(.3f+2.2f*Drag);
  }
 }
}

void ADvorYardLife::TickAnimals(float Dt,const FVector& Hero,float HeroSpeed)
{
 // ---- crows: one bird notices the hero and the whole group is off
 TSet<int32> Scared,Sounded;
 for(const FCrow& C:Crows)if(C.FlyT<0.f)if(const AActor* Bird=C.Bird.Get())if(!Bird->IsHidden())
 {
  const float Dist=FVector::Dist(Bird->GetActorLocation(),Hero);
  if(Dist<430.f||(Dist<680.f&&HeroSpeed>280.f))Scared.Add(C.Grp);
 }
 for(FCrow& C:Crows)
 {
  AActor* Bird=C.Bird.Get();if(!Bird||Bird->IsHidden())continue;
  if(C.FlyT<0.f&&Scared.Contains(C.Grp))
  {
   FVector Away=(Bird->GetActorLocation()-Hero).GetSafeNormal2D();if(Away.IsNearlyZero())Away=FVector(0,1,0);
   Away=Away.RotateAngleAxis(FMath::FRandRange(-40.f,40.f),FVector::UpVector);
   C.Vel=Away*FMath::FRandRange(380.f,520.f)+FVector(0.f,0.f,FMath::FRandRange(260.f,380.f));
   C.FlyT=0.f;C.Delay=FMath::FRandRange(0.f,.45f);++CrowsFlown;
   if(!Sounded.Contains(C.Grp))
   {
    Sounded.Add(C.Grp);
    OneShot(TEXT("S37_CrowFlap"),Bird->GetActorLocation(),.8f,300.f,4000.f);
    OneShot(FMath::RandBool()?TEXT("S37_CrowCaw1"):TEXT("S37_CrowCaw3"),Bird->GetActorLocation(),.8f,350.f,6000.f,FMath::FRandRange(.94f,1.06f));
   }
  }
  if(C.FlyT>=0.f)
  {
   C.FlyT+=Dt;const float T=C.FlyT-C.Delay;if(T<0.f)continue;
   C.Vel.Z=FMath::Max(120.,C.Vel.Z-70.*Dt);
   // no wings to flap on a static bird: it rocks and bobs with every beat instead
   Bird->SetActorLocationAndRotation(Bird->GetActorLocation()+C.Vel*Dt+FVector(0.f,0.f,60.f*FMath::Cos(T*21.f)*Dt),
    FRotator(0.f,float(C.Vel.Rotation().Yaw)-90.f,30.f*FMath::Sin(T*21.f)));
   if(T>5.5f)YlHide(Bird);
  }
  else if(C.HopT>0.f)
  {
   C.HopT-=Dt;
   Bird->SetActorLocation(C.Home+FVector(0.f,0.f,6.f*FMath::Sin(PI*FMath::Clamp(1.f-C.HopT/.5f,0.f,1.f))));
  }
 }
 CrowIdleT-=Dt;
 if(CrowIdleT<=0.f&&Crows.Num()>0)
 {
  // a caw from somewhere and a little hop: they are alive, not painted on
  CrowIdleT=FMath::FRandRange(14.f,34.f);
  FCrow& C=Crows[FMath::RandRange(0,Crows.Num()-1)];
  if(AActor* Bird=C.Bird.Get())if(!Bird->IsHidden()&&C.FlyT<0.f)
  {
   OneShot(FMath::RandBool()?TEXT("S37_CrowCaw1"):TEXT("S37_CrowCaw2"),Bird->GetActorLocation(),.5f,300.f,5000.f,FMath::FRandRange(.92f,1.08f));
   C.HopT=.5f;Bird->SetActorRotation(C.HomeRot+FRotator(0.f,FMath::FRandRange(-50.f,50.f),0.f));
  }
 }
 // ---- cats and the dog: living animals in place of the static models (stage 37b)
 CatsFled=0;Pets=0;CatWalked=0.f;CatLegTurn=0.f;AnimalLook=0.f;
 for(FCat& C:Cats)if(ADvorAnimal* Cat=C.Live.Get())
 {
  Cat->bHeroInside=bInside;
  CatsFled+=Cat->WalkAways;Pets+=Cat->PetCount;CatWalked+=Cat->GaitTravel;
  CatLegTurn=FMath::Max(CatLegTurn,Cat->MaxLegTurn);AnimalLook=FMath::Max(AnimalLook,Cat->MaxLook);
 }
 if(ADvorAnimal* Hound=DogLive.Get())
 {
  Hound->bHeroInside=bInside;
  DogBarks=Hound->Barks;Pets+=Hound->PetCount;AnimalLook=FMath::Max(AnimalLook,Hound->MaxLook);
 }
}

void ADvorYardLife::StartDrive(const TArray<TPair<int32,FVector>>& Pts,float Speed)
{
 UWorld* World=GetWorld();if(!World||Pts.Num()<2)return;
 const FTransform Xf(FRotator::ZeroRotator,Pts[0].Value);
 ADvorTrafficCar* Car=World->SpawnActorDeferred<ADvorTrafficCar>(ADvorTrafficCar::StaticClass(),Xf,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
 if(!Car)return;
 float Length=0.f;
 for(int32 I=0;I<Pts.Num();++I){Car->PathPoints.Add(Pts[I].Value);if(I>0)Length+=float(FVector::Dist2D(Pts[I-1].Value,Pts[I].Value));}
 Car->MaxSpeed=Speed;Car->Tags.AddUnique(TEXT("S37Owned"));
 UGameplayStatics::FinishSpawningActor(Car,Xf);
 FDrive D;D.Car=Car;D.Length=Length;
 D.Sound=DvorAudio::Make(this,Keep(TEXT("S37_CarLoop")),Pts[0].Value,.7f,350.f,3800.f,true);
 Drives.Add(D);++CarsSpawned;
 UE_LOG(LogTemp,Display,TEXT("DVOR_YARD car starts points=%d length=%.0f speed=%.0f"),Pts.Num(),Length,Speed);
}

void ADvorYardLife::TickFar(float Dt,const FVector& Hero)
{
 const UDvorPrologue* Story=UDvorPrologue::Get(this);
 const bool PreShop=bCalm&&Story&&Story->Order()>=UDvorPrologue::OrderOf(EDvorPrologue::Kitchen)&&Story->Order()<UDvorPrologue::OrderOf(EDvorPrologue::Shopping);
 const bool InYard=!bInside&&Hero.Z<300.f;
 // a car comes through the yard a few seconds after the hero walks out of the entrance
 if(PreShop&&InYard&&!bDriveA&&PathA.Num()>=2)
 {
  if(DriveAT<0.f)DriveAT=4.f;
  DriveAT-=Dt;
  if(DriveAT<=0.f){bDriveA=true;StartDrive(PathA,470.f);}
 }
 // another one pulls away from the kerb by the shop
 if(PreShop&&InYard&&!bDriveB&&PathB.Num()>=2&&Hero.X<-3300.f){bDriveB=true;StartDrive(PathB,420.f);}
 for(int32 I=Drives.Num()-1;I>=0;--I)
 {
  FDrive& D=Drives[I];ADvorTrafficCar* Car=D.Car.Get();
  if(!Car){Drives.RemoveAt(I);continue;}
  if(UAudioComponent* Engine=D.Sound.Get())
  {
   Engine->SetWorldLocation(Car->GetActorLocation());Engine->SetPitchMultiplier(.75f+Car->GetSpeed()/900.f);Engine->SetVolumeMultiplier(bInside?.25f:.7f);
  }
  if(Car->GetTravelled()>=D.Length-220.f||!bCalm)
  {
   if(UAudioComponent* Engine=D.Sound.Get())Engine->DestroyComponent();
   Car->Destroy();++CarsDone;Drives.RemoveAt(I);
  }
 }
 // somebody walks off along the next house and disappears in an entrance: people exist, just not here
 if(PreShop&&InYard&&!bFigure&&FigurePts.Num()>=2&&Hero.X<-1500.f&&Hero.Y<-3900.f)
 {
  bFigure=true;
  ADvorPedestrian* Source=nullptr;
  for(TActorIterator<ADvorPedestrian> It(GetWorld());It;++It)if(It->ActorHasTag(TEXT("S29Civilian"))){Source=*It;break;}
  if(Source)
  {
   // one of the hidden neighbours of stage 29 lends the look (mesh, clips, materials)
   FActorSpawnParameters Params;Params.Template=Source;Params.bDeferConstruction=true;Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
   const FTransform Xf(FRotator::ZeroRotator,FigurePts[0].Value+FVector(0.f,0.f,90.f));
   if(ADvorPedestrian* Walker=GetWorld()->SpawnActor<ADvorPedestrian>(Source->GetClass(),Xf,Params))
   {
    Walker->Tags.Remove(TEXT("S29Owned"));Walker->Tags.Remove(TEXT("S29Civilian"));Walker->Tags.AddUnique(TEXT("S37Owned"));Walker->Tags.AddUnique(TEXT("S37Walker"));
    Walker->PatrolPoints.Reset();for(const TPair<int32,FVector>& Pt:FigurePts)Walker->PatrolPoints.Add(Pt.Value);
    Walker->bLoop=false;Walker->WalkSpeed=165.f;Walker->PauseMin=0.f;Walker->PauseMax=0.f;
    UGameplayStatics::FinishSpawningActor(Walker,Xf);
    Walker->SetActorHiddenInGame(false);Walker->SetActorEnableCollision(true);Walker->SetActorTickEnabled(true);
    Figure=Walker;++FiguresSpawned;
    UE_LOG(LogTemp,Display,TEXT("DVOR_YARD figure walks off from %s"),*FigurePts[0].Value.ToString());
   }
  }
 }
 if(AActor* Walker=Figure.Get())
 {
  const FVector End=FigurePts.Last().Value;
  if(FVector::Dist2D(Walker->GetActorLocation(),End)<70.f||!bCalm)
  {
   if(bCalm)OneShot(TEXT("S37_DoorSlamFar"),End,.75f,300.f,4500.f);
   Walker->Destroy();++FiguresDone;
  }
 }
}

void ADvorYardLife::StartAlarm(float Delay)
{
 if(AlarmState!=0||!AlarmCar.IsValid()||!bCalm)return;
 AlarmState=1;AlarmT=-FMath::Max(0.f,Delay);
}

void ADvorYardLife::TickAlarm(float Dt)
{
 if(AlarmState==0||AlarmState==5)return;
 AActor* Car=AlarmCar.Get();
 if(!Car||!bCalm){if(AlarmAudio)AlarmAudio->Stop();for(auto& Light:AlarmLights)if(Light)Light->SetIntensity(0.f);AlarmState=5;return;}
 AlarmT+=Dt;
 FVector Origin,Extent;Car->GetActorBounds(true,Origin,Extent);
 if(AlarmState==1&&AlarmT>=0.f)
 {
  // it goes off: the siren and the blinkers
  AlarmState=2;AlarmT=0.f;
  if(!AlarmAudio)AlarmAudio=DvorAudio::Make(this,Keep(TEXT("S37_CarAlarm")),Origin,1.f,500.f,9000.f,false);
  if(AlarmAudio){AlarmAudio->SetVolumeMultiplier(bInside?.45f:1.f);AlarmAudio->Play();}
  const FVector Long=Extent.X>=Extent.Y?FVector(Extent.X+8.,0.,0.):FVector(0.,Extent.Y+8.,0.);
  for(int32 I=0;I<2;++I)if(!AlarmLights[I])
  {
   UPointLightComponent* Light=NewObject<UPointLightComponent>(this);Light->SetupAttachment(RootComponent);Light->SetUsingAbsoluteLocation(true);
   Light->SetIntensityUnits(ELightUnits::Candelas);Light->SetLightColor(FLinearColor(1.f,.5f,.08f));Light->SetAttenuationRadius(750.f);
   Light->SetCastShadows(false);Light->SetIntensity(0.f);Light->RegisterComponent();
   Light->SetWorldLocation(Origin+(I==0?Long:-Long)+FVector(0.f,0.f,-Extent.Z*.2f));
   AlarmLights[I]=Light;
  }
  // every dog around answers
  for(FVoice& V:Voices)if(V.Name.Contains(TEXT("DogBark")))V.Next=FMath::Min(V.Next,1.2f);
  UE_LOG(LogTemp,Display,TEXT("DVOR_YARD alarm goes off at %s"),*Origin.ToString());
 }
 if(AlarmState>=2)
 {
  const bool Blink=FMath::Frac(AlarmT/.7f)<.5f;
  for(auto& Light:AlarmLights)if(Light)Light->SetIntensity(Blink?55.f:0.f);
  if(AlarmAudio)AlarmAudio->SetVolumeMultiplier(bInside?.45f:1.f);
  const FVector YellAt=bYell?AlarmYellAt:Origin+FVector(0.f,-900.f,800.f);
  if(AlarmState==2&&AlarmT>AlarmSeconds*.33f){AlarmState=3;OneShot(TEXT("S37_AlarmYell1"),YellAt,1.f,450.f,6500.f);}
  if(AlarmState==3&&AlarmT>AlarmSeconds*.68f){AlarmState=4;OneShot(TEXT("S37_AlarmYell2"),YellAt,1.f,450.f,6500.f);}
  if(AlarmState==4&&AlarmT>AlarmSeconds)
  {
   AlarmState=5;++AlarmsDone;
   if(AlarmAudio)AlarmAudio->Stop();
   for(auto& Light:AlarmLights)if(Light)Light->SetIntensity(0.f);
   OneShot(TEXT("S37_AlarmChirp"),Origin,.9f,400.f,7000.f);
   if(UDvorPrologue* Story=UDvorPrologue::Get(this))Story->Queue(TEXT("Серёга"),TEXT("Каждый вечер. Как по расписанию."),3.4f);
   UE_LOG(LogTemp,Display,TEXT("DVOR_YARD alarm is off"));
  }
 }
}

void ADvorYardLife::EndCalm()
{
 // the peaceful chapter is over: no animals, nobody far away, no evening routine
 for(FCrow& C:Crows)YlHide(C.Bird.Get());
 for(FCat& C:Cats){YlHide(C.Cat.Get());if(ADvorAnimal* Cat=C.Live.Get())Cat->EndCalm();}
 YlHide(Dog.Get());YlHide(Smoker.Get());
 if(ADvorAnimal* Hound=DogLive.Get())Hound->EndCalm();
 if(Ember)Ember->SetVisibility(false);
 if(EmberLight)EmberLight->SetVisibility(false);
 UE_LOG(LogTemp,Display,TEXT("DVOR_YARD peaceful life ends (crows=%d cats=%d)"),Crows.Num(),Cats.Num());
}

void ADvorYardLife::Tick(float Dt)
{
 Super::Tick(Dt);Clock+=Dt;
 ADvorCharacter* Hero=Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(this,0));if(!Hero)return;
 const UDvorPrologue* Story=Hero->Prologue;
 bCalm=Story&&Story->Enabled&&Story->Order()<UDvorPrologue::OrderOf(EDvorPrologue::Loading);
 // the levels stream in: look for the tagged things a few times at the start
 ScanT-=Dt;
 if(ScanT<=0.f&&Scans<4){ScanT=Scans==0?.6f:2.5f;Scan();}
 const FVector At=Hero->GetActorLocation();
 bInside=At.Y<YlHouseWallY-3.f||(Hero->Shopping&&Hero->Shopping->bInside);
 if(bWasCalm&&!bCalm)EndCalm();
 bWasCalm=bCalm;
 TickVoices(Dt,At);
 TickLights(Dt);
 if(bCalm)TickAnimals(Dt,At,float(Hero->GetVelocity().Size2D()));
 TickFar(Dt,At);
 TickAlarm(Dt);
}
