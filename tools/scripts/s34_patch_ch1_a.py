# Stage 34a: chapter 1 polish - smooth spiral, "СПУСТЯ ПАРУ ЧАСОВ" title, forgiving A/D rocking with a timing cue,
# calm cinematic captivity (frozen clips + breathing + smoothed pose targets, the raccoon walks in with the needle, DOF).
SRC = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'

def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:80], s.count(old))
    return s.replace(old, new)

# ---------------------------------------------------------------- header
p = SRC + 'DvorPrologue.h'
s = open(p, encoding='utf-8').read()
s = sub(s, " int32 AutoLegPickups=0;",
        " int32 AutoLegPickups=0;\n"
        " /** Stage 34: rocking timing cue for the HUD (direction the chair moves now, how close to the middle of the swing,\n"
        "  *  flash + quality of the last accepted push). */\n"
        " float RockCueDir=0.f,RockCueGlow=0.f,RockPushFlash=0.f,RockPushQuality=0.f;")
s = sub(s, " struct FPuppet { TWeakObjectPtr<ASkeletalMeshActor> A; FString Species; FVector Stand=FVector::ZeroVector; FRotator Facing=FRotator::ZeroRotator; };",
        " struct FPuppet { TWeakObjectPtr<ASkeletalMeshActor> A; FString Species; FVector Stand=FVector::ZeroVector; FRotator Facing=FRotator::ZeroRotator;\n"
        "  FVector SmL=FVector::ZeroVector,SmR=FVector::ZeroVector,SmLook=FVector::ZeroVector; bool bSm=false,bWalking=false; };")
s = sub(s, " int32 ScriptLine=0,RockSign=0;bool bRockUsed=false;",
        " int32 ScriptLine=0,RockSign=0;bool bRockUsed=false;\n"
        " float RockBufDir=0.f,RockBufT=0.f;\n"
        " FVector SpiralRoot=FVector::ZeroVector;bool bSpiralRootInit=false,bDofSet=false;\n"
        " void SetCaptiveFocus(float Distance,float FStop);\n"
        " void ClearCaptiveFocus();")
open(p, 'w', encoding='utf-8').write(s)

# ---------------------------------------------------------------- cpp
p = SRC + 'DvorPrologue.cpp'
s = open(p, encoding='utf-8').read()

# 1) smooth spiral: calmer spin with ease-in/out, low-pass on the hip-following root
s = sub(s, """ // ~1.2 rev/s: clearly a turning spiral, never a strobe; it slows down and drops when they notice the hero.
 SpiralSpin+=Dt*360.f*1.2f*(Turned?FMath::Max(0.f,1.f-(SceneTime-TTurn)/.35f):1.f);""",
 """ // Stage 34: a calm ~0.8 rev/s turn that eases in, keeps a constant speed and eases out when they notice the hero.
 const float SpinRate=Turned?FMath::Max(0.f,1.f-(SceneTime-TTurn)/.6f):Ease(SceneTime/.8f);
 SpiralSpin+=Dt*360.f*.8f*SpinRate;""")
s = sub(s, """  Root+=Back*14.f+FVector(0,0,4.f);""",
 """  Root+=Back*14.f+FVector(0,0,4.f);
  // The hips follow the idle clip; a low-pass keeps the spiral riding along without the clip's small pops.
  if(!bSpiralRootInit||Dt<=0.f){SpiralRoot=Root;bSpiralRootInit=true;}else SpiralRoot=FMath::VInterpTo(SpiralRoot,Root,Dt,9.f);
  Root=SpiralRoot;""")
s = sub(s, " PoseBlend=1.f;SpiralSpin=0.f;UpdateEncounterPoses(0.f,3.4f);",
        " PoseBlend=1.f;SpiralSpin=0.f;bSpiralRootInit=false;UpdateEncounterPoses(0.f,3.4f);")

# 2) title: "a couple of hours later" instead of the beer line and the 36 hours card
s = sub(s, """ Title=TEXT("С КУПЛЕННЫМ ПИВОМ ТАК НЕ ПОСТУПАЮТ");SubTitle=FString();
 if(KeyLight.IsValid())KeyLight->Destroy();""",
 """ Title=TEXT("СПУСТЯ ПАРУ ЧАСОВ");SubTitle=FString();
 if(KeyLight.IsValid())KeyLight->Destroy();""")
s = sub(s, """ SceneTime+=Dt;Black=1;
 if(SceneTime>3.2f&&SceneTime-Dt<=3.2f){Title=TEXT("36 ЧАСОВ СПУСТЯ");SubTitle=FString();}
 if(SceneTime>5.2f)StartCaptive();""",
 """ SceneTime+=Dt;Black=1;
 if(SceneTime>3.6f)StartCaptive();""")

