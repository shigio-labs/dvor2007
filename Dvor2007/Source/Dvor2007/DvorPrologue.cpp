#include "DvorPrologue.h"
#include "DvorModels.h"
#include "DvorTv.h"
#include "DvorTitle.h"
#include "DvorGore.h"
#include "DvorCharacter.h"
#include "DvorDoor.h"
#include "DvorEnemy.h"
#include "DvorShop.h"
#include "DvorHands.h"
#include "DvorBlendAnim.h"
#include "DvorMeleeKit.h"
#include "DvorHorde.h"
#include "DvorOutbreak.h"
#include "DvorDismember.h"
#include "DvorKnockable.h"
#include "DvorSwitch.h"
#include "DvorYardLife.h"
#include "DvorHudAtlas.h"
#include "DvorAudio.h"
#include "DvorCaptiveRig.h"
#include "DvorStake.h"
#include "HAL/IConsoleManager.h"
#include "Engine/Texture.h"
#include "Engine/PointLight.h"
#include "Components/PointLightComponent.h"
#include "Animation/AnimSequence.h"
#include "Animation/SkeletalMeshActor.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/SpotLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
 inline float Ease(float X){X=FMath::Clamp(X,0.f,1.f);return X*X*(3-2*X);}
 inline float Bump(float T,float A,float B){if(T<=A||T>=B)return 0.f;return FMath::Sin(PI*(T-A)/(B-A));}
 const TCHAR* SpeciesOf(const AActor* A)
 {
  if(A->ActorHasTag(TEXT("S29Raccoon")))return TEXT("raccoon");
  if(A->ActorHasTag(TEXT("S29Cat")))return TEXT("cat_v2_fursuit");
  if(A->ActorHasTag(TEXT("S29Hyena")))return TEXT("hyena");
  return TEXT("fox");
 }
 FString JumpRequest;
 bool TestFlag(const TCHAR* F){return FParse::Param(FCommandLine::Get(),F);}
 // The break is authored, not a rigid-body explosion. Ground using the rotated mesh bounds.
 FTransform OnFloor(UStaticMesh* Mesh,const FVector& XY,const FQuat& Q,float Floor)
 {
  FTransform X(Q,FVector(XY.X,XY.Y,0),FVector(.01f));
  if(Mesh){FVector L=X.GetLocation();L.Z=Floor+.4f-Mesh->GetBoundingBox().TransformBy(X).Min.Z;X.SetLocation(L);}
  return X;
 }
 constexpr float FallHit=.72f,GripTime=1.9f,RiseStart=2.6f,RiseEnd=4.15f,ControlTime=4.5f;
 // ---- stage 38: the captivity
 // The model of the desk chair looks along its own +Y, so it is turned a quarter back from the way the tied man looks.
 TAutoConsoleVariable<float> CvChairYaw(TEXT("dvor.captive.chairyaw"),-90.f,TEXT("Captive: yaw of the chair model relative to the way the hero looks, degrees."));
 TAutoConsoleVariable<float> CvPitchMin(TEXT("dvor.captive.pitchmin"),-66.f,TEXT("Captive: how far down the tied hero can look, degrees."));
 TAutoConsoleVariable<float> CvTalkPace(TEXT("dvor.captive.pace"),21.f,TEXT("Captive: letters per second a line stays on the screen (plus 0.8 s)."));
 // The talk of the captors (the author's choice of 15.11: the raccoon is the hero's district doctor, the hero swears the way
 // people do, about a minute before the needle, the shop with Sasha is next on their list). Furries are polite, caring and
 // never swear. Cues: 1 = the doctor shows the syringe, 2 = he starts toward the hero (the needle; a retry begins one line
 // before it), 3 = the cat holds out the consent form.
 struct FCaptiveLine{const TCHAR* Who;const TCHAR* Text;uint8 Cue;};
 const FCaptiveLine CaptiveScript[]={
  {TEXT("Лис"),TEXT("Очнулся. Добрый вечер. Не волнуйтесь: вы дома, на своём стуле."),0},
  {TEXT("Серёга"),TEXT("Вы кто такие, блядь? Развяжите!"),0},
  {TEXT("Лис"),TEXT("Выездная бригада «Гармонии». Прививаем ваш дом — квартира за квартирой."),0},
  {TEXT("Лис"),TEXT("В подъезде вы последний. Остальные уже с нами. И, заметьте, никто не жалуется."),0},
  {TEXT("Гиена"),TEXT("Некому! Хи-хи."),0},
  {TEXT("Енот"),TEXT("Один укол, Серёжа, — и ты больше никогда не один. И не злишься. Шерсть — это побочное."),1},
  {TEXT("Серёга"),TEXT("…Серёжа?"),0},
  {TEXT("Енот"),TEXT("Не узнал. Борис Семёнович, третий участок. Я тебя с пяти лет веду: гланды, ветрянка, справка в военкомат."),0},
  {TEXT("Серёга"),TEXT("Борис Семёныч?.. Ёб твою мать. Вы же… енот."),0},
  {TEXT("Енот"),TEXT("Енот. Зато спина прошла. Тридцать лет на участке — ни одного «спасибо». А теперь мне все рады."),0},
  {TEXT("Гиена"),TEXT("А верёвка ваша, с балкона! Бельё я снял и сложил. Носки — по парам."),0},
  {TEXT("Кот"),TEXT("Молоко ваше я убрал в холодильник. Почти всё."),0},
  {TEXT("Лис"),TEXT("Мы ведь вам не просто укол предлагаем. Должность: старший по подъезду."),0},
  {TEXT("Кот"),TEXT("Соцпакет. Шерсть казённая, хвост на выбор, за квартиру платить не надо."),0},
  {TEXT("Серёга"),TEXT("Хвост себе в жопу засунь. На выбор."),0},
  {TEXT("Кот"),TEXT("Командир, время. В десять у нас «Сиксеновочка». Там кассирша — славная девушка. Ей пойдут ушки."),0},
  {TEXT("Серёга"),TEXT("Сашу не трогайте, суки! Слышите?!"),0},
  {TEXT("Лис"),TEXT("Вот видите, вам есть ради кого. Доктор, прошу."),0},
  {TEXT("Енот"),TEXT("Сейчас будет комарик. Пушистый."),2},
  {TEXT("Кот"),TEXT("И согласие подпишите. Вот тут, где галочка."),3},
  {TEXT("Серёга"),TEXT("У меня руки связаны, мудила!"),0},
  {TEXT("Кот"),TEXT("Ничего. Потом. Лапой."),0}};
 constexpr int32 CaptiveNeedleLine=18;
 constexpr float NeedleWalk=5.f,NeedleSeconds=11.f;      // the doctor walks in, then the needle rises; the shot lands at the end
 // stage 38b: the syringe in the doctor's paw (fitted in the game; the paw of a generated rig has no finger bones)
 // (the fursuit paw is about 20 cm long, 17 wide and 9 thick; its pads are on the side that looks UP in the reference pose)
 static TAutoConsoleVariable<float> CvSyrAlong(TEXT("dvor.syringe.along"),18.f,TEXT("Captive doctor: the middle of the syringe, cm from the wrist along the paw"));
 static TAutoConsoleVariable<float> CvSyrOut(TEXT("dvor.syringe.out"),7.f,TEXT("Captive doctor: the syringe off the line of the paw toward the palm, cm"));
 static TAutoConsoleVariable<float> CvSyrSide(TEXT("dvor.syringe.side"),0.f,TEXT("Captive doctor: the syringe across the palm, cm"));
 static TAutoConsoleVariable<float> CvSyrPalm(TEXT("dvor.syringe.palm"),-1.f,TEXT("Captive doctor: which side of the paw is the palm (1 = the side that looks down in the reference pose, -1 = the other)"));
 static TAutoConsoleVariable<float> CvSyrRoll(TEXT("dvor.syringe.roll"),0.f,TEXT("Captive doctor: extra turn of the right paw about its own line, degrees"));
 static TAutoConsoleVariable<float> CvVialAlong(TEXT("dvor.syringe.vialalong"),11.f,TEXT("Captive doctor: the vial, cm from the left wrist along the paw"));
 static TAutoConsoleVariable<float> CvVialOut(TEXT("dvor.syringe.vialout"),7.5f,TEXT("Captive doctor: the middle of the vial above the left palm, cm"));
 static TAutoConsoleVariable<float> CvSyrLean(TEXT("dvor.syringe.lean"),24.f,TEXT("Captive doctor: how far he bends over the tied man with the needle, degrees"));
 constexpr float SyrScale=1.4f;      // the syringe is a big one: in a fursuit paw a life-size one is a toothpick
 static TAutoConsoleVariable<float> CvSyrStand(TEXT("dvor.syringe.stand"),72.f,TEXT("Captive doctor: how near the chair he stops with the needle, cm"));
 // The paw in the hand bone's own frame: its long line is the forearm's line of the reference pose, its palm the side
 // that looks down there (arms spread, palms to the floor).
 bool PawFrame(const USkeletalMeshComponent* M,bool bRight,FVector& Axis,FVector& Palm)
 {
  const USkeletalMesh* SM=M?M->GetSkeletalMeshAsset():nullptr;if(!SM)return false;
  const FReferenceSkeleton& RS=SM->GetRefSkeleton();
  const int32 H=RS.FindBoneIndex(bRight?TEXT("RightHand"):TEXT("LeftHand")),A=RS.FindBoneIndex(bRight?TEXT("RightForeArm"):TEXT("LeftForeArm"));
  if(H==INDEX_NONE||A==INDEX_NONE)return false;
  auto Ref=[&RS](int32 I){FTransform T=FTransform::Identity;for(;I!=INDEX_NONE;I=RS.GetParentIndex(I))T=T*RS.GetRefBonePose()[I];return T;};
  const FTransform HT=Ref(H),AT=Ref(A);
  const FVector Along=(HT.GetLocation()-AT.GetLocation()).GetSafeNormal();
  const FVector Down=(FVector(0,0,-1)-Along*(FVector(0,0,-1)|Along)).GetSafeNormal();
  if(Along.IsNearlyZero()||Down.IsNearlyZero())return false;
  Axis=HT.GetRotation().UnrotateVector(Along).GetSafeNormal();Palm=HT.GetRotation().UnrotateVector(Down).GetSafeNormal();
  return true;
 }
 // the cat with the consent form: how long it walks and where it stops, from the chair along the hero's look / to his right
 constexpr float CatWalk=1.7f,CatAhead=149.f,CatSide=-13.f;
 int32 TalkerOf(const FString& Who)
 {
  return Who==TEXT("Лис")?0:(Who==TEXT("Енот")?1:(Who==TEXT("Кот")?2:(Who==TEXT("Гиена")?3:-1)));
 }
 int32 TalkerOfSpecies(const FString& Sp)
 {
  return Sp==TEXT("fox")?0:(Sp==TEXT("raccoon")?1:(Sp.StartsWith(TEXT("cat"))?2:(Sp==TEXT("hyena")?3:-1)));
 }
}

UDvorPrologue::UDvorPrologue(){PrimaryComponentTick.bCanEverTick=true;}
UDvorPrologue* UDvorPrologue::Get(const UObject* C)
{
 auto* P=C?Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(C,0)):nullptr;
 return P?P->Prologue.Get():nullptr;
}
APlayerController* UDvorPrologue::PC() const
{auto* P=Player.Get();return P?Cast<APlayerController>(P->GetController()):nullptr;}

int32 UDvorPrologue::OrderOf(EDvorPrologue S)
{
 switch(S)
 {
 // stage 37: the balcony (the last cigarette) sits between the fridge and the way to the shop
 case EDvorPrologue::Wake:return 0;case EDvorPrologue::Kitchen:return 1;case EDvorPrologue::Balcony:return 2;case EDvorPrologue::ToShop:return 3;case EDvorPrologue::Shopping:return 4;
 case EDvorPrologue::ReturnHome:return 5;case EDvorPrologue::Loading:return 6;case EDvorPrologue::Encounter:return 7;case EDvorPrologue::Blackout:return 8;
 case EDvorPrologue::Title:return 9;case EDvorPrologue::Captive:return 10;case EDvorPrologue::Breakout:return 11;case EDvorPrologue::Fight:return 12;
 case EDvorPrologue::Cleared:return 13;case EDvorPrologue::Stairs:return 14;case EDvorPrologue::YardLoading:return 15;case EDvorPrologue::Yard:return 16;
 case EDvorPrologue::Complete:return 17;default:return 0;
 }
}
bool UDvorPrologue::LookLocked() const
{
 if(!Enabled)return false;
 switch(Stage){case EDvorPrologue::Loading:case EDvorPrologue::Encounter:case EDvorPrologue::Blackout:case EDvorPrologue::Title:case EDvorPrologue::Complete:case EDvorPrologue::YardLoading:return true;
 case EDvorPrologue::Breakout:return !bControlBack;
 case EDvorPrologue::Cleared:return Stake&&Stake->LookLocked();     // stage 38: from the run-up to the railing on
 default:return false;}
}
bool UDvorPrologue::StakeOwns() const {return Enabled&&Stage==EDvorPrologue::Cleared&&Stake&&Stake->Owns();}
void UDvorPrologue::StakePrompt(int32& Key,int32& Icon,float& Ring) const
{
 if(StakeOwns()){Key=Stake->PromptKey;Icon=Stake->PromptIcon;Ring=Stake->PromptRing;}
}
bool UDvorPrologue::MoveLocked() const {return Enabled&&(LookLocked()||Stage==EDvorPrologue::Captive||StakeOwns());}
// the story has the camera and the hands: captivity, the fall with the chair, the stake on the stairs
bool UDvorPrologue::CaptiveView() const {return Enabled&&(Stage==EDvorPrologue::Captive||(Stage==EDvorPrologue::Breakout&&!bControlBack)||StakeOwns());}
bool UDvorPrologue::OwnsBody() const {return Enabled&&Rig&&Rig->IsBound();}
bool UDvorPrologue::HideBody() const {return CaptiveView()&&!OwnsBody();}

void UDvorPrologue::BeginPlay()
{
 Super::BeginPlay();Player=Cast<ADvorCharacter>(GetOwner());
 // Existing combat/vehicle automation remains available, while a normal launch
 // always starts the peaceful chapter. -DvorStory also exercises it in automation.
 FString Auto;const bool Test=FParse::Value(FCommandLine::Get(),TEXT("DvorAuto="),Auto);
 Enabled=!FParse::Param(FCommandLine::Get(),TEXT("DvorSandbox"))&&(!Test||FParse::Param(FCommandLine::Get(),TEXT("DvorStory")));
 FParse::Value(FCommandLine::Get(),TEXT("DvorStoryJump="),JumpRequest);
 if(!Enabled){SetComponentTickEnabled(false);return;}
 SetStage(EDvorPrologue::Wake,WantsOpening()?TEXT(""):TEXT("Проснуться"));
 PrepareWorld();
 // stage 37: the life of the yard without people in it (sounds from windows, animals, lamps, passing cars)
 YardLife=GetWorld()->SpawnActor<ADvorYardLife>();
}
void UDvorPrologue::SetStage(EDvorPrologue S,const FString& Task)
{
 Stage=S;Objective=Task;UpdateGoal();
 UE_LOG(LogTemp,Display,TEXT("DVOR_STORY stage=%d objective=%s"),int32(Stage),*Objective);
}
void UDvorPrologue::Say(const FString& Who,const FString& Text,float Seconds,FName Cue)
{
 if(Cue==TEXT("SashaHello"))for(TActorIterator<ADvorShopTill> It(GetWorld());It;++It){const float Length=It->StartVoicedGreeting();if(Length>0.f)Seconds=Length+.4f;break;}
 Speaker=Who;Line=Text;LineLeft=Seconds;LineAge=0;UE_LOG(LogTemp,Display,TEXT("DVOR_DIALOGUE %s: %s"),*Who,*Text);
}
void UDvorPrologue::Queue(const FString& Who,const FString& Text,float Seconds,FName Cue)
{if(!HasDialogue()&&Pending.IsEmpty())Say(Who,Text,Seconds,Cue);else Pending.Add({Who,Text,Seconds,Cue});}
void UDvorPrologue::OnDoor(AActor* Door,bool Open)
{
 if(!Enabled||!Door||!Open)return;
 // Stage 38: the flat is cleared and the hero opens his own door - on the landing below a furry does not see him.
 if(Stage==EDvorPrologue::Cleared&&Stake&&Stake->IsArmed()&&Door->GetActorNameOrLabel().Contains(TEXT("Door_Apartment"))){Stake->Begin();return;}
 // Back from the shop: the street door of the podyezd cuts to black, as if loading.
 if(Stage==EDvorPrologue::ReturnHome&&bWasOutside&&Door->GetActorNameOrLabel().Contains(TEXT("Door_Entrance"))){StartLoading();return;}
 // Stage 35: after the captivity the fridge still holds the stash - two bottles for the way out.
 if(Order()>=OrderOf(EDvorPrologue::Fight)&&!bFridgeBeer&&Door->ActorHasTag(TEXT("DvorStoryFridge")))
 {
  bFridgeBeer=true;
  // Stage 36: the home stash is ordinary beer; the furries' craft ale «НЯ!» waits further on, where there are many of them.
  if(auto* P=Player.Get())if(P->Hands){const int32 N=P->Hands->AddBeer(0,1)+P->Hands->AddBeer(1,1);
   if(N>0)Queue(TEXT("Серёга"),TEXT("Заначка цела. Хоть что-то в этом доме работает."),3.4f);}
  return;
 }
 if(Order()>OrderOf(EDvorPrologue::Kitchen))return;
 if(!Door->ActorHasTag(TEXT("DvorStoryFridge")))return;
 bFridgeChecked=true;
 if(bSmoked||!BalconyDoor.IsValid())
 {
  SetStage(EDvorPrologue::ToShop,TEXT("Сходить в «Сиксеновочку» за хлебом и молоком"));
  Queue(TEXT("Серёга"),TEXT("Так… В холодильнике только свет. Схожу за хлебом и молоком."),5.5f);
  Queue(TEXT("Серёга"),TEXT("И к Саше заодно. Она сегодня до восьми."),4.f);
  return;
 }
 // stage 37: first the last cigarette on the balcony, then the shop
 SetStage(EDvorPrologue::Balcony,TEXT("Выкурить последнюю сигарету на балконе"));
 Queue(TEXT("Серёга"),TEXT("Так… В холодильнике только свет."),3.6f);
 Queue(TEXT("Серёга"),TEXT("Перекурю — и в магазин. За хлебом и молоком."),4.2f);
}
void UDvorPrologue::OnShopEntry()
{
 if(Enabled&&(Stage==EDvorPrologue::ToShop||Stage==EDvorPrologue::Kitchen||Stage==EDvorPrologue::Balcony)){
  SetStage(EDvorPrologue::Shopping,TEXT("Взять хлеб и молоко"));
  OnSashaGreeting();
 }
}
void UDvorPrologue::OnSashaGreeting()
{
 if(!Enabled||bGreeted)return;bGreeted=true;
 Queue(TEXT("Саша"),TEXT("О, привет! Там что, дождь? Блин, а я зонт дома забыла…"),5.81f,TEXT("SashaHello"));
 Queue(TEXT("Серёга"),TEXT("Да, льёт. Могу потом проводить. Я пока за хлебом и молоком."),5.2f);
 Queue(TEXT("Саша"),TEXT("Хлеб ещё свежий. Молоко у дальней стены. Я здесь, не потеряешь."),5.3f);
}
void UDvorPrologue::OnPurchase()
{
 if(!Enabled||bAppointment||Order()<OrderOf(EDvorPrologue::ToShop)||Order()>OrderOf(EDvorPrologue::Shopping))return;
 auto* P=Player.Get();if(!P||!P->Shopping)return;
 if(P->Shopping->Inventory.FindRef(TEXT("bread"))<1||P->Shopping->Inventory.FindRef(TEXT("milk"))<1){
  Queue(TEXT("Серёга"),TEXT("Хлеб и молоко ещё нужны. Чуть не забыл."),4.f);return;
 }
 bAppointment=true;
 Queue(TEXT("Саша"),TEXT("Держи пакет. Слушай… Сегодня же всё в силе? Пивка, фильм у тебя?"),6.5f);
 Queue(TEXT("Серёга"),TEXT("Конечно. Всё в силе. Я как раз домой — наведу хоть какой-нибудь порядок."),5.8f);
 Queue(TEXT("Саша"),TEXT("Только не включай без меня. После смены зайду."),5.f);
 Queue(TEXT("Серёга"),TEXT("Договорились. Буду ждать."),3.6f);
 SetStage(EDvorPrologue::ReturnHome,TEXT("Вернуться домой с покупками"));
}

