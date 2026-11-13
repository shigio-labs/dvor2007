# Stage 35 (task 6): enemy reactions - shove, parry, kick into the environment, wall slam, procedural flinch.
SRC = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)

p = SRC + 'DvorEnemy.h'; s = open(p, encoding='utf-8').read()
s = sub(s, """ bool IsAlerted() const { return Alert; }
 bool IsBusyAttacking() const;""", """ bool IsAlerted() const { return Alert; }
 bool IsBusyAttacking() const;
 /** Stage 35 reactions: L4D shove (interrupts, staggers), parried blow (long stun, open for a finisher), kick into the
  *  environment (wall slam / over a railing / down a drop / long push) and a procedural flinch of the torso and head. */
 void Shove(const FVector& Dir,bool bStrong);
 void Parried(const FVector& Dir);
 void Kicked(const FVector& Dir);
 void AddFlinch(const FVector& WorldDir,float Degrees);
 bool IsStunned() const { return !IsDown()&&StaggerT>.45f; }
 int32 ShovedCount=0,ParriedCount=0,WallSlams=0,KickedOver=0;
 float MaxFlinch=0.f;""")
s = sub(s, """ bool IsBear() const { return EnemyRole==3||EnemyRole==8; }""", """ FVector FlinchDirW=FVector::ZeroVector;float FlinchDeg=0.f,FlinchVel=0.f;
 bool bSlamming=false;float SlamT=0.f;
 void SlamImpact();
 void TickFlinch(float Dt);
 bool IsBear() const { return EnemyRole==3||EnemyRole==8; }""")
open(p, 'w', encoding='utf-8').write(s)

