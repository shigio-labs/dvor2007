# Stage 30c: overlapping motion for the first-person hands (camera sway, breathing, per-finger curl springs)
import sys
SRC = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'

p = SRC + 'DvorHands.h'
s = open(p, encoding='utf-8').read()
old = "\tstruct FFinger { int32 Bone; float MaxDeg; int32 Group; FVector AxisLocal; float Mul = 1.f; float Phase = 0.f; };"
new = "\tstruct FFinger { int32 Bone; float MaxDeg; int32 Group; FVector AxisLocal; float Mul = 1.f; float Phase = 0.f; float Om = 16.f; };"
assert old in s; s = s.replace(old, new)
old = "\tFVector ShoulderCam[2];\n"
new = """\tFVector ShoulderCam[2];
\t// stage 30c: overlapping motion - the hands trail camera turns and breathe, each finger settles on its own spring
\t// (index leads, pinky trails), so grips close in a wave instead of all joints moving as one rubber piece.
\tvoid UpdateSway(float Dt);
\tfloat SwayWeight(const FPose& R) const;
\tbool IsFreeFist(bool bRight) const;
\tFVector SwayOff = FVector::ZeroVector, SwayVel = FVector::ZeroVector;
\tFQuat PrevCamQ = FQuat::Identity;
\tbool bHavePrevCam = false, bKitGripFrame = false;
\tfloat TickDt = 0.f, LastSolveClock = -1.f;
\tTArray<float> FCurl[2], FCurlV[2];
"""
assert old in s; s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)

p = SRC + 'DvorHands.cpp'
s = open(p, encoding='utf-8').read()
old = "\t\t\tFingers[s].Add({ I, D.Deg, D.Group, AL, Mul, float(Fingers[s].Num()) * 1.37f + s * 0.6f });"
new = """\t\t\tconst float Om = FN.StartsWith(TEXT("index")) ? 19.f : FN.StartsWith(TEXT("middle")) ? 17.f : FN.StartsWith(TEXT("ring")) ? 15.5f : FN.StartsWith(TEXT("pinky")) ? 14.f : 16.f;
\t\t\tFingers[s].Add({ I, D.Deg, D.Group, AL, Mul, float(Fingers[s].Num()) * 1.37f + s * 0.6f, Om });"""
assert old in s, 'fingers add'; s = s.replace(old, new)

a = s.index("\tconst float Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;\n\t// The closed fist is for the free guard hand only")
b = s.index("FVector UDvorHandsComponent::AnchorPoint")
blk = """\tconst float Now = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
\tconst bool FreeFist = IsFreeFist(bRight);
\tfor (int32 i = 0; i < Fingers[s].Num(); ++i)
\t{
\t\tconst FFinger& F = Fingers[s][i];
\t\t// curl from the finger's spring (SolveFrame), falling back to the pose value before the first solve
\t\tconst float C = FCurl[s].IsValidIndex(i) ? FCurl[s][i] : (F.Group == 0 ? P.CurlIM : (F.Group == 1 ? P.CurlRP : P.CurlT));
\t\t// Relaxed hands are never perfectly still: a slow per-finger drift, smaller when the hand grips.
\t\tconst float Relax = 1.f - FMath::Clamp(C, 0.f, 1.f);
\t\tconst float Live = (0.012f + 0.03f * Relax) * FMath::Sin(Now * (0.9f + 0.13f * F.Group) + F.Phase);
\t\tconst float Cc = FMath::Clamp(C * (F.Group == 2 ? 1.f : F.Mul) + Live, -0.05f, 1.3f);
\t\tLoc[F.Bone].SetRotation(RefLocal[F.Bone].GetRotation() * FQuat(F.AxisLocal, FMath::DegreesToRadians(F.MaxDeg * Cc)));
\t}
\tif (FreeFist && !bMetaArms)
\t{
\t\t// Use an authored closed fist (captured on the MakeHuman bone frames); procedural bottle/smoking curls remain independent.
\t\tfor (const auto& F : DvorFistBones) { if (F.Name[FCString::Strlen(F.Name) - 1] != (bRight ? TEXT('r') : TEXT('l'))) continue; const int32 Index = Arms->GetBoneIndex(F.Name); if (Index >= 0) Loc[Index].SetRotation(FQuat::Slerp(Loc[Index].GetRotation(), F.Rotation, CombatPoseWeight)); }
\t}
}

bool UDvorHandsComponent::IsFreeFist(bool bRight) const
{
\t// The closed fist is for the free guard hand only: a hand holding the chair leg / knife wraps the handle
\t// with the procedural curls instead of digging the fingers into the palm.
\tconst ADvorCharacter* KitOwner = Cast<ADvorCharacter>(GetOwner());
\tconst bool KitGrip = bRight && KitOwner && KitOwner->MeleeKit && KitOwner->MeleeKit->IsArmed();
\treturn Act == 0 && !bStoryPose && !bWeaponPose && CombatPoseWeight > .01f && !KitGrip;
}

float UDvorHandsComponent::SwayWeight(const FPose& R) const
{
\t// Contacts fixed to the face (cigarette filter on the lips, bottle mouth) and hands glued to the melee kit grip do not trail.
\tif (bKitGripFrame) return 0.f;
\tfloat W = 1.f;
\tif (Act == 1) W = FMath::Clamp((FVector::Dist(R.Pos, Lips) - 6.f) / 12.f, 0.f, 1.f);
\telse if (Act == 2) W = FMath::Clamp((FVector::Dist(R.Pos, FVector(12.5f, 0.f, -7.f)) - 6.f) / 12.f, 0.f, 1.f);
\treturn bStoryPose ? W * 0.5f : W;
}

void UDvorHandsComponent::UpdateSway(float Dt)
{
\tconst FQuat Q = GetComponentQuat();
\tFVector Target(0.f, 0.f, 0.16f * FMath::Sin(Clock * 1.7f));   // slow breathing
\tif (bHavePrevCam && Dt > 1e-4f)
\t{
\t\t// where the current view direction lies in the previous camera frame: +Y turned right, +Z turned up
\t\tconst FVector F = PrevCamQ.UnrotateVector(Q.GetForwardVector());
\t\tconst float YawRate = FMath::Atan2(F.Y, F.X) / Dt, PitchRate = FMath::Atan2(F.Z, F.X) / Dt;
\t\tTarget += FVector(0.f, -YawRate * 0.55f, -PitchRate * 0.45f).GetClampedToMaxSize(2.6f);
\t}
\tPrevCamQ = Q; bHavePrevCam = true;
\tconst float Om = 11.f, H = FMath::Min(Dt, 1.f / 30.f);
\tSwayVel += (Om * Om * (Target - SwayOff) - 2.f * Om * SwayVel) * H;
\tSwayOff += SwayVel * H;
}

"""
s = s[:a] + blk + s[b:]

