# Stage 40: the enemy uses the move library - a strike is a recorded move over walking legs with a step into it, a hit is a
# recorded reaction on top of the body while the legs step back with the recoil, a death starts as a recorded fall.
import io

SRC = 'E:\\dvor2007\\Dvor2007\\Source\\Dvor2007\\'


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)


def load(name):
    return io.open(SRC + name, encoding='utf-8').read()


def save(name, s):
    io.open(SRC + name, 'w', encoding='utf-8', newline='').write(s)


# ---------------------------------------------------------------- DvorEnemy.h
s = load('DvorEnemy.h')
s = sub(s, ''' int32 GetDriveIndex() const { return DriveIdx; }
''', ''' int32 GetDriveIndex() const { return DriveIdx; }
 // ---------------------------------------------------------------- stage 40: recorded strikes, reactions and deaths
 /** The moves of this species (null: the old single attack and hit clips). */
 const struct FDvorMoveSet* Moves=nullptr;
 bool UseMoves() const;
 /** How often the library was used, the last move, and how far the nearer paw was from the hero's body when a blow landed. */
 int32 MoveStrikes=0,MoveReacts=0,MoveDeaths=0;FName LastMove;float LastPawGap=-1.f,PawGapSum=0.f;int32 PawGapN=0;
 /** Test stage: stands where it was put, faces the hero and does only what it is told (dvor.anim.duel / .do / .hit). */
 void SetStage(bool bOn){bStage=bOn;if(bOn){Alert=true;bDrive=false;}}
 bool IsStage() const { return bStage; }
 /** Test: start a strike now. Name = a move of the species ("jab", "hook" ...), "chop", or empty for the next of its list. */
 bool ForceStrike(const FString& Name);
''')
s = sub(s, ''' float LookWant=0.f,ReachWant=0.f,FrenzyWant=.2f,SnapYaw=0.f,SnapT=0.f;
''', ''' float LookWant=0.f,ReachWant=0.f,FrenzyWant=.2f,SnapYaw=0.f,SnapT=0.f;
 // stage 40
 const struct FDvorMove* Act=nullptr;const struct FDvorMove* ActOld=nullptr;const struct FDvorMove* ForcedMove=nullptr;
 float ActT=0.f,ActWind=0.f,ActTotal=0.f,ActIn=.08f,ActGain=1.f,ActW=0.f,ActOldClip=0.f,ActOldW=0.f,ActOldGain=1.f;
 float StepLeft=0.f,Stepped=0.f;int32 LastStrike=-1;bool bActionClip=true,bStaggerClip=true,bStage=false;
 void BeginMove(const struct FDvorMove& M,float WindSeconds,float TotalSeconds,float BlendIn=.08f,float Gain=1.f);
 void TickMove(float Dt);
 void EndMove();
 const struct FDvorMove* PickStrike();
 /** Kind: 0 a light hit, 1 a heavy one, 2 a long stagger, 3 thrown off the feet. False: no library, play the old clip. */
 bool React(int32 Kind,const FVector& WorldDir,float ImpactZ,float Seconds);
 void HitPose(int32 Kind,const FVector& WorldDir,float ImpactZ,float Seconds,float OldRate,float OldBlend);
 class UAnimSequence* PickDeath(const FVector& WorldDir,bool bHeavy);
 float PawGap() const;
 void TickStage(float Dt,class ADvorCharacter* Player);
''')
save('DvorEnemy.h', s)

