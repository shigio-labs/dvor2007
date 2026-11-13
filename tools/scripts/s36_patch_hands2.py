# Stage 36, second pass on the hands:
#  - a handle lies obliquely across the palm (hammer grip ~20 deg, sabre grip of the knife ~50 deg off the knuckle line), so the
#    wrist stays near neutral even when the weapon points almost along the forearm;
#  - finger flexion for a handle is computed per joint from the phalanx lengths (every phalanx tangent to the handle),
#    the anchor is the real axis of that cylinder;
#  - free hands and fists keep the palm direction and take the knuckle line from the forearm.
import io, sys
SRC = r'E:\dvor2007\Dvor2007\Source\Dvor2007'


def sub(s, old, new, n=1):
    c = s.count(old)
    assert c == n, 'expected %d of %r, found %d' % (n, old[:80], c)
    return s.replace(old, new)


p = SRC + r'\DvorHands.h'
s = io.open(p, encoding='utf-8').read()
HEADER_DONE = 'WrapW' in s
if 'MakeGrip(' in io.open(SRC + r'\DvorHands.cpp', encoding='utf-8').read():
    print('already patched'); sys.exit(0)
if not HEADER_DONE:
  s = sub(s, 'float CurlIM = 0.f, CurlRP = 0.f, CurlT = 0.f; uint8 Auto = 0; };',
        '''float CurlIM = 0.f, CurlRP = 0.f, CurlT = 0.f; uint8 Auto = 0;
		/** Wrap: radius (cm) of a handle the four fingers close around (per-joint flexion from the phalanx lengths), WrapW its
		 *  weight; Oblique (deg, Auto 1): how far the handle is turned from the knuckle line toward the fingers. */
		float Wrap = 0.f, WrapW = 0.f, Oblique = 0.f; };''')
  s = sub(s, 'float Mul = 1.f; float Phase = 0.f; float Om = 16.f; FVector OppAxisLocal = FVector::ZeroVector; };',
        'float Mul = 1.f; float Phase = 0.f; float Om = 16.f; FVector OppAxisLocal = FVector::ZeroVector; float LenPrev = 0.f, LenThis = 0.f; };')
  s = sub(s, '''	void CalibrateGrip(float Radius, float& Curl, float& Clear) const;
	float GripClear = 2.4f, KnifeCurl = 1.f, KnifeClear = 2.1f, LegCurl = .9f, LegClear = 2.8f;''',
        '''	FPose MakeGrip(const FVector& Pos, const FVector& Handle, float Radius, float ObliqueDeg, float ThumbCurl = 1.f) const;
	float GripRho[2] = { 2.3f, 2.3f };   // handle radius + half a finger, per hand (anchor A_Grip)''')
io.open(p, 'w', encoding='utf-8', newline='').write(s)

p = SRC + r'\DvorHands.cpp'
s = io.open(p, encoding='utf-8').read()
# finger segment lengths
s = sub(s, '''			if (FN == TEXT("thumb_01"))
			{''', '''			if (D.Group != 2)
			{
				// phalanx lengths for the wrap: the segment before this joint and the one it moves
				const int32 Num = FCString::Atoi(*FN.Right(1));
				const int32 Prev = Num > 1 ? BS(*(FN.LeftChop(1) + FString::FromInt(Num - 1))) : -1;
				FFinger& Fg = Fingers[s].Last();
				Fg.LenThis = Child >= 0 ? float(FVector::Dist(P(Child), P(I))) : 2.3f;
				Fg.LenPrev = Prev >= 0 ? float(FVector::Dist(P(I), P(Prev))) : 4.2f;   // first joint: the palm touches the handle ~2 cm behind it
			}
			if (FN == TEXT("thumb_01"))
			{''')
