# Stage 35: craft beer «НЯ!» - the world flips pink and cute for ~22 s.
#  - screen: M_PP_Kawaii blended over the chosen look (snaps in, melts out);
#  - sound: an original cute loop starts at once, a sparkle run-up on top; at the end the loop "runs out of air";
#  - furries take the hero for one of their own (stand, watch, hearts overhead) until he hits one in front of them;
#  - new blood is pink, hits squeak; «Гармония» creeps up while it lasts (it is their brew).
SRC = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)

# ------------------------------------------------------------------ screen filter overlay
p = SRC + 'DvorScreenFilter.h'; s = open(p, encoding='utf-8').read()
s = sub(s, """	/** Seconds spent in the current look (VHS tape counter, phone clock). */
	float GetModeAge() const;""", """	/** Seconds spent in the current look (VHS tape counter, phone clock). */
	float GetModeAge() const;
	/** Stage 35: a temporary whole-world overlay under the chosen look (the craft beer's pink world), weight 0..1. */
	void SetOverlay(float Weight);
	float GetOverlay() const { return OverlayW; }""")
s = sub(s, """	void Apply();""", """	void Apply();
	void ApplyBlendables();
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> OverlayMid;
	float OverlayW = 0.f;""")
open(p, 'w', encoding='utf-8').write(s)
p = SRC + 'DvorScreenFilter.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """	int32 Start = 0;
	GConfig->GetInt(GIniSection, TEXT("Mode"), Start, GGameUserSettingsIni);""", """	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/PostProcess/M_PP_Kawaii.M_PP_Kawaii"))) OverlayMid = UMaterialInstanceDynamic::Create(M, this);
	int32 Start = 0;
	GConfig->GetInt(GIniSection, TEXT("Mode"), Start, GGameUserSettingsIni);""")
s = sub(s, """	if (Volume)
	{
		FPostProcessSettings& S = Volume->Settings;
		S.WeightedBlendables.Array.Reset();
		if (Mids.IsValidIndex(Mode) && Mids[Mode]) S.WeightedBlendables.Array.Add(FWeightedBlendable(1.f, Mids[Mode]));
	}""", """	ApplyBlendables();""")
s += """
void UDvorScreenFilter::ApplyBlendables()
{
	if (!Volume) return;
	FPostProcessSettings& S = Volume->Settings;
	S.WeightedBlendables.Array.Reset();
	// the overlay first (lower blendable priority in the material too): the chosen look is applied over the pink world
	if (OverlayMid && OverlayW > 0.003f) S.WeightedBlendables.Array.Add(FWeightedBlendable(OverlayW, OverlayMid));
	if (Mids.IsValidIndex(Mode) && Mids[Mode]) S.WeightedBlendables.Array.Add(FWeightedBlendable(1.f, Mids[Mode]));
}

void UDvorScreenFilter::SetOverlay(float Weight)
{
	Weight = FMath::Clamp(Weight, 0.f, 1.f);
	if (FMath::Abs(Weight - OverlayW) < 0.004f && !((Weight <= 0.f || Weight >= 1.f) && Weight != OverlayW)) return;
	OverlayW = Weight;
	ApplyBlendables();
}
"""
open(p, 'w', encoding='utf-8').write(s)

# ------------------------------------------------------------------ gore: cute blood flag
p = SRC + 'DvorGore.h'; s = open(p, encoding='utf-8').read()
s = sub(s, """	static FString Stats(UWorld* W);""", """	static FString Stats(UWorld* W);
	/** Stage 35: under the craft beer new splats are pink. */
	static void SetKawaii(bool bOn);
	static bool IsKawaii();""")
open(p, 'w', encoding='utf-8').write(s)
p = SRC + 'DvorGore.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """int32 FDvorGore::NumCorpses()""", """static bool GGoreKawaii = false;
void FDvorGore::SetKawaii(bool bOn) { GGoreKawaii = bOn; }
bool FDvorGore::IsKawaii() { return GGoreKawaii; }