void UDvorPrologue::PrepareWorld()
{
 if(!Enabled)return;HiddenEnemies=0;
 const bool HideCast=Order()<OrderOf(EDvorPrologue::Encounter);
 for(TActorIterator<AActor> It(GetWorld());It;++It){
  AActor* A=*It;
  if(A->IsA<ADvorEnemy>()&&!A->ActorHasTag(TEXT("DvorCaptivityEnemy"))){
   A->SetActorHiddenInGame(true);A->SetActorEnableCollision(false);A->SetActorTickEnabled(false);++HiddenEnemies;
  }
  if(A->ActorHasTag(TEXT("DvorStoryFridgeFood"))||A->ActorHasTag(TEXT("DvorWeaponPickup"))){A->SetActorHiddenInGame(true);A->SetActorEnableCollision(false);}
  if(A->ActorHasTag(TEXT("S29Encounter"))){
   if(auto* S=Cast<ASkeletalMeshActor>(A))if(!EncounterActors.Contains(S))EncounterActors.Add(S);
   if(HideCast){A->SetActorHiddenInGame(true);A->SetActorEnableCollision(false);}
  }
  if(A->ActorHasTag(TEXT("S29Spinner"))){
   if(!SpinnerParts.Contains(A)){SpinnerParts.Add(A);SpinnerScale.Add(A->GetActorScale3D());}
   A->SetActorHiddenInGame(true); // stage 30: the tiny gadget is replaced by the fluffy tail
  }
  if(A->ActorHasTag(TEXT("S29WindowResident"))&&!Residents.Contains(A)){
   Residents.Add(A);ResidentOrigins.Add(A->GetActorLocation());
  }
  // stage 37: nobody walks or sits in the peaceful yard - the neighbours of stage 29 are gone (silhouettes in windows stay)
  if(A->ActorHasTag(TEXT("S29Owned"))&&!A->ActorHasTag(TEXT("S29Encounter"))&&!A->ActorHasTag(TEXT("S29WindowResident"))
   &&(A->IsA<ASkeletalMeshActor>()||A->ActorHasTag(TEXT("S29Civilian")))&&!A->IsHidden())
  {A->SetActorHiddenInGame(true);A->SetActorEnableCollision(false);A->SetActorTickEnabled(false);++HiddenResidents;}
  if(!BalconyDoor.IsValid()&&A->ActorHasTag(TEXT("DvorBalconyDoor")))BalconyDoor=A;
  // things the level keeps only as a record (the old radiator pipes across the balcony door): not seen, not in the way
  if(A->ActorHasTag(TEXT("S37Hidden"))&&A->GetActorEnableCollision()){A->SetActorHiddenInGame(true);A->SetActorEnableCollision(false);}
  if(!FridgeDoor.IsValid()&&A->ActorHasTag(TEXT("DvorStoryFridge")))FridgeDoor=A;
  if(A->ActorHasTag(TEXT("DvorJoy")))JoyActors.AddUnique(A);
  // the hero fell asleep with the light on: the lamps stay as they are in the level, so his own body reads in the frame
  // (-DvorWakeLights=1 switches the ceiling lamp off, 2 the desk lamp too: tried, the room is too dark to see anything)
  if(!bLightsOff&&Stage==EDvorPrologue::Wake&&WantsOpening())if(auto* Sw=Cast<ADvorSwitch>(A))
  {
   int32 Mode=0;FParse::Value(FCommandLine::Get(),TEXT("DvorWakeLights="),Mode);
   const FString Nm=A->GetActorNameOrLabel();
   if((Mode>=1&&Nm.Contains(TEXT("Switch_Room")))||(Mode>=2&&Nm.Contains(TEXT("Switch_Desk"))))Sw->SetOn(false);
  }
 }
 if(Elapsed>4.f)bLightsOff=true;
}

// ------------------------------------------------------------------ loading + encounter
void UDvorPrologue::StartLoading()
{
 auto* P=Player.Get();if(!P||Order()>=OrderOf(EDvorPrologue::Loading))return;
 SceneTime=0;Pending.Empty();LineLeft=0;
 SetStage(EDvorPrologue::Loading,TEXT(""));
 P->CancelStrike();P->GetCharacterMovement()->StopMovementImmediately();P->GetCharacterMovement()->DisableMovement();
 if(P->Hands)P->Hands->Interrupt(TEXT("story"));
}
void UDvorPrologue::TickLoading(float Dt)
{
 SceneTime+=Dt;Black=Ease(SceneTime/.32f);LoadingIcon=SceneTime>.32f?1.f:0.f;
 if(SceneTime>=1.75f)StartEncounter();
}
void UDvorPrologue::StartEncounter()
{
 auto* P=Player.Get();if(!P||EncounterCount>0)return;
 ++EncounterCount;SceneTime=0;Pending.Empty();LineLeft=0;LoadingIcon=0;Black=1;
 SetStage(EDvorPrologue::Encounter,TEXT(""));
 P->CancelStrike();P->bWeaponEquipped=false;P->GetCharacterMovement()->StopMovementImmediately();P->GetCharacterMovement()->DisableMovement();
 if(P->Hands)P->Hands->Interrupt(TEXT("story"));
 PrepareWorld();
 // The black "loading" hides the cut: the hero is now just inside the lobby, facing the stairs.
 const FVector Stand(560,-4635,92);const FVector Look(585,-4905,92); // the bent-over hyena: whole group in frame, 2.5-3.5 m away
 P->SetActorLocation(Stand,false,nullptr,ETeleportType::TeleportPhysics);
 ViewFrom=Stand+FVector(0,0,P->EyeHeight);ViewRotation=(Look-ViewFrom).Rotation();
 if(auto* C=PC())C->SetControlRotation(FRotator(0,ViewRotation.Yaw,0));
 P->GetMesh()->SetHiddenInGame(true);
 auto* Cam=GetWorld()->SpawnActor<ACameraActor>(ViewFrom,ViewRotation);
 if(Cam){Cam->GetCameraComponent()->FieldOfView=P->Camera->FieldOfView;Cam->GetCameraComponent()->bConstrainAspectRatio=false;SceneCamera=Cam;
  if(auto* C=PC())C->SetViewTargetWithBlend(Cam,0.f);}
 // Harsh, flash-like key light from the hero (the reference clip is lit by a phone light in the dark).
 if(auto* L=GetWorld()->SpawnActor<ASpotLight>(ViewFrom+FVector(0,12,26),(Look-(ViewFrom+FVector(0,12,26))).Rotation()))
 {
  USpotLightComponent* SL=L->SpotLightComponent;SL->SetMobility(EComponentMobility::Movable);SL->SetIntensityUnits(ELightUnits::Candelas);SL->SetIntensity(6500.f);
  SL->SetUseTemperature(true);SL->SetTemperature(6400.f);SL->SetOuterConeAngle(38.f);SL->SetInnerConeAngle(16.f);SL->SetAttenuationRadius(1500.f);
  SL->SetCastShadows(true);SL->SetSourceRadius(2.f);SL->SetVolumetricScatteringIntensity(.6f);KeyLight=L;
 }
 CastFacing.Reset();CastLocations.Reset();
 for(auto& C:EncounterActors)if(C.IsValid()){
  C->SetActorHiddenInGame(false);CastFacing.Add(C->GetActorRotation());CastLocations.Add(C->GetActorLocation());
  auto* M=C->GetSkeletalMeshComponent();M->SetAnimInstanceClass(UDvorBlendAnim::StaticClass());
  const FString Species=SpeciesOf(C.Get());
  // Base: the calm idle; the staged pose (bend, hands, heads) is layered on top procedurally (see UpdateEncounterPoses).
  const FString Path=FString::Printf(TEXT("/Game/Dvor2007/Characters/Furries/%s/S24/A_%s_idle_anim"),*Species,*Species);
  if(auto* A=Cast<UDvorBlendAnim>(M->GetAnimInstance()))A->PlayClip(LoadObject<UAnimSequence>(nullptr,*Path),true,.7f,.25f);
 }
 // The old 8 cm "fidget spinner" is not what the reference shows: hide it. The scene centres on a huge
 // red/black fluffy costume tail twirled by the cast member standing with the back to the hero.
 for(auto& A:SpinnerParts)if(A.IsValid())A->SetActorHiddenInGame(true);
 TailHolder.Reset();float Best=-2.f;
 for(auto& C:EncounterActors)if(C.IsValid())
 {
  const float Away=-FVector::DotProduct(C->GetActorRightVector(),(ViewFrom-C->GetActorLocation()).GetSafeNormal2D());
  if(Away>Best){Best=Away;TailHolder=C.Get();}
 }
 // Reference clip: the orange foam spiral sticks out behind the bent-over one and is turned by hand.
 if(Tail.IsValid())Tail->SetActorHiddenInGame(true);
 if(!Spiral.IsValid())Spiral=SpawnProp(TEXT("/Game/Dvor2007/Prologue30/SM_S30_Spiral.SM_S30_Spiral"),FTransform(ViewFrom),false,TEXT("S30Spiral"));
 if(Spiral.IsValid()){Spiral->SetActorHiddenInGame(false);Spiral->GetStaticMeshComponent()->SetCastShadow(true);}
 PoseBlend=1.f;SpiralSpin=0.f;bSpiralRootInit=false;UpdateEncounterPoses(0.f,3.4f);
 UE_LOG(LogTemp,Display,TEXT("DVOR_STORY encounter started cast=%d spiral=%d"),EncounterActors.Num(),Spiral.IsValid()?1:0);
}
void UDvorPrologue::TickEncounter(float Dt)
{
 auto* P=Player.Get();if(!P)return;SceneTime+=Dt;
 constexpr float TTurn=3.4f,TLunge=4.9f,THit=5.25f,TBlack=5.6f,TTitle=6.2f; // unhurried: ~2.5 s of the turning spiral
 if(Stage==EDvorPrologue::Encounter&&SceneTime<.9f)Black=1.f-Ease(SceneTime/.8f);
 if(SceneCamera.IsValid()){
  FRotator R=ViewRotation;FVector L=ViewFrom+ViewRotation.Vector()*30.f*Ease(SceneTime/TLunge); // slow step in
  float Fov=FMath::Lerp(P->Camera->FieldOfView,76.f,Ease((SceneTime-TTurn)/1.2f));
  if(SceneTime>THit){const float A=Ease((SceneTime-THit)/.32f);R.Roll+=A*42;R.Pitch-=A*30;R.Yaw+=A*8;L.Z-=A*55;L+=ViewRotation.Vector()*-18*A;Fov+=A*10;}
  SceneCamera->SetActorLocationAndRotation(L,R);
  if(auto* Cam=Cast<ACameraActor>(SceneCamera.Get()))Cam->GetCameraComponent()->SetFieldOfView(Fov);
 }
 UpdateEncounterPoses(Dt,TTurn);
 if(SceneTime>TTurn&&!bTurned){
  bTurned=true;
  for(auto& C:EncounterActors)if(C.IsValid()){
   const FString Sp=SpeciesOf(C.Get());
   const FString Path=Sp==TEXT("hyena")?TEXT("/Game/Dvor2007/Prologue29/A_hyena_Alert29"):FString::Printf(TEXT("/Game/Dvor2007/Characters/Furries/%s/S24/A_%s_idle_anim"),*Sp,*Sp);
   if(auto* A=Cast<UDvorBlendAnim>(C->GetSkeletalMeshComponent()->GetAnimInstance()))A->PlayClip(LoadObject<UAnimSequence>(nullptr,*Path),true,.9f,.08f);
  }
  Say(TEXT("Серёга"),TEXT("КАКОГО ХУЯ???"),2.4f);
 }
 if(bTurned){
  // Snap: all heads round in ~0.13 s, a tiny overshoot.
  const float A=FMath::Clamp((SceneTime-TTurn)/.13f,0.f,1.f);const float Over=A<1.f?A*1.08f:1.f+.08f*FMath::Max(0.f,1.f-(SceneTime-TTurn-.13f)/.12f);
  for(int32 I=0;I<EncounterActors.Num();++I)if(EncounterActors[I].IsValid()&&CastFacing.IsValidIndex(I)){
   const FRotator Want(0,(ViewFrom-CastLocations[I]).Rotation().Yaw-90,0);
   EncounterActors[I]->SetActorRotation(FQuat::Slerp(CastFacing[I].Quaternion(),Want.Quaternion(),FMath::Min(Over,1.08f)));
  }
 }
 if(SceneTime>TTurn+.9f&&SceneTime-Dt<=TTurn+.9f)Say(TEXT("Командир"),TEXT("Гражданин, это не то, о чём вы…"),1.6f);
 if(SceneTime>TLunge&&!bStruck){
  bStruck=true;
  for(int32 I=0;I<EncounterActors.Num();++I)if(EncounterActors[I].IsValid()&&EncounterActors[I]->ActorHasTag(TEXT("S29Raccoon")))
   if(auto* A=Cast<UDvorBlendAnim>(EncounterActors[I]->GetSkeletalMeshComponent()->GetAnimInstance()))
    A->PlayClip(LoadObject<UAnimSequence>(nullptr,TEXT("/Game/Dvor2007/Characters/Furries/raccoon/Combat/A_raccoon_Attack")),false,1.35f,.06f,true);
 }
 if(bStruck){
  for(int32 I=0;I<EncounterActors.Num();++I)if(EncounterActors[I].IsValid()&&EncounterActors[I]->ActorHasTag(TEXT("S29Raccoon"))&&CastLocations.IsValidIndex(I)){
   FVector To=ViewFrom+(CastLocations[I]-ViewFrom).GetSafeNormal2D()*68;To.Z=CastLocations[I].Z;
   EncounterActors[I]->SetActorLocation(FMath::Lerp(CastLocations[I],To,Ease((SceneTime-TLunge)/.32f)));
  }
 }
 if(SceneTime>THit&&!bImpact){
  bImpact=true;Flash=1.f;LineLeft=0;Pending.Empty();
  if(P->MeleeFlesh)UGameplayStatics::PlaySound2D(this,P->MeleeFlesh,.9f,.8f);
  if(P->MeleeHard)UGameplayStatics::PlaySound2D(this,P->MeleeHard,.6f,.6f);
 }
 if(SceneTime>TBlack&&Stage==EDvorPrologue::Encounter)SetStage(EDvorPrologue::Blackout,TEXT(""));
 if(Stage==EDvorPrologue::Blackout)Black=Ease((SceneTime-TBlack)/.3f);
 if(SceneTime>TTitle)StartTitle();
}
void UDvorPrologue::UpdateTail(float Dt)
{
 AStaticMeshActor* T=Tail.Get();ASkeletalMeshActor* H=TailHolder.Get();if(!T||!H)return;
 auto* Sk=H->GetSkeletalMeshComponent();
 const FVector Back=-H->GetActorRightVector().GetSafeNormal2D(),Side=FVector::CrossProduct(FVector::UpVector,Back).GetSafeNormal();
 FVector Root=H->GetActorLocation()+FVector(0,0,92);
 for(const TCHAR* B:{TEXT("Hips"),TEXT("pelvis"),TEXT("Pelvis")})if(Sk->GetBoneIndex(B)!=INDEX_NONE){Root=Sk->GetSocketLocation(B);break;}
 Root+=Back*16.f-FVector(0,0,6);
 TailSpin+=Dt*(1.f-TailDroop)*360.f*1.3f;
 // Raised behind like the reference, sweeping a cone around that axis; after the turn it falls limp.
 const FVector Axis=(Back*.62f+FVector(0,0,.78f)).GetSafeNormal();
 const FVector Limp=(Back*.35f-FVector(0,0,.94f)).GetSafeNormal();
 const FQuat Cone=FQuat(Axis,FMath::DegreesToRadians(TailSpin))*FQuat::FindBetweenNormals(Axis,(Axis*.88f+Side*.47f).GetSafeNormal());
 const FVector Dir=FMath::Lerp(Cone.RotateVector(Axis),Limp,TailDroop).GetSafeNormal();
 const FQuat Twist=FQuat(Dir,FMath::DegreesToRadians(TailSpin*.5f));
 T->SetActorLocationAndRotation(Root,Twist*FQuat::FindBetweenNormals(FVector::ForwardVector,Dir));
 T->SetActorScale3D(FVector(1.15f));
}
void UDvorPrologue::UpdateEncounterPoses(float Dt,float TTurn)
{
 const bool Turned=bTurned;
 PoseBlend=FMath::FInterpTo(PoseBlend,Turned?0.f:1.f,Dt,Turned?10.f:3.f);
 // Stage 34: a calm ~0.8 rev/s turn that eases in, keeps a constant speed and eases out when they notice the hero.
 const float SpinRate=Turned?FMath::Max(0.f,1.f-(SceneTime-TTurn)/.6f):Ease(SceneTime/.8f);
 SpiralSpin+=Dt*360.f*.8f*SpinRate;
 ASkeletalMeshActor* Bent=nullptr;ASkeletalMeshActor* Spinner=nullptr;
 for(auto& C:EncounterActors)if(C.IsValid()){if(C->ActorHasTag(TEXT("S29Hyena")))Bent=C.Get();else if(C->ActorHasTag(TEXT("S29Cat")))Spinner=C.Get();}
 FVector Root=ViewFrom,Axis=FVector::ForwardVector;
 if(Bent)
 {
  auto* Sk=Bent->GetSkeletalMeshComponent();
  const FVector Back=-Bent->GetActorRightVector().GetSafeNormal2D();
  Root=Sk->GetBoneIndex(TEXT("Hips"))!=INDEX_NONE?Sk->GetSocketLocation(TEXT("Hips")):Bent->GetActorLocation()+FVector(0,0,95);
  Root+=Back*14.f+FVector(0,0,4.f);
  // The hips follow the idle clip; a low-pass keeps the spiral riding along without the clip's small pops.
  if(!bSpiralRootInit||Dt<=0.f){SpiralRoot=Root;bSpiralRootInit=true;}else SpiralRoot=FMath::VInterpTo(SpiralRoot,Root,Dt,9.f);
  Root=SpiralRoot;
  const FVector Raised=(Back*.9f+FVector::UpVector*.42f).GetSafeNormal(),Limp=(Back*.45f-FVector::UpVector*.9f).GetSafeNormal();
  Axis=FMath::Lerp(Limp,Raised,PoseBlend).GetSafeNormal();
  if(Spiral.IsValid())Spiral->SetActorLocationAndRotation(Root,FQuat(Axis,FMath::DegreesToRadians(SpiralSpin))*FQuat::FindBetweenNormals(FVector::ForwardVector,Axis));
 }
 const FVector SpiralMid=Root+Axis*24.f;
 const float TurnLook=Turned?FMath::Clamp((SceneTime-TTurn)/.10f,0.f,1.f):0.f;
 for(auto& C:EncounterActors)if(C.IsValid())
 {
  auto* Sk=C->GetSkeletalMeshComponent();auto* A=Cast<UDvorBlendAnim>(Sk->GetAnimInstance());if(!A)continue;
  const FTransform X=Sk->GetComponentTransform();
  const auto CS=[&](const FVector& W){return X.InverseTransformPosition(W);};
  // Heads: on the spiral while it turns, snapped onto the hero when they notice him.
  A->LookTarget=CS(FMath::Lerp(SpiralMid,ViewFrom,TurnLook));A->LookAlpha=FMath::Max(.75f*PoseBlend,TurnLook);
  if(C.Get()==Bent)
  {
   // Bent over almost horizontally (side-on to the hero), hands on the knees, the head hanging forward.
   A->BendForward=FVector(0,1,0);A->BendDegrees=82.f;A->BendAlpha=PoseBlend;
   for(int32 S=0;S<2;++S)
   {
    const TCHAR* Knee=S==0?TEXT("LeftLeg"):TEXT("RightLeg");
    if(Sk->GetBoneIndex(Knee)!=INDEX_NONE)A->SetHandGoal(S,Sk->GetBoneLocation(Knee,EBoneSpaces::ComponentSpace)+FVector(0,9,10),PoseBlend);
   }
   A->LookTarget=CS(FMath::Lerp(C->GetActorLocation()+C->GetActorRightVector()*130.f-FVector(0,0,10),ViewFrom,TurnLook));
   A->LookAlpha=FMath::Max(.6f*PoseBlend,TurnLook);
  }
  else if(C.Get()==Spinner)
  {
   // Leans in and turns the spiral by hand: the right hand runs a small circle around its axis, in phase.
   const FVector To=CS(Root);A->BendForward=FVector(To.X,To.Y,0.f);A->BendDegrees=20.f;A->BendAlpha=PoseBlend;
   const FVector P1=FVector::CrossProduct(Axis,FVector::UpVector).GetSafeNormal(),P2=FVector::CrossProduct(Axis,P1).GetSafeNormal();
   const float Ang=FMath::DegreesToRadians(SpiralSpin);
   A->SetHandGoal(1,CS(Root+Axis*34.f+(P1*FMath::Cos(Ang)+P2*FMath::Sin(Ang))*6.f),PoseBlend);A->HandGoals[0].Alpha=0.f;
  }
  else
  {
   // Watchers: the fox with paws together at the chest, the raccoon with hands on the belly.
   const bool Fox=C->ActorHasTag(TEXT("S29Fox"));const TCHAR* Bone=Fox?TEXT("Spine"):TEXT("Spine02");
   if(Sk->GetBoneIndex(Bone)!=INDEX_NONE)
   {
    const FVector B=Sk->GetBoneLocation(Bone,EBoneSpaces::ComponentSpace);
    const float Sx=Fox?5.f:9.f,Fy=Fox?24.f:27.f,Dz=Fox?2.f:-2.f;
    A->SetHandGoal(0,B+FVector(Sx,Fy,Dz),.9f*PoseBlend);A->SetHandGoal(1,B+FVector(-Sx,Fy,Dz),.9f*PoseBlend);
   }
  }
 }
}
void UDvorPrologue::StartTitle()
{
 SceneTime=0;Black=1;Flash=0;SetStage(EDvorPrologue::Title,TEXT(""));
 Title=TEXT("СПУСТЯ ПАРУ ЧАСОВ");SubTitle=FString();
 if(KeyLight.IsValid())KeyLight->Destroy();
 for(auto& A:SpinnerParts)if(A.IsValid())A->SetActorHiddenInGame(true);
 if(Tail.IsValid())Tail->SetActorHiddenInGame(true);
 if(Spiral.IsValid())Spiral->SetActorHiddenInGame(true);
 for(auto& C:EncounterActors)if(C.IsValid())if(auto* A=Cast<UDvorBlendAnim>(C->GetSkeletalMeshComponent()->GetAnimInstance()))
 {A->ClearHandGoals();A->BendAlpha=0.f;A->LookAlpha=0.f;}
}
void UDvorPrologue::TickTitle(float Dt)
{
 SceneTime+=Dt;Black=1;
 if(SceneTime>3.6f)StartCaptive();
}

