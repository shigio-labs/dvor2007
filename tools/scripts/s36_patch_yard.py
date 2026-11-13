# Stage 36: story continues after the flat fight - stairwell ambush, loading at the entrance door, the yard horde with the
# «НЯ!» tasting stand and the loudspeaker, up to the shop door.
import io, sys
SRC = r'E:\dvor2007\Dvor2007\Source\Dvor2007'


def sub(s, old, new, n=1):
    c = s.count(old)
    assert c == n, 'expected %d of %r, found %d' % (n, old[:70], c)
    return s.replace(old, new)


# ------------------------------------------------------------------ header
p = SRC + r'\DvorPrologue.h'
s = io.open(p, encoding='utf-8').read()
if 'YardLoading' in s:
    print('already patched'); sys.exit(0)
s = sub(s, 'Captive, Breakout, Fight, Cleared };', 'Captive, Breakout, Fight, Cleared, Stairs, YardLoading, Yard };')
s = sub(s, ' static UDvorPrologue* Get(const UObject* Context);\nprivate:', ''' static UDvorPrologue* Get(const UObject* Context);
 /** Stage 36: the way out. Stairs (two come up from the lobby) -> entrance door (loading) -> the yard horde up to the shop.
  *  On the way stands the «НЯ!» tasting table of «Гармония-Фарм»; the yard loudspeaker comments on what the hero does. */
 UPROPERTY(Transient) TObjectPtr<class UDvorHordeDirector> Horde;
 float GoalDistance=0.f;
 int32 StandTaken=0,Announcements=0;
 int32 StandLeft() const { return StandBottles.Num()-StandTaken; }
 FVector GetStandLocation() const { return StandAt; }
private:
 TArray<TWeakObjectPtr<AActor>> StandBottles,StandNecks,Balloons;
 TArray<FVector> BalloonBase;
 FVector StandAt=FVector::ZeroVector;
 bool bStandSeen=false,bStairsAmbush=false,bYardBuilt=false,bSaidLow=false,bSaidHello=false,bSaidFirst=false,bSaidEight=false;
 float YardT=0.f;
 int32 CutsAtYard=0,KicksAtYard=0,TripsAtYard=0;
 void StartStairs();
 void TickStairs(float Dt);
 void StartYardLoading();
 void TickYardLoading(float Dt);
 void StartYard();
 void TickYard(float Dt);
 void BuildStand(const FVector& At,float Yaw);
 void Announce(const FString& Text,float Seconds=4.8f);''')
io.open(p, 'w', encoding='utf-8', newline='').write(s)

# ------------------------------------------------------------------ source
p = SRC + r'\DvorPrologue.cpp'
s = io.open(p, encoding='utf-8').read()
s = sub(s, '#include "DvorMeleeKit.h"\n', '#include "DvorMeleeKit.h"\n#include "DvorHorde.h"\n#include "DvorDismember.h"\n#include "Engine/Texture.h"\n')
s = sub(s, ' case EDvorPrologue::Cleared:return 12;case EDvorPrologue::Complete:return 13;default:return 0;',
        ' case EDvorPrologue::Cleared:return 12;case EDvorPrologue::Stairs:return 13;case EDvorPrologue::YardLoading:return 14;case EDvorPrologue::Yard:return 15;\n case EDvorPrologue::Complete:return 16;default:return 0;')
s = sub(s, 'case EDvorPrologue::Title:case EDvorPrologue::Complete:return true;', 'case EDvorPrologue::Title:case EDvorPrologue::Complete:case EDvorPrologue::YardLoading:return true;')
s = sub(s, ''' case EDvorPrologue::Fight:case EDvorPrologue::Cleared:TickFight(Dt);return;
 case EDvorPrologue::Complete:''', ''' case EDvorPrologue::Fight:case EDvorPrologue::Cleared:TickFight(Dt);return;
 case EDvorPrologue::Stairs:TickStairs(Dt);return;
 case EDvorPrologue::YardLoading:TickYardLoading(Dt);return;
 case EDvorPrologue::Yard:TickYard(Dt);return;
 case EDvorPrologue::Complete:''')
s = sub(s, '''  if(L.Y<-5125.f&&L.Z>600.f&&L.Z<1000.f)
  {SetStage(EDvorPrologue::Complete,TEXT(""));bEnded=true;SceneTime=0;Title=TEXT("ПРОДОЛЖЕНИЕ СЛЕДУЕТ");SubTitle=TEXT("Двор 2007 · демо-эпизод «Знакомство»");}''',
        '''  if(L.Y<-5125.f&&L.Z>600.f&&L.Z<1000.f)StartStairs();   // stage 36: the story goes on down the stairwell''')
