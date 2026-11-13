# Stage 35: knife takedown - a first-person execution in the spirit of modern military shooters.
# F on a weakened / stunned furry, or on one that does not face the hero:
#   0.00 the left hand grabs the collar and pulls the victim in (held in front of the camera, bent by the grip)
#   0.30 / 0.52 / 0.74 three fast stabs into the belly, the ribs and the chest (each: blood, flinch, kick, a wound that keeps bleeding)
#   1.10 the knife goes up, 1.22 comes down into the neck (slow motion), 1.50 a twist, 1.60 ripped out sideways
#   1.62 the left hand shoves the body away (the kill and the ragdoll), 2.05 back to the stance
# Bears shrug it off unless nearly dead. The hero takes 35 % damage during the execution.
SRC = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)

# ------------------------------------------------------------------ enemy: held victim
p = SRC + 'DvorEnemy.h'; s = open(p, encoding='utf-8').read()
s = sub(s, """ bool bKawaiiProvoked=false;""", """ bool bKawaiiProvoked=false;
 /** Stage 35 knife takedown: the victim is held in front of the hero (no AI, bent by the grip) until the last stab. */
 void BeginHeld(const FVector& TowardHero);
 void EndHeld();
 bool IsHeld() const { return bHeld; }
 bool IsHeavy() const { return IsBear(); }
 /** True when the hero at Point is outside the victim's field of attention (behind or to the side, or it is not alerted). */
 bool IsUnawareOf(const FVector& Point) const;
 FVector BoneWorld(const TCHAR* Bone,float FallbackZ) const;
 bool bHeld=false;""")
open(p, 'w', encoding='utf-8').write(s)
p = SRC + 'DvorEnemy.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """ if(!IsDown())TickFlinch(Dt);""", """ if(!IsDown())TickFlinch(Dt);
 if(bHeld&&!IsDown()){CombatState=TEXT("held");MoveVelocity=FVector::ZeroVector;return;}   // stage 35: in the hero's grip""")
s += r"""
// ---------------------------------------------------------------- stage 35: knife takedown victim
void ADvorEnemy::BeginHeld(const FVector& TowardHero)
{
 if(IsDown())return;
 BreakHold();Action=EAction::None;AttackT=-1;StaggerT=0.f;bSlamming=false;MoveVelocity=RecoilVelocity=FVector::ZeroVector;HeldBottle->SetVisibility(false);
 if(HeavyProp.IsValid()){HeavyProp->Body->SetSimulatePhysics(true);HeavyProp->SetHeld(nullptr);HeavyProp.Reset();}
 bHeld=true;CombatState=TEXT("held");
 Capsule->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);   // pulled chest to chest with the hero
 Play(HitAnim,false,.55f,0,.08f,true);
 if(auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance()))
 {
  // dragged forward by the collar
  A->BendForward=Body->GetComponentTransform().InverseTransformVectorNoScale(TowardHero.GetSafeNormal2D());A->BendDegrees=13.f;A->BendAlpha=1.f;
 }
}
void ADvorEnemy::EndHeld()
{
 if(!bHeld)return;
 bHeld=false;
 Capsule->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
 if(auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance()))A->BendAlpha=0.f;
}
bool ADvorEnemy::IsUnawareOf(const FVector& Point) const
{
 if(IsDown())return false;
 const FVector To=(Point-GetActorLocation()).GetSafeNormal2D();
 return !Alert||FVector::DotProduct(GetActorForwardVector(),To)<.2f;
}
FVector ADvorEnemy::BoneWorld(const TCHAR* Bone,float FallbackZ) const
{
 return Body&&Body->GetBoneIndex(Bone)!=INDEX_NONE?Body->GetSocketLocation(Bone):GetActorLocation()+FVector(0,0,FallbackZ);
}
"""
open(p, 'w', encoding='utf-8').write(s)

# ------------------------------------------------------------------ kit
p = SRC + 'DvorMeleeKit.h'; s = open(p, encoding='utf-8').read()
s = sub(s, """ enum EMove : int32 { LegA=0,LegB,LegHeavy,LegHeavyQuick,KnifeSlash,KnifeStab,Finisher,LegC,ShoveMove,MoveCount };""",
""" enum EMove : int32 { LegA=0,LegB,LegHeavy,LegHeavyQuick,KnifeSlash,KnifeStab,Finisher,LegC,ShoveMove,Takedown,MoveCount };
 // Stage 35 takedown state
 struct FWound { FName Bone; FVector Local=FVector::ZeroVector; };
 TArray<FWound> Wounds;
 FVector FinFrom=FVector::ZeroVector,TakeL=FVector::ZeroVector;FQuat TakeLQ=FQuat::Identity;float TakeLW=0.f,BleedT=0.f;
 void Stab(ADvorEnemy* E,int32 Index,bool bFinal);
 FVector WoundPoint(const ADvorEnemy* E,int32 Index) const;""")
