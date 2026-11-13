# Stage 36: natural first-person hands.
#  - the wrist never breaks: poses marked Auto take the palm (or the thumb side) from the real forearm line of the solved arm;
#  - a weapon handle lies across the fingers (anchor A_Grip = the middle of the closed fist), curls are calibrated to its radius;
#  - the thumb opposes (wraps over the fingers / the handle) instead of sticking out;
#  - the hero's knife is the new SM_DvorKnife held blade up-left so that the flat catches the light.
import io, sys
SRC = r'E:\dvor2007\Dvor2007\Source\Dvor2007'


def sub(s, old, new, n=1):
    c = s.count(old)
    assert c == n, 'expected %d of %r, found %d' % (n, old[:80], c)
    return s.replace(old, new)


# ------------------------------------------------------------------ DvorHands.h
p = SRC + r'\DvorHands.h'
s = io.open(p, encoding='utf-8').read()
if 'A_Grip' in io.open(SRC + r'\DvorHands.cpp', encoding='utf-8').read():
    print('already patched'); sys.exit(0)
s = sub(s, 'struct FPose { FVector Pos = FVector::ZeroVector; FQuat Rot = FQuat::Identity; float CurlIM = 0.f, CurlRP = 0.f, CurlT = 0.f; };',
        '''/** Auto: 0 = Rot as given; 1 = keep the thumb-side axis (the axis of the held thing), take the palm from the forearm line;
	 *  2 = keep the palm normal, take the thumb side from the forearm line. Either way the fingers leave the wrist straight. */
	struct FPose { FVector Pos = FVector::ZeroVector; FQuat Rot = FQuat::Identity; float CurlIM = 0.f, CurlRP = 0.f, CurlT = 0.f; uint8 Auto = 0; };''')
s = sub(s, 'struct FFinger { int32 Bone; float MaxDeg; int32 Group; FVector AxisLocal; float Mul = 1.f; float Phase = 0.f; float Om = 16.f; };',
        'struct FFinger { int32 Bone; float MaxDeg; int32 Group; FVector AxisLocal; float Mul = 1.f; float Phase = 0.f; float Om = 16.f; FVector OppAxisLocal = FVector::ZeroVector; };')
s = sub(s, 'FPose MakePose(const FVector& Pos, FVector ThumbSide, FVector Palm, float IM, float RP, float T) const;',
        'FPose MakePose(const FVector& Pos, FVector ThumbSide, FVector Palm, float IM, float RP, float T, uint8 Auto = 0) const;')
s = sub(s, '	float BotCurl = 0.6f, BotGrip = 3.8f, BotMinR = 0.f;',
        '''	float BotCurl = 0.6f, BotGrip = 3.8f, BotMinR = 0.f;
	/** Stage 36: finger curl and palm clearance for a handle of a given radius (the middle of the closed fist is the anchor). */
	void CalibrateGrip(float Radius, float& Curl, float& Clear) const;
	float GripClear = 2.4f, KnifeCurl = 1.f, KnifeClear = 2.1f, LegCurl = .9f, LegClear = 2.8f;''')
s = sub(s, '	float GetHeadTilt() const { return HeadTilt; }',
        '''	float GetHeadTilt() const { return HeadTilt; }
	/** Stage 36 test metric: degrees between the forearm and the line wrist -> middle knuckle (0 = straight, > 60 reads broken). */
	float WristBend(bool bRight) const;
	float MaxWristBend[2] = { 0.f, 0.f };''')
io.open(p, 'w', encoding='utf-8', newline='').write(s)

# ------------------------------------------------------------------ DvorHands.cpp
p = SRC + r'\DvorHands.cpp'
s = io.open(p, encoding='utf-8').read()
s = sub(s, 'enum EAnchor { A_Hand = 0, A_Filter = 1, A_BottleMouth = 2, A_Flame = 3 };', 'enum EAnchor { A_Hand = 0, A_Filter = 1, A_BottleMouth = 2, A_Flame = 3, A_Grip = 4 };')
s = sub(s, '#include "TwoBoneIK.h"\n', '''#include "TwoBoneIK.h"
#include "HAL/IConsoleManager.h"

static TAutoConsoleVariable<float> CVarThumbOpp(TEXT("dvor.hands.thumbopp"), 1.f, TEXT("Thumb opposition scale (0 = the old side-out thumb)."));
''')
s = sub(s, '{ TEXT("thumb_01"), 18, 2 }, { TEXT("thumb_02"), 35, 2 }, { TEXT("thumb_03"), 35, 2 } };',
        '{ TEXT("thumb_01"), 20, 2 }, { TEXT("thumb_02"), 44, 2 }, { TEXT("thumb_03"), 50, 2 } };')