s = sub(s, '''bool UDvorPrologue::TryInteract()
{
 // Captivity uses A/D, and the cinematic pickup is automatic. E cannot skip it or start AI early.
 return false;
}''', '''bool UDvorPrologue::TryInteract()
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
void UDvorPrologue::Announce(const FString& Text,float Seconds)
{
 ++Announcements;Queue(TEXT("Громкоговоритель"),Text,Seconds);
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
  BuildStand(FVector(-1750,-3320,0),200.f);
  TArray<FVector> Doors;
  Doors.Add(FVector(-2650,-4250,95));Doors.Add(FVector(3350,-4250,95));Doors.Add(FVector(3638,-1660,95));Doors.Add(FVector(1748,-353,95));Doors.Add(FVector(470,-4420,95));
  Horde->Begin(Doors,FVector(-4750,-2650,95));
  CutsAtYard=FDvorDismember::NumSevered;KicksAtYard=P->GibKicks;TripsAtYard=P->KawaiiTrips;
 }
 LoadingIcon=0.f;Black=1.f-Ease((SceneTime-1.3f)/.5f);
 if(SceneTime>=1.8f){Black=0.f;P->GetCharacterMovement()->SetMovementMode(MOVE_Walking);StartYard();}
}
void UDvorPrologue::StartYard()
{
 SetStage(EDvorPrologue::Yard,TEXT("Добежать до «Сиксеновочки»"));YardT=0;
 Queue(TEXT("Серёга"),TEXT("Двор как двор. Только шариков многовато."),3.6f);
}
void UDvorPrologue::BuildStand(const FVector& Want,float Yaw)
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
 // the table: a cloth box to the ground (it blocks like a table) and a darker runner on top
 if(AStaticMeshActor* T=Part(Cube,FVector(0,0,39),FRotator::ZeroRotator,FVector(1.7f,.72f,.78f),Col,Milk))
 {T->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);T->GetStaticMeshComponent()->SetCollisionResponseToAllChannels(ECR_Block);}
 Part(Cube,FVector(0,0,78.6f),FRotator::ZeroRotator,FVector(1.74f,.4f,.012f),Col,Pink);
 // the sign on two posts behind the table
 for(float Sx:{-78.f,78.f})Part(Cyl,FVector(Sx,-44,95),FRotator::ZeroRotator,FVector(.035f,.035f,1.9f),Col,Milk);
 if(AStaticMeshActor* S=Part(Cube,FVector(0,-44,168),FRotator::ZeroRotator,FVector(1.7f,.03f,.62f),LabelM,Pink))
  if(auto* D=Cast<UMaterialInstanceDynamic>(S->GetStaticMeshComponent()->GetMaterial(0)))if(SignT)D->SetTextureParameterValue(TEXT("Label"),SignT);
 // six bottles in a row
 for(int32 I=0;I<6;++I)
 {
  const float X=-62.5f+I*25.f;
  AStaticMeshActor* B=Part(Cyl,FVector(X,2,79.2f+7.6f),FRotator::ZeroRotator,FVector(.066f,.066f,.152f),LabelM,FLinearColor(.78f,.2f,.44f));
  if(B)if(auto* D=Cast<UMaterialInstanceDynamic>(B->GetStaticMeshComponent()->GetMaterial(0)))if(LabelT)D->SetTextureParameterValue(TEXT("Label"),LabelT);
  AStaticMeshActor* N=Part(Cyl,FVector(X,2,79.2f+15.2f+4.6f),FRotator::ZeroRotator,FVector(.028f,.028f,.092f),GlassM,FLinearColor(.78f,.2f,.44f));
  StandBottles.Add(B);StandNecks.Add(N);
 }
 // balloons on strings
 const FVector Bl[3]={FVector(-92,-40,238),FVector(92,-40,226),FVector(100,-30,262)};const FLinearColor Bc[3]={Hot,Milk,Pink};
 for(int32 I=0;I<3;++I)
 {
  Part(Cyl,FVector(Bl[I].X,Bl[I].Y,(190.f+Bl[I].Z-17.f)*.5f),FRotator::ZeroRotator,FVector(.006f,.006f,(Bl[I].Z-17.f-190.f)/100.f),Col,Milk);
  if(AStaticMeshActor* A=Part(Sph,Bl[I],FRotator::ZeroRotator,FVector(.34f,.34f,.4f),Col,Bc[I],.35f)){Balloons.Add(A);BalloonBase.Add(A->GetActorLocation());}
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
  if(!bStandSeen){bStandSeen=true;Queue(TEXT("Серёга"),TEXT("«Дегустация. Бесплатно. С любовью». Ну, раз с любовью…"),4.4f);}
  StoryPrompt=P->Hands&&P->Hands->BeerTotal()>=UDvorHandsComponent::MaxBeer?TEXT("Больше трёх бутылок не унести"):TEXT("E — взять «НЯ!»");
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
  else if(!bSaidEight&&Kills>=8){bSaidEight=true;Announce(TEXT("Напоминаем: насилие негармонично. Сорвано уже восемь объятий."));}
  else if(!bSaidLow&&P->CombatHealth<35.f){bSaidLow=true;Announce(TEXT("Вам плохо? Не двигайтесь. К вам уже бегут. Все."));}
 }
 if(GoalDistance<330.f)
 {
  if(Horde)Horde->End();
  SetStage(EDvorPrologue::Complete,TEXT(""));bEnded=true;SceneTime=0;Pending.Empty();
  Title=TEXT("ПРОДОЛЖЕНИЕ СЛЕДУЕТ");SubTitle=TEXT("Двор 2007 · глава 2 «Двор»");
 }
}''')
s = sub(s, ''' PrepareWorld();
 if(To==TEXT("captive")||To==TEXT("fight")){''', ''' PrepareWorld();
 if(To==TEXT("yard"))
 {
  // stage 36 automation: armed, at the entrance door, the yard chapter starts with its loading screen
  EncounterCount=1;bFightSpawned=true;
  P->TeleportTo(FVector(470,-4400,96),FRotator(0,90,0));
  if(auto* C=PC())C->SetControlRotation(FRotator(0,150,0));
  if(P->MeleeKit){P->MeleeKit->Give(EDvorKitWeapon::Knife,false);P->MeleeKit->Give(EDvorKitWeapon::ChairLeg,true);}
  Stage=EDvorPrologue::Stairs;StartYardLoading();return;
 }
 if(To==TEXT("captive")||To==TEXT("fight")){''')