int32 FDvorGore::NumCorpses()""")
s = sub(s, """		GGoreWorld = W; GCorpses.Reset(); GCells.Reset(); GOrder.Reset(); GSpots.Reset();""", """		GGoreWorld = W; GCorpses.Reset(); GCells.Reset(); GOrder.Reset(); GSpots.Reset(); GGoreKawaii = false;""")
open(p, 'w', encoding='utf-8').write(s)
p = SRC + 'DvorBloodFX.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """			const float Red = bFresh ? FMath::FRandRange(.075f,.12f) : .05f;
			Mi->SetVectorParameterValue(TEXT("Fresh"), FLinearColor(Red,.002f,.0012f));
			Mi->SetVectorParameterValue(TEXT("Dark"), FLinearColor(.018f,.0006f,.0004f));""", """			const float Red = bFresh ? FMath::FRandRange(.075f,.12f) : .05f;
			if (FDvorGore::IsKawaii())
			{
				// stage 35: the pink world bleeds strawberry syrup
				Mi->SetVectorParameterValue(TEXT("Fresh"), FLinearColor(1.f, FMath::FRandRange(.16f,.3f), FMath::FRandRange(.45f,.62f)));
				Mi->SetVectorParameterValue(TEXT("Dark"), FLinearColor(.55f,.07f,.3f));
			}
			else
			{
			Mi->SetVectorParameterValue(TEXT("Fresh"), FLinearColor(Red,.002f,.0012f));
			Mi->SetVectorParameterValue(TEXT("Dark"), FLinearColor(.018f,.0006f,.0004f));
			}""")
open(p, 'w', encoding='utf-8').write(s)

# ------------------------------------------------------------------ hands: the third brand
p = SRC + 'DvorHands.h'; s = open(p, encoding='utf-8').read()
s = sub(s, """	int32 Beer[3] = { 1, 0, 0 };   // 0 «Волжское светлое», 1 «Девятка крепкое», 2 «Шахтёр тёмное»""",
"""	int32 Beer[3] = { 1, 0, 0 };   // 0 «Волжское светлое», 1 «Девятка крепкое», 2 «НЯ! клубничный крафтовый эль»""")
open(p, 'w', encoding='utf-8').write(s)
p = SRC + 'DvorHands.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """		const TCHAR* Names[3] = { TEXT("Volga"), TEXT("Nine"), TEXT("Miner") };""", """		const TCHAR* Names[3] = { TEXT("Volga"), TEXT("Nine"), TEXT("Nya") };""")
s = sub(s, """	return Brand == 1 ? TEXT("Девятка крепкое") : (Brand == 2 ? TEXT("Шахтёр тёмное") : TEXT("Волжское светлое"));""",
"""	return Brand == 1 ? TEXT("Девятка крепкое") : (Brand == 2 ? TEXT("НЯ! клубничный эль") : TEXT("Волжское светлое"));""")
s = sub(s, """	return Brand == 1 ? TEXT("9") : (Brand == 2 ? TEXT("Ш") : TEXT("В"));""", """	return Brand == 1 ? TEXT("9") : (Brand == 2 ? TEXT("Н") : TEXT("В"));""")
s = sub(s, """FLinearColor(0.085f, 0.03f, 0.008f), FLinearColor(0.006f, 0.005f, 0.004f) };""", """FLinearColor(0.085f, 0.03f, 0.008f), FLinearColor(0.78f, 0.2f, 0.44f) };""")
open(p, 'w', encoding='utf-8').write(s)

# ------------------------------------------------------------------ character
p = SRC + 'DvorCharacter.h'; s = open(p, encoding='utf-8').read()
s = sub(s, """	void TickVice(float Dt);""", """	void TickVice(float Dt);
	/** Stage 35: the craft beer «НЯ!» flips the world pink and cute; furries take the hero for one of their own until he hits one. */
	float KawaiiT=0.f,KawaiiW=0.f,KawaiiEndT=-1.f;
	int32 KawaiiTrips=0;
	bool IsKawaii() const { return KawaiiT>0.f; }
	void StartKawaii(float Seconds);
	UPROPERTY(Transient) TObjectPtr<class UAudioComponent> KawaiiAudio;""")