# ---------------------------------------------------------------- DvorEnemy.cpp
s = load('DvorEnemy.cpp')
s = sub(s, '''#include "DvorLoco.h"
''', '''#include "DvorLoco.h"
#include "DvorMoves.h"
''')
s = sub(s, '''static TAutoConsoleVariable<int32> CVarAnimFootIK(TEXT("dvor.anim.footik"), 1,
 TEXT("1: each foot of a moving enemy follows the ground under it (steps, kerbs)."));
''', '''static TAutoConsoleVariable<int32> CVarAnimFootIK(TEXT("dvor.anim.footik"), 1,
 TEXT("1: each foot of a moving enemy follows the ground under it (steps, kerbs)."));
static TAutoConsoleVariable<int32> CVarAnimMoves(TEXT("dvor.anim.moves"), 1,
 TEXT("1: strikes, hit reactions and deaths come from the recorded move library (stage 40). 0: the old single clips and the plain ragdoll."));
static TAutoConsoleVariable<float> CVarDeathSpring(TEXT("dvor.anim.deathspring"), 900.f,
 TEXT("Strength of the joint motors that follow the recorded death at its start (0 = plain ragdoll)."));
static TAutoConsoleVariable<float> CVarDeathDamp(TEXT("dvor.anim.deathdamp"), 60.f, TEXT("Damping of those joint motors."));
static TAutoConsoleVariable<float> CVarDeathTime(TEXT("dvor.anim.deathtime"), .7f, TEXT("Seconds the joints follow the recorded death before the body goes limp."));
''')
s = sub(s, ''' if(auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance()))A->SetLocomotion(Loco,IdleAnim,Seed*31+int32(GetUniqueID()%977));
''', ''' if(auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance()))A->SetLocomotion(Loco,IdleAnim,Seed*31+int32(GetUniqueID()%977));
 // stage 40: its strikes, reactions and death starts
 Moves=FDvorMoves::Get(Body);
 UE_LOG(LogTemp,Display,TEXT("DVOR_MOVES %s role=%d attack %.2f..%.2f blow %.2f rate %.2f -> wind %.2f len %.2f | special %.2f..%.2f at %.2f rate %.2f cooldown %.2f"),*GetActorNameOrLabel(),EnemyRole,
  AttackStartTime,AttackEndTime,AttackContactTime,AttackPlayRate,(AttackContactTime-AttackStartTime)/FMath::Max(.01f,AttackPlayRate),(AttackEndTime-AttackStartTime)/FMath::Max(.01f,AttackPlayRate),
  SpecialStart,SpecialEnd,SpecialContact,SpecialRate,AttackCooldown);
''')
s = sub(s, ''' Play(IdleAnim,true,1,0,.1f,true);
}''', ''' EndMove();bActionClip=true;bStaggerClip=true;
 Play(IdleAnim,true,1,0,.1f,true);
}''')
s = sub(s, ''' BreakHold();Action=EAction::None;AttackT=-1;StaggerT=0;Alert=false;HeldBottle->SetVisibility(false);
 bDrive=''', ''' BreakHold();Action=EAction::None;AttackT=-1;StaggerT=0;Alert=false;HeldBottle->SetVisibility(false);EndMove();bStage=false;
 bDrive=''')
