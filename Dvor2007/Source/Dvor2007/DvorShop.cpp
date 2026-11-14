#include "DvorShop.h"
#include "DvorPrologue.h"
#include "DvorCharacter.h"
#include "DvorHands.h"
#include "DvorBlendAnim.h"
#include "SashaHelloTiming.h"
#include "Components/AudioComponent.h"
#include "Sound/SoundWave.h"
#include "Sound/SoundAttenuation.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Animation/AnimSequence.h"
#include "Engine/StaticMesh.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "UObject/ConstructorHelpers.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"

namespace
{
 // Till space (SM_S30_ShopCounter shares the till transform): customer at -Y, Sasha at +Y, counter top z=93.5.
 constexpr float CounterTop=93.5f;
 const FVector ItemIn(-22.f,26.f,CounterTop);     // where the customer's product waits
 const FVector ItemLook(-8.f,40.f,104.f);         // held at chest height in front of her to read the price tag
 const FVector ItemOut(-46.f,32.f,CounterTop);    // the bag / packed side
 const FVector RestL(-30.f,40.f,CounterTop+6.f),RestR(2.f,41.f,CounterTop+6.f); // leaning on the counter
 // Number keys of the register (top surface), nearest rows to her; the last one is the total key.
 const FVector Keys[]={FVector(18.5f,36.8f,108.7f),FVector(26.9f,32.1f,109.5f),FVector(22.7f,36.8f,108.7f),FVector(31.1f,27.4f,110.3f),FVector(43.7f,32.1f,109.5f)};
 inline float Sm(float X){X=FMath::Clamp(X,0.f,1.f);return X*X*(3.f-2.f*X);}
 inline float Pulse(float T,float Start,float Peak,float End){return T<Peak?Sm((T-Start)/FMath::Max(.001f,Peak-Start)):1.f-Sm((T-Peak)/FMath::Max(.001f,End-Peak));}
}

UDvorShoppingComponent::UDvorShoppingComponent(){PrimaryComponentTick.bCanEverTick=true;}
FString UDvorShoppingComponent::Price(int32 K){return K%100?FString::Printf(TEXT("%d,%02d руб."),K/100,K%100):FString::Printf(TEXT("%d руб."),K/100);}
int32 UDvorShoppingComponent::Total() const {int32 N=0;for(ADvorShopItem* I:Basket)if(IsValid(I))N+=I->PriceKopeks;return N;}
FString UDvorShoppingComponent::Add(ADvorShopItem* I)
{
 auto* P=Cast<ADvorCharacter>(GetOwner());if(!IsValid(I)||!P||P->CombatHealth<=0||I->PriceKopeks<=0)return TEXT("shop_invalid");
 if(bCheckout)return TEXT("shop_busy");
 if(Basket.Num()>=12){P->ShowHint(TEXT("Корзина полна. Подойди к кассе."),2);return TEXT("shop_full");}
 int32 Reserved=0;for(ADvorShopItem* B:Basket)if(B==I)++Reserved;
 if(I->Stock<=Reserved){P->ShowHint(TEXT("Больше на полке нет."),2);return TEXT("shop_sold_out");}
 Basket.Add(I);P->ShowHint(I->ProductName+TEXT(" — в корзине."),2.5f);return TEXT("shop_add");
}
void UDvorShoppingComponent::RemoveLast()
{
 if(!bCheckout&&Basket.Num()){Basket.Pop();if(auto* P=Cast<ADvorCharacter>(GetOwner()))P->ShowHint(TEXT("Последний товар возвращён на полку."),2);}
}
FString UDvorShoppingComponent::Pay()
{
 auto* P=Cast<ADvorCharacter>(GetOwner());if(!P||Basket.IsEmpty())return TEXT("shop_empty");
 const int32 Cost=Total();if(Cost>Wallet)return TEXT("shop_no_money");
 TMap<ADvorShopItem*,int32> Counts;
 for(ADvorShopItem* I:Basket){if(!IsValid(I)||I->PriceKopeks<=0)return TEXT("shop_invalid");++Counts.FindOrAdd(I);}
 for(const auto& Pair:Counts)if(Pair.Key->Stock<Pair.Value)return TEXT("shop_sold_out");
 Wallet-=Cost;
 FString Detail;
 for(const auto& Pair:Counts){auto* I=Pair.Key;I->Stock-=Pair.Value;Inventory.FindOrAdd(I->ProductId)+=Pair.Value;
  if(I->ProductId==TEXT("beer")&&P->Hands)P->Hands->AddBeerBottles(Pair.Value);
  Detail+=I->ProductName+FString::Printf(TEXT(" x%d   "),Pair.Value);
 }
 ItemsBought+=Basket.Num();++Receipts;Basket.Empty();ReceiptTime=10;
 LastReceipt=FString::Printf(TEXT("Чек №%03d  •  Оплачено %s  •  Осталось %s"),Receipts,*Price(Cost),*Price(Wallet));
 if(P->Prologue&&P->Prologue->Enabled)P->Prologue->OnPurchase();else P->ShowHint(Receipts==1?TEXT("Саша: «Держи. И капюшон надень — там опять льёт».  Покупки у тебя."):TEXT("Саша: «Спасибо. Чай ещё тёплый, если не торопишься».  Покупки у тебя."),5);
 UE_LOG(LogTemp,Display,TEXT("DVOR_SHOP receipt=%d amount=%d balance=%d items=%s"),Receipts,Cost,Wallet,*Detail);
 return TEXT("shop_paid");
}
void UDvorShoppingComponent::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Fn)
{
 Super::TickComponent(Dt,Type,Fn);auto* P=Cast<ADvorCharacter>(GetOwner());if(!P)return;
 const FVector L=P->GetActorLocation();
 const bool WasInside=bInside;
 bInside=L.X<-4950&&L.X>-5940&&L.Y>-3300&&L.Y<-1700&&L.Z<400;
 if(bInside&&!WasInside){++Visits;if(P->Prologue)P->Prologue->OnShopEntry();}
 if(bInside&&!bVisited)bVisited=true;   // stage 37c: no list of keys at the door any more
 ReceiptTime=FMath::Max(0.f,ReceiptTime-Dt);
 auto* PC=Cast<APlayerController>(P->GetController());
 if(PC&&!P->IsLying()&&!P->IsInCar()&&P->CombatHealth>0){
  if(PC->WasInputKeyJustPressed(EKeys::X))RemoveLast();
  if(PC->WasInputKeyJustPressed(EKeys::H)){
   for(FName Id:{FName(TEXT("bread")),FName(TEXT("milk")),FName(TEXT("apple"))})if(Inventory.FindRef(Id)>0&&P->CombatHealth<100){--Inventory.FindOrAdd(Id);P->CombatHealth=FMath::Min(100.f,P->CombatHealth+20);P->ShowHint(TEXT("Перекусил. Полегчало."),2);break;}
  }
 }
 if(Receipts>0&&!bReturnedHome&&L.Z>680&&L.Z<950&&L.X>310&&L.X<800&&L.Y>-5075&&L.Y<-4400){bReturnedHome=true;P->ShowHint(TEXT("Покупки дома."),4);}
}