# 3) puppets: frozen neutral frame + breathing + smoothed goals; the raccoon prepares, walks in and brings the needle
a = s.index("void UDvorPrologue::TickPuppets(float Dt)")
b = s.index("void UDvorPrologue::CreateVaccineProps()")
s = s[:a] + r'''void UDvorPrologue::TickPuppets(float Dt)
{
 // Stage 34: a calm, cinematic captivity. Clips are frozen on a neutral frame (the looping Meshy idles popped), every pose
 // target is spring-smoothed, bodies breathe slowly and only the raccoon acts: he prepares the shot at his spot, walks in as
 // the danger grows and brings the needle to the hero's neck.
 const FVector Eye=ChairSpot+FVector(0,0,124),Neck=ChairSpot+FVector(0,0,106);
 const bool Captive=Stage==EDvorPrologue::Captive;const float T=SceneTime;
 for(int32 I=0;I<Puppets.Num();++I)
 {
  FPuppet& Pp=Puppets[I];
  ASkeletalMeshActor* A=Pp.A.Get();if(!A)continue;
  auto* M=A->GetSkeletalMeshComponent();auto* B=Cast<UDvorBlendAnim>(M->GetAnimInstance());if(!B)continue;
  const bool Raccoon=Pp.Species==TEXT("raccoon");
  FVector Base=A->GetActorLocation();
  const bool Moving=Raccoon&&Captive&&T>19.f&&T<24.f;
  if(Moving!=Pp.bWalking){Pp.bWalking=Moving;PlayPuppet(A,Pp.Species,Moving?TEXT("walk"):TEXT("idle"),true,Moving?.55f:0.f);}
  if(Raccoon&&Captive)
  {
   // Walk in between 19 s and 24 s, stop ~75 cm in front of the chair.
   const FVector ToChair=(ChairSpot-Pp.Stand).GetSafeNormal2D();
   const FVector Close(ChairSpot.X-ToChair.X*75.f,ChairSpot.Y-ToChair.Y*75.f,Pp.Stand.Z);
   const FVector Want=FMath::Lerp(Pp.Stand,Close,Ease((T-19.f)/5.f));
   A->SetActorLocation(Want);Base=Want;
  }
  else if(!Raccoon)CaptorDrift=FMath::Max(CaptorDrift,float(FVector::Dist(Base,Pp.Stand)));
  const FVector F=A->GetActorRightVector(),R=FVector::CrossProduct(FVector::UpVector,F);
  // Slow breathing and a little weight shift: never a twitch.
  const float Breath=FMath::Sin(Elapsed*1.3f+I*1.7f),Shift=FMath::Sin(Elapsed*.21f+I*2.3f);
  B->BendForward=FVector(.12f*Shift,1.f,0.f);B->BendDegrees=3.f+1.2f*Breath;B->BendAlpha=1.f;
  FVector LH,RH,Look=Eye,PL,PR;
  const FVector Up(0,0,1);
  if(Pp.Species==TEXT("fox"))
  {   // the commander: hands clasped behind the back
   LH=Base-F*14.f-R*6.f+Up*98.f;RH=Base-F*14.f+R*6.f+Up*100.f;PL=Base-R*45.f-F*12.f+Up*112.f;PR=Base+R*45.f-F*12.f+Up*112.f;
  }
  else if(Pp.Species.StartsWith(TEXT("cat")))
  {   // arms crossed, weight on one leg
   LH=Base+F*19.f+R*10.f+Up*(118.f+.6f*Breath);RH=Base+F*21.f-R*10.f+Up*(121.f+.6f*Breath);PL=Base-R*40.f+F*12.f+Up*100.f;PR=Base+R*40.f+F*12.f+Up*100.f;
  }
  else if(!Raccoon)
  {   // hyena: hands on the hips, elbows out
   LH=Base-R*21.f+F*4.f+Up*98.f;RH=Base+R*21.f+F*4.f+Up*98.f;PL=Base-R*55.f-F*6.f+Up*108.f;PR=Base+R*55.f-F*6.f+Up*108.f;
  }
  else
  {
   PL=Base-R*43.f+Up*107.f;PR=Base+R*43.f+Up*107.f;
   LH=Base+F*26.f-R*9.f+Up*116.f;                      // vial at the chest
   RH=Base+F*28.f+R*2.f+Up*122.f;                      // drawing the serum
   Look=(LH+RH)*.5f;
   if(T>8.f){RH=Base+F*30.f+R*8.f+Up*134.f;            // syringe up, two deliberate flicks, a test squirt
    RH.Z+=3.f*(Bump(T,8.6f,8.9f)+Bump(T,9.3f,9.6f));Look=RH;}
   if(T>11.f){LH=Base+F*10.f-R*20.f+Up*96.f;Look=Eye;} // vial away, attention on the hero
   if(T>19.f){RH=Base+F*26.f+R*12.f+Up*128.f;}         // carried in front while walking in
   if(T>24.f)
   {   // the needle comes to the neck; the free paw steadies the hero's shoulder
    const float N=Ease((T-24.f)/4.5f);
    const FVector Side=FVector::CrossProduct(Up,(Neck-Base).GetSafeNormal2D());
    RH=FMath::Lerp(RH,Neck+Side*8.f-(Neck-Base).GetSafeNormal2D()*20.f,N);
    LH=FMath::Lerp(LH,ChairSpot-Side*20.f+Up*112.f,N*.85f);
    Look=FMath::Lerp(Eye,Neck,N*.6f);
    SetCaptiveFocus(FVector::Dist(Eye,RH),FMath::Lerp(4.f,1.6f,N));
   }
  }
  if(!Pp.bSm){Pp.SmL=LH;Pp.SmR=RH;Pp.SmLook=Look;Pp.bSm=true;}
  Pp.SmL=FMath::VInterpTo(Pp.SmL,LH,Dt,6.f);Pp.SmR=FMath::VInterpTo(Pp.SmR,RH,Dt,6.f);Pp.SmLook=FMath::VInterpTo(Pp.SmLook,Look,Dt,3.f);
  const FTransform X=M->GetComponentTransform();
  const FVector CPL=X.InverseTransformPosition(PL),CPR=X.InverseTransformPosition(PR);
  B->SetHandGoal(0,X.InverseTransformPosition(Pp.SmL),1.f,&CPL);
  B->SetHandGoal(1,X.InverseTransformPosition(Pp.SmR),1.f,&CPR);
  B->LookTarget=X.InverseTransformPosition(Pp.SmLook);B->LookAlpha=Raccoon?.7f:.5f;
  if(Raccoon)
  {
   const FQuat PropQ=FRotationMatrix::MakeFromXZ(F,FVector::UpVector).ToQuat();
   if(Syringe.IsValid())Syringe->SetActorLocationAndRotation(M->GetSocketLocation(TEXT("RightHand"))+F*12.f+R*2.f+FVector(0,0,7),PropQ*FQuat(FVector::RightVector,FMath::DegreesToRadians(T>24.f?-70.f:-18.f)));
   if(Vial.IsValid())Vial->SetActorLocationAndRotation(M->GetSocketLocation(TEXT("LeftHand"))+F*3.f+FVector(0,0,3),PropQ);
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

''' + s[b:]

