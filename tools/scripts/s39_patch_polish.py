# Stage 39 polish: softer lean, the body turns into an action instead of snapping to it, steps round on the spot.
import io


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:80], s.count(old))
    return s.replace(old, new)


P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorBlendAnim.cpp'
s = io.open(P, encoding='utf-8').read()
s = sub(s, '''  const float RollDeg=Tilt+Tr.Roll*FMath::Sin(Ph)*M,PitchDeg=Frenzy*4.f*M*Ahead;
  const float LeanDeg=(Tr.Lean*(.35f+.65f*Gait)+Frenzy*7.f)*M*Ahead;''',
        '''  const float RollDeg=Tilt+Tr.Roll*FMath::Sin(Ph)*M,PitchDeg=Frenzy*3.f*Gait*M*Ahead;
  const float LeanDeg=(Tr.Lean*(.35f+.65f*Gait)+Frenzy*5.f*Gait)*M*Ahead;''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)

P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorLoco.cpp'
s = io.open(P, encoding='utf-8').read()
s = sub(s, '''T.Cadence = .86f; T.Sway = 4.5f; T.Roll = 4.f; T.Widen = 5.f; T.Lean = 7.f;''', '''T.Cadence = .86f; T.Sway = 4.5f; T.Roll = 4.f; T.Widen = 5.f; T.Lean = 4.f;''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)

P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorEnemy.h'
s = io.open(P, encoding='utf-8').read()
s = sub(s, ''' float LookWant=0.f,ReachWant=0.f,FrenzyWant=.2f;''', ''' float LookWant=0.f,ReachWant=0.f,FrenzyWant=.2f,SnapYaw=0.f,SnapT=0.f;''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)

P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorEnemy.cpp'
s = io.open(P, encoding='utf-8').read()
s = sub(s, ''' ActionDir=(ActionTarget-ActionFrom).GetSafeNormal2D();SetActorRotation(ActionDir.Rotation());''',
        ''' ActionDir=(ActionTarget-ActionFrom).GetSafeNormal2D();
 // stage 39: the body turns into the action over a few frames instead of snapping to it
 if(Loco&&CVarAnimLoco.GetValueOnGameThread()!=0&&!ActionDir.IsNearlyZero()){SnapYaw=ActionDir.Rotation().Yaw;SnapT=.12f;}else SetActorRotation(ActionDir.Rotation());''')
s = sub(s, ''' if(Action!=EAction::None){TickAction(Dt,P);return;}
 if(!Alert){MoveVelocity=FVector::ZeroVector;CombatState=TEXT("idle");Play(IdleAnim,true);return;}''',
        ''' if(SnapT>0.f)
 {
  const float Cur=GetActorRotation().Yaw;
  SetActorRotation(FRotator(0.f,Cur+FMath::FindDeltaAngleDegrees(Cur,SnapYaw)*FMath::Clamp(Dt/SnapT,0.f,1.f),0.f));SnapT-=Dt;
  if(Action==EAction::None)SnapT=0.f;
 }
 if(Action!=EAction::None){TickAction(Dt,P);return;}
 if(!Alert){MoveVelocity=FVector::ZeroVector;CombatState=TEXT("idle");Play(IdleAnim,true);return;}''')
s = sub(s, ''' A->DriveLocomotion(FVector2D(-FVector::DotProduct(ActualVel,Rt),FVector::DotProduct(ActualVel,F)),.22f);''',
        ''' FVector2D Mesh(-FVector::DotProduct(ActualVel,Rt),FVector::DotProduct(ActualVel,F));
 // turning on the spot it steps round instead of spinning on its soles
 if(ActualSpeed<30.f&&FMath::Abs(YawRate)>50.f)Mesh+=FVector2D(YawRate>0.f?-20.f:20.f,40.f);
 A->DriveLocomotion(Mesh,.22f);''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('polish patched')
