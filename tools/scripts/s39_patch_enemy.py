# Stage 39: ADvorEnemy moves on the measured locomotion set (DvorEnemy.cpp). Run once:  python -I s39_patch_enemy.py
import io

P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorEnemy.cpp'
s = io.open(P, encoding='utf-8').read()


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:80], s.count(old))
    return s.replace(old, new)


s = sub(s, '#include "DvorBlendAnim.h"\n', '#include "DvorBlendAnim.h"\n#include "DvorLoco.h"\n')
s = sub(s, '''ADvorEnemy::ADvorEnemy()
{''', '''static TAutoConsoleVariable<int32> CVarAnimLoco(TEXT("dvor.anim.loco"), 1,
 TEXT("1: enemies move on the measured walk/run loops (stage 39). 0: the old single walk clip at any speed (for comparison)."));
static TAutoConsoleVariable<int32> CVarAnimFootIK(TEXT("dvor.anim.footik"), 1,
 TEXT("1: each foot of a moving enemy follows the ground under it (steps, kerbs)."));

ADvorEnemy::ADvorEnemy()
{''')

# the species' loops, once the body and the standing clip are known
s = sub(s, ''' Play(IdleAnim,true);
 FDvorDismember::CanSever(this);   // stage 36: build the parts of this species now, not at the first kill
}''', ''' Play(IdleAnim,true);
 FDvorDismember::CanSever(this);   // stage 36: build the parts of this species now, not at the first kill
 // stage 39: the measured walk and run loops of this species; the standing clip stays the species' own
 Loco=FDvorLoco::Get(Body);
 if(auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance()))A->SetLocomotion(Loco,IdleAnim,Seed*31+int32(GetUniqueID()%977));
}''')

s = sub(s, ''' Route.Reset();PathT=0;MoveVelocity=FVector::ZeroVector;ActualSpeed=0;PreviousSpeed=0;StuckT=0;''',
        ''' Route.Reset();PathT=0;MoveVelocity=FVector::ZeroVector;ActualSpeed=0;ActualVel=FVector::ZeroVector;YawRate=0;PreviousSpeed=0;StuckT=0;bToeValid=false;''')

# the velocity really travelled, as a vector
s = sub(s, ''' ActualSpeed=FMath::FInterpTo(ActualSpeed,Speed,Dt,9);Travelled+=FVector::Dist2D(Before,Loc);''',
        ''' ActualSpeed=FMath::FInterpTo(ActualSpeed,Speed,Dt,9);Travelled+=FVector::Dist2D(Before,Loc);
 ActualVel=FMath::VInterpTo(ActualVel,FVector(Loc.X-Before.X,Loc.Y-Before.Y,0.f)/FMath::Max(Dt,.001f),Dt,12.f);''')