# freeze the clip on a neutral frame when the puppets are set up
s = sub(s, """  PlayPuppet(A,Pp.Species,TEXT("idle"),true,.7f);
  if(auto* B=Cast<UDvorBlendAnim>(M->GetAnimInstance()))B->ClearHandGoals();""",
 """  PlayPuppet(A,Pp.Species,TEXT("idle"),true,0.f);   // frozen neutral frame; life comes from the procedural layer
  if(auto* B=Cast<UDvorBlendAnim>(M->GetAnimInstance()))B->ClearHandGoals();""")

# 4) rocking: buffered presses, no braking, push strength by timing, cue for the HUD
s = sub(s, """ if(T>12.f&&!bInjected)StoryPrompt=TEXT("A / D — раскачивать стул: жми туда, куда он качается");""",
 """ if(T>12.f&&!bInjected)StoryPrompt=TEXT("A / D — раскачать стул: жми туда, куда он идёт, сильнее всего — на середине маха");""")
s = sub(s, """  // Pumping a swing: a push counts only with the swing and only once per half swing (best near the bottom, where the
  // chair moves fastest); a push against the swing brakes it. Rhythm tips it over in ~3-5 s, mashing A/D does nothing.
  auto Push=[this](float D){if(RockVel*D>=-6.f){if(!bRockUsed){RockVel+=D*(20.f+.1f*FMath::Abs(RockVel));bRockUsed=true;}}else RockVel*=.6f;};
  if(auto* C=PC())
  {
   if(C->WasInputKeyJustPressed(EKeys::A)||C->WasInputKeyJustPressed(EKeys::Left))Push(-1.f);
   if(C->WasInputKeyJustPressed(EKeys::D)||C->WasInputKeyJustPressed(EKeys::Right))Push(1.f);
  }""",
 """  // Stage 34: a press is kept for 0.35 s and lands as soon as the chair swings that way (early presses are no longer
  // lost or turned into a brake). One push per half swing; it is strongest through the middle of the swing and weak at the
  // ends, so a rhythm tips the chair in ~3 s while mashing at the ends stalls. A retry gives a wider margin.
  if(auto* C=PC())
  {
   if(C->WasInputKeyJustPressed(EKeys::A)||C->WasInputKeyJustPressed(EKeys::Left)){RockBufDir=-1.f;RockBufT=.35f;}
   if(C->WasInputKeyJustPressed(EKeys::D)||C->WasInputKeyJustPressed(EKeys::Right)){RockBufDir=1.f;RockBufT=.35f;}
  }
  RockBufT-=Dt;
  const float Omega=4.58f;   // sqrt(21): ~1.37 s swing period
  const float Amp=FMath::Sqrt(FMath::Square(RockAngle)+FMath::Square(RockVel/Omega));
  const bool AtRest=Amp<1.5f;
  if(RockBufT>0.f&&!bRockUsed&&(AtRest||RockVel*RockBufDir>3.f))
  {
   const float Q=AtRest?1.f:FMath::Clamp(1.f-FMath::Abs(RockAngle)/FMath::Max(4.f,Amp),CaptiveTries>0?.35f:.2f,1.f);
   RockVel+=RockBufDir*(18.f+.08f*FMath::Abs(RockVel))*Q*(CaptiveTries>0?1.2f:1.f);
   bRockUsed=true;RockSign=RockBufDir>0.f?1:-1;RockBufT=0.f;RockPushFlash=1.f;RockPushQuality=Q;
   if(P->MeleeHard)UGameplayStatics::PlaySoundAtLocation(this,P->MeleeHard,ChairSpot,.16f+.22f*Q,.48f+.25f*Q);
  }
  RockPushFlash=FMath::Max(0.f,RockPushFlash-Dt*3.f);
  RockCueDir=RockVel>3.f?1.f:(RockVel<-3.f?-1.f:0.f);
  RockCueGlow=AtRest?1.f:FMath::Clamp(1.f-FMath::Abs(RockAngle)/FMath::Max(4.f,Amp),0.f,1.f);""")