// ------------------------------------------------------------------ captivity
AStaticMeshActor* UDvorPrologue::SpawnProp(const TCHAR* Mesh,const FTransform& Xf,bool Physics,const FName& Tag)
{
 UStaticMesh* M=LoadObject<UStaticMesh>(nullptr,Mesh);if(!M)return nullptr;
 FActorSpawnParameters SP;SP.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
 auto* A=GetWorld()->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(),Xf,SP);if(!A)return nullptr;
 auto* C=A->GetStaticMeshComponent();C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(M);A->SetActorScale3D(Xf.GetScale3D());
 A->Tags.Add(Tag);Spawned.Add(A);
 if(Physics){C->SetCollisionProfileName(TEXT("PhysicsActor"));C->SetSimulatePhysics(true);}
 else C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
 return A;
}
void UDvorPrologue::PlayPuppet(ASkeletalMeshActor* A,const FString& Sp,const TCHAR* Clip,bool Loop,float Rate)
{
 if(!A)return;auto* M=A->GetSkeletalMeshComponent();
 if(!Cast<UDvorBlendAnim>(M->GetAnimInstance()))M->SetAnimInstanceClass(UDvorBlendAnim::StaticClass());
 const FString Path=FString(Clip)==TEXT("attack")?FString::Printf(TEXT("/Game/Dvor2007/Characters/Furries/%s/Combat/A_%s_Attack"),*Sp,*Sp)
  :FString::Printf(TEXT("/Game/Dvor2007/Characters/Furries/%s/S24/A_%s_%s_anim"),*Sp,*Sp,Clip);
 if(auto* B=Cast<UDvorBlendAnim>(M->GetAnimInstance()))B->PlayClip(LoadObject<UAnimSequence>(nullptr,*Path),Loop,Rate,.2f);
}
void UDvorPrologue::SetupPuppets()
{
 Puppets.Reset();TArray<FVector> Taken;
 // The doctor is staged first so nobody can stand between his hands and the player.
 TArray<TWeakObjectPtr<ASkeletalMeshActor>> StagedActors=EncounterActors;
 StagedActors.StableSort([](const auto& A,const auto& B){return A.IsValid()&&A->ActorHasTag(TEXT("S29Raccoon"))&&!(B.IsValid()&&B->ActorHasTag(TEXT("S29Raccoon")));});
 for(auto& W:StagedActors)
 {
  ASkeletalMeshActor* A=W.Get();if(!A)continue;
  FPuppet Pp;Pp.A=A;Pp.Species=SpeciesOf(A);
  // Stage 34: everyone in the tied hero's view (he faces -Y): commander front-left, doctor front-right at the desk,
  // the cat by the door, the hyena by the window.
  FVector Want(655,-4850,ChairSpot.Z);
  if(Pp.Species==TEXT("fox"))Want=FVector(495,-4835,ChairSpot.Z);
  else if(Pp.Species==TEXT("hyena"))Want=FVector(440,-4960,ChairSpot.Z);
  else if(Pp.Species==TEXT("cat_v2_fursuit"))Want=FVector(760,-4930,ChairSpot.Z);
  const FVector Floor=FreeFloorNear(Want,Taken);Taken.Add(Floor);
  Pp.Stand=FVector(Floor.X,Floor.Y,ChairSpot.Z);Pp.Home=Pp.Stand;
  Pp.Facing=FRotator(0,(ChairSpot-Pp.Stand).Rotation().Yaw-90.f,0);
  A->SetActorLocationAndRotation(Pp.Stand,Pp.Facing,false,nullptr,ETeleportType::TeleportPhysics);
  A->SetActorHiddenInGame(false);A->SetActorEnableCollision(false);
  auto* M=A->GetSkeletalMeshComponent();M->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
  M->bEnableUpdateRateOptimizations=false;M->AddTickPrerequisiteComponent(this);
  PlayPuppet(A,Pp.Species,TEXT("idle"),true,0.f);   // frozen neutral frame; life comes from the procedural layer
  if(auto* B=Cast<UDvorBlendAnim>(M->GetAnimInstance()))B->ClearHandGoals();
  Pp.bPaw=PawFrame(M,false,Pp.PawAxis[0],Pp.PawPalm[0])&&PawFrame(M,true,Pp.PawAxis[1],Pp.PawPalm[1]);
  if(Pp.Species==TEXT("raccoon"))UE_LOG(LogTemp,Display,TEXT("DVOR_CAPTIVE paw raccoon ok=%d axisR=%s palmR=%s axisL=%s palmL=%s"),Pp.bPaw?1:0,
   *Pp.PawAxis[1].ToCompactString(),*Pp.PawPalm[1].ToCompactString(),*Pp.PawAxis[0].ToCompactString(),*Pp.PawPalm[0].ToCompactString());
  Puppets.Add(Pp);
  UE_LOG(LogTemp,Display,TEXT("DVOR_CAPTIVE stand %s %s"),*Pp.Species,*Pp.Stand.ToCompactString());
 }
 CreateVaccineProps();
}
void UDvorPrologue::TickPuppets(float Dt)
{
 // Stage 34: a calm, cinematic captivity. Clips are frozen on a neutral frame (the looping Meshy idles popped), every pose
 // target is spring-smoothed, bodies breathe slowly and only the raccoon acts: he prepares the shot at his spot, walks in as
 // the danger grows and brings the needle to the hero's neck.
 // Stage 38: the doctor acts on his own clock RT (he shows the syringe when he first speaks, walks in on the fox's word);
 // whoever speaks nods and moves a paw; the cat holds out the consent form.
 const bool bRig=Rig&&Rig->IsBound();
 const FVector Eye=bRig?Rig->EyeUpright():ChairSpot+FVector(0,0,124),Neck=bRig?Rig->NeckUpright():ChairSpot+FVector(0,0,106);
 const bool Captive=Stage==EDvorPrologue::Captive;const float T=SceneTime;
 const float RT=Captive?RaccoonT:T;
 const int32 Talker=HasDialogue()?TalkerOf(Speaker):-1;
 for(int32 I=0;I<Puppets.Num();++I)
 {
  FPuppet& Pp=Puppets[I];
  ASkeletalMeshActor* A=Pp.A.Get();if(!A)continue;
  auto* M=A->GetSkeletalMeshComponent();auto* B=Cast<UDvorBlendAnim>(M->GetAnimInstance());if(!B)continue;
  const bool Raccoon=Pp.Species==TEXT("raccoon"),Cat=Pp.Species.StartsWith(TEXT("cat"));
  const int32 Me=TalkerOfSpecies(Pp.Species);
  const float CatGo=(Cat&&Captive&&SheetAt>=0.f)?T-SheetAt:-1.f;     // the cat is on its way with the form
  float Talk=0.f;
  if(Me>=0){TalkW[Me]=FMath::FInterpTo(TalkW[Me],(Captive&&Talker==Me)?1.f:0.f,Dt,7.f);Talk=TalkW[Me];}
  FVector Base=A->GetActorLocation();
  const bool Moving=(Raccoon&&Captive&&RT>19.f&&RT<19.f+NeedleWalk)||(CatGo>=0.f&&CatGo<CatWalk);
  if(Moving!=Pp.bWalking){Pp.bWalking=Moving;PlayPuppet(A,Pp.Species,Moving?TEXT("walk"):TEXT("idle"),true,Moving?(Cat?.85f:.55f):0.f);}
  if(Raccoon&&Captive)
  {
   // Walk in on the fox's word and stop by the tied man's knees (stage 38b: near enough for the needle to reach his neck;
   // from 95 cm the arm fell 30 cm short, from 82 cm 16).
   const FVector ToChair=(ChairSpot-Pp.Stand).GetSafeNormal2D();
   const float Near=CvSyrStand.GetValueOnGameThread();
   const FVector Close(ChairSpot.X-ToChair.X*Near,ChairSpot.Y-ToChair.Y*Near,Pp.Stand.Z);
   const FVector Want=FMath::Lerp(Pp.Stand,Close,Ease((RT-19.f)/NeedleWalk));
   A->SetActorLocation(Want);Base=Want;
  }
  else if(CatGo>=0.f)
  {
   // stage 38: the cat comes up with the consent form and stops behind the fox's and the doctor's shoulders: the sheet
   // is held out between the two, in front of the tied man's face
   const FVector Fwd=FRotator(0,ChairFacing,0).Vector(),Side=FVector::CrossProduct(FVector::UpVector,Fwd);
   const FVector Close=FVector(ChairSpot.X,ChairSpot.Y,Pp.Stand.Z)+Fwd*CatAhead+Side*CatSide;
   const float K=Ease(CatGo/CatWalk);
   const FVector Want=FMath::Lerp(Pp.Stand,Close,K);
   // it turns the way it goes, then to the chair
   const float YawGo=(Close-Pp.Stand).Rotation().Yaw-90.f,YawChair=(ChairSpot-Want).Rotation().Yaw-90.f;
   float Yaw=Pp.Facing.Yaw+FMath::FindDeltaAngleDegrees(Pp.Facing.Yaw,YawGo)*Ease(K/.2f);
   Yaw+=FMath::FindDeltaAngleDegrees(Yaw,YawChair)*Ease((K-.55f)/.45f);
   A->SetActorLocationAndRotation(Want,FRotator(0,Yaw,0));Base=Want;Pp.Home=Want;
  }
  else if(!Raccoon)CaptorDrift=FMath::Max(CaptorDrift,float(FVector::Dist(Base,Pp.Home)));
  const FVector F=A->GetActorRightVector(),R=FVector::CrossProduct(FVector::UpVector,F);
  // Stage 34: the crash startles everyone: half a step back, paws up for a moment.
  const float Startle=(Stage==EDvorPrologue::Breakout&&HitTime>=0.f)?Ease((T-HitTime)/.35f):0.f;
  const float PawsUp=(Stage==EDvorPrologue::Breakout&&HitTime>=0.f)?Bump(T,HitTime,HitTime+1.3f):0.f;
  if(Startle>0.f&&!Raccoon){A->SetActorLocation(Pp.Home-F*14.f*Startle);Base=A->GetActorLocation();}
  // Slow breathing and a little weight shift: never a twitch.
  const float Breath=FMath::Sin(Elapsed*1.3f+I*1.7f),Shift=FMath::Sin(Elapsed*.21f+I*2.3f);
  // the hyena's giggle shakes its shoulders; whoever speaks leans in a little
  const float Giggle=(Me==3?Talk:0.f)*FMath::Sin(Elapsed*23.f);
  // stage 38b: the doctor bends over the tied man while the needle goes to his neck
  const float NeedleN=(Raccoon&&Captive&&RT>19.f+NeedleWalk)?Ease((RT-19.f-NeedleWalk)/(NeedleSeconds-NeedleWalk-.5f)):0.f;
  B->BendForward=FVector(.12f*Shift,1.f,0.f);B->BendDegrees=3.f+1.2f*Breath+2.2f*Talk+2.4f*Giggle+CvSyrLean.GetValueOnGameThread()*NeedleN;B->BendAlpha=1.f;
  FVector LH,RH,Look=Eye,PL,PR;
  const FVector Up(0,0,1);
  // stage 38b: the way the needle comes to the neck (up from under the chin) and where the palm looks then
  auto NeedleFrame=[&](FVector& Dir,FVector& PalmDir)
  {
   const FVector Toward=(Neck-Base).GetSafeNormal2D();
   Dir=(Toward*.72f+Up*.5f).GetSafeNormal();
   PalmDir=Toward*.5f-Up*.72f;PalmDir=(PalmDir-Dir*(PalmDir|Dir)).GetSafeNormal();
  };
  // Pose targets hang off the body (chest / hips bones), so they fit each fursuit's proportions.
  const FVector Chest=M->GetBoneIndex(TEXT("Spine02"))!=INDEX_NONE?M->GetBoneLocation(TEXT("Spine02")):Base+Up*120.f;
  const FVector Hips=M->GetBoneIndex(TEXT("Hips"))!=INDEX_NONE?M->GetBoneLocation(TEXT("Hips")):Base+Up*90.f;
  if(Pp.Species==TEXT("fox"))
  {   // the commander: paws folded in front at the belt, elbows out
   LH=Hips+F*22.f-R*4.f+Up*12.f;RH=Hips+F*23.f+R*4.f+Up*14.f;PL=Hips-R*42.f-F*6.f+Up*30.f;PR=Hips+R*42.f-F*6.f+Up*30.f;
  }
  else if(Pp.Species.StartsWith(TEXT("cat")))
  {   // arms folded low, weight on one leg
   LH=Chest+F*20.f+R*7.f-Up*(14.f-.6f*Breath);RH=Chest+F*22.f-R*7.f-Up*(12.f-.6f*Breath);PL=Chest-R*40.f+F*8.f-Up*20.f;PR=Chest+R*40.f+F*8.f-Up*20.f;
  }
  else if(!Raccoon)
  {   // hyena: hands on the hips, elbows out
   LH=Hips-R*21.f+F*6.f+Up*6.f;RH=Hips+R*21.f+F*6.f+Up*6.f;PL=Hips-R*55.f-F*6.f+Up*16.f;PR=Hips+R*55.f-F*6.f+Up*16.f;
  }
  else
  {
   PL=Chest-R*43.f-Up*14.f;PR=Chest+R*43.f-Up*14.f;
   LH=Chest+F*22.f-R*8.f-Up*6.f;                       // vial at the chest
   RH=Chest+F*24.f+R*2.f-Up*1.f;                       // drawing the serum
   Look=(LH+RH)*.5f;
   if(RT>8.f){RH=Chest+F*26.f+R*8.f+Up*12.f;           // syringe up, two deliberate flicks, a test squirt
    RH.Z+=3.f*(Bump(RT,8.6f,8.9f)+Bump(RT,9.3f,9.6f));Look=RH;}
   if(RT>11.f){LH=Hips+F*8.f-R*18.f;Look=Eye;}         // vial away, attention on the hero
   if(RT>19.f){RH=Chest+F*22.f+R*10.f-Up*8.f;}         // carried low in front while walking in
   if(RT>19.f+NeedleWalk)
   {   // the needle comes to the neck; the free paw steadies the hero's shoulder
    const float N=Ease((RT-19.f-NeedleWalk)/(NeedleSeconds-NeedleWalk-.5f));
    const FVector Side=FVector::CrossProduct(Up,(Neck-Base).GetSafeNormal2D());
    // stage 38b: the wrist stops where the needle - it lies along the paw, on the palm - comes to the neck. It comes up from
    // under the chin (the paw stays low in the tied man's view; brought in level it covered half of it), to the side of
    // the neck that is nearer the doctor.
    FVector NeedleDir,NeedlePalm;NeedleFrame(NeedleDir,NeedlePalm);
    RH=FMath::Lerp(RH,Neck-Side*4.f-NeedleDir*(CvSyrAlong.GetValueOnGameThread()+8.f*SyrScale-1.f)-NeedlePalm*CvSyrOut.GetValueOnGameThread(),N);
    LH=FMath::Lerp(LH,Chest+F*30.f-R*6.f,N*.6f);
    Look=FMath::Lerp(Eye,Neck,N*.6f);
    SetCaptiveFocus(FVector::Dist(Eye,RH),FMath::Lerp(4.f,1.6f,N));
   }
  }
  // stage 38: whoever speaks nods and opens a paw toward the hero; the hyena looks at the one who speaks
  if(Talk>.01f&&!(Raccoon&&RT>19.f))
  {
   const float Beat=FMath::Sin(Elapsed*5.2f+I);
   if(!Raccoon)RH+=(F*9.f+R*7.f+Up*(9.f+2.5f*Beat))*Talk;
   Look+=Up*(2.6f*Beat*Talk);
  }
  else if(Me==3&&Talker>=0&&Talker!=3)for(const FPuppet& Other:Puppets)if(Other.A.IsValid()&&TalkerOfSpecies(Other.Species)==Talker)
   Look=Other.A->GetActorLocation()+Up*150.f;
  // the cat holds the consent form out to the tied man: arm straight, the sheet upright at the height of his eyes
  if(Cat&&Captive&&SheetAt>=0.f)
  {
   const float Hold=Ease((T-SheetAt-CatWalk*.5f)/.8f);
   const float Lift=FMath::Clamp(float(Eye.Z-17.f-Chest.Z),-28.f,12.f);    // the sheet stands 13 cm above the paw
   RH=FMath::Lerp(RH,Chest+F*46.f+R*4.f+Up*Lift,Hold);
   LH=FMath::Lerp(LH,Chest+F*30.f-R*10.f-Up*10.f,Hold*.7f);Look=Eye;
  }
  if(PawsUp>0.f){LH+=FVector(0,0,22.f*PawsUp)+F*8.f*PawsUp;RH+=FVector(0,0,22.f*PawsUp)+F*8.f*PawsUp;Look=FallFloorEye;}
  if(!Pp.bSm){Pp.SmL=LH;Pp.SmR=RH;Pp.SmLook=Look;Pp.bSm=true;}
  Pp.SmL=FMath::VInterpTo(Pp.SmL,LH,Dt,6.f);Pp.SmR=FMath::VInterpTo(Pp.SmR,RH,Dt,6.f);Pp.SmLook=FMath::VInterpTo(Pp.SmLook,Look,Dt,3.f);
  const FTransform X=M->GetComponentTransform();
  const FVector CPL=X.InverseTransformPosition(PL),CPR=X.InverseTransformPosition(PR);
  FQuat PawQ[2];const FQuat* PawRot[2]={nullptr,nullptr};
  const float PalmSign=CvSyrPalm.GetValueOnGameThread()<0.f?-1.f:1.f;
  if(Raccoon&&Pp.bPaw)
  {
   // stage 38b: where the paws point (Aim) and where their palms look (Palm), in the world.
   //  right: upright while he draws the serum and shows the syringe, its back to the hero; up and ahead while he walks
   //         in; at the neck, palm down, when the needle comes;
   //  left:  palm up under the vial; then down at the hip; then forward to steady the shoulder.
   FVector Aim[2],Palm[2];
   Aim[1]=Up*.95f+F*.28f-R*.06f;Palm[1]=-F*.55f-R*.83f;
   Aim[0]=F*.62f+R*.72f+Up*.18f;Palm[0]=Up;
   if(RT>11.f){Aim[0]=-Up*.9f+F*.35f;Palm[0]=R;}
   if(RT>19.f){Aim[1]=Up*.72f+F*.68f;Palm[1]=-R*.9f-F*.3f;}
   if(RT>19.f+NeedleWalk)
   {
    const float N=Ease((RT-19.f-NeedleWalk)/(NeedleSeconds-NeedleWalk-.5f));
    FVector NeedleDir,NeedlePalm;NeedleFrame(NeedleDir,NeedlePalm);     // the same line the wrist is put on
    Aim[1]=FMath::Lerp(Aim[1],NeedleDir,FMath::Min(1.f,N*1.6f));Palm[1]=FMath::Lerp(Palm[1],NeedlePalm,FMath::Min(1.f,N*1.6f));
    Aim[0]=FMath::Lerp(Aim[0],F*.9f-Up*.25f,N*.6f);Palm[0]=FMath::Lerp(Palm[0],-Up,N*.6f);
   }
   for(int32 S=0;S<2;++S)
   {
    if(Pp.SmAim[S].IsNearlyZero()){Pp.SmAim[S]=Aim[S].GetSafeNormal();Pp.SmPalm[S]=Palm[S].GetSafeNormal();}
    Pp.SmAim[S]=FMath::VInterpTo(Pp.SmAim[S],Aim[S].GetSafeNormal(),Dt,5.f).GetSafeNormal();
    Pp.SmPalm[S]=FMath::VInterpTo(Pp.SmPalm[S],Palm[S].GetSafeNormal(),Dt,5.f).GetSafeNormal();
    const FVector AimC=X.GetRotation().UnrotateVector(Pp.SmAim[S]).GetSafeNormal(),PalmC=X.GetRotation().UnrotateVector(Pp.SmPalm[S]).GetSafeNormal();
    PawQ[S]=FRotationMatrix::MakeFromXZ(AimC,PalmC).ToQuat()*FRotationMatrix::MakeFromXZ(Pp.PawAxis[S],Pp.PawPalm[S]*PalmSign).ToQuat().Inverse();
    if(S==1)PawQ[S]=FQuat(AimC,FMath::DegreesToRadians(CvSyrRoll.GetValueOnGameThread()))*PawQ[S];
    PawQ[S].Normalize();PawRot[S]=&PawQ[S];
   }
  }
  B->SetHandGoal(0,X.InverseTransformPosition(Pp.SmL),1.f,&CPL,PawRot[0]);
  B->SetHandGoal(1,X.InverseTransformPosition(Pp.SmR),1.f,&CPR,PawRot[1]);
  B->LookTarget=X.InverseTransformPosition(Pp.SmLook);B->LookAlpha=Raccoon?.7f:.5f;
  if(FMath::FloorToInt(Elapsed)!=FMath::FloorToInt(Elapsed-Dt)&&FParse::Param(FCommandLine::Get(),TEXT("DvorPoseLog")))
   UE_LOG(LogTemp,Display,TEXT("DVOR_POSE %s t=%.1f goalL=%s handL=%.1f goalR=%s handR=%.1f scale=%s"),*Pp.Species,T,*Pp.SmL.ToCompactString(),
    FVector::Dist(Pp.SmL,M->GetSocketLocation(TEXT("LeftHand"))),*Pp.SmR.ToCompactString(),FVector::Dist(Pp.SmR,M->GetSocketLocation(TEXT("RightHand"))),*M->GetComponentScale().ToCompactString());
  if(Raccoon)
  {
   // stage 38b: the syringe lies along the right palm, the needle past the finger tips, its scale to whoever sees the
   // palm; the vial stands on the left palm until he is done with it, then it is in his pocket.
   const FTransform HR=M->GetSocketTransform(TEXT("RightHand")),HL=M->GetSocketTransform(TEXT("LeftHand"));
   const FVector AxR=HR.GetRotation().RotateVector(Pp.PawAxis[1]).GetSafeNormal(),PaR=HR.GetRotation().RotateVector(Pp.PawPalm[1]*PalmSign).GetSafeNormal();
   const FVector AxL=HL.GetRotation().RotateVector(Pp.PawAxis[0]).GetSafeNormal(),PaL=HL.GetRotation().RotateVector(Pp.PawPalm[0]*PalmSign).GetSafeNormal();
   if(Syringe.IsValid())
   {
    const FVector At=HR.GetLocation()+AxR*CvSyrAlong.GetValueOnGameThread()+PaR*CvSyrOut.GetValueOnGameThread()+FVector::CrossProduct(PaR,AxR)*CvSyrSide.GetValueOnGameThread();
    Syringe->SetActorLocationAndRotation(At,FRotationMatrix::MakeFromZX(AxR,PaR).ToQuat());
    const FVector Tip=At+AxR*(8.f*SyrScale);
    SyringeGrip=float(FVector::Dist(At,HR.GetLocation()));NeedleNeck=float(FVector::Dist(Tip,Neck));
    // (measured from the wrist: at the neck itself the point of the needle is too near for a direction to mean anything)
    NeedleAim=FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(float(AxR|(Neck-HR.GetLocation()).GetSafeNormal()),-1.f,1.f)));
    // how far the syringe is from the line of the paw (it must lie on the paw, not beside it)
    SyringeOffPaw=float(FVector::Dist(At,HR.GetLocation()+AxR*((At-HR.GetLocation())|AxR)));
   }
   if(Vial.IsValid())
   {
    // once in the pocket it stays there (a new one is made when the scene starts again)
    if(Captive&&RT>=11.7f)Vial->SetActorHiddenInGame(true);
    if(!Vial->IsHidden())Vial->SetActorLocationAndRotation(HL.GetLocation()+AxL*CvVialAlong.GetValueOnGameThread()+PaL*CvVialOut.GetValueOnGameThread(),FRotationMatrix::MakeFromZX(PaL,AxL).ToQuat());
   }
  }
  if(Cat&&Sheet.IsValid())
  {
   // the sheet stands on the paw, its face to the hero, leaning back a little
   const FQuat SheetQ=FRotationMatrix::MakeFromXZ(F,FVector::UpVector).ToQuat()*FQuat(FVector::RightVector,FMath::DegreesToRadians(-12.f));
   Sheet->SetActorLocationAndRotation(M->GetSocketLocation(TEXT("RightHand"))+F*7.f+FVector(0,0,13),SheetQ);
  }
 }
}
void UDvorPrologue::SetCaptiveFocus(float Distance,float FStop)
{
 auto* P=Player.Get();if(!P||!P->Camera)return;
 FPostProcessSettings& S=P->Camera->PostProcessSettings;
 S.bOverride_DepthOfFieldFocalDistance=true;S.DepthOfFieldFocalDistance=FMath::Max(10.f,Distance);
 S.bOverride_DepthOfFieldFstop=true;S.DepthOfFieldFstop=FStop;P->Camera->PostProcessBlendWeight=1.f;bDofSet=true;
}
void UDvorPrologue::ClearCaptiveFocus()
{
 auto* P=Player.Get();if(!P||!P->Camera||!bDofSet)return;
 FPostProcessSettings& S=P->Camera->PostProcessSettings;
 S.bOverride_DepthOfFieldFocalDistance=false;S.bOverride_DepthOfFieldFstop=false;bDofSet=false;
}

