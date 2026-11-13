# Stage 35 (task 6): melee kit - right mouse = shove (tap) / block (hold) / parry (timed), chair-leg 3-hit combo
# ("табуретный вальс"), stunned enemies open for the finisher, knife stab on hold / R, kick hint.
SRC = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)

p = SRC + 'DvorMeleeKit.h'; s = open(p, encoding='utf-8').read()
s = sub(s, """ /** Automation: 0 light, 1 heavy, 2 stab, 3 finisher. */
 bool TestAttack(int32 Kind);""", """ /** Automation: 0 light, 1 heavy, 2 stab, 3 finisher, 4 shove. */
 bool TestAttack(int32 Kind);
 /** Stage 35: the character resolved a parry (slow-mo, recoil, the attacker is open for F). */
 void OnParry(class ADvorEnemy* E);
 int32 ComboSpins=0,ShoveMoves=0;
 float GuardW=0.f;""")
s = sub(s, """ enum EMove : int32 { LegA=0,LegB,LegHeavy,LegHeavyQuick,KnifeSlash,KnifeStab,Finisher,MoveCount };""",
""" enum EMove : int32 { LegA=0,LegB,LegHeavy,LegHeavyQuick,KnifeSlash,KnifeStab,Finisher,LegC,ShoveMove,MoveCount };
 bool bShoveFired=false,bKnifeHoldUsed=false;""")
open(p, 'w', encoding='utf-8').write(s)

p = SRC + 'DvorMeleeKit.cpp'; s = open(p, encoding='utf-8').read()
# --- new moves
s = sub(s, """ for(auto& M:Moves)M.Len=M.Keys.Num()?M.Keys.Last().T:0.f;""", """ // Stage 35: third hit of the leg combo - "табуретный вальс": wound up far right, a flat wide sweep across the whole view.
 RestPose(EDvorKitWeapon::ChairLeg,L,R);
 {auto& M=Moves[LegC];M.Keys={{0.f,L,R},{.10f,FVector(18,38,4),FRotator(22,84,-70)},{.17f,FVector(50,10,-6),FRotator(2,-6,-84)},
  {.25f,FVector(32,-36,-16),FRotator(-12,-82,-72)},{.52f,L,R}};M.From=.11f;M.To=.24f;M.Damage=46;M.Push=420;M.Cleave=3;M.Pitch=.88f;M.Radius=12;M.Reach=LegReach;}
 // Shove (both weapons): the weapon held flat with both hands, a short push forward. No sweep - DoShove hits the cone.
 {auto& M=Moves[ShoveMove];M.Keys={{0.f,L,R},{.06f,FVector(26,6,-8),FRotator(6,-70,-12)},{.12f,FVector(46,4,-9),FRotator(4,-76,-10)},
  {.30f,L,R}};M.From=-1.f;M.To=-1.f;M.Damage=0;M.Push=0;M.Cleave=0;M.Pitch=1.15f;M.Radius=0;M.Reach=0;}
 for(auto& M:Moves)M.Len=M.Keys.Num()?M.Keys.Last().T:0.f;""")
# --- swing sound / kick per move: the spin gets a yaw kick, the shove a forward one
s = sub(s, """ const float Side=(Id==LegB)?1.f:-1.f;
 Kick(M.bHeavy?-.6f:-.25f,Side*(M.bHeavy?.2f:.6f),Side*.4f);""", """ const float Side=(Id==LegB)?1.f:-1.f;
 if(Id==LegC){Kick(-.3f,-2.4f,-1.2f,.4f);++ComboSpins;}
 else if(Id==ShoveMove){Kick(-.5f,0,0,-.8f);bShoveFired=false;++ShoveMoves;}
 else Kick(M.bHeavy?-.6f:-.25f,Side*(M.bHeavy?.2f:.6f),Side*.4f);
 if(Id==LegA||Id==LegB||Id==LegC)ComboGrace=M.Len+.35f;""")
# --- the finisher accepts stunned / parried enemies
s = sub(s, """  const bool Weak=E->Health<=E->MaxHealth*.5f||(Hit&&Time-*Hit<.9f);""", """  const bool Weak=E->Health<=E->MaxHealth*.5f||(Hit&&Time-*Hit<.9f)||E->IsStunned();""")
# --- test hook
s = sub(s, """ case 2:return TryStart(Weapon==EDvorKitWeapon::Knife?KnifeStab:LegHeavyQuick);""", """ case 2:return TryStart(Weapon==EDvorKitWeapon::Knife?KnifeStab:LegHeavyQuick);
 case 4:return TryStart(ShoveMove);""")