s = sub(s, '''			Fingers[s].Add({ I, D.Deg, D.Group, AL, Mul, float(Fingers[s].Num()) * 1.37f + s * 0.6f, Om });''',
        '''			Fingers[s].Add({ I, D.Deg, D.Group, AL, Mul, float(Fingers[s].Num()) * 1.37f + s * 0.6f, Om });
			if (FN == TEXT("thumb_01"))
			{
				// Stage 36 opposition: the thumb swings around the line of the hand in front of the palm (to wrap a handle / a fist)
				FVector Oa = RefCam[I].InverseTransformVectorNoScale(Fdir);
				if ((FQuat(Oa, 0.3f).RotateVector(DL) | NL) < (DL | NL)) Oa = -Oa;
				Fingers[s].Last().OppAxisLocal = Oa;
			}''')
s = sub(s, '''	CalibrateBottle();
	Arms->SetVisibility(false);''', '''	CalibrateBottle();
	CalibrateGrip(1.45f, KnifeCurl, KnifeClear);   // knife handle
	CalibrateGrip(2.15f, LegCurl, LegClear);       // chair leg
	UE_LOG(LogTemp, Display, TEXT("DVOR_HANDS grip calib knife curl=%.2f clear=%.2f leg curl=%.2f clear=%.2f"), KnifeCurl, KnifeClear, LegCurl, LegClear);
	Arms->SetVisibility(false);''')
s = sub(s, '''UDvorHandsComponent::FPose UDvorHandsComponent::MakePose(const FVector& Pos, FVector ThumbSide, FVector Palm, float IM, float RP, float T) const
{
	FPose P; P.Pos = Pos;
	P.Rot = FRotationMatrix::MakeFromZX(Palm.GetSafeNormal(), ThumbSide.GetSafeNormal()).ToQuat();
	P.CurlIM = IM; P.CurlRP = RP; P.CurlT = T;
	return P;
}''', '''UDvorHandsComponent::FPose UDvorHandsComponent::MakePose(const FVector& Pos, FVector ThumbSide, FVector Palm, float IM, float RP, float T, uint8 Auto) const
{
	FPose P; P.Pos = Pos;
	P.Rot = (Auto == 1 ? FRotationMatrix::MakeFromXZ(ThumbSide.GetSafeNormal(), Palm.GetSafeNormal()) : FRotationMatrix::MakeFromZX(Palm.GetSafeNormal(), ThumbSide.GetSafeNormal())).ToQuat();
	P.CurlIM = IM; P.CurlRP = RP; P.CurlT = T; P.Auto = Auto;
	return P;
}''')
s = sub(s, '''	P.CurlIM = FMath::Lerp(A.CurlIM, B.CurlIM, W); P.CurlRP = FMath::Lerp(A.CurlRP, B.CurlRP, W); P.CurlT = FMath::Lerp(A.CurlT, B.CurlT, W);
	return P;''', '''	P.CurlIM = FMath::Lerp(A.CurlIM, B.CurlIM, W); P.CurlRP = FMath::Lerp(A.CurlRP, B.CurlRP, W); P.CurlT = FMath::Lerp(A.CurlT, B.CurlT, W);
	P.Auto = W > .5f ? B.Auto : A.Auto;
	return P;''')
s = sub(s, '''		Loc[F.Bone].SetRotation(RefLocal[F.Bone].GetRotation() * FQuat(F.AxisLocal, FMath::DegreesToRadians(F.MaxDeg * Cc)));
	}
	if (FreeFist && !bMetaArms)''', '''		FQuat Fq = RefLocal[F.Bone].GetRotation() * FQuat(F.AxisLocal, FMath::DegreesToRadians(F.MaxDeg * Cc));
		if (bMetaArms && !F.OppAxisLocal.IsNearlyZero())
			Fq = Fq * FQuat(F.OppAxisLocal, FMath::DegreesToRadians(50.f * FMath::Clamp(C, 0.f, 1.f) * CVarThumbOpp.GetValueOnGameThread()));
		Loc[F.Bone].SetRotation(Fq);
	}
	if (FreeFist && !bMetaArms)''')