s = sub(s, '''	CalibrateGrip(1.45f, KnifeCurl, KnifeClear);   // knife handle
	CalibrateGrip(2.15f, LegCurl, LegClear);       // chair leg
	UE_LOG(LogTemp, Display, TEXT("DVOR_HANDS grip calib knife curl=%.2f clear=%.2f leg curl=%.2f clear=%.2f"), KnifeCurl, KnifeClear, LegCurl, LegClear);
''', '')
s = sub(s, '''	P.CurlIM = IM; P.CurlRP = RP; P.CurlT = T; P.Auto = Auto;
	return P;
}''', '''	P.CurlIM = IM; P.CurlRP = RP; P.CurlT = T; P.Auto = Auto;
	return P;
}

UDvorHandsComponent::FPose UDvorHandsComponent::MakeGrip(const FVector& Pos, const FVector& Handle, float Radius, float ObliqueDeg, float ThumbCurl) const
{
	// Pos = a point on the handle axis in the middle of the fist; the palm comes from the forearm when the frame is solved
	FPose P = MakePose(Pos, Handle, FVector(0, -1, 0), .9f, .95f, ThumbCurl, 1);
	P.Wrap = Radius; P.WrapW = 1.f; P.Oblique = ObliqueDeg;
	return P;
}''')
s = sub(s, '''	P.Auto = W > .5f ? B.Auto : A.Auto;
	return P;''', '''	P.Auto = W > .5f ? B.Auto : A.Auto;
	P.WrapW = FMath::Lerp(A.WrapW, B.WrapW, W);
	P.Wrap = (A.WrapW > 0.f && B.WrapW > 0.f) ? FMath::Lerp(A.Wrap, B.Wrap, W) : (B.WrapW > 0.f ? B.Wrap : A.Wrap);
	P.Oblique = W > .5f ? B.Oblique : A.Oblique;
	return P;''')
s = sub(s, '''	case A_Grip:
	{
		// the axis of a handle held in the fist: between the first and second finger joints, GripClear off the palm
		return ((P(BIdx1[s]) + P(BPinky1[s])) * 0.5f + (P(BIdx2[s]) + P(BPinky2[s])) * 0.5f) * 0.5f + N * GripClear;
	}''', '''	case A_Grip:
	{
		// the axis of a handle in the closed fist: it touches the middle of the first phalanges from the palm side
		const FVector Mid = ((P(BIdx1[s]) + P(BPinky1[s])) * 0.5f + (P(BIdx2[s]) + P(BPinky2[s])) * 0.5f) * 0.5f;
		const FVector D1 = ((P(BIdx2[s]) - P(BIdx1[s])).GetSafeNormal() + (P(BPinky2[s]) - P(BPinky1[s])).GetSafeNormal()).GetSafeNormal();
		const FVector Np = (s == 0 ? FVector::CrossProduct(D1, Up) : FVector::CrossProduct(Up, D1)).GetSafeNormal();
		return Mid + Np * GripRho[s];
	}''')
# remove the old calibration function
a = s.index('void UDvorHandsComponent::CalibrateGrip(float Radius, float& Curl, float& Clear) const')
b = s.index('void UDvorHandsComponent::SolveFrame(', a)
s = s[:a] + s[b:]
# finger targets: wrap
s = sub(s, '''			float T = F.Group == 0 ? P.CurlIM : (F.Group == 1 ? P.CurlRP : P.CurlT);
			// MetaHuman arms: the authored fist''', '''			float T = F.Group == 0 ? P.CurlIM : (F.Group == 1 ? P.CurlRP : P.CurlT);
			if (P.WrapW > 0.f && F.Group != 2 && F.LenThis > 0.f)
			{
				// every phalanx tangent to the handle (radius + half a finger): the joint turns by the two half-segments it joins
				const float Rho = P.Wrap + .8f;
				const float Deg = FMath::RadiansToDegrees(FMath::Atan(F.LenPrev * .5f / Rho) + FMath::Atan(F.LenThis * .5f / Rho));
				T = FMath::Lerp(T, Deg / FMath::Max(1.f, F.MaxDeg * F.Mul), P.WrapW);
			}
			// MetaHuman arms: the authored fist''')
s = sub(s, '''				if (Poses[s]->Auto == 1)
				{
					const FVector Fp = (Fo - Ts * (Fo | Ts)).GetSafeNormal();
					if (!Fp.IsNearlyZero()) Pm = s == 0 ? FVector::CrossProduct(Fp, Ts) : FVector::CrossProduct(Ts, Fp);
				}''', '''				if (Poses[s]->Auto == 1)
				{
					// Ts holds the handle axis H. The palm plane contains H and the forearm; in it the fingers lie Oblique degrees
					// off the perpendicular of H toward its tip (hammer ~20, sabre ~50), on the forearm's side.
					const FVector H = Ts;
					const FVector Pp = (Fo - H * (Fo | H)).GetSafeNormal();
					if (!Pp.IsNearlyZero())
					{
						float Sn, Cs; FMath::SinCos(&Sn, &Cs, FMath::DegreesToRadians(Poses[s]->Oblique));
						const FVector Fd = Pp * Cs + H * Sn;
						Ts = H * Cs - Pp * Sn;
						Pm = s == 0 ? FVector::CrossProduct(Fd, Ts) : FVector::CrossProduct(Ts, Fd);
					}
				}''')