s = sub(s, ''' Action=New;ActionT=0;ActionLength=FMath::Max(.4f,(End-Start)/Rate);ContactT=(Contact-Start)/Rate;
 bActionHit=false;bReleased=false;MoveVelocity=FVector::ZeroVector;AttackT=0;Delivered=false;
 ActionFrom=GetActorLocation();ActionTarget=TargetPlayer.IsValid()?TargetPlayer->GetActorLocation():LastKnown;
 ActionDir=(ActionTarget-ActionFrom).GetSafeNormal2D();
 // stage 39: the body turns into the action over a few frames instead of snapping to it
 if(Loco&&CVarAnimLoco.GetValueOnGameThread()!=0&&!ActionDir.IsNearlyZero()){SnapYaw=ActionDir.Rotation().Yaw;SnapT=.12f;}else SetActorRotation(ActionDir.Rotation());
 Play(Anim,false,Rate,Start,.075f,true);if(New!=EAction::Melee)++Specials;
''', ''' Action=New;ActionT=0;ActionLength=FMath::Max(.4f,(End-Start)/Rate);ContactT=(Contact-Start)/Rate;
 bActionHit=false;bReleased=false;AttackT=0;Delivered=false;
 ActionFrom=GetActorLocation();ActionTarget=TargetPlayer.IsValid()?TargetPlayer->GetActorLocation():LastKnown;
 ActionDir=(ActionTarget-ActionFrom).GetSafeNormal2D();
 // stage 40: a recorded move over the walking body instead of one whole-body clip. The timing stays the game's own.
 const FDvorMove* M=nullptr;
 if(UseMoves())
 {
  if(New==EAction::Melee)M=PickStrike();
  else if(New==EAction::Throw&&!HeavyProp.IsValid()&&Moves->Throw.IsValid())M=&Moves->Throw;
  else if(New==EAction::Slam&&Moves->Heavy.IsValid())M=&Moves->Heavy;
 }
 bActionClip=M==nullptr;
 if(bActionClip||New!=EAction::Melee)MoveVelocity=FVector::ZeroVector;   // a blow keeps the run it came in with and steps into it
 Stepped=0.f;StepLeft=M&&New==EAction::Melee?FMath::Clamp(float(FVector::Dist2D(ActionTarget,ActionFrom))-95.f,0.f,M->Step):0.f;
 // stage 39: the body turns into the action over a few frames instead of snapping to it
 if(Loco&&CVarAnimLoco.GetValueOnGameThread()!=0&&!ActionDir.IsNearlyZero()){SnapYaw=ActionDir.Rotation().Yaw;SnapT=.12f;}else SetActorRotation(ActionDir.Rotation());
 if(M){BeginMove(*M,ContactT,ActionLength);if(New==EAction::Melee)++MoveStrikes;}
 else Play(Anim,false,Rate,Start,.075f,true);
 if(New!=EAction::Melee)++Specials;
''')
s = sub(s, ''' UE_LOG(LogTemp,Display,TEXT("DVOR_ROLE %s action=%s"),*GetActorNameOrLabel(),*CombatState);
}''', ''' UE_LOG(LogTemp,Display,TEXT("DVOR_ROLE %s action=%s wind=%.2f len=%.2f move=%s step=%.0f"),*GetActorNameOrLabel(),*CombatState,ContactT,ActionLength,M?*M->Name.ToString():TEXT("clip"),StepLeft);
}''')
s = sub(s, '''{Action=EAction::None;AttackT=-1;CoolT=Recovery;PathT=0;ActualSpeed=0;ActualVel=FVector::ZeroVector;YawRate=0;HeldBottle->SetVisibility(false);CombatState=TEXT("recover");Play(IdleAnim,true,1,0,.12f);}''',
        '''{
 Action=EAction::None;AttackT=-1;CoolT=Recovery;PathT=0;ActualSpeed=0;ActualVel=FVector::ZeroVector;YawRate=0;HeldBottle->SetVisibility(false);CombatState=TEXT("recover");
 if(bActionClip)Play(IdleAnim,true,1,0,.12f);   // a recorded move ends by itself and the walking layer never left
 bActionClip=true;
}''')
s = sub(s, ''' if(Action==EAction::Grab){Action=EAction::None;AttackT=-1;StaggerT=.85f;CoolT=1.2f;Play(HitAnim,false,1,0,.06f,true);}''',
        ''' if(Action==EAction::Grab){Action=EAction::None;AttackT=-1;StaggerT=.85f;CoolT=1.2f;HitPose(0,-GetActorForwardVector(),GetActorLocation().Z,0.f,1.f,.06f);}''')
s = sub(s, '''    if(P->Blocks>Blocks){FinishAction(1);StaggerT=.6f;Play(HitAnim,false,1,0,.06f,true);return;}''',
        '''    if(P->Blocks>Blocks){FinishAction(1);StaggerT=.6f;HitPose(1,-ActionDir,GetActorLocation().Z,0.f,1.f,.06f);return;}''')
s = sub(s, '''   if(FVector::Dist2D(Before,GetActorLocation())<Dt*90){FinishAction(1.4f);StaggerT=1.4f;Play(HitAnim,false,1,0,.08f,true);return;}''',
        '''   if(FVector::Dist2D(Before,GetActorLocation())<Dt*90){FinishAction(1.4f);StaggerT=1.4f;HitPose(2,-ActionDir,GetActorLocation().Z,1.4f,1.f,.08f);return;}''')