# --- grip: two hands on the guard / shove
s = sub(s, """ const bool TwoHands=Weapon==EDvorKitWeapon::ChairLeg&&(((MoveId==LegHeavy||MoveId==LegHeavyQuick)&&MoveT>=0)||bCharging);
 if(TwoHands){LPos=P.TransformPosition(FVector(-7.f,-1.6f,-2.f));LRot=RRot;}""", """ const bool TwoHands=Weapon==EDvorKitWeapon::ChairLeg&&(((MoveId==LegHeavy||MoveId==LegHeavyQuick)&&MoveT>=0)||bCharging);
 const bool Flat=(MoveId==ShoveMove&&MoveT>=0)||GuardW>.5f;
 if(Flat&&Weapon==EDvorKitWeapon::ChairLeg){LPos=P.TransformPosition(FVector(24.f,-1.6f,-2.f));LRot=RRot;}       // both hands on the leg, held across
 else if(Flat){LPos=P.TransformPosition(FVector(2.f,-12.f,-3.f));LRot=RRot;}                                       // knife: the free palm pushes beside it
 else if(TwoHands){LPos=P.TransformPosition(FVector(-7.f,-1.6f,-2.f));LRot=RRot;}""")
# --- hints
s = sub(s, """ FString S=Weapon==EDvorKitWeapon::Knife?TEXT("НОЖ   ЛКМ — полоснуть  ·  ПКМ — ткнуть"):(Weapon==EDvorKitWeapon::ChairLeg?TEXT("НОЖКА СТУЛА   ЛКМ — удар  ·  держать ЛКМ / ПКМ — с размаху"):TEXT("Кулаки"));
 S+=TEXT("  ·  F — добить  ·  1 — ножка  ·  2 — нож");""", """ FString S=Weapon==EDvorKitWeapon::Knife?TEXT("НОЖ   ЛКМ — полоснуть  ·  держать ЛКМ / R — ткнуть"):(Weapon==EDvorKitWeapon::ChairLeg?TEXT("НОЖКА   ЛКМ — удар (3 подряд — вальс)  ·  держать ЛКМ — с размаху"):TEXT("Кулаки"));
 S+=TEXT("  ·  ПКМ — толчок, держать — блок  ·  Q — пинок  ·  F — добить  ·  1/2 — ножка/нож");""")
s = sub(s, """ return (IsArmed()&&FinT<0&&bHasKnife&&FindFinisherTarget())?FString(TEXT("F — нож в горло")):FString();""", """ if(IsArmed()&&FinT<0&&bHasKnife)if(ADvorEnemy* E=FindFinisherTarget())return E->IsStunned()?FString(TEXT("Открылся!  F — нож в горло")):FString(TEXT("F — нож в горло"));
 return FString();""")