open(p, 'w', encoding='utf-8').write(s)

p = SRC + 'DvorCharacter.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """ const float Cure=Brand==1?20.f:(Brand==2?15.f:45.f);
 const float Before=Garmonia;
 Garmonia=FMath::Max(0.f,Garmonia-Cure);
 BuzzT=20.f;BuzzStack=BuzzStackT>0.f?BuzzStack+1:1;BuzzStackT=60.f;
 if(Brand==2)BeerHealLeft+=35.f;
 FString Note=FString::Printf(TEXT("«%s»: Гармония −%d"),UDvorHandsComponent::BeerName(Brand),FMath::RoundToInt(Before-Garmonia));
 if(Brand==2)Note+=TEXT(", здоровье понемногу возвращается");""", """ const float Cure=Brand==1?20.f:(Brand==2?0.f:45.f);
 const float Before=Garmonia;
 Garmonia=FMath::Max(0.f,Garmonia-Cure);
 BuzzT=20.f;BuzzStack=BuzzStackT>0.f?BuzzStack+1:1;BuzzStackT=60.f;
 FString Note=FString::Printf(TEXT("«%s»: Гармония −%d"),UDvorHandsComponent::BeerName(Brand),FMath::RoundToInt(Before-Garmonia));
 if(Brand==2)
 {
  // the furries' own brew: no cure - the world turns into theirs for a while, and they take the hero for one of their own
  StartKawaii(22.f);AddGarmonia(10.f);
  Note=TEXT("«НЯ!»  Мир, дружба, блёстки. Пушистые считают тебя своим — пока не ударишь.");
 }""")
s = sub(s, """   if(bFurryFail){bFurryFail=false;Garmonia=35.f;}BuzzT=RageT=HangoverT=0.f;BuzzStack=0;}""",
"""   if(bFurryFail){bFurryFail=false;Garmonia=35.f;}BuzzT=RageT=HangoverT=0.f;BuzzStack=0;if(KawaiiT>0.f)KawaiiT=.01f;}""")
s = sub(s, """ if(auto* PC=Cast<APlayerController>(Controller))if(PC->WasInputKeyJustPressed(EKeys::V)&&!IsInCar()&&Hands)Hands->CycleBeer();
}""", """ if(auto* PC=Cast<APlayerController>(Controller))if(PC->WasInputKeyJustPressed(EKeys::V)&&!IsInCar()&&Hands)Hands->CycleBeer();
 // --- the pink world of «НЯ!» ---
 if(KawaiiT>0.f)
 {
  KawaiiT-=Dt;
  Garmonia=FMath::Min(99.f,Garmonia+1.f*Dt);   // it is their brew: the meter creeps while the world is pink (never the last point)
  if(KawaiiT<=0.f)
  {
   KawaiiT=0.f;KawaiiEndT=.9f;FDvorGore::SetKawaii(false);
   if(auto* S=LoadObject<USoundBase>(nullptr,TEXT("/Game/Dvor2007/Audio/Kawaii/S_KawaiiEnd.S_KawaiiEnd")))UGameplayStatics::PlaySound2D(this,S,.7f);
   ShowHint(TEXT("Отпустило. Тьфу. Больше никогда… ну, может, ещё разок."),3.2f);
   UE_LOG(LogTemp,Display,TEXT("DVOR_VICE kawaii end garmonia=%.0f"),Garmonia);
  }
 }
 KawaiiW=FMath::FInterpTo(KawaiiW,KawaiiT>0.f?1.f:0.f,Dt,KawaiiT>0.f?16.f:3.f);   // snaps in, melts out
 if(ScreenFilter)ScreenFilter->SetOverlay(KawaiiW);
 if(KawaiiAudio&&KawaiiEndT>=0.f)
 {
  // the tune runs out of air: pitch and level slide down, then silence
  KawaiiEndT-=Dt;const float K=FMath::Max(0.f,KawaiiEndT/.9f);
  KawaiiAudio->SetPitchMultiplier(FMath::Max(.3f,K));KawaiiAudio->SetVolumeMultiplier(.8f*K);
  if(KawaiiEndT<=0.f){KawaiiAudio->Stop();KawaiiEndT=-1.f;}
 }
}