void UDvorPrologue::CreateVaccineProps()
{
 for(auto* A:{Syringe.Get(),Vial.Get()})if(A)A->Destroy();
 auto Make=[this](bool IsSyringe)->AActor*
 {
  AActor* A=GetWorld()->SpawnActor<AActor>();if(!A)return nullptr;
  auto* Root=NewObject<USceneComponent>(A);A->SetRootComponent(Root);Root->RegisterComponent();
  A->Tags.Add(TEXT("DvorCaptiveVaccine"));Spawned.Add(A);
  auto Part=[&](const FVector& L,const FVector& Size,const FLinearColor& Tint,const TCHAR* Shape=TEXT("Cylinder"))
  {
   auto* C=NewObject<UStaticMeshComponent>(A);C->SetupAttachment(Root);
   C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Engine/BasicShapes/%s.%s"),Shape,Shape)));
   C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetCanEverAffectNavigation(false);
   if(auto* Mat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/Materials/Instances/MI_Col_CigPaper.MI_Col_CigPaper")))
    if(auto* MID=UMaterialInstanceDynamic::Create(Mat,C)){MID->SetVectorParameterValue(TEXT("Tint"),Tint);C->SetMaterial(0,MID);}
   C->SetRelativeLocation(L);C->SetRelativeScale3D(Size/100.f);C->RegisterComponent();
  };
  if(IsSyringe){
   Part(FVector(0,0,0),FVector(1.9f,1.9f,9),FLinearColor(.7f,.74f,.7f));
   Part(FVector(0,0,-6),FVector(.7f,.7f,4),FLinearColor(.16f,.25f,.2f));
   Part(FVector(0,0,-8),FVector(3,3,.5f),FLinearColor(.7f,.74f,.7f));
   Part(FVector(0,0,5.2f),FVector(1.3f,1.3f,1.6f),FLinearColor(.15f,.38f,.26f));
   Part(FVector(0,0,7),FVector(.13f,.13f,2),FLinearColor(.65f,.67f,.66f));
   for(int32 I=0;I<5;++I)Part(FVector(.95f,0,-3+I*1.25f),FVector(.04f,.9f,.11f),FLinearColor(.04f,.05f,.04f),TEXT("Cube"));
  }else{
   Part(FVector(0,0,0),FVector(3.8f,3.8f,6),FLinearColor(.18f,.3f,.19f));
   Part(FVector(0,0,3.3f),FVector(2.4f,2.4f,1),FLinearColor(.4f,.42f,.4f));
   Part(FVector(0,0,-.2f),FVector(3.86f,3.86f,2.7f),FLinearColor(.7f,.67f,.51f));
  }
  return A;
 };
 Syringe=Make(true);Vial=Make(false);
 if(Syringe.IsValid()){Syringe->Tags.Add(TEXT("DvorCaptiveSyringe"));Syringe->SetActorScale3D(FVector(SyrScale));}
 SyringeGrip=NeedleNeck=NeedleAim=SyringeOffPaw=-1.f;
}
void UDvorPrologue::CreateSheet()
{
 // the consent form the cat holds out: a sheet of paper with lines of print, a box with a tick and a place for the signature
 if(AActor* Old=Sheet.Get())Old->Destroy();
 AActor* A=GetWorld()->SpawnActor<AActor>();if(!A)return;
 auto* Root=NewObject<USceneComponent>(A);A->SetRootComponent(Root);Root->RegisterComponent();
 A->Tags.Add(TEXT("DvorCaptiveSheet"));Spawned.Add(A);
 UStaticMesh* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
 UMaterialInterface* Mat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/Materials/Instances/MI_Col_CigPaper.MI_Col_CigPaper"));
 // the sheet faces -X of the actor (toward the hero when the actor looks at him): X = thickness, Y = across, Z = up
 auto Part=[&](const FVector& L,const FVector& Size,const FLinearColor& Tint)
 {
  auto* C=NewObject<UStaticMeshComponent>(A);C->SetupAttachment(Root);C->SetStaticMesh(Cube);
  C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetCanEverAffectNavigation(false);C->SetCastShadow(false);
  if(Mat)if(auto* MID=UMaterialInstanceDynamic::Create(Mat,C)){MID->SetVectorParameterValue(TEXT("Tint"),Tint);C->SetMaterial(0,MID);}
  C->SetRelativeLocation(L);C->SetRelativeScale3D(Size/100.f);C->RegisterComponent();
 };
 const FLinearColor Paper(.78f,.76f,.7f),Ink(.03f,.03f,.035f),Pink(.85f,.25f,.5f);
 Part(FVector(0,0,0),FVector(.12f,21.f,29.7f),Paper);
 Part(FVector(.1f,0,12.2f),FVector(.1f,13.f,1.5f),Pink);                       // the heading of «Гармония»
 for(int32 I=0;I<9;++I)Part(FVector(.1f,(I%3==2)?2.f:0.f,8.6f-I*1.75f),FVector(.1f,(I%3==2)?13.f:17.f,.42f),Ink);
 // the box with the tick and the line for the signature
 Part(FVector(.1f,-7.2f,-9.6f),FVector(.1f,2.2f,.22f),Ink);Part(FVector(.1f,-7.2f,-11.6f),FVector(.1f,2.2f,.22f),Ink);
 Part(FVector(.1f,-8.2f,-10.6f),FVector(.1f,.22f,2.2f),Ink);Part(FVector(.1f,-6.2f,-10.6f),FVector(.1f,.22f,2.2f),Ink);
 Part(FVector(.14f,-7.3f,-10.5f),FVector(.1f,1.5f,.5f),Pink);
 Part(FVector(.1f,1.8f,-11.4f),FVector(.1f,11.f,.2f),Ink);
 Sheet=A;
}

void UDvorPrologue::PlaceChair()
{
 // the rocking chair: tips about the line of its legs on the side it leans to
 const FQuat Q=FQuat(FVector(0,1,0),FMath::DegreesToRadians(RockAngle))*FRotator(0,ChairYaw,0).Quaternion();
 for(auto* A:{ChairBody.Get(),ChairLeg.Get()})if(A)A->SetActorLocationAndRotation(ChairSpot+FVector(RockAngle*.6f,0,FMath::Abs(RockAngle)*.25f),Q);
}

void UDvorPrologue::UpdateRig(float Dt,bool bCamera,float Strain)
{
 if(!Rig||!Rig->IsBound())return;
 FRotator Look(-6.f,0.f,0.f);
 if(auto* C=PC()){const FRotator CR=C->GetControlRotation();Look=FRotator(FRotator::NormalizeAxis(CR.Pitch),FRotator::NormalizeAxis(CR.Yaw-ChairFacing),0.f);}
 const FTransform Now=ChairBody.IsValid()?ChairBody->GetActorTransform():FTransform(FRotator(0,ChairYaw,0),ChairSpot);
 Rig->Update(Dt,Now,Look,bCamera,Strain);
}

void UDvorPrologue::StartCaptive()
{
 auto* P=Player.Get();if(!P)return;
 SceneTime=0;ScriptLine=0;RockAngle=RockVel=0;RockSign=0;bRockUsed=false;RockMeter=0;DangerMeter=0;bTipped=false;bInjected=false;Title.Empty();SubTitle.Empty();StoryPrompt.Empty();
 RockBufDir=RockBufT=0.f;RockCueDir=RockCueGlow=RockPushFlash=RockPushQuality=0.f;ClearCaptiveFocus();EndSlowMo();HitTime=-1.f;
 for(auto& C:ChairChunks)if(C.IsValid())C->Destroy();ChairChunks.Reset();
 CaptorDrift=ChairFloorError=ChairTravel=PickupHandError=0.f;LowestFallEye=10000.f;AutoLegPickups=0;bLegGripped=false;
 Pending.Empty();LineLeft=0;CreakCool=PrevRockVel=0;
 for(auto* A:{ChairBroken.Get(),LegPickup.Get()})if(A)A->Destroy();
 ChairBroken.Reset();LegPickup.Reset();
 if(AActor* Old=Sheet.Get())Old->Destroy();Sheet.Reset();
 // stage 38: the talk and the doctor's clock. A second try starts at the fox's last word, not from the awakening.
 ScriptLines=int32(UE_ARRAY_COUNT(CaptiveScript));LinesShown=0;NeedleAt=-1.f;SheetAt=-1.f;InjectAt=0.f;bRockEver=false;
 bPrep=CaptiveTries>0;RaccoonT=CaptiveTries>0?14.f:0.f;
 ScriptLine=CaptiveTries>0?CaptiveNeedleLine-1:0;NextLineAt=CaptiveTries>0?1.6f:1.8f;
 for(float& W:TalkW)W=0.f;
 SetStage(EDvorPrologue::Captive,TEXT(""));
 if(SceneCamera.IsValid())SceneCamera->Destroy();
 if(auto* C=PC())C->SetViewTargetWithBlend(P,0.f);
 P->GetMesh()->SetHiddenInGame(false);
 // The desk chair is the one they tied him to.
 if(HiddenDeskChair.Num()==0)for(TActorIterator<AActor> It(GetWorld());It;++It)
  if(It->GetActorNameOrLabel().StartsWith(TEXT("S16K_Mesh_Chair"))){It->SetActorHiddenInGame(true);It->SetActorEnableCollision(false);HiddenDeskChair.Add(*It);}
 // stage 38: the chair looks where the tied man looks - at the captors (it stood a quarter turn off: he sat across it)
 ChairYaw=ChairFacing+CvChairYaw.GetValueOnGameThread();
 const FTransform ChairXf(FRotator(0,ChairYaw,0),ChairSpot,FVector(.01f));
 if(!ChairBody.IsValid())ChairBody=SpawnProp(TEXT("/Game/Dvor2007/ThirdParty/Meshy/Room/chair_wooden_breakable/chair_body.chair_body"),ChairXf,false,TEXT("DvorCaptiveChair"));
 if(!ChairLeg.IsValid())ChairLeg=SpawnProp(TEXT("/Game/Dvor2007/ThirdParty/Meshy/Room/chair_wooden_breakable/chair_leg_FL.chair_leg_FL"),ChairXf,false,TEXT("DvorCaptiveChair"));
 for(auto* A:{ChairBody.Get(),ChairLeg.Get()})if(A){A->SetActorTransform(ChairXf);A->SetActorHiddenInGame(false);}
 P->GetCharacterMovement()->StopMovementImmediately();P->GetCharacterMovement()->DisableMovement();
 P->SetActorLocation(ChairSpot+FVector(0,6,92),false,nullptr,ETeleportType::TeleportPhysics);
 P->SetActorRotation(FRotator(0,ChairFacing,0));
 P->Camera->bUsePawnControlRotation=true;P->Camera->SetRelativeRotation(FRotator::ZeroRotator);P->Camera->ClearAdditiveOffset();
 P->Camera->SetRelativeLocation(FVector(0,0,P->EyeHeight-38.f));
 // he comes to with his head down: the first thing he sees is his own tied hands
 if(auto* C=PC())C->SetControlRotation(FRotator(CaptiveTries>0?-6.f:CvPitchMin.GetValueOnGameThread()+2.f,ChairFacing,0));
 if(P->MeleeKit)P->MeleeKit->TakeAll();
 if(P->Hands){P->Hands->AddTickPrerequisiteComponent(this);P->Hands->Interrupt(TEXT("captivity"));P->Hands->SetStoryPose(FVector::ZeroVector,FQuat::Identity,FVector::ZeroVector,FQuat::Identity,0,0,0);}
 PrepareWorld();SetupPuppets();
 // stage 38: his own body on the chair and the ropes (the clothes line from his balcony)
 if(!Rig){Rig=NewObject<UDvorCaptiveRig>(P);Rig->RegisterComponent();}
 const bool bTied=Rig->Begin(P,FTransform(FRotator(0,ChairYaw,0),ChairSpot),ChairFacing);
 UpdateRig(0.f,true,0.f);
 // how the chair stands to the captors: its front against the way to the middle of them
 {
  FVector Mid=FVector::ZeroVector;int32 N=0;
  for(const FPuppet& Pp:Puppets)if(Pp.A.IsValid()){Mid+=Pp.Stand;++N;}
  ChairFacingError=0.f;
  if(N>0)
  {
   const FVector To=(Mid/float(N)-ChairSpot).GetSafeNormal2D();
   // the model's front is its +Y
   const FVector Front=FRotator(0,ChairYaw,0).RotateVector(FVector(0,1,0));
   ChairFacingError=FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(float(Front|To),-1.f,1.f)));
  }
 }
 Black=1;
 UE_LOG(LogTemp,Display,TEXT("DVOR_STORY captive start tries=%d puppets=%d tied=%d chair_yaw=%.0f facing_error=%.1f lines=%d"),CaptiveTries,Puppets.Num(),bTied?1:0,ChairYaw,ChairFacingError,ScriptLines);
}
void UDvorPrologue::TickCaptive(float Dt)
{
 auto* P=Player.Get();if(!P)return;SceneTime+=Dt;const float T=SceneTime;
 // Waking up: two heavy blinks.
 if(!bInjected)Black=FMath::Clamp(1.f-Ease(T/1.7f)+.55f*Bump(T,.85f,1.3f),0.f,1.f);
 // The talk: one line after another, each stays as long as it takes to read; the cues move the doctor and the cat.
 if(!bInjected&&ScriptLine<ScriptLines&&T>=NextLineAt)
 {
  const FCaptiveLine& L=CaptiveScript[ScriptLine];
  const float Sec=FMath::Max(1.5f,FCString::Strlen(L.Text)/FMath::Max(8.f,CvTalkPace.GetValueOnGameThread())+.8f);
  Say(L.Who,L.Text,Sec);
  NextLineAt=T+Sec+.15f;++ScriptLine;++LinesShown;
  if(L.Cue==1)bPrep=true;
  if(L.Cue==2){NeedleAt=T;RaccoonT=FMath::Max(RaccoonT,19.f);}
  if(L.Cue==3){SheetAt=T;CreateSheet();}
 }
 // the doctor's clock: draws the serum (up to 8), shows the syringe from his first words (8..19), walks in and brings the needle (19..30)
 if(IsNeedle())RaccoonT+=Dt;
 else RaccoonT=FMath::Min(RaccoonT+Dt,bPrep?18.9f:7.9f);
 if(bPrep&&RaccoonT<8.f)RaccoonT=8.f;
 if((IsNeedle()||bRockEver||CaptiveTries>0)&&!bInjected)StoryPrompt=TEXT("A / D — раскачать стул: жми туда, куда он идёт, сильнее всего — на середине маха");
 // The cast stays planted throughout captivity; preparation is a hand gesture, never a patrol.
 DangerMeter=FMath::Clamp((RaccoonT-19.f)/NeedleSeconds,0.f,1.f);
 TickPuppets(Dt);
 // Look stays free but limited to what a tied man can turn to. He comes to with the head down on his own tied hands.
 if(auto* C=PC()){const FRotator CR=C->GetControlRotation();
  const float Wake=CaptiveTries>0?0.f:1.f-Ease((T-2.7f)/1.9f);
  float Y=FMath::Clamp(FRotator::NormalizeAxis(CR.Yaw-ChairFacing),-78.f,78.f);
  float Pi=FMath::Clamp(FRotator::NormalizeAxis(CR.Pitch),CvPitchMin.GetValueOnGameThread(),32.f);
  // while he lifts the head the look is led from his hands to the captors; then it is the player's
  if(Wake>0.f){Pi=FMath::Lerp(-6.f,CvPitchMin.GetValueOnGameThread()+2.f,Wake);Y*=1.f-Wake;}
  C->SetControlRotation(FRotator(Pi,ChairFacing+Y,0));}
 // Rocking: a damped pendulum pumped by A/D in time with the swing.
 if(!bInjected&&T>.5f)
 {
  // Stage 34: a press is kept for 0.35 s and lands as soon as the chair swings that way (early presses are no longer
  // lost or turned into a brake). One push per half swing; it is strongest through the middle of the swing and weak at the
  // ends, so a rhythm tips the chair in ~3 s while mashing at the ends stalls. A retry gives a wider margin.
  if(auto* C=PC())
  {
   if(C->WasInputKeyJustPressed(EKeys::A)||C->WasInputKeyJustPressed(EKeys::Left)){RockBufDir=-1.f;RockBufT=.35f;UE_LOG(LogTemp,Display,TEXT("DVOR_ROCK press A t=%.2f ang=%.1f vel=%.1f used=%d"),T,RockAngle,RockVel,bRockUsed?1:0);}
   if(C->WasInputKeyJustPressed(EKeys::D)||C->WasInputKeyJustPressed(EKeys::Right)){RockBufDir=1.f;RockBufT=.35f;UE_LOG(LogTemp,Display,TEXT("DVOR_ROCK press D t=%.2f ang=%.1f vel=%.1f used=%d"),T,RockAngle,RockVel,bRockUsed?1:0);}
  }
  RockBufT-=Dt;
  const float Omega=4.58f;   // sqrt(21): ~1.37 s swing period
  const float Amp=FMath::Sqrt(FMath::Square(RockAngle)+FMath::Square(RockVel/Omega));
  const bool AtRest=Amp<1.5f;
  if(RockBufT>0.f&&!bRockUsed&&(AtRest||RockVel*RockBufDir>3.f))
  {
   const float Q=AtRest?1.f:FMath::Clamp(1.f-FMath::Abs(RockAngle)/FMath::Max(4.f,Amp),CaptiveTries>0?.6f:.5f,1.f);
   RockVel+=RockBufDir*(26.f+.12f*FMath::Abs(RockVel))*Q*(CaptiveTries>0?1.15f:1.f);
   bRockUsed=true;RockSign=RockBufDir>0.f?1:-1;RockBufT=0.f;RockPushFlash=1.f;RockPushQuality=Q;bRockEver=true;
   UE_LOG(LogTemp,Display,TEXT("DVOR_ROCK push dir=%.0f q=%.2f t=%.2f ang=%.1f vel=%.1f amp=%.1f"),RockBufDir,Q,T,RockAngle,RockVel,Amp);
   if(P->MeleeHard)UGameplayStatics::PlaySoundAtLocation(this,P->MeleeHard,ChairSpot,.16f+.22f*Q,.48f+.25f*Q);
  }
  RockPushFlash=FMath::Max(0.f,RockPushFlash-Dt*3.f);
  RockCueDir=RockVel>3.f?1.f:(RockVel<-3.f?-1.f:0.f);
  RockCueGlow=AtRest?1.f:FMath::Clamp(1.f-FMath::Abs(RockAngle)/FMath::Max(4.f,Amp),0.f,1.f);
  // ~1.37 s swing period.
  RockVel+=(-21.f*RockAngle-.3f*RockVel)*Dt;RockAngle+=RockVel*Dt;
  {const int32 Sg=RockVel>6.f?1:(RockVel<-6.f?-1:RockSign);if(Sg!=RockSign){RockSign=Sg;bRockUsed=false;}}
  CreakCool-=Dt;
  if(FMath::Sign(RockVel)!=FMath::Sign(PrevRockVel)&&FMath::Abs(RockAngle)>5.f&&CreakCool<=0.f&&P->MeleeHard){UGameplayStatics::PlaySoundAtLocation(this,P->MeleeHard,ChairSpot,.25f,.55f);CreakCool=.3f;}
  PrevRockVel=RockVel;
  RockMeter=FMath::Max(FMath::Abs(RockAngle)/15.f,RockMeter-Dt*.6f);
  PlaceChair();
  if(FMath::Abs(RockAngle)>15.f){UpdateRig(Dt,true,1.f);StartBreakout();return;}
 }
 // stage 38: the body, the eyes and the ropes go with the chair; a push strains the wrists against the rope
 UpdateRig(Dt,true,RockPushFlash);
 // Too slow: the vaccine goes in, the scene restarts.
 if(RaccoonT>19.f+NeedleSeconds&&!bTipped&&!bInjected){bInjected=true;InjectAt=T;Flash=1.f;StoryPrompt.Empty();Title=TEXT("ВАКЦИНА ВВЕДЕНА…");SubTitle=TEXT("Раскачивай стул: один толчок на каждый мах, в ту сторону, куда он идёт");LineLeft=0;}
 if(bInjected){Black=Ease((T-InjectAt)/.7f);if(T>InjectAt+3.5f){++CaptiveTries;StartCaptive();}}
}
void UDvorPrologue::StartBreakout()
{
 auto* P=Player.Get();if(!P||bTipped)return;
 bTipped=true;FallSide=RockAngle>=0?1.f:-1.f;SceneTime=0;bControlBack=false;bFightSpawned=false;bFightAlerted=false;bLegGripped=false;
 ClearCaptiveFocus();RockCueDir=RockCueGlow=RockPushFlash=0.f;
 StoryPrompt.Empty();DangerMeter=RockMeter=0;Pending.Empty();LineLeft=0;
 P->CancelStrike();P->GetCharacterMovement()->StopMovementImmediately();P->GetCharacterMovement()->DisableMovement();
 // stage 38: the chair and the tied man on it stand as the rocking left them (also when automation jumps straight here)
 PlaceChair();UpdateRig(0.f,true,1.f);
 // Capture the rendered view, including the last rocking offset: no snap when the cutscene takes over.
 FMinimalViewInfo View;P->Camera->GetCameraView(0.f,View);
 FallEyeFrom=View.Location;FallViewFrom=View.Rotation.Quaternion();
 P->Camera->bUsePawnControlRotation=false;P->Camera->ClearAdditiveOffset();
 P->Camera->SetWorldLocationAndRotation(FallEyeFrom,FallViewFrom);
 FallChairFrom=ChairBody.IsValid()?ChairBody->GetActorTransform():FTransform(FRotator(0,ChairYaw,0),ChairSpot,FVector(.01f));
 FallFloorEye=ChairSpot+FVector(FallSide*30.f,-18.f,30.f);
 // Stage 34: the fall starts from the rocking tilt and its speed, around the floor edge on the falling side.
 FallTheta0=FallTheta=FMath::Clamp(FMath::Abs(RockAngle),8.f,20.f);FallOmega=FMath::Clamp(FMath::Abs(RockVel)*.35f,10.f,40.f);HitTime=-1.f;
 FallPivot=FVector(ChairSpot.X+FallSide*21.f,ChairSpot.Y,ChairSpot.Z);
 for(auto& C:ChairChunks)if(C.IsValid())C->Destroy();ChairChunks.Reset();
 if(P->MeleeHard)UGameplayStatics::PlaySoundAtLocation(this,P->MeleeHard,ChairSpot,.3f,.42f);   // the joints creak on two legs
 StandingEye=P->GetActorLocation()+FVector(0,0,P->EyeHeight);
 FloorGrip=ChairSpot+FVector(FallSide*38.f,-52.f,5.f);
 // Reach over the shaft with the palm facing the floor; the wrist stays above the rug.
 FloorGripQ=FRotator(0,ChairFacing+FallSide*25.f,-85.f).Quaternion();
 SetStage(EDvorPrologue::Breakout,TEXT(""));
 UE_LOG(LogTemp,Display,TEXT("DVOR_STORY breakout side=%.0f tries=%d"),FallSide,CaptiveTries);
}
void UDvorPrologue::EndSlowMo()
{
 if(!bSlowMo)return;bSlowMo=false;UGameplayStatics::SetGlobalTimeDilation(this,1.f);
}
void UDvorPrologue::BreakChair(const FTransform& ChairXf,const FVector& EyeAtHit)
{
 static const TCHAR* Names[]={TEXT("Back"),TEXT("Seat"),TEXT("LegBL"),TEXT("LegBR"),TEXT("LegFR"),TEXT("Rail")};
 FRandomStream Rs(int32(CaptiveTries*7+13));
 for(const TCHAR* N:Names)
 {
  const FString Path=FString::Printf(TEXT("/Game/Dvor2007/Prologue34/ChairChunks/SM_ChairChunk_%s.SM_ChairChunk_%s"),N,N);
  AStaticMeshActor* C=SpawnProp(*Path,ChairXf,true,TEXT("DvorChairChunk"));if(!C)continue;
  auto* M=C->GetStaticMeshComponent();
  // Pieces never fly into the face: away from the hero's head, along the floor, a little up, tumbling.
  const FVector Ctr=M->Bounds.Origin;
  FVector Away=(Ctr-EyeAtHit);Away.Z=0.f;Away=Away.GetSafeNormal();if(Away.IsNearlyZero())Away=FVector(FallSide,0,0);
  const bool Seat=FString(N)==TEXT("Seat");
  const float Speed=Seat?60.f:Rs.FRandRange(150.f,260.f);
  M->SetPhysicsLinearVelocity((Away+FVector(0,0,Seat?.15f:Rs.FRandRange(.25f,.6f))).GetSafeNormal()*Speed);
  M->SetPhysicsAngularVelocityInDegrees(FVector(Rs.FRandRange(-1.f,1.f),Rs.FRandRange(-1.f,1.f),Rs.FRandRange(-1.f,1.f))*Rs.FRandRange(180.f,420.f));
  M->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);   // debris never blocks the hero getting up
  ChairChunks.Add(C);
 }
 UE_LOG(LogTemp,Display,TEXT("DVOR_CAPTIVE chair_break chunks=%d"),ChairChunks.Num());
}
void UDvorPrologue::TickBreakout(float Dt)
{
 auto* P=Player.Get();if(!P||!P->Camera)return;const float Prev=SceneTime;SceneTime+=Dt;const float T=SceneTime;
 if(bSlowMo&&FPlatformTime::Seconds()>=SlowMoUntil)EndSlowMo();
 const FQuat Upright=FRotator(0,ChairYaw,0).Quaternion();
 auto ChairQ=[&](float Theta){return FQuat(FVector::RightVector,FMath::DegreesToRadians(FallSide*Theta))*Upright;};
 // stage 38: while he is still tied the body and the ropes fall with the chair, and the eyes fall exactly with them
 const bool bTied=Rig&&Rig->IsBound();
 // --- the fall: a short teeter on two legs, then gravity tips it over the floor edge (inverted pendulum) ---
 constexpr float Teeter=.3f;
 if(HitTime<0.f)
 {
  if(T<Teeter)FallOmega=FMath::Max(5.f,FallOmega-Dt*90.f);                                  // balancing on two legs
  else FallOmega+=Dt*705.f*FMath::Sin(FMath::DegreesToRadians(FMath::Max(FallTheta,4.f)));     // g/L ~ 12.3 1/s^2
  FallTheta=FMath::Min(88.f,FallTheta+FallOmega*Dt);
 }
 // The view starts at the rocking tilt and ends lying flat: the remaining rotation is stretched to the full 88 degrees.
 const float Rot=bTied?FallTheta-FallTheta0:(FallTheta-FallTheta0)*88.f/FMath::Max(1.f,88.f-FallTheta0);
 const FQuat ArcQ(FVector::RightVector,FMath::DegreesToRadians(FallSide*Rot));
 const FQuat ChairArcQ(FVector::RightVector,FMath::DegreesToRadians(FallSide*(FallTheta-FallTheta0)));
 // Chair: rotates about the pivot edge, the bottom stays on the floor.
 if(HitTime<0.f)for(auto* C:{ChairBody.Get(),ChairLeg.Get()})if(C)
 {
  const FQuat Q=ChairQ(FallTheta);
  FTransform X=OnFloor(ChairBody.IsValid()?ChairBody->GetStaticMeshComponent()->GetStaticMesh():C->GetStaticMeshComponent()->GetStaticMesh(),
                       FallPivot+ChairArcQ.RotateVector(FallChairFrom.GetLocation()-FallPivot),Q,ChairSpot.Z);
  C->SetActorTransform(X);
 }
 // Camera: the head travels on the same arc and rolls with the chair.
 FVector Eye=FallPivot+ArcQ.RotateVector(FallEyeFrom-FallPivot);
 FQuat Look=ArcQ*FallViewFrom;
 Eye.Z=FMath::Max(Eye.Z,ChairSpot.Z+20.f);
 if(HitTime<0.f&&FallTheta>=88.f)
 {
  HitTime=T;Flash=.25f;FallFloorEye=Eye;
  // The leg lands in front of the face, a little toward the chair: always within arm's reach of where the head ended up.
  FloorGrip=FVector(Eye.X-FallSide*22.f,Eye.Y-38.f,ChairSpot.Z+5.f);
  if(P->MeleeHard)UGameplayStatics::PlaySoundAtLocation(this,P->MeleeHard,Eye,.9f,.62f);
  if(P->MeleeFlesh)UGameplayStatics::PlaySoundAtLocation(this,P->MeleeFlesh,Eye,.35f,.6f);
  const FTransform ChairXf=ChairBody.IsValid()?ChairBody->GetActorTransform():FTransform(ChairQ(88.f),ChairSpot,FVector(.01f));
  for(auto* C:{ChairBody.Get(),ChairLeg.Get()})if(C)C->SetActorHiddenInGame(true);
  // stage 38: the chair is in pieces - the ropes go slack and stay on the floor, the hands are free
  if(Rig&&Rig->IsBound()){UpdateRig(0.f,false,1.f);Rig->Release();if(P->Hands)P->Hands->SetStoryPose(FVector::ZeroVector,FQuat::Identity,FVector::ZeroVector,FQuat::Identity,0,0,0);}
  BreakChair(ChairXf,Eye);
  if(ChairChunks.Num()==0)
  {   // fallback when the chunk meshes are missing: the old single broken chair
   const FVector ChairEnd=ChairSpot+FVector(FallSide*44.f,32.f,0);
   ChairBroken=SpawnProp(TEXT("/Game/Dvor2007/ThirdParty/Meshy/Room/chair_broken_no_leg/SM_chair_broken_no_leg.SM_chair_broken_no_leg"),FTransform(ChairQ(88.f),ChairEnd,FVector(.01f)),false,TEXT("DvorBrokenChair"));
   if(ChairBroken.IsValid())ChairBroken->SetActorTransform(OnFloor(ChairBroken->GetStaticMeshComponent()->GetStaticMesh(),ChairEnd,ChairQ(88.f),ChairSpot.Z));
  }
  // The detached leg lands in arm's reach. It uses exactly the held model's pivot and orientation.
  const FQuat MeshQ=FloorGripQ*FRotator(-90,0,0).Quaternion();
  LegPickup=SpawnProp(TEXT("/Game/Dvor2007/ThirdParty/Meshy/Room/weapon_chair_leg/SM_weapon_chair_leg.SM_weapon_chair_leg"),
   FTransform(MeshQ,FloorGrip-FloorGripQ.RotateVector(FVector(9,0,0)),FVector(.01f)),false,TEXT("DvorChairLegPickup"));
  if(LegPickup.IsValid())
  {
   UStaticMesh* M=LegPickup->GetStaticMeshComponent()->GetStaticMesh();
   const float Bottom=M->GetBoundingBox().TransformBy(LegPickup->GetActorTransform()).Min.Z;
   const FVector Adjust(0,0,ChairSpot.Z+.5f-Bottom);FloorGrip+=Adjust;
   LegPickup->AddActorWorldOffset(Adjust,false,nullptr,ETeleportType::TeleportPhysics);
  }
  UGameplayStatics::SetGlobalTimeDilation(this,.3f);bSlowMo=true;SlowMoUntil=FPlatformTime::Seconds()+.32;
  UE_LOG(LogTemp,Display,TEXT("DVOR_CAPTIVE floor_contact t=%.3f leg=%d chunks=%d"),T,LegPickup.IsValid(),ChairChunks.Num());
 }
 TickPuppets(Dt);
 // QA on the biggest piece (the seat) or the fallback chair.
 {
  AStaticMeshActor* Q=ChairBroken.Get();
  for(auto& C:ChairChunks)if(C.IsValid()&&C->ActorHasTag(TEXT("DvorChairChunk"))&&C->GetStaticMeshComponent()->GetStaticMesh()&&C->GetStaticMeshComponent()->GetStaticMesh()->GetName().EndsWith(TEXT("Seat")))Q=C.Get();
  if(Q){const FBox B=Q->GetComponentsBoundingBox();ChairFloorError=FMath::Max(ChairFloorError,FMath::Max(0.f,float(ChairSpot.Z-B.Min.Z)));ChairTravel=FMath::Max(ChairTravel,float(FVector::Dist2D(B.GetCenter(),ChairSpot)));}
 }
 // Later beats are timed from the real impact.
 const float H=HitTime>=0.f?HitTime:1e6f;
 const float ReachStart=H+.43f,GripT=H+1.18f,RiseS=H+1.88f,RiseE=H+3.43f,CtrlT=H+3.78f;
 FRotator FloorLook=(FloorGrip-FallFloorEye).Rotation();FloorLook.Roll=FallSide*8.f;
 if(HitTime>=0.f)
 {
  const float S=T-H;
  Eye=FallFloorEye;
  // Bounce, shake and a ringing blink; then the gaze settles on the leg.
  const float Shake=FMath::Exp(-S*7.f);
  Eye+=FVector(FMath::Sin(S*61.f),FMath::Sin(S*47.f+1.f),FMath::Sin(S*53.f+2.f))*2.2f*Shake;
  const FQuat ImpactQ=Look*FQuat(FVector::ForwardVector,FMath::DegreesToRadians(FallSide*6.f*Shake*FMath::Sin(S*30.f)));
  Look=FQuat::Slerp(ImpactQ,FloorLook.Quaternion(),Ease(S/.55f));
  if(T>RiseS)
  {
   const float A=Ease((T-RiseS)/(RiseE-RiseS));
   Eye=FMath::Lerp(FallFloorEye,StandingEye,A);
   FRotator Stand(-6,ChairFacing,0);Stand.Roll=-FallSide*5.f*Bump(T,RiseS+.9f,RiseE+.25f);   // a stumble while getting up
   Look=FQuat::Slerp(FloorLook.Quaternion(),Stand.Quaternion(),A);
  }
 }
 LowestFallEye=FMath::Min(LowestFallEye,float(Eye.Z-ChairSpot.Z));
 P->Camera->ClearAdditiveOffset();P->Camera->SetWorldLocationAndRotation(Eye,Look);
 // stage 38: still tied - the body, the ropes and the tied hands go down with the chair
 const bool bStillTied=Rig&&Rig->IsBound();
 if(bStillTied)UpdateRig(Dt,false,1.f);
 Black=HitTime>=0.f?.22f*Bump(T,H,H+.25f):0.f;
 const FTransform Cam(Look,Eye);
 FVector GripCam=Cam.InverseTransformPosition(FloorGrip);
 FQuat GripQ=Cam.InverseTransformRotation(FloorGripQ);
 const FVector FloorWrist(-1,7,0),HeldWrist(-1,2.6f,-1.6f);
 FVector RH=GripCam+GripQ.RotateVector(FloorWrist);
 const float Reach=Ease((T-ReachStart)/(GripT-ReachStart));
 RH=FMath::Lerp(FVector(23,17,-26),RH,Reach);
 const float Lift=Ease((T-GripT)/.65f);
 const float Rise=Ease((T-RiseS)/(RiseE-RiseS));
 if(T>=GripT)
 {
  if(!bLegGripped)
  {
   bLegGripped=true;++AutoLegPickups;
   if(P->Hands)PickupHandError=P->Hands->StoryHandTargetError;
   if(P->MeleeKit){P->MeleeKit->Give(EDvorKitWeapon::Knife,false);P->MeleeKit->Give(EDvorKitWeapon::ChairLeg,true);}
   if(LegPickup.IsValid())LegPickup->Destroy();LegPickup.Reset();
   UE_LOG(LogTemp,Display,TEXT("DVOR_CAPTIVE auto_grip t=%.3f hand_error=%.2f wrist=%s target=%s"),T,PickupHandError,
    P->Hands?*P->Hands->GetBoneWorld(TEXT("hand_r")).ToCompactString():TEXT("none"),*Cam.TransformPosition(RH).ToCompactString());
  }
  const FVector RaisedGrip=FloorGrip+FVector(0,0,22)-FRotator(0,ChairFacing,0).RotateVector(FVector(10,0,0));
  GripCam=Cam.InverseTransformPosition(FMath::Lerp(FloorGrip,RaisedGrip,Lift));
  GripCam=FMath::Lerp(GripCam,FVector(39,18,-17),Rise);
  GripQ=Cam.InverseTransformRotation(FQuat::Slerp(FloorGripQ,FRotator(65,ChairFacing+10,-14).Quaternion(),Lift));
  GripQ=FQuat::Slerp(GripQ,FRotator(55,4,-14).Quaternion(),Rise);
  if(P->MeleeKit)P->MeleeKit->SetCinematicGrip(GripCam,GripQ.Rotator());
  RH=GripCam+GripQ.RotateVector(FMath::Lerp(FloorWrist,HeldWrist,Lift));
 }
 const FVector Brace=Cam.InverseTransformPosition(FallFloorEye+FRotator(0,ChairFacing,0).RotateVector(FVector(24,-24,0))+FVector(0,0,-23));
 const FVector LH=FMath::Lerp(Brace,FVector(31,-19,-17),Rise);
 const FQuat PalmDown=FRotator(-18,0,75).Quaternion(),Guard=FRotator(80,0,0).Quaternion();
 const float GripCurl=FMath::Lerp(.15f,.65f,Ease((T-(GripT-.25f))/.25f));
 if(P->Hands&&!bStillTied)P->Hands->SetStoryPose(RH,GripQ,LH,FQuat::Slerp(PalmDown,Guard,Rise),FMath::Lerp(GripCurl,1.18f,Lift),FMath::Lerp(.12f,1.25f,Rise),
  HitTime>=0.f?Ease((T-H-.11f)/.3f):0.f,HitTime>=0.f?Ease((T-H-.13f)/.55f)*(1.f-Rise):0.f);
 if(T>=CtrlT)
 {
  EndSlowMo();
  bControlBack=true;Black=Flash=0;
  if(auto* C=PC())C->SetControlRotation(FRotator(-6,ChairFacing,0));
  P->Camera->SetRelativeLocationAndRotation(FVector(0,0,P->EyeHeight),FRotator::ZeroRotator);P->Camera->bUsePawnControlRotation=true;
  if(P->Hands)P->Hands->ClearStoryPose();
  for(auto* A:{Syringe.Get(),Vial.Get(),Sheet.Get()})if(A)A->Destroy();Syringe.Reset();Vial.Reset();Sheet.Reset();
  P->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
  SetStage(EDvorPrologue::Fight,TEXT("Отбиться"));SpawnFighters();bFightAlerted=true;SceneTime=0;
  Say(TEXT("Лис"),TEXT("Держите его! Нежно!"),2.f);
  P->ShowLegend(7.f);
  UE_LOG(LogTemp,Display,TEXT("DVOR_CAPTIVE handoff armed=%d pickups=%d drift=%.2f floor_error=%.2f chair_travel=%.1f eye_min=%.1f"),P->MeleeKit&&P->MeleeKit->HasLeg(),AutoLegPickups,CaptorDrift,ChairFloorError,ChairTravel,LowestFallEye);
 }
}
bool UDvorPrologue::TryInteract()
{
 // Captivity uses A/D, and the cinematic pickup is automatic. E cannot skip it or start AI early.
 // Stage 36: the tasting table in the yard - one bottle of «НЯ!» per press while the pockets have room.
 auto* P=Player.Get();
 if(Stage==EDvorPrologue::Yard&&P&&P->Hands&&StandLeft()>0&&FVector::Dist2D(P->GetActorLocation(),StandAt)<240.f)
 {
  if(P->Hands->AddBeer(2,1)>0)
  {
   if(AActor* B=StandBottles[StandTaken].Get())B->Destroy();
   if(StandNecks.IsValidIndex(StandTaken))if(AActor* N=StandNecks[StandTaken].Get())N->Destroy();
   ++StandTaken;
   UE_LOG(LogTemp,Display,TEXT("DVOR_STORY stand bottle taken=%d left=%d"),StandTaken,StandLeft());
  }
  return true;
 }
 return false;
}