s = sub(s, """ int32 ComboSpins=0,ShoveMoves=0;""", """ int32 ComboSpins=0,ShoveMoves=0,Stabs=0,Takedowns=0;
 /** Degrees the view narrows during the takedown (the character subtracts it from the field of view). */
 float FovZoom=0.f;""")
open(p, 'w', encoding='utf-8').write(s)

p = SRC + 'DvorMeleeKit.cpp'; s = open(p, encoding='utf-8').read()
# the timeline of the knife
s = sub(s, """ for(auto& M:Moves)M.Len=M.Keys.Num()?M.Keys.Last().T:0.f;""", """ // Stage 35 takedown: three low stabs, the knife goes up, down into the neck, a twist, ripped out to the left.
 RestPose(EDvorKitWeapon::Knife,L,R);
 {auto& M=Moves[Takedown];M.Keys={{0.f,L,R},{.16f,FVector(22,17,-22),FRotator(-18,-12,-70)},{.30f,FVector(46,7,-21),FRotator(-6,-8,-84)},
  {.40f,FVector(24,17,-20),FRotator(-14,-14,-72)},{.52f,FVector(47,5,-16),FRotator(-2,-6,-84)},{.62f,FVector(25,16,-16),FRotator(-8,-14,-72)},
  {.74f,FVector(48,3,-11),FRotator(2,-4,-84)},{.88f,FVector(30,15,-6),FRotator(20,-10,-78)},{1.10f,FVector(24,13,6),FRotator(52,-8,-82)},
  {1.22f,FVector(47,1,-1),FRotator(-14,-2,-84)},{1.50f,FVector(48,0,-2),FRotator(-10,4,-112)},{1.60f,FVector(36,-20,-8),FRotator(-6,-62,-80)},
  {2.05f,L,R}};M.From=-1.f;M.To=-1.f;M.Damage=0;M.Push=0;M.Cleave=0;M.Pitch=.9f;M.Radius=0;M.Reach=KnifeReach;}
 for(auto& M:Moves)M.Len=M.Keys.Num()?M.Keys.Last().T:0.f;""")
# start: F
s = sub(s, """  if(ADvorEnemy* E=FindFinisherTarget()){FinTarget=E;FinT=0;bFinContact=false;FinReturn=Weapon;if(bHasKnife)Weapon=EDvorKitWeapon::Knife;MoveId=Finisher;MoveStartL=CurL;MoveStartR=CurR;return true;}""",
"""  if(ADvorEnemy* E=FindFinisherTarget())
  {
   FinTarget=E;FinT=0;bFinContact=false;FinReturn=Weapon;if(bHasKnife)Weapon=EDvorKitWeapon::Knife;MoveId=Takedown;MoveStartL=CurL;MoveStartR=CurR;
   FinFrom=E->GetActorLocation();Wounds.Reset();BleedT=0.f;TakeLW=0.f;++Takedowns;
   if(const ADvorCharacter* C=Owner())E->BeginHeld(C->GetActorLocation()-E->GetActorLocation());
   UE_LOG(LogTemp,Display,TEXT("DVOR_KIT takedown start target=%s"),*E->GetName());
   return true;
  }""")
# eligibility: weak / stunned / unaware; bears only when nearly dead
s = sub(s, """  const bool Weak=E->Health<=E->MaxHealth*.5f||(Hit&&Time-*Hit<.9f)||E->IsStunned();
  if(!Weak)continue;""", """  const bool Weak=E->Health<=E->MaxHealth*.5f||(Hit&&Time-*Hit<.9f)||E->IsStunned()||E->IsUnawareOf(C->GetActorLocation());
  if(!Weak||E->IsHeld())continue;
  if(E->IsHeavy()&&E->Health>E->MaxHealth*.25f)continue;   // a bear shrugs the grab off until it is nearly done""")