s = sub(s, '''	default: return P(BHand[s]);
	}
}''', '''	case A_Grip:
	{
		// the axis of a handle held in the fist: between the first and second finger joints, GripClear off the palm
		return ((P(BIdx1[s]) + P(BPinky1[s])) * 0.5f + (P(BIdx2[s]) + P(BPinky2[s])) * 0.5f) * 0.5f + N * GripClear;
	}
	default: return P(BHand[s]);
	}
}

float UDvorHandsComponent::WristBend(bool bRight) const
{
	const int32 s = bRight ? 0 : 1;
	if (!bRig) return 0.f;
	const FVector Fore = (CamPose[BHand[s]].GetLocation() - CamPose[BLower[s]].GetLocation()).GetSafeNormal();
	const FVector Fing = (CamPose[BMid1[s]].GetLocation() - CamPose[BHand[s]].GetLocation()).GetSafeNormal();
	return FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(float(Fore | Fing), -1.f, 1.f)));
}

void UDvorHandsComponent::CalibrateGrip(float Radius, float& Curl, float& Clear) const
{
	// the finger joints of the right hand should lie one finger half-thickness off a cylinder of this radius
	const int32 s = 0;
	const int32 Tips[] = { BIdx3[s], BMid3[s], BRing2[s], BIdx2[s], BMid2[s], BPinky2[s] };
	float BestScore = 1e9f;
	Curl = .9f; Clear = Radius + 1.f;
	for (float Cv = 0.40f; Cv <= 1.351f; Cv += 0.05f)
	{
		TArray<FTransform> Loc = RefLocal, Cam;
		for (const FFinger& F : Fingers[s])
		{
			if (F.Group == 2) continue;
			Loc[F.Bone].SetRotation(RefLocal[F.Bone].GetRotation() * FQuat(F.AxisLocal, FMath::DegreesToRadians(F.MaxDeg * Cv * F.Mul)));
		}
		FK(Loc, Cam);
		const FQuat HR = Cam[BHand[s]].GetRotation();
		const FVector N = HR.RotateVector(PalmLocal[s]).GetSafeNormal(), Up = HR.RotateVector(ThumbSideLocal[s]).GetSafeNormal();
		auto Pt = [&](int32 I) { return Cam[I].GetLocation(); };
		const FVector F0 = ((Pt(BIdx1[s]) + Pt(BPinky1[s])) * 0.5f + (Pt(BIdx2[s]) + Pt(BPinky2[s])) * 0.5f) * 0.5f;
		for (float G = Radius * .5f; G <= Radius + 3.01f; G += 0.2f)
		{
			const FVector C0 = F0 + N * G;
			float MinR = 1e9f, Err = 0.f;
			for (int32 I : Tips)
			{
				const FVector D = Pt(I) - C0; const float R = (D - Up * (D | Up)).Size() - Radius;
				MinR = FMath::Min(MinR, R); Err += FMath::Square(R - 0.85f);
			}
			const float Score = Err + (MinR < 0.35f ? 200.f * (0.35f - MinR) : 0.f);
			if (Score < BestScore) { BestScore = Score; Curl = Cv; Clear = G; }
		}
	}
}''')
s = sub(s, '''	TArray<FTransform> Loc;
	for (int32 Pass = 0; Pass < 3; ++Pass)
	{
		Loc = Base;
		FK(Loc, CamPose);
		PlaceArm(true, HPos[0], HRot[0], R2, Loc);
		PlaceArm(false, HPos[1], HRot[1], L2, Loc);
		FK(Loc, CamPose);
		for (int32 s = 0; s < 2; ++s)
		{
			const FVector Hand = CamPose[BHand[s]].GetLocation();
			const FVector A = AnchorPoint(s == 0, Anch[s], CamPose);
			AnchorOff[s] = HRot[s].Inverse().RotateVector(A - Hand);
			if (Pass < 2) HPos[s] += Poses[s]->Pos - A;
		}
	}''', '''	TArray<FTransform> Loc;
	const int32 Passes = (R2.Auto || L2.Auto) ? 5 : 3;
	for (int32 Pass = 0; Pass < Passes; ++Pass)
	{
		Loc = Base;
		FK(Loc, CamPose);
		PlaceArm(true, HPos[0], HRot[0], R2, Loc);
		PlaceArm(false, HPos[1], HRot[1], L2, Loc);
		FK(Loc, CamPose);
		for (int32 s = 0; s < 2; ++s)
		{
			const FVector Hand = CamPose[BHand[s]].GetLocation();
			const FVector A = AnchorPoint(s == 0, Anch[s], CamPose);
			AnchorOff[s] = HRot[s].Inverse().RotateVector(A - Hand);
			if (Pass >= Passes - 1) continue;
			if (Poses[s]->Auto)
			{
				// Stage 36: the fingers leave the wrist along the real forearm of the arm just solved (no broken wrist)
				const FVector Fo = (Hand - CamPose[BLower[s]].GetLocation()).GetSafeNormal();
				FVector Ts = Poses[s]->Rot.GetAxisX(), Pm = Poses[s]->Rot.GetAxisZ();
				if (Poses[s]->Auto == 1)
				{
					const FVector Fp = (Fo - Ts * (Fo | Ts)).GetSafeNormal();
					if (!Fp.IsNearlyZero()) Pm = s == 0 ? FVector::CrossProduct(Fp, Ts) : FVector::CrossProduct(Ts, Fp);
				}
				else
				{
					const FVector Fp = (Fo - Pm * (Fo | Pm)).GetSafeNormal();
					if (!Fp.IsNearlyZero()) Ts = s == 0 ? FVector::CrossProduct(Pm, Fp) : FVector::CrossProduct(Fp, Pm);
				}
				HRot[s] = FRotationMatrix::MakeFromZX(Pm, Ts).ToQuat() * HandFrameLocal[s].Inverse();
				HPos[s] = Poses[s]->Pos - HRot[s].RotateVector(AnchorOff[s]);
			}
			else HPos[s] += Poses[s]->Pos - A;
		}
	}
	for (int32 s = 0; s < 2; ++s) MaxWristBend[s] = FMath::Max(MaxWristBend[s], WristBend(s == 0));''')