s = sub(s, '	const int32 Passes = (R2.Auto || L2.Auto) ? 5 : 3;', '''	const int32 Passes = (R2.Auto || L2.Auto) ? 5 : 3;
	GripRho[0] = R2.Wrap + .8f; GripRho[1] = L2.Wrap + .8f;''')
# fists: palm kept, knuckle line from the forearm
s = sub(s, '''                FPose PR=MakePose(RP,FVector(0,0,1),FVector(0,-1,0),1.12f,1.12f,1.f,bMetaArms?1:0);
                FPose PL=MakePose(LP,FVector(0,0,1),FVector(0,1,0),1.12f,1.12f,1.f,bMetaArms?1:0);''',
        '''                FPose PR=MakePose(RP,FVector(0,0,1),FVector(0,-1,0),1.12f,1.12f,1.f,bMetaArms?2:0);
                FPose PL=MakePose(LP,FVector(0,0,1),FVector(0,1,0),1.12f,1.12f,1.f,bMetaArms?2:0);''')
a = s.index('                if(Grip&&bMetaArms){')
b = s.index('                else if(Grip){', a)
s = s[:a] + '''                if(Grip&&bMetaArms){
                    // Stage 36: the handle lies obliquely across the palm, the fingers wrap it joint by joint, the thumb closes over.
                    const bool KnifeHeld=Owner->MeleeKit->GetWeapon()==EDvorKitWeapon::Knife;
                    const float Rad=KnifeHeld?1.35f:2.1f,Obl=KnifeHeld?48.f:22.f;
                    const FVector Hx=GripRR.RotateVector(FVector(1,0,0));
                    PR=MakeGrip(GripR,Hx,Rad,Obl);AncR=A_Grip;
                    if(GripLR.Equals(FQuat::Identity))PL=MakePose(GripL,FVector(.2f,.3f,1),FVector(-.1f,.9f,-.42f),.6f,.78f,.55f,2);   // the free hand: a loose half-fist, palm inward
                    else if(Owner->MeleeKit->IsFinishing())PL=MakePose(GripL,GripLR.RotateVector(FVector(1,0,0)),GripLR.RotateVector(FVector(0,1,0)),1.18f,1.18f,1.f);
                    else if(!Owner->MeleeKit->IsLeftOnShaft())PL=MakePose(GripL,GripLR.RotateVector(FVector(1,0,0)),GripLR.RotateVector(FVector(0,1,0)),.2f,.26f,.15f,2);   // open palm pushing beside the knife
                    else{PL=MakeGrip(GripL,GripLR.RotateVector(FVector(1,0,0)),Rad,Obl);AncL=A_Grip;}
                }
''' + s[b:]
# bottle calibration: the thumb is no longer part of the fit (it opposes now)
s = sub(s, 'const int32 Tips[] = { BIdx3[s], BMid3[s], BRing2[s], BIdx2[s], BMid2[s], BThumb3[s] };\n\tfloat BestScore = 1e9f;\n\tfor (float Cv = 0.30f',
        'const int32 Tips[] = { BIdx3[s], BMid3[s], BRing2[s], BIdx2[s], BMid2[s] };\n\tfloat BestScore = 1e9f;\n\tfor (float Cv = 0.30f')
io.open(p, 'w', encoding='utf-8', newline='').write(s)

p = SRC + r'\DvorMeleeKit.cpp'
s = io.open(p, encoding='utf-8').read()
s = sub(s, ' else{L=FVector(39,18,-17);R=FRotator(55,4,-14);}\n // review override', ' else{L=FVector(38,19,-19);R=FRotator(70,-8,-14);}   // stage 36: more upright - a club is carried across the forearm, not along it\n // review override')
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('patched')