void ADvorCharacter::StartKawaii(float Seconds)
{
 KawaiiT=Seconds;KawaiiEndT=-1.f;++KawaiiTrips;FDvorGore::SetKawaii(true);
 if(Grabber.IsValid()){auto* E=Grabber.Get();Grabber.Reset();E->BreakHold();HintTime=0;}
 if(auto* S=LoadObject<USoundBase>(nullptr,TEXT("/Game/Dvor2007/Audio/Kawaii/S_KawaiiStart.S_KawaiiStart")))UGameplayStatics::PlaySound2D(this,S,.8f);
 if(!KawaiiAudio)if(auto* L=LoadObject<USoundBase>(nullptr,TEXT("/Game/Dvor2007/Audio/Kawaii/S_KawaiiLoop.S_KawaiiLoop")))
  KawaiiAudio=UGameplayStatics::SpawnSound2D(this,L,.8f,1.f,0.f,nullptr,false,false);
 if(KawaiiAudio){KawaiiAudio->SetPitchMultiplier(1.f);KawaiiAudio->SetVolumeMultiplier(.8f);KawaiiAudio->Stop();KawaiiAudio->Play(0.f);}
 UE_LOG(LogTemp,Display,TEXT("DVOR_VICE kawaii start seconds=%.0f trips=%d"),Seconds,KawaiiTrips);
}""")
for inc in ('#include "Components/AudioComponent.h"', '#include "DvorGore.h"', '#include "DvorScreenFilter.h"', '#include "Sound/SoundBase.h"'):
    if inc not in s:
        i = s.index('#include "DvorCharacter.h"\n') + len('#include "DvorCharacter.h"\n')
        s = s[:i] + inc + '\n' + s[i:]
open(p, 'w', encoding='utf-8').write(s)

# ------------------------------------------------------------------ enemy: friends while the world is pink
p = SRC + 'DvorEnemy.h'; s = open(p, encoding='utf-8').read()
s = sub(s, """ int32 ShovedCount=0,ParriedCount=0,WallSlams=0,KickedOver=0;""", """ int32 ShovedCount=0,ParriedCount=0,WallSlams=0,KickedOver=0;
 /** Stage 35: under the craft beer the furries take the hero for one of their own; a blow in front of them ends it for the witnesses. */
 bool bKawaiiProvoked=false;
 bool IsKawaiiFriend() const { return !IsDown()&&CombatState==TEXT("friend"); }""")
open(p, 'w', encoding='utf-8').write(s)
p = SRC + 'DvorEnemy.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """ FVector To=P->GetActorLocation()-GetActorLocation();float Dist=To.Size2D();SenseT-=Dt;LostT+=Dt;""", """ // Stage 35: under «НЯ!» the furries see one of their own - they stop, turn and watch, until he hits somebody in front of them.
 if(P->IsKawaii()&&!bKawaiiProvoked)
 {
  BreakHold();if(Action!=EAction::None){Action=EAction::None;AttackT=-1;HeldBottle->SetVisibility(false);}
  MoveVelocity=FVector::ZeroVector;CombatState=TEXT("friend");
  FRotator Face=(P->GetActorLocation()-GetActorLocation()).Rotation();Face.Pitch=0;Face.Roll=0;
  SetActorRotation(FMath::RInterpTo(GetActorRotation(),Face,Dt,3.f));
  Play(IdleAnim,true);return;
 }
 if(!P->IsKawaii())bKawaiiProvoked=false;
 FVector To=P->GetActorLocation()-GetActorLocation();float Dist=To.Size2D();SenseT-=Dt;LostT+=Dt;""")
s = sub(s, """ bool Heavy=Damage>=30;
 // Stage 35: the stain stays on the fur""", """ bool Heavy=Damage>=30;
 if(const ADvorCharacter* Hero=Cast<ADvorCharacter>(Causer))if(Hero->IsKawaii())
 {
  // "ты не наш!" - the one who was hit and everybody close enough to see it turn on him again
  bKawaiiProvoked=true;
  for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It)if(!It->IsDown()&&FVector::DistSquared(It->GetActorLocation(),GetActorLocation())<650.f*650.f)It->bKawaiiProvoked=true;
 }
 // Stage 35: the stain stays on the fur""")