# fists / guard / kit grip
s = sub(s, '''                FPose PR=MakePose(RP,FVector(0,0,1),FVector(0,-1,0),1.12f,1.12f,1.4f);
                FPose PL=MakePose(LP,FVector(0,0,1),FVector(0,1,0),1.12f,1.12f,1.4f);''',
        '''                FPose PR=MakePose(RP,FVector(0,0,1),FVector(0,-1,0),1.12f,1.12f,1.f,bMetaArms?1:0);
                FPose PL=MakePose(LP,FVector(0,0,1),FVector(0,1,0),1.12f,1.12f,1.f,bMetaArms?1:0);''')
s = sub(s, '''                if(Grip){
                    // Fist closed around the handle: thumb towards the tip (+X of the grip), palm onto the shaft (-Y).
                    PR=MakePose(GripR,GripRR.RotateVector(FVector(1,0,0)),GripRR.RotateVector(FVector(0,-1,0)),.84f,.9f,.62f); // wraps a ~4 cm handle
                    PL=GripLR.Equals(FQuat::Identity)?MakePose(GripL,FVector(.25f,.2f,1),FVector(.35f,1,.1f),1.25f,1.25f,1.3f)
                      :MakePose(GripL,GripLR.RotateVector(FVector(1,0,0)),GripLR.RotateVector(FVector(0,1,0)),1.18f,1.18f,1.25f);
                }
                PR=Blend(LowR,PR,CombatPoseWeight);PL=Blend(LowL,PL,CombatPoseWeight);
                bKitGripFrame=Grip||Knife;   // hands glued to the weapon / finisher path do not trail the camera
                SolveFrame(PR,PL,A_Hand,A_Hand);''',
        '''                int32 AncR=A_Hand,AncL=A_Hand;
                if(Grip&&bMetaArms){
                    // Stage 36: the handle lies across the fingers (anchor = the middle of the closed fist), the fingers leave the
                    // wrist along the forearm (auto palm), the curl is calibrated to the handle radius, the thumb wraps over.
                    const bool KnifeHeld=Owner->MeleeKit->GetWeapon()==EDvorKitWeapon::Knife;
                    GripClear=KnifeHeld?KnifeClear:LegClear;const float Gc=KnifeHeld?KnifeCurl:LegCurl;
                    PR=MakePose(GripR,GripRR.RotateVector(FVector(1,0,0)),GripRR.RotateVector(FVector(0,-1,0)),Gc,Gc*1.04f,1.f,1);AncR=A_Grip;
                    if(GripLR.Equals(FQuat::Identity))PL=MakePose(GripL,FVector(.2f,.3f,1),FVector(.35f,1,.1f),.62f,.8f,.55f,1);   // the free hand: a loose half-fist
                    else if(Owner->MeleeKit->IsFinishing())PL=MakePose(GripL,GripLR.RotateVector(FVector(1,0,0)),GripLR.RotateVector(FVector(0,1,0)),1.18f,1.18f,1.f);
                    else if(!Owner->MeleeKit->IsLeftOnShaft())PL=MakePose(GripL,GripLR.RotateVector(FVector(1,0,0)),GripLR.RotateVector(FVector(0,1,0)),.2f,.26f,.15f,1);   // open palm pushing beside the knife
                    else{PL=MakePose(GripL,GripLR.RotateVector(FVector(1,0,0)),GripLR.RotateVector(FVector(0,1,0)),Gc,Gc*1.04f,1.f,1);AncL=A_Grip;}
                }
                else if(Grip){
                    PR=MakePose(GripR,GripRR.RotateVector(FVector(1,0,0)),GripRR.RotateVector(FVector(0,-1,0)),.84f,.9f,.62f);
                    PL=GripLR.Equals(FQuat::Identity)?MakePose(GripL,FVector(.25f,.2f,1),FVector(.35f,1,.1f),1.25f,1.25f,1.3f)
                      :MakePose(GripL,GripLR.RotateVector(FVector(1,0,0)),GripLR.RotateVector(FVector(0,1,0)),1.18f,1.18f,1.25f);
                }
                PR=Blend(LowR,PR,CombatPoseWeight);PL=Blend(LowL,PL,CombatPoseWeight);
                bKitGripFrame=Grip||Knife;   // hands glued to the weapon / finisher path do not trail the camera
                SolveFrame(PR,PL,AncR,AncL);''')