ADvorShopItem::ADvorShopItem()
{
 PrimaryActorTick.bCanEverTick=false;Selection=CreateDefaultSubobject<UBoxComponent>(TEXT("Selection"));RootComponent=Selection;
 Selection->SetBoxExtent(FVector(25,30,22));Selection->SetCollisionEnabled(ECollisionEnabled::QueryOnly);Selection->SetCollisionResponseToAllChannels(ECR_Ignore);Selection->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);Selection->SetCanEverAffectNavigation(false);Selection->SetGenerateOverlapEvents(false);
 Display=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Display"));Display->SetupAttachment(RootComponent);Display->SetCollisionEnabled(ECollisionEnabled::NoCollision);Tags.Add(TEXT("NoKnock"));
}
FString ADvorShopItem::GetPrompt() const{return Stock>0?TEXT("E — в корзину: ")+ProductName+TEXT("  /  ")+UDvorShoppingComponent::Price(PriceKopeks):ProductName+TEXT(" — закончился");}

ADvorShopTill::ADvorShopTill()
{
 PrimaryActorTick.bCanEverTick=true;Scene=CreateDefaultSubobject<USceneComponent>(TEXT("Scene"));RootComponent=Scene;
 ScanProduct=CreateDefaultSubobject<USceneComponent>(TEXT("ScanProduct"));ScanProduct->SetupAttachment(Scene);
 Selection=CreateDefaultSubobject<UBoxComponent>(TEXT("Selection"));Selection->SetupAttachment(Scene);Selection->SetRelativeLocation(FVector(0,0,115));Selection->SetBoxExtent(FVector(65,65,50));Selection->SetCollisionEnabled(ECollisionEnabled::QueryOnly);Selection->SetCollisionResponseToAllChannels(ECR_Ignore);Selection->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);Selection->SetCanEverAffectNavigation(false);Selection->SetGenerateOverlapEvents(false);
 Cashier=CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Cashier"));Cashier->SetupAttachment(Scene);Cashier->SetRelativeLocation(FVector(0,110,0));Cashier->SetCollisionEnabled(ECollisionEnabled::NoCollision);Cashier->SetAnimationMode(EAnimationMode::AnimationSingleNode);Cashier->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
 SashaVoice=CreateDefaultSubobject<UAudioComponent>(TEXT("SashaVoice"));SashaVoice->SetupAttachment(Cashier,TEXT("Head"));SashaVoice->bAutoActivate=false;SashaVoice->bAutoDestroy=false;
 SashaVoice->bOverrideAttenuation=true;SashaVoice->AttenuationOverrides.bAttenuate=true;SashaVoice->AttenuationOverrides.bSpatialize=true;
 SashaVoice->AttenuationOverrides.AttenuationShapeExtents=FVector(850.f);SashaVoice->AttenuationOverrides.FalloffDistance=1500.f;
 SashaVoice->AttenuationOverrides.bEnableOcclusion=true;SashaVoice->AttenuationOverrides.OcclusionLowPassFilterFrequency=1800.f;SashaVoice->AttenuationOverrides.OcclusionVolumeAttenuation=.6f;
 SashaVoice->VolumeMultiplier=1.25f;SashaVoice->bIsUISound=false;
 CustomerDisplay=CreateDefaultSubobject<UTextRenderComponent>(TEXT("CustomerDisplay"));CustomerDisplay->SetupAttachment(Scene);CustomerDisplay->SetRelativeLocation(FVector(95,-30,132));CustomerDisplay->SetRelativeRotation(FRotator(0,-90,0));CustomerDisplay->SetWorldSize(3.8f);CustomerDisplay->SetHorizontalAlignment(EHTA_Center);CustomerDisplay->SetTextRenderColor(FColor(110,235,160));CustomerDisplay->SetText(FText::FromString(TEXT("0.00")));Tags.Add(TEXT("NoKnock"));
}
void ADvorShopTill::BeginPlay()
{
 Super::BeginPlay();Cashier->SetAnimInstanceClass(UDvorBlendAnim::StaticClass());
 if(!Greeting&&Cashier->GetBoneIndex(TEXT("LeftHand"))!=INDEX_NONE)
  Greeting=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Dvor2007/Characters/Sasha/A_Sasha_Wave_One_Hand.A_Sasha_Wave_One_Hand"));
 if(!ScanBody&&Cashier->GetBoneIndex(TEXT("LeftHand"))!=INDEX_NONE)
  ScanBody=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Dvor2007/Characters/Sasha/A_Sasha_Idle.A_Sasha_Idle"));
 if(!HelloVoice)HelloVoice=LoadObject<USoundWave>(nullptr,TEXT("/Game/Dvor2007/Voice/Sasha/SW_Sasha_Hello.SW_Sasha_Hello"));
 if(!HelloBody)HelloBody=LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Dvor2007/Characters/Sasha31/A_Sasha_HelloBody31.A_Sasha_HelloBody31"));
 SashaVoice->OnAudioPlaybackPercent.AddDynamic(this,&ADvorShopTill::GreetingPlayback);
 SashaVoice->OnAudioFinished.AddDynamic(this,&ADvorShopTill::GreetingFinished);
 PlayCashier(Idle);
}
float ADvorShopTill::StartVoicedGreeting()
{
 if(GreetingPlays>0)return 0.f;
 ++GreetingPlays;GreetingLeft=0.f;VoiceTime=0.f;AudioTime=0.f;VoiceRelease=0.f;bAudioClock=false;bVoicePose=true;bVoicing=true;
 VoiceDuration=HelloVoice?HelloVoice->GetDuration():SashaHello31::Duration;
 PlayCashier(HelloBody?HelloBody.Get():Idle.Get(),false,1.f,true);
 if(HelloVoice){SashaVoice->SetSound(HelloVoice);SashaVoice->Play();}
 UE_LOG(LogTemp,Display,TEXT("DVOR_SASHA voice_start plays=%d duration=%.4f sound=%s morphs=%d"),GreetingPlays,VoiceDuration,*GetNameSafe(HelloVoice),Cashier->GetSkeletalMeshAsset()?Cashier->GetSkeletalMeshAsset()->GetMorphTargets().Num():0);
 return VoiceDuration;
}
void ADvorShopTill::GreetingPlayback(const USoundWave* Wave,const float Percent)
{
 if(bVoicing&&Wave==HelloVoice){AudioTime=FMath::Clamp(Percent,0.f,1.f)*VoiceDuration;bAudioClock=true;}
}
void ADvorShopTill::GreetingFinished()
{
 if(!bVoicing)return;
 bVoicing=false;VoiceTime=VoiceDuration;VoiceRelease=0.f;++GreetingFinishes;
 UE_LOG(LogTemp,Display,TEXT("DVOR_SASHA voice_end finishes=%d clock=audio max_mouth=%.3f"),GreetingFinishes,MaxMouthOpen);
}
void ADvorShopTill::UpdateVoice(float Dt)
{
 if(!bVoicePose)return;
 if(bVoicing){
  VoiceTime=bAudioClock?AudioTime:VoiceTime+Dt;bAudioClock=false;
  // Missing audio/device fallback still releases the face. Normal completion comes from the audio callback.
  if(VoiceTime>VoiceDuration+.5f){bVoicing=false;VoiceRelease=0.f;UE_LOG(LogTemp,Warning,TEXT("DVOR_SASHA voice fallback finish"));}
 }else{VoiceRelease+=Dt;VoiceTime=VoiceDuration+VoiceRelease;}
 const float T=VoiceTime,Release=1.f-Sm(VoiceRelease/.35f);
 const float E=bVoicing?SashaHello31::Envelope(T):0.f;
 const float Round=Pulse(T,.02f,.16f,.35f)+Pulse(T,1.83f,1.95f,2.10f)+Pulse(T,2.18f,2.38f,2.62f)+Pulse(T,3.91f,4.03f,4.28f)+Pulse(T,4.30f,4.40f,4.55f);
 const float Wide=Pulse(T,.48f,.77f,1.01f)+Pulse(T,3.08f,3.20f,3.36f)+Pulse(T,4.74f,4.93f,5.13f);
 const float Blink=FMath::Max3(Pulse(T,1.13f,1.22f,1.34f),Pulse(T,2.83f,2.92f,3.04f),Pulse(T,5.04f,5.13f,5.25f));
 const auto Shape=[&](FName Name,float Target){const float V=FMath::FInterpTo(Cashier->GetMorphTarget(Name),Target*Release,Dt,32.f);Cashier->SetMorphTarget(Name,V);return V;};
 const float Mouth=Shape(TEXT("SpeechOpen"),E*.72f);MaxMouthOpen=FMath::Max(MaxMouthOpen,Mouth);
 Shape(TEXT("SpeechRound"),FMath::Min(1.f,Round)*E*.8f);Shape(TEXT("SpeechWide"),FMath::Min(1.f,Wide)*E*.7f);
 Shape(TEXT("Smile"),.65f*Pulse(T,0.f,.48f,1.6f)+.22f*Pulse(T,4.7f,5.3f,5.7f));
 Shape(TEXT("BrowRaise"),.45f*Pulse(T,0.f,.25f,1.05f)+.70f*Pulse(T,1.36f,2.1f,2.85f));
 Shape(TEXT("BrowWorry"),.65f*Pulse(T,2.95f,3.33f,4.8f));Shape(TEXT("Blink"),Blink);
 if(!bVoicing&&VoiceRelease>.38f){bVoicePose=false;for(FName N:{FName(TEXT("SpeechOpen")),FName(TEXT("SpeechRound")),FName(TEXT("SpeechWide")),FName(TEXT("Smile")),FName(TEXT("BrowRaise")),FName(TEXT("BrowWorry")),FName(TEXT("Blink"))})Cashier->SetMorphTarget(N,0.f);if(ScanLeft<=0.f)PlayCashier(Idle);}
}
void ADvorShopTill::PlayCashier(UAnimSequence* Clip,bool Loop,float Rate,bool Restart)
{
 if(auto* A=Cast<UDvorBlendAnim>(Cashier->GetAnimInstance()))A->PlayClip(Clip,Loop,Rate,.3f,Restart);
}
void ADvorShopTill::UpdateGreeting(float Dt)
{
 if(GreetingLeft>0){GreetingLeft-=Dt;if(GreetingLeft<=0)PlayCashier(Idle);}
 auto* P=Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(this,0));
 if(!P||!P->Shopping||P->CombatHealth<=0||P->IsInCar())return;
 auto* S=P->Shopping.Get();
 // The story queue starts voice/pose together at the doorway. Approaching the till must not replay a wave.
 if(P->Prologue&&P->Prologue->Enabled){if(S->bInside&&!P->Prologue->bGreeted)P->Prologue->OnSashaGreeting();return;}
 if(!S->bInside||S->Visits==GreetedVisit||FVector::Dist2D(P->GetActorLocation(),GetActorLocation())>280)return;
 GreetedVisit=S->Visits;
 if(GreetedVisit<=1){StartVoicedGreeting();P->ShowHint(TEXT("Саша: «О, привет! Там что, дождь? Блин, а я зонт дома забыла…»"),VoiceDuration+.4f);return;}
 if(Greeting){PlayCashier(Greeting,false,1.f,true);GreetingLeft=Greeting->GetPlayLength();}
 if(P->Prologue&&P->Prologue->Enabled)P->Prologue->OnSashaGreeting();else P->ShowHint(GreetedVisit<=1?TEXT("Саша: «Привет. Ты с улицы или прямо из лужи?»"):TEXT("Саша: «О, опять ты. Ну как там — дождь передумал?»"),5);
 UE_LOG(LogTemp,Display,TEXT("DVOR_SHOP Sasha greeting visit=%d"),GreetedVisit);
}
void ADvorShopTill::UpdateCashierHands(float Dt,float T,bool bScanning)
{
 auto* A=Cast<UDvorBlendAnim>(Cashier->GetAnimInstance());
 if(!A||Cashier->GetBoneIndex(TEXT("LeftHand"))==INDEX_NONE||Cashier->GetBoneIndex(TEXT("RightHand"))==INDEX_NONE)return;
 const bool Waving=GreetingLeft>0.f;
 HandAlphaL=FMath::FInterpTo(HandAlphaL,(bScanning||bVoicePose)?1.f:.85f,Dt,bScanning?8.f:3.f);
 HandAlphaR=FMath::FInterpTo(HandAlphaR,(bScanning||bVoicePose)?1.f:(Waving?0.f:.85f),Dt,bScanning?8.f:(Waving?10.f:3.f));
 // Wrist targets: the product is held from above (wrist 7 cm behind the palm, above the item's middle).
 const float Grip=FMath::Clamp(PreviewHeight*.55f,5.f,12.f);
 const auto Wrist=[&](const FVector& Item){return Item+FVector(0,7,Grip);};
 const float Breath=FMath::Sin(GetWorld()->GetTimeSeconds()*1.7f)*.6f;
 FVector L=RestL+FVector(0,0,Breath),R=RestR+FVector(0,0,Breath*.8f);
 if(bScanning)
 {
  const FVector In=Wrist(ItemIn),Look=Wrist(ItemLook),Out=Wrist(ItemOut);
  if(T<.20f)L=FMath::Lerp(RestL,In+FVector(0,0,6),Sm(T/.15f));
  else if(T<.26f)L=FMath::Lerp(In+FVector(0,0,6),In,Sm((T-.20f)/.03f)); // settles on the product, fingers close
  else if(T<.42f){const float U=Sm((T-.26f)/.16f);L=FMath::Lerp(In,Look,U)+FVector(0,0,7.f*FMath::Sin(U*PI));}
  else if(T<.70f){const float W=(T-.42f)*6.f;L=Look+FVector(FMath::Sin(W*4.f)*1.2f,0,FMath::Sin(W*2.6f)*.8f);} // turns it to read the tag
  else if(T<.86f){const float U=Sm((T-.70f)/.16f);L=FMath::Lerp(Look,Out,U)+FVector(0,0,9.f*FMath::Sin(U*PI));}
  else L=FMath::Lerp(Out+FVector(0,0,4),RestL,Sm((T-.86f)/.14f));
  // Right hand rings the price while the left one holds the product up: four keys, then the total.
  R=RestR;
  const float K=(T-.40f)/.06f;
  if(K>-1.f&&K<5.f)
  {
   const int32 I=FMath::Clamp(FMath::FloorToInt(K),0,4);const float F=FMath::Clamp(K-I,0.f,1.f);
   const FVector Key=Keys[I]+FVector(0,11,7); // wrist behind/above the fingertip
   const FVector Hover=Key+FVector(0,0,5);
   if(K<0.f)R=FMath::Lerp(RestR,Hover,Sm(K+1.f));
   else R=FMath::Lerp(Hover,Key,FMath::Sin(F*PI));
   if(K>=0.f&&F>.5f&&KeyClick<I){KeyClick=I;if(ScannerSound&&I<4)UGameplayStatics::PlaySoundAtLocation(this,ScannerSound,GetActorTransform().TransformPosition(Keys[I]),.07f,2.2f);}
  }
  else if(K>=5.f)R=FMath::Lerp(Keys[4]+FVector(0,11,12),RestR,Sm((T-.70f)/.12f));
  if(T<.40f)KeyClick=-1;
 }
 const float V=VoiceTime,VoiceWeight=bVoicePose?1.f-Sm(VoiceRelease/.35f):0.f;
 const float Hello=Pulse(V,.06f,.45f,1.36f)*VoiceWeight;
 const float Forgot=Pulse(V,2.98f,3.65f,5.38f)*VoiceWeight;
 if(VoiceWeight>0.f&&!bScanning){
  // Small greeting from the wrist, then an open palm when she remembers the umbrella; counter hand stays planted.
  const FVector Greet(17.f+FMath::Sin(V*9.f)*2.2f,53.f,137.f);
  R=FMath::Lerp(R,Greet,Hello);R=FMath::Lerp(R,FVector(15.f,42.f,116.f),Forgot*.85f);
 }
 const FTransform C=Cashier->GetComponentTransform(),Till=GetActorTransform();
 const auto CS=[&](const FVector& Local){return C.InverseTransformPosition(Till.TransformPosition(Local));};
 const auto CSDir=[&](const FVector& Local){return C.InverseTransformVectorNoScale(Till.TransformVectorNoScale(Local.GetSafeNormal()));};
 const FVector PoleL=CS(FVector(-62,80,92)),PoleR=CS(FVector(44,80,92));
 // Fingers: flat and forward on the counter, forward-down over the product and the keys.
 const FVector AimFlat=CSDir(FVector(0,-1,-.25f)),AimDown=CSDir(FVector(0,-.6f,-.8f));
 const bool Holding=bScanning&&T>=.20f&&T<.86f,Typing=bScanning&&T>=.36f&&T<.80f;
 // Eyes: the product while she holds it, the keys while she rings it, otherwise the customer when he is near.
 FVector Look=FVector::ZeroVector;float LookW=0.f;
 if(bScanning&&T>=.36f&&T<.80f){Look=CS(T<.58f?ItemLook+FVector(0,0,8):Keys[2]);LookW=.85f;}
 else if(bScanning&&T<.36f){Look=CS(ItemIn+FVector(0,0,10));LookW=.7f;}
 else if(auto* Pl=UGameplayStatics::GetPlayerPawn(this,0))if(FVector::Dist(Pl->GetActorLocation(),GetActorLocation())<450.f)
 {Look=C.InverseTransformPosition(Pl->GetActorLocation()+FVector(0,0,60));LookW=.6f;}
 if(VoiceWeight>0.f&&!bScanning){
  if(auto* Pl=UGameplayStatics::GetPlayerPawn(this,0)){Look=C.InverseTransformPosition(Pl->GetActorLocation()+FVector(0,0,60));LookW=.55f;}
  const float Window=Pulse(V,1.25f,2.02f,2.92f)*.36f;
  Look=FMath::Lerp(Look,CS(FVector(210,-180,160)),Window);
  const float Regret=Pulse(V,3.03f,3.36f,4.13f)*.45f;
  Look=FMath::Lerp(Look,CS(FVector(0,-50,118)),Regret);
 }
 LookBlend=FMath::FInterpTo(LookBlend,LookW,Dt,5.f);
 if(LookW>0.f)LookAt=FMath::VInterpTo(LookAt.IsNearlyZero()?Look:LookAt,Look,Dt,9.f);
 A->LookTarget=LookAt;A->LookAlpha=LookBlend;
 A->LookNeckWeight=.12f;A->LookLimitDegrees=48.f;
 A->SetHandGoal(0,CS(L),HandAlphaL,&PoleL,nullptr,Holding?&AimDown:&AimFlat);
 const FVector GreetingAim=CSDir(FVector(.22f,-.48f,.85f)),RegretAim=CSDir(FVector(.7f,-.7f,.13f));
 const FVector VoiceAim=FMath::Lerp(AimFlat,FMath::Lerp(GreetingAim,RegretAim,Forgot),FMath::Max(Hello,Forgot)).GetSafeNormal();
 A->SetHandGoal(1,CS(R),HandAlphaR,&PoleR,nullptr,Typing?&AimDown:(VoiceWeight>0.f?&VoiceAim:&AimFlat));
}
void ADvorShopTill::ClearProducts(){for(UStaticMeshComponent* C:PreviewParts)if(IsValid(C))C->DestroyComponent();PreviewParts.Empty();}
void ADvorShopTill::ShowProduct(const ADvorShopItem* Item)
{
 ClearProducts();if(!Item)return;PreviewHeight=Item->CheckoutHeight;FBox Bounds(ForceInit);
 for(UStaticMesh* M:Item->CheckoutMeshes)if(M)Bounds+=M->GetBoundingBox();
 if(!Bounds.IsValid||Bounds.GetSize().Z<.01f)return;
 const float Scale=Item->CheckoutHeight/Bounds.GetSize().Z;
 const FVector Origin(Bounds.GetCenter().X,Bounds.GetCenter().Y,Bounds.Min.Z);
 for(UStaticMesh* M:Item->CheckoutMeshes)if(M){
  auto* C=NewObject<UStaticMeshComponent>(this);C->SetupAttachment(ScanProduct);C->SetMobility(EComponentMobility::Movable);
  C->SetStaticMesh(M);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetCanEverAffectNavigation(false);
  C->SetRelativeScale3D(FVector(Scale));C->SetRelativeLocation(-Origin*Scale);
  if(Item->CheckoutMaterial)for(int32 I=0;I<C->GetNumMaterials();++I)C->SetMaterial(I,Item->CheckoutMaterial);
  C->RegisterComponent();PreviewParts.Add(C);
 }
}
void ADvorShopTill::EndPlay(const EEndPlayReason::Type Reason){bVoicing=false;if(SashaVoice)SashaVoice->Stop();if(auto* P=Customer.Get())if(P->Shopping)P->Shopping->bCheckout=false;Super::EndPlay(Reason);}
FString ADvorShopTill::GetPrompt(const ADvorCharacter* P) const
{
 if(IsScanning())return TEXT("Саша пробивает покупки…");
 if(IsVoicing())return FString(); // The subtitle panel already identifies the speaker; leave her face unobstructed.
 const auto* S=P?P->Shopping.Get():nullptr;
 return S&&!S->Basket.IsEmpty()?TEXT("E — оплатить ")+UDvorShoppingComponent::Price(S->Total()):TEXT("E — поговорить с Сашей. Товары — на полках.");
}
FString ADvorShopTill::Interact(ADvorCharacter* P)
{
 if(!P||!P->Shopping)return TEXT("shop_invalid");
 if(IsVoicing())return TEXT("shop_talking");
 if(IsScanning())return TEXT("shop_busy");auto* S=P->Shopping.Get();
 if(S->Basket.IsEmpty()){
  if(P->Prologue&&P->Prologue->Enabled){P->Prologue->OnSashaGreeting();if(P->Prologue->bAppointment&&!P->Prologue->HasDialogue())P->Prologue->Say(TEXT("Саша"),TEXT("Увидимся вечером. И пакет не забудь."),4.f);return TEXT("shop_empty");}
  const TCHAR* Lines[]={TEXT("Саша: «Если погреться — можно и без покупки. Только дверь прикрой»."),TEXT("Саша: «Это не список должников. Афишу рисую. Группа пока ещё без названия»."),TEXT("Саша: «На диске третий трек послушай. Секунд двадцать потерпи — дальше хороший»."),TEXT("Саша: «Чай налить? Сахар в банке из-под кофе. Да, у нас всё сложно»." )};
  P->ShowHint(Lines[ConversationIndex++%UE_ARRAY_COUNT(Lines)],6);return TEXT("shop_empty");
 }
 if(S->Total()>S->Wallet){P->ShowHint(TEXT("Не хватает денег."),3);return TEXT("shop_no_money");}
 if(P->HeldProp||P->StrikeTime>=0||(P->Hands&&P->Hands->IsBusy())){P->ShowHint(TEXT("Освободи руки для оплаты."),2);return TEXT("shop_hands_busy");}
 Customer=P;S->bCheckout=true;GreetingLeft=0;
 // Preserve the authored hand motion. Each product gets one complete checkout cycle.
 ScanPeriod=2.6f; // one brisk cycle per product (the old 5 s clip made the checkout drag)
 ScanLeft=ScanTotal=ScanPeriod*S->Basket.Num();PreviewIndex=-1;BeepIndex=-1;
 P->ShowHint(TEXT(""),0);
 CustomerDisplay->SetText(FText::FromString(FString::Printf(TEXT("%.2f"),S->Total()/100.f)));
 if(UAnimSequence* Body=ScanBody?ScanBody.Get():Scan.Get())PlayCashier(Body,true,1.f,false);KeyClick=-1;return TEXT("shop_scan");
}
void ADvorShopTill::Tick(float Dt)
{
 Super::Tick(Dt);UpdateVoice(Dt);if(ScanLeft<=0){UpdateGreeting(Dt);UpdateCashierHands(Dt,0.f,false);return;}
 auto* P=Customer.Get();
 if(!P||P->CombatHealth<=0||P->IsInCar()||FVector::Dist2D(P->GetActorLocation(),GetActorLocation())>260){if(P&&P->Shopping){P->Shopping->bCheckout=false;P->ShowHint(TEXT("Оплата отменена. Товары остались в корзине."),3);}ScanLeft=0;Customer.Reset();ClearProducts();PlayCashier(Idle);CustomerDisplay->SetText(FText::FromString(TEXT("0.00")));return;}
 ScanLeft-=Dt;
 const float Progress=(ScanTotal-FMath::Max(0.f,ScanLeft))/ScanPeriod;
 const int32 Index=FMath::Min(FMath::FloorToInt(Progress),P->Shopping->Basket.Num()-1);
 if(Index>=0&&Index!=PreviewIndex){PreviewIndex=Index;ShowProduct(P->Shopping->Basket[Index]);}
 const float T=FMath::Clamp(Progress-Index,0.f,1.f);
 const auto Ease=[](float A){A=FMath::Clamp(A,0.f,1.f);return A*A*(3.f-2.f*A);};
 UpdateCashierHands(Dt,T,true);
 if(Cashier->GetBoneIndex(TEXT("LeftHand"))!=INDEX_NONE){
  // The product waits on the counter edge, travels in her left hand (palm ~7 cm in front of the wrist), then stands in the bag spot.
  FVector Item=ItemIn;
  if(T>=.20f&&T<.86f){
   Item=GetActorTransform().InverseTransformPosition(Cashier->GetSocketLocation(TEXT("LeftHand")))+FVector(0,-7,0);
   Item.Z=FMath::Max(CounterTop,Item.Z-FMath::Clamp(PreviewHeight*.55f,5.f,12.f));
  }else if(T>=.86f)Item=ItemOut;
  ScanProduct->SetRelativeLocation(Item);
 }else{
  const float X=T<.45f?FMath::Lerp(-65.f,18.f,Ease(T/.45f)):FMath::Lerp(18.f,105.f,Ease((T-.60f)/.40f));
  ScanProduct->SetRelativeLocation(FVector(X,6,93));
 }
 // Register: soft clicks per key (in UpdateCashierHands) and the "total" beep on the last key.
 if(T>=.66f&&BeepIndex!=Index){BeepIndex=Index;if(ScannerSound)UGameplayStatics::PlaySoundAtLocation(this,ScannerSound,GetActorTransform().TransformPosition(FVector(33,30,112)),.22f);}
 if(ScanLeft<=0){P->Shopping->bCheckout=false;P->LastInteract=P->Shopping->Pay();ClearProducts();PlayCashier(Idle);Customer.Reset();}
}
ADvorShopDoor::ADvorShopDoor()
{
 LeafSize=FVector(2,174,226);OpenSpeedDeg=100;
 static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
 for(int32 I=0;I<7;++I){auto* C=CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Frame%d"),I));C->SetupAttachment(Hinge);C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(Cube.Object);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);Frame.Add(C);}Tags.Add(TEXT("NoKnock"));
}
void ADvorShopDoor::BeginPlay()
{
 Super::BeginPlay();
 // a level-placed door keeps what the editor saved: the pull handles of the old hinged leaf go here
 if(bAutomatic)for(int32 I=5;I<Frame.Num();++I)if(Frame[I])Frame[I]->SetVisibility(false);
}
void ADvorShopDoor::Tick(float Dt)
{
 if(!bAutomatic){Super::Tick(Dt);return;}
 AActor::Tick(Dt);
 // the sensor over the doorway: anybody near the free end of the leaf (the middle of the pair) on either side
 const FVector Free=GetActorTransform().TransformPosition(FVector(0.f,LeafSize.Y,0.f));
 bool Near=false;
 for(TActorIterator<APawn> It(GetWorld());It&&!Near;++It)
 {
  const APawn* Walker=*It;
  const FVector At=Walker->GetActorLocation();
  Near=!Walker->IsHidden()&&FVector::Dist2D(At,Free)<SenseRadius&&FMath::Abs(float(At.Z-Free.Z))<260.f;
 }
 if(Near)OpenFor=HoldOpen;else OpenFor=FMath::Max(0.f,OpenFor-Dt);
 const bool Want=OpenFor>0.f;
 if(Want!=bWanted)
 {
  bWanted=Want;if(Want)++Cycles;
  if(USoundBase* Motor=LoadObject<USoundBase>(nullptr,Want?TEXT("/Game/Dvor2007/Audio/S37/S37_ShopDoorOpen.S37_ShopDoorOpen"):TEXT("/Game/Dvor2007/Audio/S37/S37_ShopDoorClose.S37_ShopDoorClose")))
   UGameplayStatics::PlaySoundAtLocation(this,Motor,Free+FVector(0.f,0.f,200.f),.5f,FMath::FRandRange(.97f,1.03f));
 }
 // a motor: it gathers speed, slows before the stop
 const float Target=Want?SlideTravel:0.f,Left=Target-Slide;
 const float Top=FMath::Min(210.f,FMath::Abs(Left)*5.f+18.f);
 Speed=FMath::FInterpTo(Speed,FMath::Sign(Left)*Top,Dt,9.f);
 if(FMath::Abs(Left)<.3f){Slide=Target;Speed=0.f;}
 else Slide=FMath::Clamp(Slide+Speed*Dt,0.f,SlideTravel);
 // towards its own hinge side: the two leaves part in the middle
 Hinge->SetRelativeLocation(FVector(0.f,-Slide,0.f));
 bOpen=Slide>SlideTravel*.5f;Current=0.f;
}
void ADvorShopDoor::OnConstruction(const FTransform& T)
{
 Super::OnConstruction(T);const float W=LeafSize.Y,H=LeafSize.Z;
 const FVector P[]={FVector(0,3,H/2),FVector(0,W-3,H/2),FVector(0,W/2,3),FVector(0,W/2,H-3),FVector(0,W/2,42),FVector(7,W-17,105),FVector(-7,W-17,105)};
 const FVector Sz[]={FVector(6,6,H),FVector(6,6,H),FVector(6,W,6),FVector(6,W,6),FVector(6,W,5),FVector(3,3,34),FVector(3,3,34)};
 for(int32 I=0;I<Frame.Num();++I){Frame[I]->SetRelativeLocation(P[I]);Frame[I]->SetRelativeScale3D(Sz[I]/100);if(HandleMaterial)Frame[I]->SetMaterial(0,HandleMaterial);}
 Handle->SetVisibility(false);Leaf->SetCanEverAffectNavigation(false);
 // stage 37b: a sliding leaf has no pull handles
 if(bAutomatic)for(int32 I=5;I<Frame.Num();++I)Frame[I]->SetVisibility(false);
}