s = sub(s, """ if(IsArmed()&&FinT<0&&bHasKnife)if(ADvorEnemy* E=FindFinisherTarget())return E->IsStunned()?FString(TEXT("Открылся!  F — нож в горло")):FString(TEXT("F — нож в горло"));""",
""" if(IsArmed()&&FinT<0&&bHasKnife)if(ADvorEnemy* E=FindFinisherTarget())
 {
  const ADvorCharacter* C=Owner();
  if(E->IsStunned())return FString(TEXT("Открылся!  F — зарезать"));
  if(C&&E->IsUnawareOf(C->GetActorLocation()))return FString(TEXT("Не видит.  F — зарезать со спины"));
  return FString(TEXT("F — зарезать"));
 }""")
s = sub(s, """ else if(FinT>=0&&MoveId==Finisher)SamplePose(Finisher,FinT,BaseL,BaseR);""", """ else if(FinT>=0&&MoveId==Takedown)SamplePose(Takedown,FinT,BaseL,BaseR);
 FovZoom=FMath::FInterpTo(FovZoom,FinT>=0.f&&FinT<1.7f?11.f:0.f,Dt,FinT>=0.f?9.f:5.f);""")
# left hand on the collar
s = sub(s, """ const bool Flat=(MoveId==ShoveMove&&MoveT>=0)||GuardW>.5f;""", """ if(FinT>=0.f&&TakeLW>.01f)
 {
  // stage 35 takedown: the free hand holds the victim by the collar, then shoves the body away
  const float Breath=FMath::Sin(Time*2.1f)*.25f;
  LPos=FMath::Lerp(FVector(33,-16,-14+Breath),TakeL,TakeLW);LRot=TakeLQ;
  return true;
 }
 const bool Flat=(MoveId==ShoveMove&&MoveT>=0)||GuardW>.5f;""")
