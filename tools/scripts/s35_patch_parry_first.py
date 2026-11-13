# Stage 35: a press right before a committed blow is a parry at once (it used to become a shove that merely interrupted).
SRC = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)

p = SRC + 'DvorCharacter.h'; s = open(p, encoding='utf-8').read()
s = sub(s, """	int32 DoShove();""", """	int32 DoShove();
	/** Parry at the press: a committed blow from the front lands within ParryWindow -> parried now. */
	bool TryParryNow();
	void ResolveParry(class ADvorEnemy* E,const FVector& ToAttacker);""")
open(p, 'w', encoding='utf-8').write(s)

p = SRC + 'DvorCharacter.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """ if(bParryable&&IsParryWindow()&&Attacker&&FVector::DotProduct(Camera->GetForwardVector().GetSafeNormal2D(),To)>.2f)
 {
  ++Parries;++Blocks;ImpactFeedback=.45f;StaminaDelay=.3f;CombatStamina=FMath::Min(100.f,CombatStamina+8.f);
  if(auto* E=Cast<ADvorEnemy>(Attacker))E->Parried(-To);
  if(MeleeKit)MeleeKit->OnParry(Cast<ADvorEnemy>(Attacker));
  if(MeleeHard)UGameplayStatics::PlaySoundAtLocation(this,MeleeHard,Camera->GetComponentLocation()+Camera->GetForwardVector()*60,.9f,MeleeKit&&MeleeKit->IsArmed()?.8f:1.25f);
  ShowHint(MeleeKit&&MeleeKit->HasKnife()?TEXT("Парировал!  F — добить"):TEXT("Парировал!"),1.1f);
  UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT parry by=%s guard=%.3f"),*GetNameSafe(Attacker),GuardHeldT);
  return;
 }""", """ if(bParryable&&IsParryWindow()&&Attacker&&FVector::DotProduct(Camera->GetForwardVector().GetSafeNormal2D(),To)>.2f)
 {
  ResolveParry(Cast<ADvorEnemy>(Attacker),To);
  return;
 }""")
s = sub(s, """ // Stage 35: right mouse = guard timer for both fists and weapons (press = shove + parry window, hold = block).
 {
  const bool Guard=Active&&!bWeaponEquipped&&PC->IsInputKeyDown(EKeys::RightMouseButton)&&(!Hands||!Hands->IsBusy());
  GuardHeldT=Guard?(GuardHeldT<0.f?0.f:GuardHeldT+Dt):-1.f;
  ShoveFatigue=FMath::Max(0.f,ShoveFatigue-Dt*1.25f);
 }""", """ // Stage 35: right mouse = guard timer for both fists and weapons (press = shove + parry window, hold = block).
 {
  const bool Guard=Active&&!bWeaponEquipped&&PC->IsInputKeyDown(EKeys::RightMouseButton)&&(!Hands||!Hands->IsBusy());
  GuardHeldT=Guard?(GuardHeldT<0.f?0.f:GuardHeldT+Dt):-1.f;
  ShoveFatigue=FMath::Max(0.f,ShoveFatigue-Dt*1.25f);
  if(GuardHeldT==0.f)TryParryNow();
 }""")
s += """
bool ADvorCharacter::TryParryNow()
{
 if(!Camera)return false;
 const FVector Fwd=Camera->GetForwardVector().GetSafeNormal2D();
 ADvorEnemy* Best=nullptr;float BestT=ParryWindow+.001f;
 for(TActorIterator<ADvorEnemy> It(GetWorld());It;++It)
 {
  ADvorEnemy* E=*It;if(!E||E->IsDown()||E->IsHidden())continue;
  const float T=E->TimeToContact();if(T<0.f||T>ParryWindow)continue;
  const FVector To=E->GetActorLocation()-GetActorLocation();
  if(To.Size2D()>E->AttackRange+90.f||FMath::Abs(To.Z)>125.f||FVector::DotProduct(Fwd,To.GetSafeNormal2D())<.2f)continue;
  if(T<BestT){BestT=T;Best=E;}
 }
 if(!Best)return false;
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT parry_press contact_in=%.3f"),BestT);
 ResolveParry(Best,(Best->GetActorLocation()-GetActorLocation()).GetSafeNormal2D());
 return true;
}

void ADvorCharacter::ResolveParry(ADvorEnemy* E,const FVector& To)
{
 ++Parries;++Blocks;ImpactFeedback=.45f;StaminaDelay=.3f;CombatStamina=FMath::Min(100.f,CombatStamina+8.f);
 if(E)E->Parried(-To);
 if(MeleeKit)MeleeKit->OnParry(E);
 if(MeleeHard)UGameplayStatics::PlaySoundAtLocation(this,MeleeHard,Camera->GetComponentLocation()+Camera->GetForwardVector()*60,.9f,MeleeKit&&MeleeKit->IsArmed()?.8f:1.25f);
 ShowHint(MeleeKit&&MeleeKit->HasKnife()?TEXT("Парировал!  F — добить"):TEXT("Парировал!"),1.1f);
 UE_LOG(LogTemp,Display,TEXT("DVOR_COMBAT parry by=%s guard=%.3f"),*GetNameSafe(E),GuardHeldT);
}
"""
open(p, 'w', encoding='utf-8').write(s)

# the shove that follows a parry must not shorten the parry stun
p = SRC + 'DvorEnemy.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """ CoolT=FMath::Max(CoolT,bStrong?.8f:.35f);
 if(bStrong){StaggerT=Big?.25f:.6f;RecoilVelocity=PushDir.GetSafeNormal2D()*(Big?90.f:300.f);Play(HitAnim,false,1.15f,0,.05f,true);}
 else{StaggerT=FMath::Max(StaggerT,.18f);RecoilVelocity=PushDir.GetSafeNormal2D()*120.f;}
 CombatState=TEXT("stagger");""", """ CoolT=FMath::Max(CoolT,bStrong?.8f:.35f);
 const bool Stunned=StaggerT>.6f;   // parried / slammed: the push adds distance, never shortens the stun
 if(bStrong){if(!Stunned)Play(HitAnim,false,1.15f,0,.05f,true);StaggerT=FMath::Max(StaggerT,Big?.25f:.6f);RecoilVelocity=PushDir.GetSafeNormal2D()*(Big?90.f:300.f);}
 else{StaggerT=FMath::Max(StaggerT,.18f);RecoilVelocity=PushDir.GetSafeNormal2D()*120.f;}
 if(!Stunned)CombatState=TEXT("stagger");""")
open(p, 'w', encoding='utf-8').write(s)
print('ok')