s = sub(s, '''  if(!bActionHit&&ActionT>=ContactT){bActionHit=true;StrikePlayer(AttackDamage,AttackRange,IsBear()?330.f:65.f);}
 }
 if(ActionT>=ActionLength){bool Pounced=Action==EAction::Pounce;FinishAction(Pounced?1.2f:AttackCooldown);}''',
        '''  if(!bActionClip)
  {
   // stage 40: the body steps into the blow on its own legs and stands as the paw lands
   const float V=ActionT<ContactT&&StepLeft>1.f?FMath::Clamp(2.f*StepLeft/FMath::Max(.08f,ContactT-ActionT),0.f,320.f):0.f;
   MoveVelocity=FMath::VInterpConstantTo(MoveVelocity,ActionDir*V,Dt,2400.f);
   const FVector Was=GetActorLocation();MoveGround(MoveVelocity,Dt);
   const float Went=float(FVector::Dist2D(Was,GetActorLocation()));StepLeft=FMath::Max(0.f,StepLeft-Went);Stepped+=Went;
  }
  if(!bActionHit&&ActionT>=ContactT)
  {
   bActionHit=true;LastPawGap=PawGap();if(LastPawGap>=0.f){PawGapSum+=LastPawGap;++PawGapN;}
   // the reach is counted from where the blow began, so the step changes how it looks and not whom it hits
   StrikePlayer(AttackDamage,AttackRange-(bActionClip?0.f:Stepped),IsBear()?330.f:65.f);
  }
 }
 if(!bActionClip&&Action!=EAction::None)
 {
  // a recorded move: the legs go on living under it (they stand, step in or turn), the head stays on the prey
  if(Action!=EAction::Melee)MoveGround(FVector::ZeroVector,Dt);
  YawRate=FMath::FInterpTo(YawRate,0.f,Dt,10.f);LeanTilt=FMath::FInterpTo(LeanTilt,0.f,Dt,6.f);LookWant=1.f;
  if(auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance()))
   A->ChaseLook=Body->GetComponentTransform().InverseTransformPosition(P->Camera?P->Camera->GetComponentLocation():P->GetActorLocation()+FVector(0,0,60.f));
  AnimateMovement(Dt,ActionDir);
 }
 if(ActionT>=ActionLength){bool Pounced=Action==EAction::Pounce;FinishAction(Pounced?1.2f:AttackCooldown);}''')
s = sub(s, '''  if(!IsDown()&&!bHeld)TickSlide(Dt,bWasLoco);
''', '''  if(!IsDown()&&!bHeld)TickSlide(Dt,bWasLoco);
  if(!IsDown()&&!bHeld)TickMove(Dt);else if(Act||ActOld)EndMove();
''')
s = sub(s, ''' if(bDrive){TickDrive(Dt);return;}
''', ''' if(bDrive){TickDrive(Dt);return;}
 if(bStage){TickStage(Dt,P);return;}
''')
s = sub(s, '''  const FVector Before=GetActorLocation();MoveGround(RecoilVelocity,Dt);
  if(bSlamming)''', '''  const FVector Before=GetActorLocation();MoveGround(RecoilVelocity,Dt);
  if(!bStaggerClip&&UseMoves())AnimateMovement(Dt,GetActorForwardVector());   // stage 40: the legs step back with the recoil
  if(bSlamming)''')
s = sub(s, '''  const FVector FallAxis=FVector::CrossProduct(FVector::UpVector,Direction.GetSafeNormal2D());
  KnockdownSpin(Direction*(Heavy?330.f:190.f)+FVector(0,0,85),FallAxis*125.f);
  CombatState=TEXT("down");
''', '''  const FVector FallAxis=FVector::CrossProduct(FVector::UpVector,Direction.GetSafeNormal2D());
  // stage 40: the fall starts as a recorded death - for a moment the joints still follow it, then the body goes limp.
  // A runner carries its speed into the fall.
  UAnimSequence* DeathClip=UseMoves()&&!bHeld&&CVarDeathSpring.GetValueOnGameThread()>0.f?PickDeath(Direction,Heavy):nullptr;
  EndMove();
  if(DeathClip)Play(DeathClip,false,1.1f,.07f,.05f,true);
  KnockdownSpin(Direction*(Heavy?330.f:190.f)+FVector(0,0,85)+(DeathClip?ActualVel*.7f:FVector::ZeroVector),FallAxis*(DeathClip?70.f:125.f));
  if(DeathClip){StartDeathMotors(CVarDeathTime.GetValueOnGameThread(),CVarDeathSpring.GetValueOnGameThread(),CVarDeathDamp.GetValueOnGameThread());++MoveDeaths;LastMove=DeathClip->GetFName();}
  CombatState=TEXT("down");
''')
s = sub(s, '''  Play(HitAnim,false,Heavy?1.05f:1.2f,0,.045f,true);RecoilVelocity=Direction.GetSafeNormal2D()*(Heavy?200.f:85.f);''',
        '''  HitPose(Heavy?1:0,Direction,Impact.Z,0.f,Heavy?1.05f:1.2f,.045f);RecoilVelocity=Direction.GetSafeNormal2D()*(Heavy?200.f:85.f);''')
