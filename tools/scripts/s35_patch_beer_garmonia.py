# Stage 35 (task 8): beer as a resource + "Гармония" meter.
#  - up to 3 bottles of three fictional brands (V cycles, B drinks one whole bottle per press):
#      «Волжское светлое»  -45 Гармонии;  «Девятка крепкое»  -20 Гармонии + 8 s of «Пивной угар»;
#      «Шахтёр тёмное»  -15 Гармонии + 35 HP over 12 s;
#  - every bottle: 20 s of buzz (camera sway, gun spread x1.6; melee x1.2, damage taken x0.8);
#    three bottles within 60 s -> 15 s «Угар» (melee x1.5, damage taken x0.6), then 15 s «Похмелье» (slower, weaker);
#  - Гармония grows from furry blows (the raccoon's syringe most), hugs and holds; at 100 the hero "becomes fluffy" (fail);
#  - the weapon is lowered while smoking / drinking, an attack input cancels the act.
SRC = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)

# ------------------------------------------------------------------ hands
p = SRC + 'DvorHands.h'; s = open(p, encoding='utf-8').read()
s = sub(s, """	int32 GetSipsLeft() const { return SipsLeft; }
	void AddBeerBottles(int32 Count) { SipsLeft+=FMath::Max(0,Count)*SipsPerBottle; }""",
"""	/** Stage 35: beer is a resource - up to MaxBeer bottles of three brands, one press drinks one bottle. */
	static constexpr int32 MaxBeer = 3;
	int32 Beer[3] = { 1, 0, 0 };   // 0 «Волжское светлое», 1 «Девятка крепкое», 2 «Шахтёр тёмное»
	int32 SelBeer = 0, DrinkingBrand = 0, BottlesDrunk = 0;
	int32 BeerTotal() const { return Beer[0] + Beer[1] + Beer[2]; }
	/** Returns how many bottles fit (the rest stay where they were). */
	int32 AddBeer(int32 Brand, int32 Count = 1);
	void CycleBeer();
	static const TCHAR* BeerName(int32 Brand);
	static const TCHAR* BeerShort(int32 Brand);
	int32 GetSipsLeft() const { return BeerTotal(); }
	void AddBeerBottles(int32 Count) { AddBeer(0, Count); }""")
s = sub(s, """	void CigFrame(FVector& Filter, FVector& Axis) const;""", """	void CigFrame(FVector& Filter, FVector& Axis) const;
	void ApplyBeerLook(int32 Brand);
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> BeerLabelMid;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> BeerGlassMid;
	UPROPERTY(Transient) TObjectPtr<class UTexture> BeerLabels[3];""")
s = sub(s, """	UPROPERTY(EditAnywhere, Category = "Dvor|Beer") float BeerSpeedMul = 1.10f;
	UPROPERTY(EditAnywhere, Category = "Dvor|Beer") float BeerDuration = 45.f;
	UPROPERTY(EditAnywhere, Category = "Dvor|Beer") int32 SipsPerBottle = 4;""",
"""	UPROPERTY(EditAnywhere, Category = "Dvor|Beer") float BeerSpeedMul = 1.0f;    // stage 35: the buzz no longer speeds the hero up
	UPROPERTY(EditAnywhere, Category = "Dvor|Beer") float BeerDuration = 20.f;    // seconds of buzz per bottle
	UPROPERTY(EditAnywhere, Category = "Dvor|Beer") int32 SipsPerBottle = 1;""")
open(p, 'w', encoding='utf-8').write(s)