# the sequence itself
i0 = s.index("void UDvorMeleeKit::TickFinisher(float Dt,APlayerController* PC)")
s = s[:i0] + r"""FVector UDvorMeleeKit::WoundPoint(const ADvorEnemy* E,int32 Index) const
{
 // belly, ribs, chest, neck - on the surface that faces the hero
 const ADvorCharacter* C=Owner();
 static const TCHAR* Bones[4]={TEXT("Hips"),TEXT("Spine01"),TEXT("Spine02"),TEXT("neck")};
 static const float Up[4]={10.f,4.f,6.f,2.f},Fallback[4]={-5.f,18.f,38.f,58.f};
 const int32 I=FMath::Clamp(Index,0,3);
 FVector P=E->BoneWorld(Bones[I],Fallback[I])+FVector(0,0,Up[I]);
 if(C&&C->Camera)P+=(C->Camera->GetComponentLocation()-P).GetSafeNormal2D()*(I==3?7.f:13.f);
 return P;
}

void UDvorMeleeKit::Stab(ADvorEnemy* E,int32 Index,bool bFinal)
{
 ADvorCharacter* C=Owner();if(!C||!E||!C->Camera)return;
 const FVector Fwd=C->Camera->GetForwardVector(),Right=C->Camera->GetRightVector();
 const FVector P=WoundPoint(E,Index);
 ++Stabs;++Hits;C->HitMarkerTime=.15f;
 // the wound stays and keeps bleeding (bone-relative, so it follows the body)
 if(auto* Sk=Cast<USkeletalMeshComponent>(E->GetBodyComp()))
 {
  static const TCHAR* Bones[4]={TEXT("Hips"),TEXT("Spine01"),TEXT("Spine02"),TEXT("neck")};
  const FName B(Bones[FMath::Clamp(Index,0,3)]);
  if(Sk->GetBoneIndex(B)!=INDEX_NONE)Wounds.Add({B,Sk->GetSocketTransform(B).InverseTransformPosition(P)});
  FDvorGore::AddBlood(Sk,P,bFinal?13.f:8.f,bFinal?.2f:.1f);
 }
 const float Side=(Index%2)?1.f:-1.f;
 if(auto* FX=GetWorld()->SpawnActor<ADvorBloodFX>(P,FRotator::ZeroRotator))
  FX->Burst(bFinal?(-Fwd*90.f+Right*Side*60.f+FVector(0,0,250)):(-Fwd*130.f+Right*Side*90.f+FVector(0,0,70)),nullptr,bFinal?40:12,E);
 if(bFinal)ExtraBlood(P,Fwd,5,300.f);
 StainKit(P,bFinal?6.f:4.5f,bFinal?.25f:.12f,bFinal?8.f:6.f);
 E->AddFlinch(Fwd,bFinal?26.f:15.f);
 ScreenBlood=FMath::Max(ScreenBlood,bFinal?.85f:.3f);AddScreenSplat(bFinal?1.f:.5f,bFinal?3:1);
 Kick(bFinal?-3.6f:-1.5f,Side*.7f,Side*(bFinal?2.2f:.9f),bFinal?1.5f:.9f);
 StartHitStop(bFinal?.34f:.045f,bFinal?.2f:.08f);   // the last one in slow motion
 if(FleshSound)UGameplayStatics::PlaySoundAtLocation(this,FleshSound,P,bFinal?1.f:.8f,bFinal?.8f:(1.12f+.07f*Index)*(C->IsKawaii()?1.9f:1.f));
 UE_LOG(LogTemp,Display,TEXT("DVOR_KIT stab %d final=%d target=%s"),Index,bFinal?1:0,*E->GetName());
}

void UDvorMeleeKit::TickFinisher(float Dt,APlayerController* PC)
{
 // Stage 35: the takedown (see BuildMoves for the knife path). Event times in seconds of the sequence.
 constexpr float TGrab=.10f,TStab[3]={.30f,.52f,.74f},TFinal=1.22f,TRip=1.56f,TShove=1.62f;
 ADvorCharacter* C=Owner();ADvorEnemy* E=FinTarget.Get();
 const float Prev=FinT;FinT+=Dt;
 auto Cross=[&](float T){return Prev<T&&FinT>=T;};
 const FVector Eye=C->Camera->GetComponentLocation();
 FVector Fwd=C->GetActorForwardVector();Fwd.Z=0;Fwd.Normalize();
 const bool Holding=E&&!E->IsDown()&&FinT<TShove;
 if(Holding)
 {
  // the victim is pulled in and kept chest to chest, facing the hero
  FVector Want=C->GetActorLocation()+Fwd*62.f;Want.Z=FinFrom.Z;
  E->SetActorLocation(FMath::Lerp(FinFrom,Want,Smooth(FinT/.18f)),false,nullptr,ETeleportType::TeleportPhysics);
  FRotator Face=(-Fwd).Rotation();Face.Pitch=0;Face.Roll=0;
  E->SetActorRotation(FMath::RInterpTo(E->GetActorRotation(),Face,Dt,16.f));
 }
 if(E&&PC)
 {
  // eyes on the work: the chest for the body stabs, the neck for the last one
  const FVector LookAt=FinT<.95f?FMath::Lerp(WoundPoint(E,1),WoundPoint(E,2),.5f):WoundPoint(E,3);
  if(FinT<TShove)
  {
   const FRotator Want=(LookAt-Eye).Rotation();
   PC->SetControlRotation(FMath::RInterpTo(PC->GetControlRotation(),FRotator(FMath::Clamp(Want.Pitch,-42.f,28.f),Want.Yaw,0.f),Dt,13.f));
  }
  // the free hand: onto the collar, and at the end a shove
  const FTransform Cam=C->Camera->GetComponentTransform();
  FVector Collar=Cam.InverseTransformPosition(E->BoneWorld(TEXT("Spine02"),38.f)+FVector(0,0,14))+FVector(-10,-9,0);
  Collar.X=FMath::Clamp(Collar.X,30.f,50.f);Collar.Y=FMath::Clamp(Collar.Y,-22.f,2.f);Collar.Z=FMath::Clamp(Collar.Z,-20.f,4.f);
  if(FinT>=TShove)Collar=FMath::Lerp(Collar,FVector(54,-7,-9),Smooth((FinT-TShove)/.09f));
  TakeL=Collar;
  TakeLQ=FRotationMatrix::MakeFromXY(FVector(-.14f,.97f,-.06f),FinT>=TShove?FVector(1.f,.05f,-.1f):FVector(.9f,.1f,-.4f)).ToQuat();
  TakeLW=FinT<TShove+.12f?Smooth(FinT/TGrab):FMath::Max(0.f,1.f-Smooth((FinT-TShove-.12f)/.25f));
 }
 else TakeLW=0.f;
 if(Holding)
 {
  for(int32 I=0;I<3;++I)if(Cross(TStab[I]))Stab(E,I,false);
  if(Cross(TFinal)){Stab(E,3,true);bFinContact=true;}
  // every wound keeps running until the body is let go
  BleedT-=Dt;
  if(BleedT<=0.f&&Wounds.Num()>0)
  {
   BleedT=.11f;
   if(auto* Sk=Cast<USkeletalMeshComponent>(E->GetBodyComp()))for(const FWound& Wd:Wounds)
   {
    const FVector P=Sk->GetSocketTransform(Wd.Bone).TransformPosition(Wd.Local);
    FDvorGore::AddBlood(Sk,P+FVector(0,0,-3.f),6.f,.015f);
    if(FMath::FRand()<.6f)if(auto* FX=GetWorld()->SpawnActor<ADvorBloodFX>(P,FRotator::ZeroRotator))
     FX->Burst(-Fwd*FMath::FRandRange(15.f,45.f)+FVector(FMath::FRandRange(-20.f,20.f),FMath::FRandRange(-20.f,20.f),-40.f),nullptr,5,E);
   }
  }
  if(Cross(TRip))
  {
   // ripped out sideways: an arc of blood across the view
   const FVector P=WoundPoint(E,3);
   if(auto* FX=GetWorld()->SpawnActor<ADvorBloodFX>(P,FRotator::ZeroRotator))FX->Burst(-C->Camera->GetRightVector()*260.f+FVector(0,0,150)-Fwd*40.f,nullptr,30,E);
   AddScreenSplat(.9f,2);Kick(-1.f,-1.4f,-1.8f,.6f);
   if(FleshSound)UGameplayStatics::PlaySoundAtLocation(this,FleshSound,P,.9f,1.25f);
  }
 }
 if(Cross(TShove))
 {
  ++Finishers;
  if(E&&!E->IsDown())
  {
   E->EndHeld();
   const FVector Neck=WoundPoint(E,3);
   FHitResult H;H.ImpactPoint=Neck;H.Location=Neck;H.ImpactNormal=-Fwd;
   UGameplayStatics::ApplyPointDamage(E,999.f,Fwd,H,C->GetController(),C,nullptr);
   if(E->IsDown()){++Kills;C->CombatHealth=FMath::Min(100.f,C->CombatHealth+18.f);}   // aggression pays
  }
  Kick(1.2f,0,0,-1.2f);
  LastEvent=TEXT("finisher");
  UE_LOG(LogTemp,Display,TEXT("DVOR_KIT finisher target=%s stabs=%d"),*GetNameSafe(E),Wounds.Num());
 }
 if(FinT>=Moves[Takedown].Len||(!E&&FinT<TShove))
 {
  if(E)E->EndHeld();
  FinT=-1;MoveId=-1;FinTarget.Reset();TakeLW=0.f;Wounds.Reset();
  if(FinReturn!=EDvorKitWeapon::None&&FinReturn!=Weapon){Weapon=FinReturn;EquipT=.4f;}
 }
}
"""
open(p, 'w', encoding='utf-8').write(s)