old = """\tconst FPose* Poses[2] = { &R, &L };
\tconst int32 Anch[2] = { AnchorR, AnchorL };"""
new = """\t// overlapping motion: trail camera turns, breathe, and let each finger settle on its spring
\tconst float SW = SwayWeight(R);
\tFPose R2 = R, L2 = L;
\tR2.Pos += SwayOff * SW; L2.Pos += SwayOff * SW;
\tconst bool bSnap = LastSolveClock < 0.f || Clock - LastSolveClock > 0.25f;   // arms were hidden: start settled
\tLastSolveClock = Clock;
\tconst float H = FMath::Min(TickDt, 1.f / 30.f);
\tfor (int32 s = 0; s < 2; ++s)
\t{
\t\tconst FPose& P = s == 0 ? R2 : L2;
\t\tconst bool Fist = bMetaArms && IsFreeFist(s == 0);
\t\tFCurl[s].SetNum(Fingers[s].Num()); FCurlV[s].SetNum(Fingers[s].Num());
\t\tfor (int32 i = 0; i < Fingers[s].Num(); ++i)
\t\t{
\t\t\tconst FFinger& F = Fingers[s][i];
\t\t\tfloat T = F.Group == 0 ? P.CurlIM : (F.Group == 1 ? P.CurlRP : P.CurlT);
\t\t\t// MetaHuman arms: the authored fist (DvorFistPose.h) was captured on the MakeHuman bone frames, so their guard fist is procedural.
\t\t\tif (Fist && F.Group != 2) T = FMath::Lerp(T, F.Group == 0 ? 1.15f : 1.22f, CombatPoseWeight);
\t\t\tif (bSnap) { FCurl[s][i] = T; FCurlV[s][i] = 0.f; continue; }
\t\t\tFCurlV[s][i] += (F.Om * F.Om * (T - FCurl[s][i]) - 2.f * 0.78f * F.Om * FCurlV[s][i]) * H;
\t\t\tFCurl[s][i] += FCurlV[s][i] * H;
\t\t}
\t}
\tconst FPose* Poses[2] = { &R2, &L2 };
\tconst int32 Anch[2] = { AnchorR, AnchorL };"""
assert old in s, 'poses'; s = s.replace(old, new)
old = """\t\tPlaceArm(true, HPos[0], HRot[0], R, Loc);
\t\tPlaceArm(false, HPos[1], HRot[1], L, Loc);"""
new = """\t\tPlaceArm(true, HPos[0], HRot[0], R2, Loc);
\t\tPlaceArm(false, HPos[1], HRot[1], L2, Loc);"""
assert old in s, 'placearm'; s = s.replace(old, new)
old = "\tif (bStoryPose) StoryHandTargetError = FVector::Dist(R.Pos, CamPose[BHand[0]].GetLocation());"
new = "\tif (bStoryPose) StoryHandTargetError = FVector::Dist(R2.Pos, CamPose[BHand[0]].GetLocation());"
assert old in s, 'story err'; s = s.replace(old, new)
old = """\tSuper::TickComponent(DeltaTime, TickType, ThisTickFunction);
\tClock += DeltaTime;"""
new = """\tSuper::TickComponent(DeltaTime, TickType, ThisTickFunction);
\tClock += DeltaTime;
\tTickDt = DeltaTime;
\tUpdateSway(DeltaTime);
\tbKitGripFrame = false;"""
assert old in s, 'tick'; s = s.replace(old, new)
old = """                PR=Blend(LowR,PR,CombatPoseWeight);PL=Blend(LowL,PL,CombatPoseWeight);
                SolveFrame(PR,PL,A_Hand,A_Hand);"""
new = """                PR=Blend(LowR,PR,CombatPoseWeight);PL=Blend(LowL,PL,CombatPoseWeight);
                bKitGripFrame=Grip||Knife;   // hands glued to the weapon / finisher path do not trail the camera
                SolveFrame(PR,PL,A_Hand,A_Hand);"""
assert old in s, 'combat'; s = s.replace(old, new)
open(p, 'w', encoding='utf-8').write(s)
print('patched')