# smoke / beer timelines: the real forearm instead of the assumed elbow
s = sub(s, 'const FPose RHold = MakePose(HoldPos, ThumbSideOf(HoldPalm, HoldPos - ElbowR), HoldPalm, cIM, cRP, cT);',
        'const FPose RHold = MakePose(HoldPos, ThumbSideOf(HoldPalm, HoldPos - ElbowR), HoldPalm, cIM, cRP, cT, bMetaArms ? 2 : 0);')
s = sub(s, 'const FPose RMouth = MakePose(Lips, ThumbSideOf(MouthPalm, Lips - ElbowR), MouthPalm, cIM, cRP, cT);',
        'const FPose RMouth = MakePose(Lips, ThumbSideOf(MouthPalm, Lips - ElbowR), MouthPalm, cIM, cRP, cT, bMetaArms ? 2 : 0);')
s = sub(s, '		return MakePose(MouthPos, A, PalmOf(A, Fist - ElbowR), bIM, bRP, bT);',
        '		return MakePose(MouthPos, A, PalmOf(A, Fist - ElbowR), bIM, bRP, bT, bMetaArms ? 1 : 0);')
io.open(p, 'w', encoding='utf-8', newline='').write(s)

# ------------------------------------------------------------------ DvorMeleeKit
p = SRC + r'\DvorMeleeKit.h'
s = io.open(p, encoding='utf-8').read()
s = sub(s, ' bool IsShoving() const { return MoveId==ShoveMove&&MoveT>=0.f; }',
        ''' bool IsShoving() const { return MoveId==ShoveMove&&MoveT>=0.f; }
 /** Stage 36: the left hand grips the shaft too (leg held across / two-handed swing) - the hands close it around the handle. */
 bool IsLeftOnShaft() const { return bLeftOnShaft; }''')
s = sub(s, ' bool bShoveFired=false,bKnifeHoldUsed=false,bWasInactive=false;', ' bool bShoveFired=false,bKnifeHoldUsed=false,bWasInactive=false;\n mutable bool bLeftOnShaft=false;\n FString RestOverride;')
io.open(p, 'w', encoding='utf-8', newline='').write(s)