// ------------------------------------------------------------------ stage 36: stairwell, entrance door, the yard horde
static TAutoConsoleVariable<int32> CVarOutbreak(TEXT("dvor.outbreak"),1,TEXT("1 = the yard after the entrance door is an outbreak (fire, wrecks, the cordon, neighbours caught before the hero's eyes, the crates of the delivery van); 0 = the old quiet yard with the tasting table. Read when the yard is built."));
void UDvorPrologue::Announce(const FString& Text,float Seconds)
{
 ++Announcements;Queue(TEXT("Громкоговоритель"),Text,Seconds);
}
bool UDvorPrologue::OnHeroRespawn(FVector& At,float& Yaw)
{
 if(!Enabled||Stage!=EDvorPrologue::Yard)return false;
 ++YardDeaths;At=FVector(470,-4400,96);Yaw=150.f;
 if(Horde)Horde->Restart();
 Pending.Empty();
 Queue(TEXT("Громкоговоритель"),TEXT("Гражданин, не притворяйтесь. Мы видели, вы моргнули."),4.2f);
 UE_LOG(LogTemp,Display,TEXT("DVOR_STORY yard respawn deaths=%d"),YardDeaths);
 return true;
}
void UDvorPrologue::StartStairs()
{
 SetStage(EDvorPrologue::Stairs,TEXT("Спуститься во двор"));SceneTime=0;bStairsAmbush=false;
 Queue(TEXT("Серёга"),TEXT("Третий этаж, лифта нет. Зато внизу, судя по звукам, меня уже ждут."),4.6f);
}
void UDvorPrologue::TickStairs(float Dt)
{
 auto* P=Player.Get();if(!P)return;SceneTime+=Dt;const FVector L=P->GetActorLocation();
 if(!bStairsAmbush&&L.Z<430.f)
 {
  // one flight above the lobby: two of them are waiting at the mailboxes
  bStairsAmbush=true;
  if(!Horde){Horde=NewObject<UDvorHordeDirector>(P);Horde->RegisterComponent();}
  const FVector A(600,-4690,95),B(520,-4760,95);
  Horde->SpawnNow(TEXT("fox"),&A);Horde->SpawnNow(TEXT("hyena"),&B);
  Queue(TEXT("Лис"),TEXT("Гражданин, вы куда без прививки? Стойте, мы только обнять."),4.2f);
 }
 if(L.Z<210.f&&L.Y>-4470.f)StartYardLoading();   // out through the entrance door
}
void UDvorPrologue::StartYardLoading()
{
 auto* P=Player.Get();if(!P)return;
 SceneTime=0;Pending.Empty();LineLeft=0;bYardBuilt=false;
 SetStage(EDvorPrologue::YardLoading,TEXT(""));
 P->CancelStrike();P->GetCharacterMovement()->StopMovementImmediately();P->GetCharacterMovement()->DisableMovement();
 if(P->Hands)P->Hands->Interrupt(TEXT("story"));
}
void UDvorPrologue::TickYardLoading(float Dt)
{
 auto* P=Player.Get();if(!P)return;SceneTime+=Dt;
 // every way out of a podyezd goes through a loading screen: fade, icon, the yard is set up behind it, fade back
 if(SceneTime<1.3f){Black=Ease(SceneTime/.3f);LoadingIcon=SceneTime>.3f?1.f:0.f;return;}
 if(!bYardBuilt)
 {
  bYardBuilt=true;
  if(!Horde){Horde=NewObject<UDvorHordeDirector>(P);Horde->RegisterComponent();}
  // the neighbours of the evening are gone: after the "vaccination" the yard belongs to the furries
  for(TActorIterator<AActor> It(GetWorld());It;++It)
   if(It->ActorHasTag(TEXT("S29Owned"))&&!It->ActorHasTag(TEXT("S29Encounter"))&&(It->IsA<ASkeletalMeshActor>()||It->ActorHasTag(TEXT("S29Civilian"))))
   {It->SetActorHiddenInGame(true);It->SetActorEnableCollision(false);It->SetActorTickEnabled(false);}
  // stage 42: the outbreak set; the crates of «НЯ!» lie by the delivery van instead of the tasting table
  bStandIsVan=false;
  if(CVarOutbreak.GetValueOnGameThread()!=0)
  {
   if(!Outbreak){Outbreak=NewObject<UDvorOutbreak>(P);Outbreak->RegisterComponent();}
   Outbreak->Build(this,Horde);
   FVector VanAt;float VanYaw=0.f;
   if(Outbreak->GetVanSpot(VanAt,VanYaw)){bStandIsVan=true;BuildStand(VanAt,VanYaw,true);}
  }
  if(!bStandIsVan)BuildStand(FVector(-1250,-4180,0),0.f);   // on the kerb of the drive along the house, facing the road
  TArray<FVector> Doors;
  Doors.Add(FVector(-2650,-4250,95));Doors.Add(FVector(3350,-4250,95));Doors.Add(FVector(3638,-1660,95));Doors.Add(FVector(1748,-353,95));Doors.Add(FVector(470,-4420,95));
  Horde->Begin(Doors,FVector(-4750,-2650,95));
  // stage 42: the first wave waits for the scene on the road (a neighbour is caught before the hero's eyes)
  if(Outbreak&&Outbreak->IsBuilt())Horde->HoldRelax(6.5f);
  CutsAtYard=FDvorDismember::NumSevered;KicksAtYard=P->GibKicks;TripsAtYard=P->KawaiiTrips;ShotsAtYard=P->CorpseShots;SlipsAtYard=P->EnemySlips;
 }
 LoadingIcon=0.f;Black=1.f-Ease((SceneTime-1.3f)/.5f);
 if(SceneTime>=1.8f){Black=0.f;P->GetCharacterMovement()->SetMovementMode(MOVE_Walking);StartYard();}
}
void UDvorPrologue::StartYard()
{
 SetStage(EDvorPrologue::Yard,TEXT("Добежать до «Сиксеновочки»"));YardT=0;
 if(Outbreak&&Outbreak->IsBuilt())Queue(TEXT("Серёга"),TEXT("Так. Вчера тут было тише."),3.2f);
 else Queue(TEXT("Серёга"),TEXT("Двор как двор. Только шариков многовато."),3.6f);
}
void UDvorPrologue::BuildStand(const FVector& Want,float Yaw,bool bCrates)
{
 // «Гармония-Фарм» tasting table: a pink cloth to the ground, six bottles, a sign, three balloons. Built from basic shapes.
 FVector At=Want;
 {
  FHitResult H;FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorStand),false);if(auto* P=Player.Get())Q.AddIgnoredActor(P);
  if(GetWorld()->LineTraceSingleByChannel(H,Want+FVector(0,0,300),Want-FVector(0,0,400),ECC_Visibility,Q))At=H.ImpactPoint;
 }
 StandAt=At;StandTaken=0;StandBottles.Reset();StandNecks.Reset();Balloons.Reset();BalloonBase.Reset();
 const FRotator R(0,Yaw,0);const FTransform Base(R,At);
 UMaterialInterface* Col=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/Materials/Instances/MI_Col_CigPaper.MI_Col_CigPaper"));
 UMaterialInterface* LabelM=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/Props/Beer/M_DvorBeerLabel.M_DvorBeerLabel"));
 UMaterialInterface* GlassM=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/Props/Beer/M_DvorBeerGlass.M_DvorBeerGlass"));
 UTexture* LabelT=LoadObject<UTexture>(nullptr,TEXT("/Game/Dvor2007/Props/Beer/T_BeerLabel_Nya.T_BeerLabel_Nya"));
 UTexture* SignT=LoadObject<UTexture>(nullptr,TEXT("/Game/Dvor2007/Props/Beer/T_NyaStand_Sign.T_NyaStand_Sign"));
 auto Part=[&](const TCHAR* Shape,const FVector& Local,const FRotator& Rot,const FVector& Scale,UMaterialInterface* M,const FLinearColor& Tint,float Glow=0.f)->AStaticMeshActor*
 {
  AStaticMeshActor* A=SpawnProp(Shape,FTransform((R.Quaternion()*Rot.Quaternion()),Base.TransformPosition(Local),Scale),false,TEXT("DvorNyaStand"));
  if(!A)return nullptr;
  auto* C=A->GetStaticMeshComponent();
  if(UMaterialInstanceDynamic* D=M?UMaterialInstanceDynamic::Create(M,A):nullptr)
  {
   D->SetVectorParameterValue(TEXT("Tint"),Tint);D->SetVectorParameterValue(TEXT("Glass"),Tint);
   if(Glow>0.f){D->SetVectorParameterValue(TEXT("EmissiveColor"),Tint);D->SetScalarParameterValue(TEXT("EmissiveMask"),1.f);D->SetScalarParameterValue(TEXT("EmissiveStrength"),Glow);}
   C->SetMaterial(0,D);
  }
  return A;
 };
 const TCHAR* Cube=TEXT("/Engine/BasicShapes/Cube.Cube");const TCHAR* Cyl=TEXT("/Engine/BasicShapes/Cylinder.Cylinder");const TCHAR* Sph=TEXT("/Engine/BasicShapes/Sphere.Sphere");
 const FLinearColor Pink(1.f,.36f,.62f),Milk(1.f,.86f,.92f),Hot(1.f,.16f,.48f);
 // stage 42: with the outbreak the bottles stand on crates spilled from the delivery van, not on a tasting table
 const float Top=bCrates?34.f:79.2f;
 if(bCrates&&FDvorModels::HasAlias(TEXT("crate")))
 {
  // stage 43: real plastic crates from the van, three turned upside down as a low table and one thrown on its side
  const FString Crate=FDvorModels::Alias(TEXT("crate"),Cube);const float K=FDvorModels::AliasScale(TEXT("crate"),1.25f);
  for(float Cx:{-50.5f,0.f,50.5f})if(AStaticMeshActor* T=Part(*Crate,FVector(Cx,0,Top-.5f),FRotator(0,Cx<0?3.f:Cx>0?-4.f:1.f,180),FVector(K),nullptr,Hot))
  {T->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);T->GetStaticMeshComponent()->SetCollisionResponseToAllChannels(ECR_Block);}
  Part(*Crate,FVector(150,-52,19.f),FRotator(0,24,90),FVector(K),nullptr,Hot);
  Part(*Crate,FVector(-150,-78,0.f),FRotator(0,-35,0),FVector(K),nullptr,Hot);
 }
 else if(bCrates)
 {
  // two crates side by side (they block like a low table), one more thrown on its side, a few broken slats
  for(float Cx:{-52.f,52.f})if(AStaticMeshActor* T=Part(Cube,FVector(Cx,0,16.5f),FRotator(0,Cx<0?4.f:-6.f,0),FVector(.98f,.62f,.33f),Col,Hot))
  {T->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);T->GetStaticMeshComponent()->SetCollisionResponseToAllChannels(ECR_Block);}
  Part(Cube,FVector(0,0,33.4f),FRotator::ZeroRotator,FVector(2.0f,.5f,.012f),Col,Milk);
  Part(Cube,FVector(150,-52,31.f),FRotator(0,24,90),FVector(.98f,.62f,.33f),Col,Hot);
  Part(Cube,FVector(-140,-70,2.5f),FRotator(0,-35,0),FVector(.9f,.07f,.02f),Col,Milk);
  Part(Cube,FVector(96,68,2.5f),FRotator(0,50,0),FVector(.7f,.07f,.02f),Col,Milk);
 }
 else
 {
 // the table: a cloth box to the ground (it blocks like a table) and a darker runner on top
 if(AStaticMeshActor* T=Part(Cube,FVector(0,0,39),FRotator::ZeroRotator,FVector(1.7f,.72f,.78f),Col,Milk))
 {T->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);T->GetStaticMeshComponent()->SetCollisionResponseToAllChannels(ECR_Block);}
 Part(Cube,FVector(0,0,78.6f),FRotator::ZeroRotator,FVector(1.74f,.4f,.012f),Col,Pink);
 // the sign on two posts behind the table
 for(float Sx:{-78.f,78.f})Part(Cyl,FVector(Sx,-44,95),FRotator::ZeroRotator,FVector(.035f,.035f,1.9f),Col,Milk);
 if(AStaticMeshActor* S=Part(Cube,FVector(0,-44,168),FRotator::ZeroRotator,FVector(1.7f,.03f,.62f),LabelM,Pink))
  if(auto* D=Cast<UMaterialInstanceDynamic>(S->GetStaticMeshComponent()->GetMaterial(0)))if(SignT)D->SetTextureParameterValue(TEXT("Label"),SignT);
 }
 // six bottles in a row
 for(int32 I=0;I<6;++I)
 {
  const float X=-62.5f+I*25.f;
  AStaticMeshActor* B=Part(Cyl,FVector(X,2,Top+7.6f),FRotator::ZeroRotator,FVector(.066f,.066f,.152f),LabelM,FLinearColor(.78f,.2f,.44f));
  if(B)if(auto* D=Cast<UMaterialInstanceDynamic>(B->GetStaticMeshComponent()->GetMaterial(0)))if(LabelT)D->SetTextureParameterValue(TEXT("Label"),LabelT);
  AStaticMeshActor* N=Part(Cyl,FVector(X,2,Top+15.2f+4.6f),FRotator::ZeroRotator,FVector(.028f,.028f,.092f),GlassM,FLinearColor(.78f,.2f,.44f));
  StandBottles.Add(B);StandNecks.Add(N);
 }
 // balloons on strings
 const FVector Bl[3]={FVector(-92,-40,238),FVector(92,-40,226),FVector(100,-30,262)};const FLinearColor Bc[3]={Hot,Milk,Pink};
 for(int32 I=0;I<(bCrates?0:3);++I)   // by the van the balloons are the outbreak's own
 {
  Part(Cyl,FVector(Bl[I].X,Bl[I].Y,(190.f+Bl[I].Z-17.f)*.5f),FRotator::ZeroRotator,FVector(.006f,.006f,(Bl[I].Z-17.f-190.f)/100.f),Col,Milk);
  if(AStaticMeshActor* A=Part(Sph,Bl[I],FRotator::ZeroRotator,FVector(.34f,.34f,.4f),Col,Bc[I],.35f)){Balloons.Add(A);BalloonBase.Add(A->GetActorLocation());}
 }
 // a pink lamp over the table: the yard is dark, the stand must call from afar. By the van it is a low glow on the road
 // side of the crates (right by the white van a strong lamp bleached its whole side).
 if(APointLight* Lt=GetWorld()->SpawnActor<APointLight>(Base.TransformPosition(FVector(0,bCrates?-70.f:45.f,bCrates?85.f:215.f)),FRotator::ZeroRotator))
 {
  Lt->Tags.Add(TEXT("DvorNyaStand"));Spawned.Add(Lt);
  if(UPointLightComponent* C=Lt->PointLightComponent)
  {C->SetMobility(EComponentMobility::Movable);C->SetIntensityUnits(ELightUnits::Candelas);C->SetIntensity(bCrates?5.f:26.f);C->SetAttenuationRadius(bCrates?420.f:750.f);C->SetLightColor(FLinearColor(1.f,.55f,.78f));C->SetCastShadows(false);}
 }
 UE_LOG(LogTemp,Display,TEXT("DVOR_STORY stand built at %s bottles=%d sign=%d"),*At.ToCompactString(),StandBottles.Num(),SignT?1:0);
}
void UDvorPrologue::TickYard(float Dt)
{
 auto* P=Player.Get();if(!P)return;YardT+=Dt;const FVector L=P->GetActorLocation();
 const FVector Shop(-4750,-2650,95);
 GoalDistance=FVector::Dist2D(L,Shop);
 Objective=FString::Printf(TEXT("Добежать до «Сиксеновочки»  ·  %d м"),FMath::RoundToInt(GoalDistance/100.f));
 for(int32 I=0;I<Balloons.Num();++I)if(AActor* B=Balloons[I].Get())B->SetActorLocation(BalloonBase[I]+FVector(3.f*FMath::Sin(YardT*.9f+I*2.1f),2.f*FMath::Cos(YardT*.7f+I),2.5f*FMath::Sin(YardT*1.3f+I*1.7f)));
 // the tasting table
 StoryPrompt.Empty();
 if(StandLeft()>0&&FVector::Dist2D(L,StandAt)<240.f)
 {
  if(!bStandSeen){bStandSeen=true;Queue(TEXT("Серёга"),bStandIsVan?TEXT("«Гармония-Фарм», развозка. Ящики целые. Ну, раз целые…"):TEXT("«Дегустация. Бесплатно. С любовью». Ну, раз с любовью…"),4.4f);}
  const bool Full=P->Hands&&P->Hands->BeerTotal()>=UDvorHandsComponent::MaxBeer;
  StoryPrompt=Full?TEXT("Больше трёх бутылок не унести"):TEXT("E — взять «НЯ!»");
  StoryKey=Full?-1:int32(DvorHud::KeyE);StoryIcon=Full?int32(DvorHud::BottleEmpty):int32(DvorHud::Bottle);
 }
 // the yard loudspeaker: polite, caring, watching everything
 if(!HasDialogue()&&Pending.IsEmpty())
 {
  const int32 Kills=Horde?Horde->Killed:0;
  if(!bSaidHello&&YardT>3.f){bSaidHello=true;Announce(TEXT("Уважаемые жильцы! Во дворе замечен непривитый. Просьба окружить его заботой."));}
  else if(!bSaidFirst&&Kills>=1){bSaidFirst=true;Announce(TEXT("Гражданин, вы помяли нашего сотрудника. А он шёл вас обнять."));}
  else if(FDvorDismember::NumSevered>CutsAtYard){CutsAtYard=1000000;Announce(TEXT("Отрывать лапы запрещено правилами двора. Лапа будет приобщена к делу."));}
  else if(P->GibKicks>KicksAtYard){KicksAtYard=1000000;Announce(TEXT("В мяч у нас играют на площадке. И не головой коллеги."));}
  else if(P->KawaiiTrips>TripsAtYard){TripsAtYard=1000000;Announce(TEXT("Вот видите, как хорошо. Оставайтесь с нами. Навсегда."));}
  else if(P->CorpseShots>ShotsAtYard){ShotsAtYard=1000000;Announce(TEXT("Сотрудник уже отдыхает. Просим его не тревожить."));}
  else if(P->EnemySlips>SlipsAtYard){SlipsAtYard=1000000;Announce(TEXT("Осторожно, скользко. Двор не убран по вашей вине."));}
  else if(!bSaidEight&&Kills>=8){bSaidEight=true;Announce(TEXT("Напоминаем: насилие негармонично. Сорвано уже восемь объятий."));}
  else if(!bSaidLow&&P->CombatHealth<35.f){bSaidLow=true;Announce(TEXT("Вам плохо? Не двигайтесь. К вам уже бегут. Все."));}
 }
 if(GoalDistance<330.f)
 {
  if(Horde)Horde->End();
  SetStage(EDvorPrologue::Complete,TEXT(""));bEnded=true;SceneTime=0;Pending.Empty();
  Title=TEXT("ПРОДОЛЖЕНИЕ СЛЕДУЕТ");SubTitle=FString::Printf(TEXT("%s · глава 2 «Двор»"),DvorTitle::GameSoft());
 }
}
FVector UDvorPrologue::FreeFloorNear(const FVector& Want,const TArray<FVector>& Taken) const
{
 const float Floor=ChairSpot.Z;const auto* P=Player.Get();
 FCollisionQueryParams Q(SCENE_QUERY_STAT(DvorFightSpot),false);
 if(P)Q.AddIgnoredActor(P);
 for(auto& F:Fighters)if(F.IsValid())Q.AddIgnoredActor(F.Get());
 for(auto& Pp:Puppets)if(Pp.A.IsValid())Q.AddIgnoredActor(Pp.A.Get());
 for(auto& S:Spawned)if(S.IsValid())Q.AddIgnoredActor(S.Get());
 for(int32 Ring=0;Ring<10;++Ring)for(int32 K=0;K<(Ring==0?1:12);++K)
 {
  const float R=Ring*20.f,A=FMath::DegreesToRadians(K*30.f+Ring*13.f);
  const FVector C(Want.X+FMath::Cos(A)*R,Want.Y+FMath::Sin(A)*R,Floor);
  if(P&&FVector::Dist2D(C,P->GetActorLocation())<115.f)continue;
  bool Near=false;for(const FVector& T:Taken)if(FVector::Dist2D(C,T)<85.f){Near=true;break;}
  if(Near)continue;
  FHitResult H;
  if(!GetWorld()->LineTraceSingleByChannel(H,C+FVector(0,0,170),C-FVector(0,0,40),ECC_WorldStatic,Q)||FMath::Abs(H.ImpactPoint.Z-Floor)>6.f)continue; // furniture, not floor
  const FVector Center(C.X,C.Y,Floor+92.f);
  if(GetWorld()->OverlapAnyTestByChannel(Center,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(36.f,84.f),Q))continue;
  return Center;
 }
 return FVector(Want.X,Want.Y,Floor+92.f);
}
void UDvorPrologue::SpawnFighters()
{
 auto* P=Player.Get();if(!P||bFightSpawned)return;bFightSpawned=true;Fighters.Reset();
 TArray<FVector> Taken;
 for(auto& Pp:Puppets)
 {
  ASkeletalMeshActor* A=Pp.A.Get();if(!A)continue;
  const FString Key=Pp.Species.StartsWith(TEXT("cat"))?TEXT("cat"):Pp.Species;
  ADvorEnemy* Tpl=nullptr;
  for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It)
   if(!It->ActorHasTag(TEXT("DvorCaptivityEnemy"))&&It->BodyMesh&&It->BodyMesh->GetName().Contains(Key)){Tpl=*It;break;}
  FActorSpawnParameters SP;SP.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;SP.Template=Tpl;
  const FTransform Xf(A->GetActorRotation(),A->GetActorLocation()+FVector(0,0,95));
  ADvorEnemy* E=nullptr;
  if(Tpl)E=GetWorld()->SpawnActor<ADvorEnemy>(Tpl->GetClass(),Xf,SP);
  else if((E=GetWorld()->SpawnActorDeferred<ADvorEnemy>(ADvorEnemy::StaticClass(),Xf,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn))!=nullptr)
  {
   const FString B=TEXT("/Game/Dvor2007/Characters/Furries/")+Pp.Species+TEXT("/");
   E->BodyMesh=LoadObject<USkeletalMesh>(nullptr,*(B+TEXT("SK_")+Pp.Species));
   E->IdleAnim=LoadObject<UAnimSequence>(nullptr,*(B+TEXT("S24/A_")+Pp.Species+TEXT("_idle_anim")));
   E->WalkAnim=LoadObject<UAnimSequence>(nullptr,*(B+TEXT("S24/A_")+Pp.Species+TEXT("_walk_anim")));
   E->AttackAnim=LoadObject<UAnimSequence>(nullptr,*(B+TEXT("Combat/A_")+Pp.Species+TEXT("_Attack")));
   E->HitAnim=LoadObject<UAnimSequence>(nullptr,*(B+TEXT("Combat/A_")+Pp.Species+TEXT("_Hit")));
   UGameplayStatics::FinishSpawningActor(E,Xf);
  }
  if(!E)continue;
  E->Tags.Remove(TEXT("S29Encounter"));E->Tags.AddUnique(TEXT("DvorCaptivityEnemy"));
  // A small flat: everyone brawls (no ranged / retreating roles that walk out of the room), and they recover faster.
  E->EnemyRole=Pp.Species==TEXT("hyena")?2:(Pp.Species==TEXT("raccoon")?1:0);
  E->AttackCooldown=1.05f;E->AggroRange=3000.f;E->AttackDamage=FMath::Min(E->AttackDamage,11.f);
  E->SetActorHiddenInGame(false);E->SetActorEnableCollision(true);E->SetActorTickEnabled(true);
  // Revalidate the staged floor position before replacing each puppet with its live fighter.
  const FVector Want=Pp.Home;
  const FVector Spot=FreeFloorNear(Want,Taken);Taken.Add(Spot);
  E->RelocateForTest(Spot);E->SetActorRotation(FRotator(0,(P->GetActorLocation()-Spot).Rotation().Yaw,0));
  E->AlertAt(P->GetActorLocation(),true);
  UE_LOG(LogTemp,Display,TEXT("DVOR_STORY fighter %s %s at %s (puppet %s) scale=%.2f"),*E->GetName(),*Pp.Species,*Spot.ToCompactString(),*A->GetActorLocation().ToCompactString(),E->GetActorScale3D().Z);
  A->SetActorHiddenInGame(true);
  Fighters.Add(E);
 }
 FightEnemies=Fighters.Num();FightDown=0;
 UE_LOG(LogTemp,Display,TEXT("DVOR_STORY fight spawned=%d"),FightEnemies);
}
void UDvorPrologue::TickFight(float Dt)
{
 auto* P=Player.Get();if(!P)return;SceneTime+=Dt;
 int32 Down=0;for(auto& E:Fighters)if(!E.IsValid()||E->IsDown())++Down;FightDown=Down;
 if(Stage==EDvorPrologue::Fight)
 {
  Objective=FString::Printf(TEXT("Отбиться  %d / %d"),Down,FightEnemies);
  GoalTotal=FightEnemies;GoalDone=Down;   // the picture HUD shows them as pips
  if(TestFlag(TEXT("DvorStoryAutoAim"))&&FMath::FloorToInt(SceneTime)!=FMath::FloorToInt(SceneTime-Dt))
  {
   FString S=FString::Printf(TEXT("DVOR_FIGHT t=%.1f player=%s cam=%s"),SceneTime,*P->GetActorLocation().ToCompactString(),P->Camera?*P->Camera->GetComponentLocation().ToCompactString():TEXT("-"));
   for(auto& E:Fighters)if(E.IsValid())S+=FString::Printf(TEXT(" | %s hp=%.0f down=%d alert=%d st=%s d=%.0f loc=%s yaw=%.0f tick=%d"),*E->GetName(),E->Health,E->IsDown()?1:0,E->IsAlerted()?1:0,*E->CombatState,
    FVector::Dist2D(E->GetActorLocation(),P->GetActorLocation()),*E->GetActorLocation().ToCompactString(),E->GetActorRotation().Yaw,E->IsActorTickEnabled()?1:0);
   UE_LOG(LogTemp,Display,TEXT("%s"),*S);
   UE_LOG(LogTemp,Display,TEXT("DVOR_GORE t=%.1f %s"),SceneTime,*FDvorGore::Stats(GetWorld()));
  }
  if(TestFlag(TEXT("DvorStoryAutoAim"))&&P->Camera)
  {
   ADvorEnemy* Best=nullptr;float BestD=1e9f;
   for(auto& E:Fighters)if(E.IsValid()&&!E->IsDown()){const float D=FVector::Dist(E->GetActorLocation(),P->GetActorLocation());if(D<BestD){BestD=D;Best=E.Get();}}
   if(Best)if(auto* C=PC()){const FRotator W=(Best->GetActorLocation()+FVector(0,0,25)-P->Camera->GetComponentLocation()).Rotation();C->SetControlRotation(FMath::RInterpTo(C->GetControlRotation(),W,Dt,10.f));
    // Test input must walk into the real weapon reach; it never extends the hit trace.
    if(BestD>100.f)P->AddMovementInput((Best->GetActorLocation()-P->GetActorLocation()).GetSafeNormal2D(),1.f);}
  }
  StoryPrompt.Empty();
  if(FightEnemies>0&&Down>=FightEnemies)
  {
   SetStage(EDvorPrologue::Cleared,TEXT("Выбраться из квартиры в подъезд"));SceneTime=0;
   Queue(TEXT("Серёга"),TEXT("Ну и вечерок. Где мои ключи…"),3.4f);
   // stage 38: while he looks for the keys a furry pastes up a notice on the landing below his door
   if(!Stake){Stake=NewObject<UDvorStake>(P);Stake->RegisterComponent();}
   bStakeDone=false;Stake->Arm(P);
  }
  return;
 }
 if(Stage==EDvorPrologue::Cleared)TickStakeScene(Dt);
}
void UDvorPrologue::TickStakeScene(float Dt)
{
 auto* P=Player.Get();if(!P)return;
 const FVector L=P->GetActorLocation();
 if(Stake&&Stake->Phase!=UDvorStake::Off&&!bStakeDone)
 {
  // the door may already stand open (it was opened during the fight): then the doorway itself starts the scene
  if(Stake->IsArmed()&&FMath::Abs(L.X-560.f)<46.f&&L.Y<-5078.f&&L.Y>-5150.f&&L.Z>600.f&&L.Z<1000.f)
   for(TActorIterator<ADvorDoor> It(GetWorld());It;++It)if(It->IsOpen()&&It->GetCurrentAngle()>60.f&&It->GetActorNameOrLabel().Contains(TEXT("Door_Apartment"))){Stake->Begin();break;}
  Stake->TickStake(Dt);
  if(Stake->Phase==UDvorStake::Done){bStakeDone=true;StartStairs();return;}
  if(Stake->Owns())return;
 }
 if(L.Y<-5125.f&&L.Z>600.f&&L.Z<1000.f)
 {
  // stage 36: the story goes on down the stairwell. Whoever got there past the door (automation) has not met the furry.
  if(Stake&&Stake->IsArmed())Stake->Cancel();
  StartStairs();
 }
}
void UDvorPrologue::DebugJump(const FString& To)
{
 auto* P=Player.Get();if(!P)return;
 UE_LOG(LogTemp,Display,TEXT("DVOR_STORY debug jump to %s"),*To);
 bWasOutside=true;bAppointment=true;
 if(To==TEXT("encounter")){SetStage(EDvorPrologue::ReturnHome,TEXT(""));StartLoading();return;}
 PrepareWorld();
 if(To==TEXT("yard"))
 {
  // stage 36 automation: armed, at the entrance door, the yard chapter starts with its loading screen
  EncounterCount=1;bFightSpawned=true;
  P->TeleportTo(FVector(470,-4400,96),FRotator(0,90,0));
  if(auto* C=PC())C->SetControlRotation(FRotator(0,150,0));
  if(P->MeleeKit){P->MeleeKit->Give(EDvorKitWeapon::Knife,false);P->MeleeKit->Give(EDvorKitWeapon::ChairLeg,true);}
  Stage=EDvorPrologue::Stairs;StartYardLoading();return;
 }
 if(To==TEXT("captive")||To==TEXT("fight")){EncounterCount=1;Stage=EDvorPrologue::Title;Black=1;StartCaptive();}
 if(To==TEXT("fight")){RockAngle=16.f;StartBreakout();}
}
bool UDvorPrologue::GetCameraOffset(FRotator& R,FVector& L) const
{
 if(!Enabled)return false;
 // stage 38: the tied hero's eyes ride on the chair with his body (the rig places the camera); without the rig - the old sway
 if(Stage==EDvorPrologue::Captive&&!OwnsBody()){R=FRotator(0,0,RockAngle*1.1f);L=FVector(0,RockAngle*.8f,0);return true;}

 return false;
}
void UDvorPrologue::RestoreView()
{
 auto* P=Player.Get();if(!P)return;
 if(auto* C=PC())C->SetViewTargetWithBlend(P,0.f);
 P->Camera->SetRelativeLocation(FVector(0,0,P->EyeHeight));
}