# ------------------------------------------------------------------ character: FOV zoom, thicker skin during the execution
p = SRC + 'DvorCharacter.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """ if(!IsInCar())Camera->SetFieldOfView(FMath::Lerp(90.f,66.f,FMath::InterpEaseInOut(0.f,1.f,AdsW,2.f)));""",
""" if(!IsInCar())Camera->SetFieldOfView(FMath::Lerp(90.f,66.f,FMath::InterpEaseInOut(0.f,1.f,AdsW,2.f))-(MeleeKit?MeleeKit->FovZoom:0.f));""")
s = sub(s, """ Amount*=DamageTakenMul();""", """ Amount*=DamageTakenMul();
 if(MeleeKit&&MeleeKit->IsFinishing())Amount*=.35f;   // stage 35: busy with the knife, but not helpless""")
open(p, 'w', encoding='utf-8').write(s)

# ------------------------------------------------------------------ test counters
p = SRC + 'DvorAutoPilot.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """   else if(K==TEXT("combat_spins"))N=P->MeleeKit?P->MeleeKit->ComboSpins:-1;else if(K==TEXT("combat_blocks"))N=P->Blocks;""",
"""   else if(K==TEXT("combat_spins"))N=P->MeleeKit?P->MeleeKit->ComboSpins:-1;else if(K==TEXT("combat_blocks"))N=P->Blocks;
   else if(K==TEXT("combat_stabs"))N=P->MeleeKit?P->MeleeKit->Stabs:-1;else if(K==TEXT("combat_takedowns"))N=P->MeleeKit?P->MeleeKit->Takedowns:-1;
   else if(K==TEXT("combat_finishers"))N=P->MeleeKit?P->MeleeKit->Finishers:-1;else if(K==TEXT("combat_kills"))N=P->MeleeKit?P->MeleeKit->Kills:-1;
   else if(K==TEXT("combat_held")){N=0;for(TActorIterator<ADvorEnemy> It(W);It;++It)if(It->IsHeld())++N;}""")
open(p, 'w', encoding='utf-8').write(s)
print('takedown ok')