io.open(p, 'w', encoding='utf-8', newline='').write(s)

# ------------------------------------------------------------------ autopilot expects
p = SRC + r'\DvorAutoPilot.cpp'
s = io.open(p, encoding='utf-8').read()
s = sub(s, '''		else if(K.StartsWith(TEXT("story_"))){''', '''		else if(K.StartsWith(TEXT("horde_"))){
   // stage 36: the yard horde and the tasting table
   float N=-1.f;auto* S=P->Prologue.Get();UDvorHordeDirector* Hd=S?S->Horde.Get():nullptr;
   if(K==TEXT("horde_spawned"))N=Hd?Hd->Spawned:-1;else if(K==TEXT("horde_alive"))N=Hd?Hd->Alive():-1;else if(K==TEXT("horde_killed"))N=Hd?Hd->Killed:-1;
   else if(K==TEXT("horde_waves"))N=Hd?Hd->Waves:-1;else if(K==TEXT("horde_max_alive"))N=Hd?Hd->MaxAlive:-1;else if(K==TEXT("horde_panics"))N=Hd?Hd->Panics:-1;
   else if(K==TEXT("horde_active"))N=Hd&&Hd->IsActive()?1:0;else if(K==TEXT("horde_spawn_dist"))N=Hd?Hd->LastSpawnDist:-1;else if(K==TEXT("horde_fails"))N=Hd?Hd->SpawnFails:-1;
   else if(K==TEXT("horde_goal"))N=S?S->GoalDistance:-1;else if(K==TEXT("horde_stand_left"))N=S?S->StandLeft():-1;else if(K==TEXT("horde_stand_taken"))N=S?S->StandTaken:-1;
   else if(K==TEXT("horde_stand_dist"))N=S?FVector::Dist2D(P->GetActorLocation(),S->GetStandLocation()):-1;else if(K==TEXT("horde_announcements"))N=S?S->Announcements:-1;
   b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.2f expected %.2f..%.2f phase=%s"),*K,N,X.A,X.B,Hd?*Hd->PhaseName():TEXT("-"));
  }
		else if(K.StartsWith(TEXT("story_"))){''')
s = sub(s, '#include "DvorDismember.h"\n', '#include "DvorDismember.h"\n#include "DvorHorde.h"\n')
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('patched')