void UDvorPrologue::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Fn)
{
 Super::TickComponent(Dt,Type,Fn);if(!Enabled)return;auto* P=Player.Get();if(!P)return;Elapsed+=Dt;
 if(!JumpRequest.IsEmpty()&&Elapsed>1.5f&&!P->IsLying()){const FString J=JumpRequest;JumpRequest.Empty();DebugJump(J);}
 if(Order()<OrderOf(EDvorPrologue::Breakout)){WorldScan-=Dt;if(WorldScan<=0){WorldScan=1;PrepareWorld();}}
 LineLeft=FMath::Max(0.f,LineLeft-Dt);LineAge+=Dt;Flash=FMath::Max(0.f,Flash-Dt*2.6f);
 if(!HasDialogue()&&!Pending.IsEmpty()){FLine N=Pending[0];Pending.RemoveAt(0);Say(N.Who,N.Text,N.Seconds,N.Cue);}
 ObjectiveAge+=Dt;
 switch(Stage)
 {
 case EDvorPrologue::Loading:TickLoading(Dt);return;
 case EDvorPrologue::Encounter:case EDvorPrologue::Blackout:TickEncounter(Dt);return;
 case EDvorPrologue::Title:TickTitle(Dt);return;
 case EDvorPrologue::Captive:TickCaptive(Dt);return;
 case EDvorPrologue::Breakout:TickBreakout(Dt);return;
 case EDvorPrologue::Fight:case EDvorPrologue::Cleared:TickFight(Dt);return;
 case EDvorPrologue::Stairs:TickStairs(Dt);return;
 case EDvorPrologue::YardLoading:TickYardLoading(Dt);return;
 case EDvorPrologue::Yard:TickYard(Dt);return;
 case EDvorPrologue::Complete:SceneTime+=Dt;Black=FMath::Min(1.f,Black+Dt);return;
 default:break;
 }
 if(Stage==EDvorPrologue::Wake&&!P->IsLying()&&Elapsed>1.f){
  SetStage(EDvorPrologue::Kitchen,TEXT("Заглянуть в холодильник"));
  Queue(TEXT("Серёга"),TEXT("Ну и поспал… Уже вечер. Что там у нас поесть?"),4.8f);
 }
 const FVector L=P->GetActorLocation();
 TickPeace(Dt);
 if(Stage==EDvorPrologue::Shopping&&P->Shopping&&P->Shopping->Basket.Num()>0)
  Objective=TEXT("Хлеб и молоко в корзину, затем к Саше на кассу");
 if(Stage==EDvorPrologue::ReturnHome&&L.Y>-4450&&L.Z<200)bWasOutside=true;
 // Fallback: if the street door was already open, the lobby itself starts the cut.
 if(Stage==EDvorPrologue::ReturnHome&&bWasOutside&&!HasDialogue()&&Pending.IsEmpty()&&L.X>440&&L.X<780&&L.Y<-4560&&L.Y>-4800&&L.Z<220&&!P->IsInCar())StartLoading();
 // stage 37: the bench and the repair spot are empty now - nobody talks to the hero on the way. What is left of the
 // neighbours is their things (a bottle on the bench, tools and a playing radio by the «каблучок»): the hero notices them.
 if(!HasDialogue()&&Pending.IsEmpty()&&L.Z<220&&Order()<OrderOf(EDvorPrologue::Shopping)){
  if(!bNeighbourSpoke&&FVector::Dist2D(L,FVector(900,-4290,0))<300){bNeighbourSpoke=true;Queue(TEXT("Серёга"),TEXT("Лавочка пустая. Бутылку не допили — значит, сериал начался."),4.6f);}
  else if(!bMechanicSpoke&&FVector::Dist2D(L,FVector(-1500,-3640,0))<420){bMechanicSpoke=true;Queue(TEXT("Серёга"),TEXT("Третью неделю чинят. Инструмент бросили, магнитолу не выключили. Ужинать ушли."),5.2f);}
 }
 for(int32 I=0;I<Residents.Num();++I)if(Residents[I].IsValid()){
  FVector R=ResidentOrigins[I];const float T=Elapsed*.20f+I*2.3f;R.X+=FMath::Sin(T)*38;
  Residents[I]->SetActorLocation(R);
 }
}

