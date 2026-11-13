# Stage 35 (task 7): smoking and beer poses re-authored for the MetaHuman arms.
#  - the view-model mouth sits just above the bottom edge of the frame (it used to float 27 cm out in the middle of the view);
#  - every pose derives the hand frame from the forearm direction (elbow -> hand), so the wrist no longer breaks sideways;
#  - cigarette at rest: palm down, lit end up (ember and smoke in view); at the lips: palm to the face, cigarette forward;
#  - bottle: tilted ~20-28 deg in camera space while the head goes back (the view pitches up and returns after the sip);
#  - wrist-bend metrics for the autotest.
SRC = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)

p = SRC + 'DvorHands.h'; s = open(p, encoding='utf-8').read()
s = sub(s, """	bool bSpriteSmoke = false, bMaleArms = false, bMetaArms = false, bCigGone = false;""",
"""	bool bSpriteSmoke = false, bMaleArms = false, bMetaArms = false, bCigGone = false;
	/** Stage 35: the head goes back with the bottle - degrees of view pitch currently added by the sip. */
	float HeadTilt = 0.f, HeadTiltApplied = 0.f;""")
open(p, 'w', encoding='utf-8').write(s)

p = SRC + 'DvorHands.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """	const FVector Lips(27.f, 2.f, -9.f);        // view-model mouth anchor, clear of the camera near plane
	const FVector MouthPuff(23.f, 2.f, -11.f);""",
"""	// Stage 35: the view-model mouth sits just above the bottom edge of the frame (FOV 90, 16:9: the edge is at Z = -0.56 X),
	// 21 cm out (near plane 5 cm). It used to float 27 cm out in the middle of the view.
	const FVector Lips(21.f, 1.5f, -10.5f);
	const FVector MouthPuff(22.f, 1.5f, -11.5f);
	const FVector DrinkAt(13.f, 0.5f, -8.5f);    // bottle mouth at the lips: below the frame, the body rises into view
	// where the elbows hang in camera space: hand frames are derived from the forearm line so the wrist does not break
	const FVector ElbowR(6.f, 33.f, -46.f);
	// Right hand frame: thumb side (pinky -> index) = palm x fingers. Fingers are projected off the fixed axis.
	FVector ThumbSideOf(const FVector& Palm, const FVector& Fingers)
	{
		const FVector N = Palm.GetSafeNormal();
		return FVector::CrossProduct(N, (Fingers - N * (Fingers | N)).GetSafeNormal());
	}
	FVector PalmOf(const FVector& ThumbSide, const FVector& Fingers)
	{
		const FVector A = ThumbSide.GetSafeNormal();
		return FVector::CrossProduct((Fingers - A * (Fingers | A)).GetSafeNormal(), A);
	}""")
s = sub(s, """	const FPose RHold = MakePose(FVector(34, 15, -12), FVector(0.15f, -0.35f, 1), FVector(-0.55f, -0.83f, 0.1f), cIM, cRP, cT);
	const FVector MouthPalm(-.98f, .15f, -.12f);
	const FPose RMouth = MakePose(Lips, FVector(0,0,1), MouthPalm, cIM, cRP, cT);""",
"""	// Stage 35. At rest the hand hangs relaxed at the lower right, palm down: the lit end points up, ember and smoke in view.
	const FVector HoldPos(32, 13, -15), HoldPalm(-0.25f, -0.30f, -0.92f);
	const FPose RHold = MakePose(HoldPos, ThumbSideOf(HoldPalm, HoldPos - ElbowR), HoldPalm, cIM, cRP, cT);
	// At the lips: palm to the face, the fingers continue the forearm, the cigarette points forward and a little up.
	const FVector MouthPalm(-.97f, .10f, -.20f);
	const FPose RMouth = MakePose(Lips, ThumbSideOf(MouthPalm, Lips - ElbowR), MouthPalm, cIM, cRP, cT);""")
s = sub(s, """	const FPose BLow = MakePose(FVector(26, 22, -46), FVector(0.1f, 0, 1), FVector(-0.25f, -1, 0), bIM, bRP, bT);
	const FPose BHold = MakePose(FVector(36, 15, -8), FVector(0.05f, -0.1f, 1), FVector(-0.3f, -0.95f, 0), bIM, bRP, bT);
	const FPose BDrink = MakePose(FVector(12.5f, 0, -7), FVector(-0.72f, 0, -0.69f), FVector(0, -1, 0), bIM, bRP, bT);
	const FPose BDrink2 = MakePose(FVector(12.5f, 0, -7), FVector(-0.55f, 0, -0.83f), FVector(0, -1, 0), bIM, bRP, bT);""",
"""	// Stage 35: the pose position is the bottle mouth, the axis runs base -> mouth; the palm follows the forearm.
	auto BeerPose = [&](const FVector& MouthPos, const FVector& Axis)
	{
		const FVector A = Axis.GetSafeNormal();
		const FVector Fist = MouthPos - A * (BottleBodyOff + 18.2f);
		return MakePose(MouthPos, A, PalmOf(A, Fist - ElbowR), bIM, bRP, bT);
	};
	const FPose BLow = BeerPose(FVector(26, 22, -46), FVector(0.1f, 0, 1));
	const FPose BHold = BeerPose(FVector(36, 15, -8), FVector(0.05f, -0.1f, 1));
	// Drinking: the bottle lies 20-28 deg below the view axis, neck to the lips; the head tilt (HeadTilt) adds the rest.
	const FPose BDrink = BeerPose(DrinkAt, FVector(-0.94f, 0, -0.34f));
	const FPose BDrink2 = BeerPose(DrinkAt, FVector(-0.88f, 0, -0.47f));""")
s = sub(s, """	else if (Act == 2) W = FMath::Clamp((FVector::Dist(R.Pos, FVector(12.5f, 0.f, -7.f)) - 6.f) / 12.f, 0.f, 1.f);""",
"""	else if (Act == 2) W = FMath::Clamp((FVector::Dist(R.Pos, DrinkAt) - 6.f) / 12.f, 0.f, 1.f);""")
s = sub(s, """		if (ActT > 1.6f && ActT < 2.6f) MaxM(TEXT("sip_bottle_to_lips_max"), FVector::Dist(Mouth, FVector(12.5f, 0, -7)));""",
"""		if (ActT > 1.6f && ActT < 2.6f) { MaxM(TEXT("sip_bottle_to_lips_max"), FVector::Dist(Mouth, DrinkAt)); MaxM(TEXT("sip_wrist_bend_max"), WristBend()); MaxM(TEXT("sip_head_tilt_max"), HeadTilt); }""")
s = sub(s, """	const int32 Check[] = { BHand[0], BHand[1], BIdx3[0], BMid3[0], BIdx3[1], BLower[0], BLower[1], BThumb3[0], BThumb3[1] };""",
"""	// wrist bend of the acting hand: angle between the forearm and the line wrist -> middle knuckle (a broken wrist reads > 60)
	auto WristBend = [&]()
	{
		const FVector Fore = (CamPose[BHand[0]].GetLocation() - CamPose[BLower[0]].GetLocation()).GetSafeNormal();
		const FVector Fing = (CamPose[BMid1[0]].GetLocation() - CamPose[BHand[0]].GetLocation()).GetSafeNormal();
		return FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(float(Fore | Fing), -1.f, 1.f)));
	};
	const int32 Check[] = { BHand[0], BHand[1], BIdx3[0], BMid3[0], BIdx3[1], BLower[0], BLower[1], BThumb3[0], BThumb3[1] };""")
s = sub(s, """		if (In(ActT, S_Drag[0]) || In(ActT, S_Drag[1])) { if (ActT > S_Drag[0][0] + 0.15f) MaxM(TEXT("drag_filter_to_lips_max"), FVector::Dist(Filter, Lips)); MinM(TEXT("drag_tip_x_min"), Tip.X); }""",
"""		if (In(ActT, S_Drag[0]) || In(ActT, S_Drag[1])) { if (ActT > S_Drag[0][0] + 0.15f) MaxM(TEXT("drag_filter_to_lips_max"), FVector::Dist(Filter, Lips)); MinM(TEXT("drag_tip_x_min"), Tip.X); MaxM(TEXT("drag_wrist_bend_max"), WristBend()); MinM(TEXT("drag_cig_forward_min"), float((-N).X)); }
		if (In(ActT, S_Exhale[0]) || In(ActT, S_Exhale[1])) { MaxM(TEXT("hold_wrist_bend_max"), WristBend()); MinM(TEXT("hold_cig_up_min"), float((-N).Z)); }""")
# head tilt: runs every tick before any early return
s = sub(s, """	TickPuffs(DeltaTime);
	TickButt(DeltaTime);
	if(bStoryPose&&bRig&&Arms)""",
"""	TickPuffs(DeltaTime);
	TickButt(DeltaTime);
	{
		// Stage 35: the head goes back with the bottle - the view pitches up for the sip and comes back after it.
		const float Want = (Act == 2 && !bAway) ? 17.f * Smooth((ActT - 1.05f) / 0.55f) * (1.f - Smooth((ActT - 2.65f) / 0.55f)) : 0.f;
		HeadTilt = FMath::FInterpTo(HeadTilt, Want, DeltaTime, 9.f);
		const float D = HeadTilt - HeadTiltApplied;
		if (FMath::Abs(D) > 1e-3f)
			if (ADvorCharacter* Ch = Char())
				if (APlayerController* PC = Cast<APlayerController>(Ch->GetController()))
				{
					FRotator R = PC->GetControlRotation();
					const float P0 = FRotator::NormalizeAxis(R.Pitch), P1 = FMath::Clamp(P0 + D, -80.f, 80.f);
					R.Pitch = P1; PC->SetControlRotation(R);
					HeadTiltApplied += P1 - P0;   // what really went in (pitch limits), so the return takes out exactly that
				}
	}
	if(bStoryPose&&bRig&&Arms)""")
open(p, 'w', encoding='utf-8').write(s)

# interact scenario: dump the hands metrics too
p = SRC + 'DvorAutoPilot.cpp'; s = open(p, encoding='utf-8').read()
s = sub(s, """	if (X.Op == TEXT("parry_auto"))
	{""", """	if (X.Op == TEXT("metrics"))
	{
		TSharedPtr<FJsonObject> O = MakeShared<FJsonObject>();
		if (P->Hands) for (const TPair<FString, float>& KV : P->Hands->Metric) O->SetNumberField(KV.Key, KV.Value);
		Report->SetObjectField(TEXT("metrics_") + X.S, O);
		Log(TEXT("metrics ") + X.S + TEXT(" ") + DvorJson(O));
		NextWp(); return;
	}
	if (X.Op == TEXT("parry_auto"))
	{""")
open(p, 'w', encoding='utf-8').write(s)
print('hands ok')