p = SRC + 'DvorEnemy.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """ int32 Before=P->Blocks;P->ReceiveMeleeDamage(Damage,this);++HitsGiven;""", """ int32 Before=P->Blocks;const int32 ParriedBefore=ParriedCount;P->ReceiveMeleeDamage(Damage,this,!Radial);
 if(ParriedCount!=ParriedBefore)return false;   // stage 35: parried - no hit, no push
 ++HitsGiven;""")
s = sub(s, """  Play(HitAnim,false,Heavy?1.05f:1.2f,0,.045f,true);RecoilVelocity=Direction.GetSafeNormal2D()*(Heavy?200.f:85.f);""", """  Play(HitAnim,false,Heavy?1.05f:1.2f,0,.045f,true);RecoilVelocity=Direction.GetSafeNormal2D()*(Heavy?200.f:85.f);
  AddFlinch(Direction,Heavy?24.f:14.f);""")
s = sub(s, """void ADvorEnemy::Tick(float Dt)
{
 if(IsDown()){""", """void ADvorEnemy::Tick(float Dt)
{
 if(!IsDown())TickFlinch(Dt);
 if(IsDown()){""")
s = sub(s, """ if(StaggerT>0){CombatState=TEXT("stagger");MoveGround(RecoilVelocity,Dt);RecoilVelocity*=FMath::Exp(-8.f*Dt);return;}""", """ if(StaggerT>0){
  if(CombatState!=TEXT("parried")&&CombatState!=TEXT("stunned"))CombatState=bSlamming?TEXT("kicked"):TEXT("stagger");
  const FVector Before=GetActorLocation();MoveGround(RecoilVelocity,Dt);
  if(bSlamming)
  {
   // stage 35: flying into the wall after a kick - stopped short = the impact
   const float Want=RecoilVelocity.Size2D()*FMath::Min(Dt,.2f),Moved=FVector::Dist2D(Before,GetActorLocation());
   SlamT-=Dt;if(Want>4.f&&Moved<Want*.4f)SlamImpact();else if(SlamT<=0.f)bSlamming=false;
  }
  RecoilVelocity*=FMath::Exp(-(bSlamming?1.2f:8.f)*Dt);return;
 }""")
s += r"""
// ---------------------------------------------------------------- stage 35: reactions
void ADvorEnemy::AddFlinch(const FVector& WorldDir,float Degrees)
{
 const FVector D=WorldDir.GetSafeNormal2D();if(D.IsNearlyZero())return;
 // torso + head kick away along D, a damped spring brings them back (no clip needed, stacks with the hit clip)
 FlinchDirW=FlinchDeg>1.f?(FlinchDirW*FlinchDeg+D*Degrees).GetSafeNormal2D():D;
 FlinchVel+=Degrees*16.f;
}
void ADvorEnemy::TickFlinch(float Dt)
{
 const float D=FMath::Min(Dt,1.f/30.f),K=130.f,C=2.f*FMath::Sqrt(K)*.5f;
 FlinchVel+=(-K*FlinchDeg-C*FlinchVel)*D;FlinchDeg+=FlinchVel*D;
 if(FMath::Abs(FlinchDeg)<.02f&&FMath::Abs(FlinchVel)<.2f){FlinchDeg=0.f;FlinchVel=0.f;}
 MaxFlinch=FMath::Max(MaxFlinch,FMath::Abs(FlinchDeg));
 if(auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance()))
 {
  A->FlinchDir=Body->GetComponentTransform().InverseTransformVectorNoScale(FlinchDirW);
  A->FlinchDeg=FMath::Clamp(FlinchDeg,-40.f,40.f);
 }
}
void ADvorEnemy::Shove(const FVector& Dir,bool bStrong)
{
 if(IsDown())return;
 BreakHold();++ShovedCount;
 if(HeavyProp.IsValid()&&bStrong){HeavyProp->Body->SetSimulatePhysics(true);HeavyProp->SetHeld(nullptr);HeavyProp.Reset();}
 Action=EAction::None;AttackT=-1;MoveVelocity=FVector::ZeroVector;HeldBottle->SetVisibility(false);bSlamming=false;
 const bool Big=IsBear();
 CoolT=FMath::Max(CoolT,bStrong?.8f:.35f);
 if(bStrong){StaggerT=Big?.25f:.6f;RecoilVelocity=Dir.GetSafeNormal2D()*(Big?90.f:300.f);Play(HitAnim,false,1.15f,0,.05f,true);}
 else{StaggerT=FMath::Max(StaggerT,.18f);RecoilVelocity=Dir.GetSafeNormal2D()*120.f;}
 CombatState=TEXT("stagger");
 AddFlinch(Dir,bStrong?(Big?8.f:18.f):8.f);
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT shoved %s strong=%d"),*GetName(),bStrong?1:0);
}
void ADvorEnemy::Parried(const FVector& Dir)
{
 if(IsDown())return;
 BreakHold();++ParriedCount;bSlamming=false;
 Action=EAction::None;AttackT=-1;MoveVelocity=FVector::ZeroVector;HeldBottle->SetVisibility(false);
 StaggerT=IsBear()?.8f:1.35f;CoolT=FMath::Max(CoolT,1.6f);RecoilVelocity=Dir.GetSafeNormal2D()*140.f;
 Play(HitAnim,false,.8f,0,.05f,true);AddFlinch(Dir,22.f);CombatState=TEXT("parried");
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT parried %s"),*GetName());
}
void ADvorEnemy::Kicked(const FVector& Dir)
{
 if(IsDown())return;
 BreakHold();Action=EAction::None;AttackT=-1;MoveVelocity=FVector::ZeroVector;HeldBottle->SetVisibility(false);
 const FVector D=Dir.GetSafeNormal2D();const FVector At=GetActorLocation();
 FCollisionQueryParams Q(SCENE_QUERY_STAT(EnemyKicked),false,this);
 if(TargetPlayer.IsValid())Q.AddIgnoredActor(TargetPlayer.Get());
 for(TActorIterator<ADvorPedestrian> It(GetWorld());It;++It)Q.AddIgnoredActor(*It);
 FHitResult Knee,Chest,Floor;
 const bool bKnee=GetWorld()->SweepSingleByChannel(Knee,At-FVector(0,0,45),At-FVector(0,0,45)+D*150.f,FQuat::Identity,ECC_WorldStatic,FCollisionShape::MakeSphere(22.f),Q);
 const bool bChest=GetWorld()->SweepSingleByChannel(Chest,At+FVector(0,0,35),At+FVector(0,0,35)+D*150.f,FQuat::Identity,ECC_WorldStatic,FCollisionShape::MakeSphere(26.f),Q);
 // what is beyond: floor level 90 cm past the low obstacle (or 120 cm ahead when nothing is hit)
 const float Ahead=bKnee?Knee.Distance+90.f:120.f;
 const FVector Probe=At+D*Ahead;
 const bool bFloor=GetWorld()->LineTraceSingleByChannel(Floor,Probe+FVector(0,0,60),Probe-FVector(0,0,400),ECC_WorldStatic,Q);
 const float Drop=bFloor?(At.Z-90.f)-Floor.ImpactPoint.Z:400.f;
 const FVector Spin=FVector::CrossProduct(FVector::UpVector,D)*160.f;
 if(!bChest&&Drop>140.f)
 {
  // over the railing / off the edge: it does not end well
  ++KickedOver;if(TargetPlayer.IsValid())++TargetPlayer->KickedOver;
  UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT kicked_over %s drop=%.0f railing=%d"),*GetName(),Drop,bKnee?1:0);
  Health=0.f;CombatState=TEXT("down");
  KnockdownSpin(D*560.f+FVector(0,0,bKnee?330.f:180.f),Spin);
  return;
 }
 if(bChest&&Chest.Distance<150.f)
 {
  // into the wall: fly until the contact, then the slam (damage, blood on the wall, stun)
  bSlamming=true;SlamT=.45f;StaggerT=.6f;RecoilVelocity=D*880.f;CoolT=FMath::Max(CoolT,1.5f);
  CombatState=TEXT("kicked");Play(HitAnim,false,1.1f,0,.04f,true);AddFlinch(D,26.f);
  UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT kicked_wall %s dist=%.0f"),*GetName(),Chest.Distance);
  return;
 }
 // open floor: a long stumble back
 StaggerT=FMath::Max(StaggerT,.75f);RecoilVelocity=D*(IsBear()?160.f:430.f);CoolT=FMath::Max(CoolT,1.2f);
 CombatState=TEXT("stagger");AddFlinch(D,30.f);
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT kicked_floor %s"),*GetName());
}
void ADvorEnemy::SlamImpact()
{
 bSlamming=false;++WallSlams;
 const FVector D=RecoilVelocity.GetSafeNormal2D();
 FCollisionQueryParams Q(SCENE_QUERY_STAT(EnemySlam),false,this);
 for(TActorIterator<ADvorPedestrian> It(GetWorld());It;++It)Q.AddIgnoredActor(*It);
 if(TargetPlayer.IsValid())Q.AddIgnoredActor(TargetPlayer.Get());
 FHitResult H;const FVector Head=GetActorLocation()+FVector(0,0,45);
 if(GetWorld()->LineTraceSingleByChannel(H,Head,Head+D*90.f,ECC_Visibility,Q))
 {
  ADvorBloodFX::SplatAt(this,H,FMath::FRandRange(60.f,95.f),true);
  if(auto* FX=GetWorld()->SpawnActor<ADvorBloodFX>(H.ImpactPoint-D*12.f,FRotator::ZeroRotator))FX->Burst(-D*160.f+FVector(0,0,60),nullptr,14,this);
  FDvorGore::AddBlood(Body,H.ImpactPoint,12.f,.1f);
 }
 if(TargetPlayer.IsValid())
 {
  if(auto* S=TargetPlayer->MeleeHard.Get())UGameplayStatics::PlaySoundAtLocation(this,S,Head,.9f,.7f);
  if(auto* S=TargetPlayer->MeleeFlesh.Get())UGameplayStatics::PlaySoundAtLocation(this,S,Head,.8f,.8f);
  ++TargetPlayer->WallSlams;
 }
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT wall_slam %s"),*GetName());
 UGameplayStatics::ApplyDamage(this,34.f,TargetPlayer.IsValid()?TargetPlayer->GetController():nullptr,TargetPlayer.Get(),nullptr);
 if(IsDown())return;
 StaggerT=1.4f;RecoilVelocity=-D*70.f;CombatState=TEXT("stunned");AddFlinch(-D,30.f);
}
"""
open(p, 'w', encoding='utf-8').write(s)

# ---------------- anim instance: flinch layer
p = SRC + 'DvorBlendAnim.h'; s = open(p, encoding='utf-8').read()
s = sub(s, """ FVector BendForward=FVector::ZeroVector;float BendDegrees=0.f,BendAlpha=0.f;
 /** Last evaluated""", """ FVector BendForward=FVector::ZeroVector;float BendDegrees=0.f,BendAlpha=0.f;
 /** Stage 35 flinch (component space): the torso and the head snap along FlinchDir by FlinchDeg (spring-driven by the owner). */
 FVector FlinchDir=FVector::ZeroVector;float FlinchDeg=0.f;
 /** Last evaluated""")
open(p, 'w', encoding='utf-8').write(s)

p = SRC + 'DvorBlendAnim.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """ FBoneReference Spine[3]={FBoneReference(TEXT("Spine02")),FBoneReference(TEXT("Spine01")),FBoneReference(TEXT("Spine"))};
 virtual void Initialize_AnyThread""", """ FBoneReference Spine[3]={FBoneReference(TEXT("Spine02")),FBoneReference(TEXT("Spine01")),FBoneReference(TEXT("Spine"))};
 FVector FlinchDir=FVector::ZeroVector;float FlinchDeg=0.f;
 virtual void Initialize_AnyThread""")
s = sub(s, """  if(Goals[0].Alpha<=0.f&&Goals[1].Alpha<=0.f&&LookAlpha<=0.f&&BendAlpha<=0.f)return;""", """  if(Goals[0].Alpha<=0.f&&Goals[1].Alpha<=0.f&&LookAlpha<=0.f&&BendAlpha<=0.f&&FMath::Abs(FlinchDeg)<.05f)return;""")
s = sub(s, """  for(int32 S=0;S<2;++S)
  {
   const auto& G=Goals[S];if(G.Alpha<=0.f)continue;""", """  if(FMath::Abs(FlinchDeg)>=.05f&&!FlinchDir.IsNearlyZero())
  {
   // Stage 35 flinch: parents first (Spine -> Spine01 -> Spine02 -> neck -> Head), the rotation accumulates up the chain.
   const FVector Fwd=FVector(FlinchDir.X,FlinchDir.Y,0.f).GetSafeNormal();
   const FVector Axis=FVector::CrossProduct(FVector::UpVector,Fwd).GetSafeNormal();
   const FBoneReference* Chain[5]={&Spine[2],&Spine[1],&Spine[0],&Neck,&Head};
   const float W[5]={.14f,.18f,.22f,.18f,.28f};
   if(!Axis.IsNearlyZero())for(int32 K=0;K<5;++K)if(Chain[K]->IsValidToEvaluate(BC))
   {
    const FCompactPoseBoneIndex I=Chain[K]->GetCompactPoseIndex(BC);
    FTransform T=CS.GetComponentSpaceTransform(I);
    T.SetRotation((FQuat(Axis,FMath::DegreesToRadians(FlinchDeg*W[K]))*T.GetRotation()).GetNormalized());
    TArray<FBoneTransform> One;One.Add(FBoneTransform(I,T));CS.LocalBlendCSBoneTransforms(One,1.f);Any=true;
   }
  }
  for(int32 S=0;S<2;++S)
  {
   const auto& G=Goals[S];if(G.Alpha<=0.f)continue;""")
s = sub(s, """IK.BendForward=A->BendForward;IK.BendDegrees=A->BendDegrees;IK.BendAlpha=A->BendAlpha;""", """IK.BendForward=A->BendForward;IK.BendDegrees=A->BendDegrees;IK.BendAlpha=A->BendAlpha;IK.FlinchDir=A->FlinchDir;IK.FlinchDeg=A->FlinchDeg;""")
open(p, 'w', encoding='utf-8').write(s)
print('enemy + anim ok')