// ------------------------------------------------------------------ stage 37: the new opening (the peaceful chapter)
bool UDvorPrologue::WantsOpening() const {return Enabled&&JumpRequest.IsEmpty()&&!TestFlag(TEXT("DvorQuickWake"));}

void UDvorPrologue::UpdateGoal()
{
 ObjectiveAge=0.f;bGoalAt=false;GoalIcon=-1;GoalTotal=GoalDone=0;
 const FVector ShopDoor(-4929,-2650,110),Entrance(520,-4508,110);
 switch(Stage)
 {
 case EDvorPrologue::Kitchen:GoalIcon=DvorHud::Fridge;GoalAt=FridgeDoor.IsValid()?FridgeDoor->GetActorLocation()+FVector(0,0,60):FVector(840,-4862,770);bGoalAt=true;break;
 case EDvorPrologue::Balcony:GoalIcon=DvorHud::Cigarette;GoalAt=BalconyDoor.IsValid()?BalconyDoor->GetActorLocation()+FVector(45,30,105):FVector(495,-4466,788);bGoalAt=true;break;
 case EDvorPrologue::ToShop:GoalIcon=DvorHud::Bag;GoalAt=ShopDoor;bGoalAt=true;break;
 case EDvorPrologue::Shopping:GoalIcon=DvorHud::Basket;break;
 case EDvorPrologue::ReturnHome:GoalIcon=DvorHud::House;GoalAt=Entrance;bGoalAt=true;break;
 case EDvorPrologue::Fight:GoalIcon=DvorHud::Fist;break;
 case EDvorPrologue::Cleared:case EDvorPrologue::Stairs:GoalIcon=DvorHud::Stairs;break;
 case EDvorPrologue::Yard:GoalIcon=DvorHud::Bag;GoalAt=ShopDoor;bGoalAt=true;break;
 default:break;
 }
}