s = sub(s, ''' Play(HitAnim,false,.8f,0,.05f,true);AddFlinch(-Run,36.f);''', ''' HitPose(2,-Run,GetActorLocation().Z,1.3f,.8f,.05f);AddFlinch(-Run,36.f);''')
s = sub(s, ''' if(bStrong){if(!Stunned)Play(HitAnim,false,1.15f,0,.05f,true);''', ''' if(bStrong){if(!Stunned)HitPose(1,PushDir,GetActorLocation().Z,0.f,1.15f,.05f);''')
s = sub(s, ''' Play(HitAnim,false,.8f,0,.05f,true);AddFlinch(PushDir,22.f);CombatState=TEXT("parried");''',
        ''' HitPose(2,PushDir,GetActorLocation().Z,StaggerT,.8f,.05f);AddFlinch(PushDir,22.f);CombatState=TEXT("parried");''')
s = sub(s, '''  CombatState=TEXT("kicked");Play(HitAnim,false,1.1f,0,.04f,true);AddFlinch(D,26.f);''',
        '''  CombatState=TEXT("kicked");HitPose(3,D,GetActorLocation().Z,.5f,1.1f,.04f);AddFlinch(D,26.f);''')
s = sub(s, ''' CombatState=TEXT("stagger");AddFlinch(D,30.f);
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT kicked_floor %s"),*GetName());''', ''' CombatState=TEXT("stagger");AddFlinch(D,30.f);
 if(React(2,D,GetActorLocation().Z,.9f))bStaggerClip=false;
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT kicked_floor %s"),*GetName());''')
s = sub(s, ''' StaggerT=1.4f;RecoilVelocity=-D*70.f;CombatState=TEXT("stunned");AddFlinch(-D,30.f);''',
        ''' StaggerT=1.4f;RecoilVelocity=-D*70.f;CombatState=TEXT("stunned");AddFlinch(-D,30.f);
 if(React(2,-D,GetActorLocation().Z,1.4f))bStaggerClip=false;''')