# --- input: LMB combo of three, knife hold-stab, RMB shove + guard; R quick heavy / stab
s = sub(s, """   if(PC->WasInputKeyJustPressed(EKeys::LeftMouseButton))
   {HoldT=0;bHoldConsumed=false;TryStart(Leg?(ComboStep++%2?LegB:LegA):KnifeSlash);}
   if(PC->IsInputKeyDown(EKeys::LeftMouseButton))
   {
    HoldT+=Dt;
    // Hold after the swing: wind up an overhead smash.
    if(Leg&&!bHoldConsumed&&HoldT>.30f&&MoveT<0&&!bCharging){bCharging=true;ChargeT=0;MoveStartL=CurL;MoveStartR=CurR;Kick(-.4f,0,0);}
   }
   if(PC->WasInputKeyJustReleased(EKeys::LeftMouseButton)&&bCharging){bCharging=false;bHoldConsumed=true;if(ChargeT>.08f)StartMove(LegHeavy);}
   if(PC->WasInputKeyJustPressed(EKeys::RightMouseButton)||PC->WasInputKeyJustPressed(EKeys::R))TryStart(Leg?LegHeavyQuick:KnifeStab);""", """   if(PC->WasInputKeyJustPressed(EKeys::LeftMouseButton))
   {
    HoldT=0;bHoldConsumed=false;bKnifeHoldUsed=false;
    if(Leg)
    {
     // Stage 35: three in a row - forehand, backhand, the wide "waltz" sweep; a pause resets the count.
     if(ComboGrace<=0.f&&MoveT<0)ComboStep=0;
     const int32 Id=ComboStep%3==0?LegA:(ComboStep%3==1?LegB:LegC);
     if(TryStart(Id)||Buffered==Id)ComboStep=(ComboStep+1)%3;
    }
    else TryStart(KnifeSlash);
   }
   if(PC->IsInputKeyDown(EKeys::LeftMouseButton))
   {
    HoldT+=Dt;
    // Hold after the swing: wind up an overhead smash.
    if(Leg&&!bHoldConsumed&&HoldT>.30f&&MoveT<0&&!bCharging){bCharging=true;ChargeT=0;MoveStartL=CurL;MoveStartR=CurR;Kick(-.4f,0,0);}
    // Knife: holding turns the slash into a stab.
    if(!Leg&&!bKnifeHoldUsed&&HoldT>.24f){bKnifeHoldUsed=true;TryStart(KnifeStab);}
   }
   if(PC->WasInputKeyJustReleased(EKeys::LeftMouseButton)&&bCharging){bCharging=false;bHoldConsumed=true;if(ChargeT>.08f)StartMove(LegHeavy);}
   if(PC->WasInputKeyJustPressed(EKeys::R))TryStart(Leg?LegHeavyQuick:KnifeStab);
   // Stage 35: right mouse - the press shoves (and opens the parry window in the character), holding keeps the guard up.
   if(PC->WasInputKeyJustPressed(EKeys::RightMouseButton)){bCharging=false;TryStart(ShoveMove);}""")
# --- the shove fires at the push key; guard pose blends in while the button is held
s = sub(s, """  if(MoveT>=M.From&&Prev<=M.To)SweepHits(FMath::Max(Prev,M.From),FMath::Min(MoveT,M.To));""", """  if(M.From>=0.f&&MoveT>=M.From&&Prev<=M.To)SweepHits(FMath::Max(Prev,M.From),FMath::Min(MoveT,M.To));
  if(MoveId==ShoveMove&&!bShoveFired&&MoveT>=.09f){bShoveFired=true;if(ADvorCharacter* C=Owner())C->DoShove();}""")
s = sub(s, """ else if(FinT>=0&&MoveId==Finisher)SamplePose(Finisher,FinT,BaseL,BaseR);
 CurL=BaseL;CurR=BaseR;""", """ else if(FinT>=0&&MoveId==Finisher)SamplePose(Finisher,FinT,BaseL,BaseR);
 // Stage 35 guard: the weapon held flat across the chest while the right button is down (block; parry on the press).
 {
  const ADvorCharacter* C=Owner();
  const bool Guard=C&&C->GuardHeldT>=0.f&&MoveT<0&&!bCharging&&FinT<0;
  GuardW=FMath::FInterpTo(GuardW,Guard?1.f:0.f,Dt,Guard?20.f:12.f);
  if(GuardW>.001f)
  {
   const bool Leg=Weapon==EDvorKitWeapon::ChairLeg;
   const FVector GL=Leg?FVector(36,8,-7):FVector(31,10,-9);const FRotator GR=Leg?FRotator(10,-78,-12):FRotator(24,-18,-84);
   BaseL=FMath::Lerp(BaseL,GL,GuardW);BaseR=FQuat::Slerp(BaseR.Quaternion(),GR.Quaternion(),GuardW).Rotator();
  }
 }
 CurL=BaseL;CurR=BaseR;""")
# --- parry reaction
s = sub(s, """void UDvorMeleeKit::AddScreenSplat(float Strength,int32 Count)""", """void UDvorMeleeKit::OnParry(ADvorEnemy* E)
{
 StartHitStop(.16f,.12f);Kick(-1.6f,0,FMath::RandBool()?1.4f:-1.4f,.9f);ScreenFlash=FMath::Max(ScreenFlash,.35f);
 if(E)RecentHit.Add(E,Time);
 LastEvent=FString::Printf(TEXT("parry_%s"),*GetNameSafe(E));
 UE_LOG(LogTemp,Display,TEXT("DVOR_KIT parry target=%s"),*GetNameSafe(E));
}

void UDvorMeleeKit::AddScreenSplat(float Strength,int32 Count)""")
open(p, 'w', encoding='utf-8').write(s)
print('kit ok')