open(p, 'w', encoding='utf-8').write(s)

# ------------------------------------------------------------------ kit: hits squeak in the pink world
p = SRC + 'DvorMeleeKit.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """  if(FleshSound)UGameplayStatics::PlaySoundAtLocation(this,FleshSound,H.ImpactPoint,M.bHeavy?.95f:.72f,FMath::FRandRange(.9f,1.06f)*(Weapon==EDvorKitWeapon::Knife?1.15f:.92f));""",
"""  if(FleshSound)UGameplayStatics::PlaySoundAtLocation(this,FleshSound,H.ImpactPoint,M.bHeavy?.95f:.72f,FMath::FRandRange(.9f,1.06f)*(Weapon==EDvorKitWeapon::Knife?1.15f:.92f)*(C->IsKawaii()?1.9f:1.f));""")
open(p, 'w', encoding='utf-8').write(s)

# ------------------------------------------------------------------ story: the stash holds the furries' brew too
p = SRC + 'DvorPrologue.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """   if(N>0)Queue(TEXT("Серёга"),TEXT("Заначка цела. Хоть что-то в этом доме работает."),3.4f);}""",
"""   if(N>0){Queue(TEXT("Серёга"),TEXT("Заначка цела. Хоть что-то в этом доме работает."),3.4f);
    Queue(TEXT("Серёга"),TEXT("А это что за компот с блёстками? «Сварено с любовью»… Они мне ещё и холодильник пометили."),5.2f);}}""")
open(p, 'w', encoding='utf-8').write(s)

# ------------------------------------------------------------------ HUD: hearts over friends, banner, pink slot
p = SRC + 'DvorHUD.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """ void DvorDrawSplat(UCanvas* C,const FVector2D& Pos01,float Size01,int32 Seed,float Age,float Strength)""",
""" // Stage 35: a filled heart (triangle fan over the classic heart curve), S = half width in pixels.
 void DvorHeart(UCanvas* C,const FVector2D& Ctr,float S,const FLinearColor& Col)
 {
  if(S<1.f||Col.A<=.003f)return;
  const int32 N=22;TArray<FCanvasUVTri> Tris;Tris.Reserve(N);
  auto Pt=[&](float A){const float Sn=FMath::Sin(A);return Ctr+FVector2D(16.f*Sn*Sn*Sn,-(13.f*FMath::Cos(A)-5.f*FMath::Cos(2*A)-2.f*FMath::Cos(3*A)-FMath::Cos(4*A)))*(S/16.f);};
  FVector2D Prev=Pt(0.f);
  for(int32 I=1;I<=N;++I){const FVector2D P=Pt(2.f*PI*I/N);FCanvasUVTri T;T.V0_Pos=Ctr;T.V1_Pos=Prev;T.V2_Pos=P;T.V0_Color=T.V1_Color=T.V2_Color=Col;Tris.Add(T);Prev=P;}
  FCanvasTriangleItem Item(Tris,GWhiteTexture);Item.BlendMode=SE_BLEND_Translucent;C->DrawItem(Item);
 }
 void DvorDrawSplat(UCanvas* C,const FVector2D& Pos01,float Size01,int32 Seed,float Age,float Strength)""")