p = SRC + 'DvorHands.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """	BotBody = MakePart(Cyl, Label);
	BotShoulder = MakePart(Sph, Glass);
	BotNeck = MakePart(Cyl, Glass);""", """	// Stage 35: brand look - a wrap texture on the body, tinted glass above it (falls back to the old generic bottle).
	BeerLabelMid = Mid(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/Props/Beer/M_DvorBeerLabel.M_DvorBeerLabel")));
	BeerGlassMid = Mid(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Dvor2007/Props/Beer/M_DvorBeerGlass.M_DvorBeerGlass")));
	{
		const TCHAR* Names[3] = { TEXT("Volga"), TEXT("Nine"), TEXT("Miner") };
		for (int32 i = 0; i < 3; ++i) BeerLabels[i] = LoadObject<UTexture>(nullptr, *FString::Printf(TEXT("/Game/Dvor2007/Props/Beer/T_BeerLabel_%s.T_BeerLabel_%s"), Names[i], Names[i]));
	}
	BotBody = MakePart(Cyl, BeerLabelMid ? static_cast<UMaterialInterface*>(BeerLabelMid.Get()) : Label);
	BotShoulder = MakePart(Sph, BeerGlassMid ? static_cast<UMaterialInterface*>(BeerGlassMid.Get()) : Glass);
	BotNeck = MakePart(Cyl, BeerGlassMid ? static_cast<UMaterialInterface*>(BeerGlassMid.Get()) : Glass);
	ApplyBeerLook(0);""")
s = sub(s, """	if (SipsLeft <= 0) { Hint(TEXT("Пиво кончилось.")); return TEXT("empty"); }
	if (C->IsSprinting() || C->GetCharacterMovement()->IsFalling()) { Hint(TEXT("Не на бегу.")); return TEXT("moving"); }""",
"""	if (BeerTotal() <= 0) { Hint(TEXT("Пиво кончилось.")); return TEXT("empty"); }
	if (C->IsSprinting() || C->GetCharacterMovement()->IsFalling()) { Hint(TEXT("Не на бегу.")); return TEXT("moving"); }
	DrinkingBrand = SelBeer;
	for (int32 i = 0; i < 3 && Beer[DrinkingBrand] <= 0; ++i) DrinkingBrand = (DrinkingBrand + 1) % 3;
	SelBeer = DrinkingBrand;
	ApplyBeerLook(DrinkingBrand);""")
s = sub(s, """	if (Act == 2) { Cooldown = BeerCooldown; if (SipsLeft <= 0) Hint(TEXT("Бутылка пустая.")); }""",
"""	if (Act == 2) { Cooldown = BeerCooldown; if (BeerTotal() <= 0) Hint(TEXT("Пиво кончилось. Ищи ещё.")); }""")
s = sub(s, """			bSipGiven = true;
			SipsLeft = FMath::Max(0, SipsLeft - 1);
			BeerTimeLeft = BeerDuration; // refresh, never stacks
			SipsCompleted++;""", """			bSipGiven = true;
			Beer[DrinkingBrand] = FMath::Max(0, Beer[DrinkingBrand] - 1);
			SipsLeft = BeerTotal();
			BeerTimeLeft = BeerDuration; // refresh, never stacks
			SipsCompleted++; BottlesDrunk++;
			if (ADvorCharacter* Ch = Char()) Ch->OnBeerDrunk(DrinkingBrand);
			if (Beer[SelBeer] <= 0) for (int32 i = 0; i < 3 && Beer[SelBeer] <= 0; ++i) SelBeer = (SelBeer + 1) % 3;""")
s = sub(s, """FString UDvorHandsComponent::GetStatusLine() const
{
	if (BeerTimeLeft <= 0.f) return FString();
	return FString::Printf(TEXT("Пиво: +%d%% к скорости, %d с (глотков осталось: %d)"), FMath::RoundToInt((BeerSpeedMul - 1.f) * 100.f), FMath::CeilToInt(BeerTimeLeft), SipsLeft);
}""", """FString UDvorHandsComponent::GetStatusLine() const
{
	return FString();   // stage 35: the beer / Гармония state is drawn by the HUD (bars and bottle slots)
}

const TCHAR* UDvorHandsComponent::BeerName(int32 Brand)
{
	return Brand == 1 ? TEXT("Девятка крепкое") : (Brand == 2 ? TEXT("Шахтёр тёмное") : TEXT("Волжское светлое"));
}
const TCHAR* UDvorHandsComponent::BeerShort(int32 Brand)
{
	return Brand == 1 ? TEXT("9") : (Brand == 2 ? TEXT("Ш") : TEXT("В"));
}
int32 UDvorHandsComponent::AddBeer(int32 Brand, int32 Count)
{
	Brand = FMath::Clamp(Brand, 0, 2);
	const int32 Fit = FMath::Clamp(Count, 0, MaxBeer - BeerTotal());
	Beer[Brand] += Fit; SipsLeft = BeerTotal();
	if (Fit > 0 && Beer[SelBeer] <= 0) SelBeer = Brand;
	if (Fit < Count) Hint(TEXT("Больше трёх бутылок не унести."), 2.f);
	return Fit;
}
void UDvorHandsComponent::CycleBeer()
{
	if (BeerTotal() <= 0 || Act == 2) return;
	for (int32 i = 0; i < 3; ++i) { SelBeer = (SelBeer + 1) % 3; if (Beer[SelBeer] > 0) break; }
	Hint(FString::Printf(TEXT("Пиво: «%s»"), BeerName(SelBeer)), 1.6f);
}
void UDvorHandsComponent::ApplyBeerLook(int32 Brand)
{
	Brand = FMath::Clamp(Brand, 0, 2);
	static const FLinearColor GlassOf[3] = { FLinearColor(0.012f, 0.085f, 0.026f), FLinearColor(0.085f, 0.03f, 0.008f), FLinearColor(0.006f, 0.005f, 0.004f) };
	if (BeerLabelMid && BeerLabels[Brand]) BeerLabelMid->SetTextureParameterValue(TEXT("Label"), BeerLabels[Brand]);
	if (BeerGlassMid) BeerGlassMid->SetVectorParameterValue(TEXT("Glass"), GlassOf[Brand]);
}""")
open(p, 'w', encoding='utf-8').write(s)

# ------------------------------------------------------------------ character
p = SRC + 'DvorCharacter.h'; s = open(p, encoding='utf-8').read()
s = sub(s, """	int32 DoShove();""", """	int32 DoShove();
	/** Stage 35: «Гармония» (0..100) - the vaccine in the blood. Grows from furry blows, holds and hugs, only beer takes it down.
	 *  At 100 the hero "becomes fluffy": fail and restart. */
	float Garmonia=0.f,GarmoniaFlash=0.f;
	bool bFurryFail=false;
	int32 FurryFails=0;
	void AddGarmonia(float Amount);
	/** Beer buzz: BuzzT seconds left (sway, spread; harder hits, thicker skin); three bottles in a minute -> RageT, then HangoverT. */
	float BuzzT=0.f,RageT=0.f,HangoverT=0.f,BeerHealLeft=0.f;
	int32 BuzzStack=0;float BuzzStackT=0.f;
	int32 Rages=0;
	void OnBeerDrunk(int32 Brand);
	float MeleeDamageMul() const { return RageT>0.f?1.5f:(HangoverT>0.f?.85f:(BuzzT>0.f?1.2f:1.f)); }
	float DamageTakenMul() const { return RageT>0.f?.6f:(BuzzT>0.f?.8f:1.f); }
	float SpreadMul() const { return (BuzzT>0.f?1.6f:1.f)*(RageT>0.f?1.3f:1.f)*(HangoverT>0.f?1.25f:1.f); }
	void TickVice(float Dt);""")
open(p, 'w', encoding='utf-8').write(s)

p = SRC + 'DvorCharacter.cpp'; s = open(p, encoding='utf-8').read()
# damage in: buzz / rage skin, Гармония from the blow
s = sub(s, """ bool Blocked=bCombatBlocking&&CombatStamina>=12&&FVector::DotProduct(Camera->GetForwardVector().GetSafeNormal2D(),To)>.35f;
 if(Blocked){Amount*=.15f;CombatStamina=FMath::Max(0.f,CombatStamina-16);++Blocks;}""",
""" bool Blocked=bCombatBlocking&&CombatStamina>=12&&FVector::DotProduct(Camera->GetForwardVector().GetSafeNormal2D(),To)>.35f;
 if(Blocked){Amount*=.15f;CombatStamina=FMath::Max(0.f,CombatStamina-16);++Blocks;}
 Amount*=DamageTakenMul();
 // Stage 35: every furry touch carries a little «Гармония»; the doctor's syringe a lot. A block keeps most of it out.
 if(const ADvorEnemy* Furry=Cast<ADvorEnemy>(Attacker))AddGarmonia((Furry->IsDoctor()?14.f:4.f)*(Blocked?.25f:1.f));""")
s = sub(s, """ CombatStun=FMath::Max(0.f,CombatStun-Dt);
 if(Grabber.IsValid()){""", """ CombatStun=FMath::Max(0.f,CombatStun-Dt);
 TickVice(Dt);
 if(Grabber.IsValid())AddGarmonia(7.f*Dt);   // a hug pumps it in
 if(Grabber.IsValid()){""")
# respawn after a fail: the furry ending clears too
s = sub(s, """  if(CombatDeadT<=0){SetActorLocation(FVector(900,-5010,770),false,nullptr,ETeleportType::TeleportPhysics);CombatHealth=100;CombatStamina=100;CancelStrike();CombatCool=1;}""",
"""  if(CombatDeadT<=0){SetActorLocation(FVector(900,-5010,770),false,nullptr,ETeleportType::TeleportPhysics);CombatHealth=100;CombatStamina=100;CancelStrike();CombatCool=1;
   if(bFurryFail){bFurryFail=false;Garmonia=35.f;}BuzzT=RageT=HangoverT=0.f;BuzzStack=0;}""")
# weapon lowered while smoking / drinking; an attack input cancels the act; V cycles the brand
s = sub(s, """  bCombatBlocking=GuardHeldT>=0.f&&CombatStamina>2&&(!MeleeKit->IsAttacking()||MeleeKit->IsShoving());if(Hands)Hands->SetGuard(false);CombatHold=1.f;
  MeleeKit->TickKit(Dt,PC,Active);""", """  bCombatBlocking=GuardHeldT>=0.f&&CombatStamina>2&&(!MeleeKit->IsAttacking()||MeleeKit->IsShoving());if(Hands)Hands->SetGuard(false);CombatHold=1.f;
  // Stage 35: the weapon is lowered while smoking / drinking; any attack input drops the act and brings it back up.
  const bool HandsBusy=Hands&&Hands->IsBusy();
  if(HandsBusy&&(PC->WasInputKeyJustPressed(EKeys::LeftMouseButton)||PC->WasInputKeyJustPressed(EKeys::RightMouseButton)||PC->WasInputKeyJustPressed(EKeys::Q)||PC->WasInputKeyJustPressed(EKeys::F)))Hands->Interrupt(TEXT("melee"));
  MeleeKit->TickKit(Dt,PC,Active&&!HandsBusy);""")
s = sub(s, """void ADvorCharacter::BeerPressed(const FInputActionValue&)
{
 if(Prologue&&Prologue->MoveLocked())return;""", """void ADvorCharacter::BeerPressed(const FInputActionValue&)
{
 if(Prologue&&Prologue->MoveLocked())return;
 if(CombatHealth<=0)return;""")
# melee damage multipliers (fists)
s = sub(s, """ const float Damage=T.Damage+(StrikeKind==0&&Combo%3==0?7.f:0.f);""", """ const float Damage=(T.Damage+(StrikeKind==0&&Combo%3==0?7.f:0.f))*MeleeDamageMul();""")
# camera sway from the buzz
s = sub(s, """ if(Active&&MeleeKit)Camera->AddAdditiveOffset(FTransform(MeleeKit->KickRot,MeleeKit->KickLoc),0.f);""",
""" if(Active&&MeleeKit)Camera->AddAdditiveOffset(FTransform(MeleeKit->KickRot,MeleeKit->KickLoc),0.f);
 if(Active&&(BuzzT>0.f||HangoverT>0.f||RageT>0.f))
 {
  // Stage 35: the floor is not quite level after a bottle (stronger with every bottle in a row, heavy in a hangover)
  const float Tm=GetWorld()->GetTimeSeconds();
  const float A=FMath::Clamp(.55f*FMath::Min(BuzzT,3.f)/3.f*(1.f+.45f*FMath::Max(0,BuzzStack-1))+(HangoverT>0.f?1.1f*FMath::Min(HangoverT,2.f)/2.f:0.f),0.f,2.2f);
  Camera->AddAdditiveOffset(FTransform(FRotator(A*.6f*FMath::Sin(Tm*1.31f+.4f),A*.5f*FMath::Sin(Tm*.83f),A*1.4f*FMath::Sin(Tm*1.07f+1.2f))),0.f);
 }""")
s += """
// ---------------------------------------------------------------- stage 35: beer and «Гармония»
void ADvorCharacter::AddGarmonia(float Amount)
{
 if(CombatHealth<=0.f||Amount==0.f)return;
 const float Before=Garmonia;
 Garmonia=FMath::Clamp(Garmonia+Amount,0.f,100.f);
 if(Amount>0.f)GarmoniaFlash=FMath::Max(GarmoniaFlash,FMath::Clamp(Amount/14.f,.25f,1.f));
 if(Amount>=3.f&&int32(Before/25.f)!=int32(Garmonia/25.f))UE_LOG(LogTemp,Display,TEXT("DVOR_VICE garmonia=%.0f"),Garmonia);
 if(Garmonia>=100.f&&Before<100.f)
 {
  // "Поздравляем": the hero is one of them now - a short fluffy blackout, then back with a clearer head
  bFurryFail=true;++FurryFails;CombatHealth=0.f;CancelStrike();CombatDeadT=4.2f;GetCharacterMovement()->StopMovementImmediately();
  if(Hands)Hands->Interrupt(TEXT("furry"));
  UE_LOG(LogTemp,Display,TEXT("DVOR_VICE furry_fail count=%d"),FurryFails);
 }
}

void ADvorCharacter::OnBeerDrunk(int32 Brand)
{
 const float Cure=Brand==1?20.f:(Brand==2?15.f:45.f);
 const float Before=Garmonia;
 Garmonia=FMath::Max(0.f,Garmonia-Cure);
 BuzzT=20.f;BuzzStack=BuzzStackT>0.f?BuzzStack+1:1;BuzzStackT=60.f;
 if(Brand==2)BeerHealLeft+=35.f;
 FString Note=FString::Printf(TEXT("«%s»: Гармония −%d"),UDvorHandsComponent::BeerName(Brand),FMath::RoundToInt(Before-Garmonia));
 if(Brand==2)Note+=TEXT(", здоровье понемногу возвращается");
 if(Brand==1&&HangoverT<=0.f){RageT=FMath::Max(RageT,8.f);++Rages;Note+=TEXT(".  ПИВНОЙ УГАР!");}
 if(BuzzStack>=3&&HangoverT<=0.f){RageT=FMath::Max(RageT,15.f);HangoverT=-1.f;++Rages;BuzzStack=0;Note=TEXT("Три подряд.  ПИВНОЙ УГАР!  Потом будет плохо.");}
 ShowHint(Note,3.2f);
 UE_LOG(LogTemp,Display,TEXT("DVOR_VICE beer brand=%d garmonia=%.0f->%.0f buzz=%.0f stack=%d rage=%.0f"),Brand,Before,Garmonia,BuzzT,BuzzStack,RageT);
}

void ADvorCharacter::TickVice(float Dt)
{
 GarmoniaFlash=FMath::Max(0.f,GarmoniaFlash-Dt*1.6f);
 BuzzT=FMath::Max(0.f,BuzzT-Dt);
 if(BuzzStackT>0.f){BuzzStackT-=Dt;if(BuzzStackT<=0.f)BuzzStack=0;}
 if(BeerHealLeft>0.f&&CombatHealth>0.f){const float H=FMath::Min(BeerHealLeft,Dt*35.f/12.f);BeerHealLeft-=H;CombatHealth=FMath::Min(100.f,CombatHealth+H);}
 if(RageT>0.f)
 {
  RageT-=Dt;
  // HangoverT == -1 marks a three-in-a-row rage: the bill comes when it ends
  if(RageT<=0.f){RageT=0.f;if(HangoverT<0.f){HangoverT=15.f;ShowHint(TEXT("Похмелье. Руки ватные, пол качается."),3.f);}}
 }
 else if(HangoverT>0.f)HangoverT=FMath::Max(0.f,HangoverT-Dt);
 if(auto* PC=Cast<APlayerController>(Controller))if(PC->WasInputKeyJustPressed(EKeys::V)&&!IsInCar()&&Hands)Hands->CycleBeer();
}
"""
open(p, 'w', encoding='utf-8').write(s)

p = SRC + 'DvorEnemy.h'; s = open(p, encoding='utf-8').read()
s = sub(s, """ bool IsStunned() const { return !IsDown()&&StaggerT>.45f; }""", """ bool IsStunned() const { return !IsDown()&&StaggerT>.45f; }
 /** The raccoon doctor: his paws carry the syringe (a lot of «Гармония» per touch). */
 bool IsDoctor() const { return BodyMesh&&BodyMesh->GetName().Contains(TEXT("raccoon")); }""")
open(p, 'w', encoding='utf-8').write(s)

# ------------------------------------------------------------------ melee kit: damage multiplier, raise after the act
p = SRC + 'DvorMeleeKit.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """  const bool Kill=E->Health-M.Damage<=0.f;
  UGameplayStatics::ApplyPointDamage(E,M.Damage,Dir,H,C->GetController(),C,nullptr);""", """  const float Dmg=M.Damage*C->MeleeDamageMul();   // stage 35: buzz / rage / hangover
  const bool Kill=E->Health-Dmg<=0.f;
  UGameplayStatics::ApplyPointDamage(E,Dmg,Dir,H,C->GetController(),C,nullptr);""")
s = sub(s, """ if(!bActive){MoveT=-1;MoveId=-1;bCharging=false;FinT=-1;LegMesh->SetVisibility(false);KnifeMesh->SetVisibility(false);Shown=EDvorKitWeapon::None;return;}""",
""" if(!bActive){MoveT=-1;MoveId=-1;bCharging=false;FinT=-1;LegMesh->SetVisibility(false);KnifeMesh->SetVisibility(false);Shown=EDvorKitWeapon::None;bWasInactive=true;return;}
 if(bWasInactive){bWasInactive=false;EquipT=0.f;}   // stage 35: comes back up from below (after a smoke / a bottle / a cutscene)""")
open(p, 'w', encoding='utf-8').write(s)
p = SRC + 'DvorMeleeKit.h'; s = open(p, encoding='utf-8').read()
s = sub(s, """ bool bShoveFired=false,bKnifeHoldUsed=false;""", """ bool bShoveFired=false,bKnifeHoldUsed=false,bWasInactive=false;""")
open(p, 'w', encoding='utf-8').write(s)

# ------------------------------------------------------------------ speed: rage / hangover
p = SRC + 'DvorCharacter.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """	const float Mul = Hands ? Hands->GetSpeedMul() : 1.f;""", """	const float Mul = (Hands ? Hands->GetSpeedMul() : 1.f) * (RageT > 0.f ? 1.1f : (HangoverT > 0.f ? 0.85f : 1.f));""")
open(p, 'w', encoding='utf-8').write(s)
print('beer + garmonia ok')