# clear the DOF when leaving captivity (breakout or restart)
s = sub(s, """ bTipped=true;FallSide=RockAngle>=0?1.f:-1.f;SceneTime=0;bControlBack=false;bFightSpawned=false;bFightAlerted=false;bLegGripped=false;""",
 """ bTipped=true;FallSide=RockAngle>=0?1.f:-1.f;SceneTime=0;bControlBack=false;bFightSpawned=false;bFightAlerted=false;bLegGripped=false;
 ClearCaptiveFocus();RockCueDir=RockCueGlow=RockPushFlash=0.f;""")
s = sub(s, """ SceneTime=0;ScriptLine=0;RockAngle=RockVel=0;RockSign=0;bRockUsed=false;RockMeter=0;DangerMeter=0;bTipped=false;bInjected=false;Title.Empty();SubTitle.Empty();StoryPrompt.Empty();""",
 """ SceneTime=0;ScriptLine=0;RockAngle=RockVel=0;RockSign=0;bRockUsed=false;RockMeter=0;DangerMeter=0;bTipped=false;bInjected=false;Title.Empty();SubTitle.Empty();StoryPrompt.Empty();
 RockBufDir=RockBufT=0.f;RockCueDir=RockCueGlow=RockPushFlash=RockPushQuality=0.f;ClearCaptiveFocus();""")
open(p, 'w', encoding='utf-8').write(s)

# ---------------------------------------------------------------- HUD: rocking cue
p = SRC + 'DvorHUD.cpp'
s = open(p, encoding='utf-8').read()
s = sub(s, """   DrawRect(FLinearColor(0,0,0,.6f),X,Y,W,12);DrawRect(FLinearColor(.85f,.62f,.3f,.95f),X+2,Y+2,(W-4)*FMath::Clamp(Story->RockMeter,0.f,1.f),8);""",
 """   DrawRect(FLinearColor(0,0,0,.6f),X,Y,W,12);DrawRect(FLinearColor(.85f,.62f,.3f,.95f),X+2,Y+2,(W-4)*FMath::Clamp(Story->RockMeter,0.f,1.f),8);
   // Stage 34: which key to press now (the way the chair moves), brightest through the middle of the swing.
   const FLinearColor Off(.55f,.55f,.52f,.6f),On(1.f,.8f,.38f,1.f);
   auto Cue=[&](float D){return Story->RockCueDir==D?Off+(On-Off)*Story->RockCueGlow:Off;};
   DrawText(TEXT("←  A"),Cue(-1.f),X-118,Y-12,GEngine->GetMediumFont(),1.7f);
   DrawText(TEXT("D  →"),Cue(1.f),X+W+30,Y-12,GEngine->GetMediumFont(),1.7f);
   if(Story->RockPushFlash>.01f)DrawRect(FLinearColor(1.f,.78f,.35f,.45f*Story->RockPushFlash*(.3f+.7f*Story->RockPushQuality)),X-4,Y-4,W+8,20);""")
open(p, 'w', encoding='utf-8').write(s)
print('patched')