# the old animation stays as it was, under its own name; the new one drives the locomotion layer
s = sub(s, '''void ADvorEnemy::AnimateMovement(float Dt,const FVector& Facing)
{
 if(ActualSpeed>28){IdleT=0;if(!bMoving){bMoving=true;++LocomotionChanges;}}''', '''void ADvorEnemy::AnimateMovement(float Dt,const FVector& Facing)
{
 bLocoFrame=true;
 auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance());
 if(!Loco||!A||CVarAnimLoco.GetValueOnGameThread()==0){AnimateMovementOld(Dt,Facing);return;}
 if(ActualSpeed>28){IdleT=0;if(!bMoving){bMoving=true;++LocomotionChanges;}}
 else if(ActualSpeed<12){IdleT+=Dt;if(IdleT>.22f&&bMoving){bMoving=false;++LocomotionChanges;}}
 // what the body really does over the ground, in its own frame (mesh space: x = left, y = forward)
 const FRotator R(0.f,GetActorRotation().Yaw,0.f);
 const FVector F=R.Vector(),Rt=FRotationMatrix(R).GetScaledAxis(EAxis::Y);
 A->DriveLocomotion(FVector2D(-FVector::DotProduct(ActualVel,Rt),FVector::DotProduct(ActualVel,F)),.22f);
 A->LocoTilt=LeanTilt;
 AnimationRate=A->LocoRate;
 if(CVarAnimFootIK.GetValueOnGameThread()!=0)TickFeet();else A->LocoGround[0]=A->LocoGround[1]=0.f;
}
void ADvorEnemy::TurnTo(float Yaw,float Dt,float MaxRate)
{
 // eases into the turn and out of it; the body leans into it while it runs
 const float Cur=GetActorRotation().Yaw,Delta=FMath::FindDeltaAngleDegrees(Cur,Yaw);
 YawRate=FMath::FInterpTo(YawRate,FMath::Clamp(Delta*8.f,-MaxRate,MaxRate),Dt,14.f);
 float Step=YawRate*Dt;if(FMath::Abs(Step)>FMath::Abs(Delta))Step=Delta;
 SetActorRotation(FRotator(0.f,Cur+Step,0.f));
 const float Run=Loco?FMath::Clamp(ActualSpeed/FMath::Max(1.f,Loco->JogSpeed),0.f,1.2f):0.f;
 LeanTilt=FMath::FInterpTo(LeanTilt,FMath::Clamp(-YawRate*.035f*Run,-9.f,9.f),Dt,6.f);
}
void ADvorEnemy::TickFeet()
{
 // the ground under each foot against the floor the capsule stands on: steps and kerbs lift or drop the foot
 auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance());if(!A||!bToeValid)return;
 const float Floor=GetActorLocation().Z-Capsule->GetUnscaledCapsuleHalfHeight();
 FCollisionQueryParams Q(SCENE_QUERY_STAT(EnemyFeet),false,this);
 for(int32 S=0;S<2;++S)
 {
  FHitResult H;const FVector At(ToePrev[S].X,ToePrev[S].Y,Floor);float Off=0.f;
  if(GetWorld()->LineTraceSingleByChannel(H,At+FVector(0,0,45.f),At-FVector(0,0,45.f),ECC_WorldStatic,Q)&&H.ImpactNormal.Z>.5f)Off=H.ImpactPoint.Z-Floor-1.f;
  A->LocoGround[S]=FMath::Abs(Off)<2.5f?0.f:FMath::Clamp(Off,-24.f,24.f);
 }
}
void ADvorEnemy::TickSlide(float Dt,bool bMeasure)
{
 // Foot-slide meter. A toe counts as standing once it has stayed for 0.06 s within 1.8 cm of the lowest height it reaches
 // (that height is slowly forgotten, so any clip set finds its own floor); what it then travels over the ground is slide.
 if(Dt<=1e-4f||!Body)return;
 static const FName Toes[2]={TEXT("LeftToeBase"),TEXT("RightToeBase")};
 const float Floor=GetActorLocation().Z-Capsule->GetUnscaledCapsuleHalfHeight();
 const bool bCount=bToeValid&&bMeasure&&ActualSpeed>40.f;
 for(int32 S=0;S<2;++S)
 {
  const FVector P=Body->GetSocketLocation(Toes[S]);const float Z=P.Z-Floor;
  ToeLow[S]=FMath::Min(ToeLow[S]+Dt*3.f,Z);
  ToeLowT[S]=Z<ToeLow[S]+1.8f?ToeLowT[S]+Dt:0.f;
  if(bCount&&ToeLowT[S]>.06f){SlideDist+=FVector::Dist2D(P,ToePrev[S]);PlantTime+=Dt;}
  ToePrev[S]=P;
 }
 if(bCount){SlideMoveTime+=Dt;SlideTravel+=ActualSpeed*Dt;}
 FloorPrev=Floor;bToeValid=true;
}
void ADvorEnemy::Drive(const FVector& A,const FVector& B,float Speed,float FaceOffsetDeg)
{
 BreakHold();Action=EAction::None;AttackT=-1;StaggerT=0;Alert=false;HeldBottle->SetVisibility(false);
 bDrive=true;bDriveToB=true;DriveA=A;DriveB=B;DriveSpeed=Speed;DriveFace=FaceOffsetDeg;
}
void ADvorEnemy::TickDrive(float Dt)
{
 CombatState=TEXT("drive");
 FVector To=(bDriveToB?DriveB:DriveA)-GetActorLocation();To.Z=0.f;
 if(To.Size()<70.f){bDriveToB=!bDriveToB;To=(bDriveToB?DriveB:DriveA)-GetActorLocation();To.Z=0.f;}
 const FVector Dir=To.GetSafeNormal();
 MoveVelocity=FMath::VInterpConstantTo(MoveVelocity,Dir*DriveSpeed,Dt,950.f);
 MoveGround(MoveVelocity,Dt);
 const float Yaw=Dir.Rotation().Yaw+DriveFace;
 if(Loco&&CVarAnimLoco.GetValueOnGameThread()!=0)TurnTo(Yaw,Dt,300.f);
 else SetActorRotation(FRotator(0.f,FMath::FixedTurn(GetActorRotation().Yaw,Yaw,Dt*260.f),0.f));
 FrenzyWant=FMath::Abs(DriveFace)<45.f?.7f:.2f;
 AnimateMovement(Dt,FRotator(0.f,Yaw,0.f).Vector());
}
void ADvorEnemy::AnimateMovementOld(float Dt,const FVector& Facing)
{
 if(ActualSpeed>28){IdleT=0;if(!bMoving){bMoving=true;++LocomotionChanges;}}''')

s = sub(s, '''{Action=EAction::None;AttackT=-1;CoolT=Recovery;PathT=0;ActualSpeed=0;HeldBottle->SetVisibility(false);CombatState=TEXT("recover");Play(IdleAnim,true,1,0,.12f);}''',
        '''{Action=EAction::None;AttackT=-1;CoolT=Recovery;PathT=0;ActualSpeed=0;ActualVel=FVector::ZeroVector;YawRate=0;HeldBottle->SetVisibility(false);CombatState=TEXT("recover");Play(IdleAnim,true,1,0,.12f);}''')