s = sub(s, """            static const FLinearColor Col[3]={FLinearColor(.25f,.62f,.3f,1),FLinearColor(.78f,.16f,.12f,1),FLinearColor(.86f,.68f,.12f,1)};""",
"""            static const FLinearColor Col[3]={FLinearColor(.25f,.62f,.3f,1),FLinearColor(.78f,.16f,.12f,1),FLinearColor(1.f,.42f,.72f,1)};""")
s = sub(s, """        DrawRect(FLinearColor(0,0,0,.55f),24,Canvas->ClipY-126,184,55);""", """        if(P->KawaiiW>.02f)
        {
            // Stage 35 «НЯ!»: hearts over every furry that takes the hero for one of their own, a banner with the time left
            const float Tm=GetWorld()?GetWorld()->GetTimeSeconds():0.f;
            for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It)
            {
                if(!It->IsKawaiiFriend())continue;
                const FVector Head=It->GetActorLocation()+FVector(0,0,118.f+6.f*FMath::Sin(Tm*3.f+It->GetUniqueID()%7));
                const FVector Scr=Canvas->Project(Head);
                if(Scr.Z<=0.f)continue;
                const float D=FVector::Dist(Head,P->GetActorLocation());
                const float Sz=FMath::Clamp(2600.f/FMath::Max(D,120.f),5.f,22.f)*(1.f+.12f*FMath::Sin(Tm*6.f+It->GetUniqueID()%5));
                DvorHeart(Canvas,FVector2D(Scr.X,Scr.Y),Sz,FLinearColor(1.f,.32f,.62f,.92f*P->KawaiiW));
                DvorHeart(Canvas,FVector2D(Scr.X-Sz*.28f,Scr.Y-Sz*.3f),Sz*.28f,FLinearColor(1.f,.86f,.93f,.8f*P->KawaiiW));
            }
            const float Cx=Canvas->ClipX*.5f,Y=Canvas->ClipY*.085f;
            const FString Banner=P->KawaiiT>0.f?FString::Printf(TEXT("НЯ!   мир  ·  дружба  ·  гармония   %d с"),FMath::CeilToInt(P->KawaiiT)):FString(TEXT("…отпускает"));
            DrawCentered(this,Canvas,Banner,Y,S*1.1f,FLinearColor(1.f,.95f,.98f,P->KawaiiW));
            for(int32 Side=-1;Side<=1;Side+=2)DvorHeart(Canvas,FVector2D(Cx+Side*(Canvas->ClipX*.2f+8.f*FMath::Sin(Tm*2.f)),Y+14.f),13.f+2.f*FMath::Sin(Tm*5.f),FLinearColor(1.f,.36f,.64f,P->KawaiiW));
        }
        DrawRect(FLinearColor(0,0,0,.55f),24,Canvas->ClipY-126,184,55);""")
for inc in ('#include "DvorEnemy.h"', '#include "EngineUtils.h"'):
    if inc not in s:
        i = s.index('#include "DvorHUD.h"\n') + len('#include "DvorHUD.h"\n')
        s = s[:i] + inc + '\n' + s[i:]
open(p, 'w', encoding='utf-8').write(s)

# ------------------------------------------------------------------ autopilot checks
p = SRC + 'DvorAutoPilot.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """   else if(K==TEXT("vice_head_tilt"))N=Hd?Hd->GetHeadTilt():-1;""", """   else if(K==TEXT("vice_head_tilt"))N=Hd?Hd->GetHeadTilt():-1;
   else if(K==TEXT("vice_kawaii"))N=P->KawaiiT;else if(K==TEXT("vice_kawaii_w"))N=P->KawaiiW;else if(K==TEXT("vice_kawaii_trips"))N=P->KawaiiTrips;
   else if(K==TEXT("vice_friends")){N=0;for(TActorIterator<ADvorEnemy> It(W);It;++It)if(It->IsKawaiiFriend())++N;}
   else if(K==TEXT("vice_provoked")){N=0;for(TActorIterator<ADvorEnemy> It(W);It;++It)if(!It->IsDown()&&It->bKawaiiProvoked)++N;}""")
open(p, 'w', encoding='utf-8').write(s)
print('kawaii ok')