p = SRC + r'\DvorMeleeKit.cpp'
s = io.open(p, encoding='utf-8').read()
s = sub(s, ''' // Kitchen knife (Soviet kitchen pack). Longest bounds axis -> +X, handle behind the grip.
 KnifeMesh=MakeMesh(TEXT("KitKnife"),TEXT("/Game/SovietKitchen/Meshes/Objects/Knife03.Knife03"));
 if(UStaticMesh* K=KnifeMesh->GetStaticMesh())
 {''', ''' // Stage 36: the hero's own kitchen knife (SM_DvorKnife: +X tip, +Z spine, origin in the middle of the handle). The moves were
 // keyed for a mesh with the spine on +Y, hence the quarter roll. Fallback: the table knife of the kitchen pack.
 KnifeMesh=MakeMesh(TEXT("KitKnife"),TEXT("/Game/Dvor2007/Weapons/SM_DvorKnife.SM_DvorKnife"));
 if(KnifeMesh->GetStaticMesh())KnifeMesh->SetRelativeRotation(FRotator(0.f,0.f,90.f));
 else if(UStaticMesh* K=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/SovietKitchen/Meshes/Objects/Knife03.Knife03")))
 {
  KnifeMesh->SetStaticMesh(K);''')
s = sub(s, ''' if(W==EDvorKitWeapon::Knife){L=FVector(35,15,-15);R=FRotator(8,-8,-80);}
 else{L=FVector(39,18,-17);R=FRotator(55,4,-14);}''', ''' // Stage 36: the knife points up-left across the view (blade in sight, the flat catches the light), not straight ahead.
 if(W==EDvorKitWeapon::Knife){L=FVector(33,16,-17);R=FRotator(24,-32,-78);}
 else{L=FVector(39,18,-17);R=FRotator(55,4,-14);}
 // review override: dvor.kit.rest "x y z pitch yaw roll" (empty = authored)
 static const auto* Ov=IConsoleManager::Get().FindConsoleVariable(TEXT("dvor.kit.rest"));
 if(Ov&&!Ov->GetString().IsEmpty())
 {
  TArray<FString> T;Ov->GetString().ParseIntoArrayWS(T);
  if(T.Num()>=6){L=FVector(FCString::Atof(*T[0]),FCString::Atof(*T[1]),FCString::Atof(*T[2]));R=FRotator(FCString::Atof(*T[3]),FCString::Atof(*T[4]),FCString::Atof(*T[5]));}
 }''')
s = sub(s, ''' RRot=P.GetRotation();
 RPos=P.TransformPosition(FVector(-1.f,2.6f,-1.6f));''', ''' RRot=P.GetRotation();
 RPos=P.GetLocation();   // stage 36: the grip point itself - the hands put the middle of the fist on it
 bLeftOnShaft=false;''')
s = sub(s, ''' if(Flat&&Weapon==EDvorKitWeapon::ChairLeg){LPos=P.TransformPosition(FVector(24.f,-1.6f,-2.f));LRot=RRot;}       // both hands on the leg, held across
 else if(Flat){LPos=P.TransformPosition(FVector(2.f,-12.f,-3.f));LRot=RRot;}                                       // knife: the free palm pushes beside it
 else if(TwoHands){LPos=P.TransformPosition(FVector(-7.f,-1.6f,-2.f));LRot=RRot;}''',
        ''' if(Flat&&Weapon==EDvorKitWeapon::ChairLeg){LPos=P.TransformPosition(FVector(24.f,0.f,0.f));LRot=RRot;bLeftOnShaft=true;}   // both hands on the leg, held across
 else if(Flat){LPos=P.TransformPosition(FVector(2.f,-12.f,-3.f));LRot=RRot;}                                       // knife: the free palm pushes beside it
 else if(TwoHands){LPos=P.TransformPosition(FVector(-7.5f,0.f,0.f));LRot=RRot;bLeftOnShaft=true;}''')
s = sub(s, '#include "DvorHands.h"\n', '''#include "DvorHands.h"
#include "HAL/IConsoleManager.h"

static TAutoConsoleVariable<FString> CVarKitRest(TEXT("dvor.kit.rest"), TEXT(""), TEXT("Review: rest pose of the held weapon \\"x y z pitch yaw roll\\" (camera space). Empty = authored."));
''')
s = sub(s, ''' Time+=Dt;EnsureSounds();
 if(bHitStop&&FPlatformTime::Seconds()>=HitStopEnd)''', ''' Time+=Dt;EnsureSounds();
 {const FString Ov=CVarKitRest.GetValueOnGameThread();if(Ov!=RestOverride){RestOverride=Ov;BuildMoves();}}   // review override changed: re-key the moves
 if(bHitStop&&FPlatformTime::Seconds()>=HitStopEnd)''')
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('patched')