s += '''
// ---------------------------------------------------------------- stage 40: recorded strikes, reactions and deaths
bool ADvorEnemy::UseMoves() const
{return Moves&&Loco&&CVarAnimMoves.GetValueOnGameThread()!=0&&CVarAnimLoco.GetValueOnGameThread()!=0;}
void ADvorEnemy::BeginMove(const FDvorMove& M,float WindSeconds,float TotalSeconds,float BlendIn,float Gain)
{
 // the move it interrupts fades out from where it stood
 if(Act&&ActW>.02f){ActOld=Act;ActOldClip=Act->ClipTime(ActT,ActWind,ActTotal);ActOldW=ActW;ActOldGain=ActGain;}
 Act=&M;ActT=0.f;ActWind=WindSeconds;ActTotal=FMath::Max(.1f,TotalSeconds);ActIn=FMath::Max(.01f,BlendIn);ActGain=Gain;ActW=0.f;LastMove=M.Name;
}
void ADvorEnemy::EndMove()
{
 Act=nullptr;ActOld=nullptr;ActW=ActOldW=0.f;
 if(auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance()))A->ClearActs();
}
void ADvorEnemy::TickMove(float Dt)
{
 auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance());if(!A)return;
 auto Fill=[](UDvorBlendAnim::FAct& Slot,const FDvorMove* M,float Clip,float W)
 {
  Slot=UDvorBlendAnim::FAct();if(!M||W<=0.f)return;
  Slot.Seq=M->At(Clip,Slot.Time);Slot.Weight=W;Slot.Legs=M->Legs;Slot.Pelvis=M->Pelvis;Slot.bAdditive=M->bAdditive;
  Slot.RefTime=FMath::Max(0.f,FMath::Min(M->End,M->SeqLength()-.01f));
 };
 if(ActOld){ActOldW=FMath::Max(0.f,ActOldW-Dt/.12f);if(ActOldW<=0.f)ActOld=nullptr;}
 float Clip=0.f;
 if(Act)
 {
  ActT+=Dt;
  if(ActT>=ActTotal){Act=nullptr;ActW=0.f;}
  else
  {
   const float Out=FMath::Min(.22f,ActTotal*.35f);
   const float U=FMath::Clamp(ActT/ActIn,0.f,1.f),V=FMath::Clamp((ActTotal-ActT)/Out,0.f,1.f);
   ActW=FMath::Min(U*U*(3.f-2.f*U),V*V*(3.f-2.f*V));Clip=Act->ClipTime(ActT,ActWind,ActTotal);
  }
 }
 Fill(A->Acts[0],Act,Clip,ActW*ActGain);Fill(A->Acts[1],ActOld,ActOldClip,ActOldW*ActOldGain);
}
const FDvorMove* ADvorEnemy::PickStrike()
{
 if(ForcedMove){const FDvorMove* M=ForcedMove;ForcedMove=nullptr;return M;}
 const int32 Cnt=Moves?Moves->Strikes.Num():0;if(Cnt==0)return nullptr;
 int32 I=Rng.RandRange(0,Cnt-1);
 if(Cnt>1&&I==LastStrike)I=(I+1+Rng.RandRange(0,Cnt-2))%Cnt;   // never the same blow twice in a row
 LastStrike=I;return &Moves->Strikes[I];
}
bool ADvorEnemy::React(int32 Kind,const FVector& WorldDir,float ImpactZ,float Seconds)
{
 if(!UseMoves())return false;
 const FDvorMove* M=nullptr;float Gain=1.25f;
 // > 0: pushed the way it faces, so the blow came from behind
 const float Along=FVector::DotProduct(WorldDir.GetSafeNormal2D(),GetActorForwardVector());
 if(Kind==3&&Moves->Fly.IsValid()){M=&Moves->Fly;Gain=1.f;}
 else if(Kind==2&&Moves->Stagger.IsValid()){M=&Moves->Stagger;Gain=1.f;}
 else if(Along>.4f&&Moves->HitBack.IsValid()){M=&Moves->HitBack;Gain=1.4f;}
 else if(Kind>=1&&Moves->HitHeavy.Num()>0){M=&Moves->HitHeavy[Rng.RandRange(0,Moves->HitHeavy.Num()-1)];Gain=1.4f;}
 else if(ImpactZ>GetActorLocation().Z+52.f&&Moves->HitHead.IsValid()){M=&Moves->HitHead;Gain=1.6f;}
 else if(Moves->HitLight.Num()>0)M=&Moves->HitLight[Rng.RandRange(0,Moves->HitLight.Num()-1)];
 if(!M)return false;
 BeginMove(*M,0.f,Seconds>0.f?Seconds:M->End-M->Start,M->bAdditive?.04f:.07f,Gain);++MoveReacts;
 return true;
}
void ADvorEnemy::HitPose(int32 Kind,const FVector& WorldDir,float ImpactZ,float Seconds,float OldRate,float OldBlend)
{
 bStaggerClip=!React(Kind,WorldDir,ImpactZ,Seconds);
 if(bStaggerClip)Play(HitAnim,false,OldRate,0,OldBlend,true);
}
UAnimSequence* ADvorEnemy::PickDeath(const FVector& WorldDir,bool bHeavy)
{
 if(!Moves)return nullptr;
 const FVector D=WorldDir.GetSafeNormal2D();
 const float Along=FVector::DotProduct(D,GetActorForwardVector()),Side=FVector::DotProduct(D,GetActorRightVector());
 UAnimSequence* C=nullptr;
 if(Along>.5f)C=Moves->DeathBack;                                     // struck from behind: stumbles on and folds
 else if(Side>.7f)C=Moves->DeathLeft;                                 // pushed to its right: the blow came from its left
 else if(Side<-.7f)C=Moves->DeathRight;
 else if(bHeavy&&Moves->DeathFall&&Rng.FRand()<.5f)C=Moves->DeathFall;   // a heavy blow may throw it onto its back
 if(!C&&Moves->DeathFront.Num()>0)C=Moves->DeathFront[Rng.RandRange(0,Moves->DeathFront.Num()-1)];
 return C;
}
float ADvorEnemy::PawGap() const
{
 const ADvorCharacter* P=TargetPlayer.Get();if(!P||!Body||!P->GetCapsuleComponent())return -1.f;
 const FVector C=P->GetActorLocation();
 const float Half=P->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(),R=P->GetCapsuleComponent()->GetScaledCapsuleRadius();
 float Best=1e9f;
 for(const TCHAR* B:{TEXT("LeftHand"),TEXT("RightHand")})
 {
  if(Body->GetBoneIndex(B)==INDEX_NONE)continue;
  const FVector H=Body->GetSocketLocation(B);
  // the hero is a capsule: the distance to its axis less its radius
  const float Z=FMath::Clamp(float(H.Z),float(C.Z)-Half+R,float(C.Z)+Half-R);
  Best=FMath::Min(Best,float(FVector::Dist(H,FVector(C.X,C.Y,Z)))-R);
 }
 return Best>1e8f?-1.f:FMath::Max(0.f,Best);
}
bool ADvorEnemy::ForceStrike(const FString& Name)
{
 if(IsDown()||bHeld||!TargetPlayer.IsValid())return false;
 ForcedMove=nullptr;
 if(Moves)
 {
  for(const FDvorMove& M:Moves->Strikes)if(M.Name.ToString()==Name)ForcedMove=&M;
  if(Name==TEXT("chop")&&Moves->Heavy.IsValid())ForcedMove=&Moves->Heavy;
 }
 BreakHold();StaggerT=0.f;CoolT=0.f;
 StartAction(EAction::Melee,AttackAnim,AttackStartTime,AttackEndTime,AttackContactTime,AttackPlayRate);
 return true;
}
void ADvorEnemy::TickStage(float Dt,ADvorCharacter* P)
{
 // Test stage: no will of its own. It stands, turns to the hero, finishes what it was told to do and takes what it gets.
 CoolT=0.f;StaggerT=FMath::Max(0.f,StaggerT-Dt);
 if(StaggerT>0.f)
 {
  CombatState=TEXT("stagger");
  MoveGround(RecoilVelocity,Dt);RecoilVelocity*=FMath::Exp(-8.f*Dt);
  if(!bStaggerClip&&UseMoves())AnimateMovement(Dt,GetActorForwardVector());
  return;
 }
 if(SnapT>0.f)
 {
  const float Cur=GetActorRotation().Yaw;
  SetActorRotation(FRotator(0.f,Cur+FMath::FindDeltaAngleDegrees(Cur,SnapYaw)*FMath::Clamp(Dt/SnapT,0.f,1.f),0.f));SnapT-=Dt;
  if(Action==EAction::None)SnapT=0.f;
 }
 if(Action!=EAction::None){TickAction(Dt,P);return;}
 CombatState=TEXT("stage");
 MoveVelocity=FVector::ZeroVector;MoveGround(MoveVelocity,Dt);
 const FVector To=(P->GetActorLocation()-GetActorLocation()).GetSafeNormal2D();
 if(Loco&&CVarAnimLoco.GetValueOnGameThread()!=0)
 {
  if(!To.IsNearlyZero())TurnTo(To.Rotation().Yaw,Dt,200.f);
  LookWant=1.f;FrenzyWant=.3f;
  if(auto* A=Cast<UDvorBlendAnim>(Body->GetAnimInstance()))
   A->ChaseLook=Body->GetComponentTransform().InverseTransformPosition(P->Camera?P->Camera->GetComponentLocation():P->GetActorLocation()+FVector(0,0,60.f));
  AnimateMovement(Dt,To);
 }
 else{if(!To.IsNearlyZero())SetActorRotation(FRotator(0.f,FMath::FixedTurn(GetActorRotation().Yaw,To.Rotation().Yaw,Dt*200.f),0.f));Play(IdleAnim,true);}
}
'''
save('DvorEnemy.cpp', s)
print('enemy ok')