bool UDvorPrologue::AllowSmoke()
{
 if(!Enabled||!Peaceful())return true;
 auto* P=Player.Get();if(!P)return true;
 if(P->Hands&&P->Hands->IsBusy())return true;   // a second press ends the smoke early: the hands decide
 if(bSmoked){P->ShowHint(TEXT("Пачка пустая. Та была последняя."),2.4f);return false;}
 if(BalconyDoor.IsValid()&&!bOnBalcony){P->ShowHint(TEXT("Последняя. Выкурю на балконе."),2.4f);return false;}
 return true;
}

int32 UDvorPrologue::JoyIcon(const AActor* A) const
{
 if(!Enabled||!A||Order()>=OrderOf(EDvorPrologue::Loading))return -1;
 // light props are replaced by movable stand-ins at play time: the tags stay on the level actor
 if(const ADvorKnockable* StandIn=Cast<ADvorKnockable>(A)){A=StandIn->GetSourceActor();if(!A)return -1;}
 if(A->ActorHasTag(TEXT("S37WarmCar")))return DvorHud::Hand;
 if(!A->ActorHasTag(TEXT("DvorJoy")))return -1;
 for(const FName& Tag:A->Tags)
 {
  FString Kind=Tag.ToString();if(!Kind.RemoveFromStart(TEXT("Joy=")))continue;
  if(Kind==TEXT("tv"))return DvorHud::Tv;
  if(Kind==TEXT("radio"))return DvorHud::Radio;
  if(Kind==TEXT("kettle"))return DvorHud::Kettle;
  if(Kind==TEXT("radiator"))return DvorHud::Radiator;
  if(Kind==TEXT("computer"))return DvorHud::Computer;
  break;
 }
 return DvorHud::Hand;
}

AActor* UDvorPrologue::JoyOnRay(const FVector& From,const FVector& To) const
{
 if(!Enabled||Order()>=OrderOf(EDvorPrologue::Loading))return nullptr;
 AActor* Found=nullptr;double Nearest=1e12;
 for(const TWeakObjectPtr<AActor>& Joy:JoyActors)if(AActor* A=Joy.Get())
 {
  const FBox Bounds=A->GetComponentsBoundingBox(true).ExpandBy(4.f);
  if(!FMath::LineBoxIntersection(Bounds,From,To,To-From))continue;
  const double D=FVector::DistSquared(From,Bounds.GetCenter());
  if(D<Nearest){Nearest=D;Found=A;}
 }
 return Found;
}

bool UDvorPrologue::ToggleJoySound(const FName& Kind,const TCHAR* Sound,const FVector& At,float Volume,float Inner,float Fall)
{
 auto* P=Player.Get();if(!P)return false;
 TObjectPtr<UAudioComponent>& Voice=JoyAudio.FindOrAdd(Kind);
 if(Voice&&Voice->IsPlaying()){Voice->FadeOut(.25f,0.f);return false;}
 if(!Voice)Voice=DvorAudio::Make(P,DvorAudio::Load(Sound),At,Volume,Inner,Fall,false);
 if(Voice){Voice->SetWorldLocation(At);Voice->FadeIn(.3f,Volume);}
 return true;
}

bool UDvorPrologue::OnJoy(AActor* A)
{
 if(JoyIcon(A)<0)return false;
 auto* P=Player.Get();if(!P)return false;
 FString Kind=TEXT("hood");
 const ADvorKnockable* StandIn=Cast<ADvorKnockable>(A);
 const AActor* Tagged=StandIn?StandIn->GetSourceActor():A;
 for(const FName& Tag:Tagged->Tags){FString Text=Tag.ToString();if(Text.RemoveFromStart(TEXT("Joy="))){Kind=Text;break;}}
 const bool First=!JoysSeen.Contains(Kind);if(First){JoysSeen.Add(Kind);++JoysFound;}
 const FVector At=A->GetActorLocation();
 const bool Quiet=!HasDialogue()&&Pending.IsEmpty();
 // the hero says his dry line the first time; later only when he is not already talking
 auto Remark=[&](const TCHAR* Text,float Sec){if(First||Quiet)Queue(TEXT("Серёга"),Text,Sec);};
 const bool HandsFree=P->Hands&&!P->Hands->IsBusy();
 if(Kind==TEXT("tv"))
 {
  const bool On=ToggleJoySound(TEXT("tv"),TEXT("S37_Football"),At,.5f,150.f,1100.f);
  if(On&&!TvLight.IsValid())
  {
   // the screen lights the room: a cold flickering glow in front of the set
   const FVector Out=(P->GetActorLocation()-At).GetSafeNormal2D();
   if(auto* Glow=GetWorld()->SpawnActor<APointLight>(At+Out*30.f+FVector(0,0,12),FRotator::ZeroRotator))
   {
    auto* LC=Glow->PointLightComponent.Get();LC->SetMobility(EComponentMobility::Movable);LC->SetIntensityUnits(ELightUnits::Candelas);
    LC->SetLightColor(FLinearColor(.5f,.66f,1.f));LC->SetAttenuationRadius(520.f);LC->SetSourceRadius(14.f);LC->SetCastShadows(false);LC->SetIntensity(9.f);
    TvLight=Glow;
   }
  }
  if(AActor* Glow=TvLight.Get())Glow->SetActorHiddenInGame(!On);
  // stage 37c: the set shows the match as well (the sheet in front of its glass is in the level)
  if(!TvSet.IsValid())if(ADvorTvSet* Set=GetWorld()->SpawnActor<ADvorTvSet>()){if(Set->Attach())TvSet=Set;else Set->Destroy();}
  if(ADvorTvSet* Set=TvSet.Get())Set->SetOn(On);
  if(On)Remark(TEXT("Наши опять проигрывают. Хоть что-то в жизни стабильно."),4.2f);
 }
 else if(Kind==TEXT("radio")){if(ToggleJoySound(TEXT("radio"),TEXT("S37_RadioKitchen"),At,.5f,140.f,1000.f))Remark(TEXT("Хоть кто-то в этом доме бодрый."),3.2f);}
 else if(Kind==TEXT("kettle"))Remark(TEXT("Чайник ещё тёплый. Значит, днём я всё-таки вставал."),4.2f);
 else if(Kind==TEXT("radiator")){if(HandsFree)WarmT=3.f;Remark(TEXT("Топят. Жить можно."),3.f);}
 else if(Kind==TEXT("computer"))Remark(TEXT("Сейв двухнедельной давности. Потом. Всё потом."),4.f);
 else if(Kind==TEXT("pelmeni"))Remark(TEXT("Вчерашние пельмени. Слиплись в один большой. Тоже еда."),4.4f);
 else if(Kind==TEXT("cassette"))Remark(TEXT("Сборник «Шансон. Лучшее». Подарили. Честное слово."),4.f);
 else{if(HandsFree)WarmT=3.f;Remark(TEXT("Капот тёплый. Кот не дурак."),3.2f);}
 UE_LOG(LogTemp,Display,TEXT("DVOR_STORY joy kind=%s first=%d found=%d"),*Kind,First?1:0,JoysFound);
 return true;
}

void UDvorPrologue::TickPeace(float Dt)
{
 auto* P=Player.Get();if(!P)return;PeaceT+=Dt;
 const FVector Here=P->GetActorLocation();
 // the balcony: outside the wall with the tagged door, on the slab
 bOnBalcony=false;
 if(AActor* Door=BalconyDoor.Get())
 {
  const FVector Rel=Here-Door->GetActorLocation();
  bOnBalcony=Rel.Y>8.f&&Rel.Y<125.f&&Rel.X>-70.f&&Rel.X<250.f&&Rel.Z>40.f&&Rel.Z<150.f;
 }
 const bool PreShop=Order()<OrderOf(EDvorPrologue::Shopping);
 if(bOnBalcony&&!bBalconyLine&&PreShop&&!HasDialogue()&&Pending.IsEmpty()){bBalconyLine=true;Queue(TEXT("Серёга"),TEXT("Двор как двор. Зато свой."),3.4f);}
 StoryPrompt.Empty();StoryKey=StoryIcon=-1;
 if(PreShop&&bOnBalcony&&!bSmoked&&P->Hands&&!P->Hands->IsBusy()&&P->Hands->GetCooldownLeft()<=0.f)
 {StoryPrompt=TEXT("C");StoryKey=DvorHud::KeyC;StoryIcon=DvorHud::Cigarette;}
 if(P->Hands)
 {
  // the cigarette is lit: somewhere below a car alarm goes off (the yard's own evening routine)
  if(!bSmokeStarted&&bOnBalcony&&P->Hands->GetActName()==TEXT("smoke")&&P->Hands->IsLit()){bSmokeStarted=true;if(YardLife)YardLife->StartAlarm(2.5f);}
  if(!bSmoked&&P->Hands->SmokesCompleted>SmokesBase)
  {
   bSmoked=true;
   if(Stage==EDvorPrologue::Balcony)
   {
    SetStage(EDvorPrologue::ToShop,TEXT("Сходить в «Сиксеновочку» за хлебом и молоком"));
    Queue(TEXT("Серёга"),TEXT("Всё. Последняя. Теперь точно в магазин."),3.8f);
    Queue(TEXT("Серёга"),TEXT("И к Саше заодно. Она сегодня до восьми."),4.f);
   }
  }
  // warm hands over the radiator / the bonnet
  if(WarmT>0.f)
  {
   const float Since=3.f-WarmT;WarmT-=Dt;
   const float Wt=Ease(FMath::Min(Since,WarmT)/.45f),Rub=FMath::Sin(PeaceT*5.f);
   // both palms held out over the warmth, in the lower half of the frame wherever the hero looks
   // stage 37c: open palms turned to the heat, the fingers up (seen from the eyes the old pose read as two fists)
   P->Hands->SetStoryPose(FVector(39.f,11.f+1.f*Rub,-19.f),UDvorHandsComponent::StoryQuat(true,FVector(.5f,-.1f,.86f),FVector(.86f,0.f,-.5f)),
    FVector(39.f,-11.f-1.f*Rub,-19.f),UDvorHandsComponent::StoryQuat(false,FVector(.5f,.1f,.86f),FVector(.86f,0.f,-.5f)),.06f,.06f,Wt,0.f);
   if(WarmT<=0.f){P->Hands->ClearStoryPose();P->Hands->CombatPoseWeight=0.f;}
  }
 }
 if(AActor* Glow=TvLight.Get())if(!Glow->IsHidden())if(auto* PL=Cast<APointLight>(Glow))
  {
   PL->PointLightComponent->SetIntensity(9.f*(.62f+.38f*FMath::PerlinNoise1D(PeaceT*7.3f))*(FMath::Fmod(PeaceT,3.7f)<.12f?.45f:1.f));
   if(const ADvorTvSet* Set=TvSet.Get())if(Set->IsOn())PL->PointLightComponent->SetLightColor(Set->Glow());   // the room takes the colour of the picture
  }
}