# the charge runs on the same loops, in a frenzy
s = sub(s, '''   CombatState=TEXT("charge");Play(ChargeAnim?ChargeAnim.Get():WalkAnim.Get(),true,1.15f,0,.08f);
   FVector Before=GetActorLocation();MoveGround(ActionDir*(IsBear()?620.f:780.f),Dt);''',
        '''   CombatState=TEXT("charge");
   FVector Before=GetActorLocation();MoveGround(ActionDir*(IsBear()?620.f:780.f),Dt);
   if(Loco&&CVarAnimLoco.GetValueOnGameThread()!=0){FrenzyWant=1.f;LookWant=1.f;ReachWant=IsBear()?0.f:.8f;AnimateMovement(Dt,ActionDir);}
   else Play(ChargeAnim?ChargeAnim.Get():WalkAnim.Get(),true,1.15f,0,.08f);''')

# the tick: the meter and the decaying shaping first, the test drive before the fight
s = sub(s, '''void ADvorEnemy::Tick(float Dt)
{
 if(!IsDown())TickFlinch(Dt);''', '''void ADvorEnemy::Tick(float Dt)
{
 {
  // stage 39: measure what the last frame showed, then let the chase shaping fade unless this tick asks for it again
  const bool bWasLoco=bLocoFrame;bLocoFrame=false;
  if(!IsDown()&&!bHeld)TickSlide(Dt,bWasLoco);
  LookA=FMath::FInterpTo(LookA,LookWant,Dt,4.f);ReachA=FMath::FInterpTo(ReachA,ReachWant,Dt,5.f);Frenzy=FMath::FInterpTo(Frenzy,FrenzyWant,Dt,3.f);
  LookWant=0.f;ReachWant=0.f;FrenzyWant=.2f;
  if(!bWasLoco){YawRate=FMath::FInterpTo(YawRate,0.f,Dt,10.f);LeanTilt=FMath::FInterpTo(LeanTilt,0.f,Dt,6.f);}
  if(auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance())){A->ChaseLookAlpha=IsDown()?0.f:LookA;A->LocoReachAlpha=ReachA;A->LocoFrenzy=Frenzy;}
 }
 if(!IsDown())TickFlinch(Dt);''')
s = sub(s, ''' ADvorCharacter* P=Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(this,0));if(!P)return;TargetPlayer=P;
 CoolT=FMath::Max(0.f,CoolT-Dt);''', ''' ADvorCharacter* P=Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(this,0));if(!P)return;TargetPlayer=P;
 if(bDrive){TickDrive(Dt);return;}
 CoolT=FMath::Max(0.f,CoolT-Dt);''')

# the end of the approach: eased turn, and the body goes for the hero
s = sub(s, ''' MoveGround(MoveVelocity,Dt);FVector Face=(CanSee&&Dist<430)?Fwd:MoveVelocity.GetSafeNormal2D();if(Face.IsNearlyZero())Face=Fwd;
 SetActorRotation(FRotator(0,FMath::FixedTurn(GetActorRotation().Yaw,Face.Rotation().Yaw,Dt*260),0));AnimateMovement(Dt,Face);
}''', ''' MoveGround(MoveVelocity,Dt);FVector Face=(CanSee&&Dist<430)?Fwd:MoveVelocity.GetSafeNormal2D();if(Face.IsNearlyZero())Face=Fwd;
 if(Loco&&CVarAnimLoco.GetValueOnGameThread()!=0)
 {
  TurnTo(Face.Rotation().Yaw,Dt,FMath::Lerp(330.f,220.f,FMath::Clamp(ActualSpeed/500.f,0.f,1.f)));
  // the infected look: eyes on the prey, a harder run while it is in sight, hands out for it over the last metres
  const bool bChase=CombatState==TEXT("approach")&&CanSee;
  LookWant=CanSee?1.f:0.f;FrenzyWant=bChase?(BuffRemaining>0?1.f:.75f):.3f;
  ReachWant=bChase&&Dist<340.f&&Dist>100.f?FMath::Clamp((340.f-Dist)/150.f,0.f,1.f):0.f;
  if(auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance()))
  {
   const FTransform ToMesh=Body->GetComponentTransform();
   A->LocoReach=ToMesh.InverseTransformPosition(P->GetActorLocation()+FVector(0,0,30.f));
   A->ChaseLook=ToMesh.InverseTransformPosition(P->Camera?P->Camera->GetComponentLocation():P->GetActorLocation()+FVector(0,0,60.f));
  }
 }
 else SetActorRotation(FRotator(0,FMath::FixedTurn(GetActorRotation().Yaw,Face.Rotation().Yaw,Dt*260),0));
 AnimateMovement(Dt,Face);
}''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('enemy patched')

# the car chase keeps its own turn but shares the animation call - nothing to change there.
