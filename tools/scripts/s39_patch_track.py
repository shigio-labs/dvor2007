# Stage 39: (1) strides are counted by the swing of the left toe along the way the clip travels (the toe height alone split
# one stance in two), (2) the test drive follows a closed track of way points, (3) the parade runs a rectangle circuit.
import io


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:80], s.count(old))
    return s.replace(old, new)


P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorLoco.cpp'
s = io.open(P, encoding='utf-8').read()
a = s.index('\t\t// strides: landings of the left foot')
b = s.index('\t\tfloat H = 0.f;\n\t\tfor (const FVector& V : K.Hips) H += V.Z;')
s = s[:a] + '''\t\t// strides: in place the left toe goes back while it stands and forward while it swings, once per stride. Count the
\t\t// swings along the way the clip travels (with a dead band, over the loop twice so the start state is settled) and take
\t\t// the moment the toe is furthest ahead - the landing - as the start of the stride.
\t\tconst FVector2D Way = C.Speed > 1.f ? C.Vel / C.Speed : FVector2D(0.f, 1.f);
\t\tTArray<float> S;
\t\tS.SetNum(N);
\t\tfloat Lo = 1e9f, Hi = -1e9f;
\t\tfor (int32 i = 0; i < N; ++i) { S[i] = K.ToeL[i].X * Way.X + K.ToeL[i].Y * Way.Y; Lo = FMath::Min(Lo, S[i]); Hi = FMath::Max(Hi, S[i]); }
\t\tconst float Mid = (Lo + Hi) * .5f, Band = (Hi - Lo) * .2f;
\t\tint32 State = 0, Swings = 0, Best = INDEX_NONE, FirstLanding = INDEX_NONE;
\t\tfor (int32 Pass = 0; Pass < 2; ++Pass)
\t\t\tfor (int32 i = 0; i < N; ++i)
\t\t\t{
\t\t\t\tif (S[i] > Mid + Band)
\t\t\t\t{
\t\t\t\t\tif (State != 1) { State = 1; Best = i; if (Pass == 1) ++Swings; }
\t\t\t\t\telse if (Best != INDEX_NONE && S[i] > S[Best]) Best = i;
\t\t\t\t}
\t\t\t\telse if (S[i] < Mid - Band)
\t\t\t\t{
\t\t\t\t\tif (State == 1 && Pass == 1 && FirstLanding == INDEX_NONE && Best != INDEX_NONE) FirstLanding = Best;
\t\t\t\t\tState = -1;
\t\t\t\t}
\t\t\t}
\t\tC.Cycles = FMath::Max(1, Swings);
\t\tC.Period = C.Length / C.Cycles;
\t\tC.Start = FirstLanding != INDEX_NONE ? FMath::Fmod(FirstLanding * Dt, C.Period) : 0.f;
''' + s[b:]
io.open(P, 'w', encoding='utf-8', newline='').write(s)

P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorEnemy.h'
s = io.open(P, encoding='utf-8').read()
s = sub(s, ''' /** Test drive: back and forth between two points at a fixed speed, the body turned by FaceOffset from the way it goes
  *  (0 runs forward, 90 steps sideways, 180 backs away). No fighting meanwhile. */
 void Drive(const FVector& A,const FVector& B,float Speed,float FaceOffsetDeg);''', ''' /** Test drive: round a closed track of way points at a fixed speed, the body turned by FaceOffset from the way it goes
  *  (0 runs forward, 90 steps sideways, 180 backs away). No fighting meanwhile. */
 void Drive(const TArray<FVector>& Track,int32 First,float Speed,float FaceOffsetDeg);''')
s = sub(s, ''' bool bDrive=false,bDriveToB=true,bToeValid=false,bLocoFrame=false;
 FVector DriveA=FVector::ZeroVector,DriveB=FVector::ZeroVector,ToePrev[2]={FVector::ZeroVector,FVector::ZeroVector};''',
        ''' bool bDrive=false,bToeValid=false,bLocoFrame=false;
 TArray<FVector> DriveTrack;int32 DriveIdx=0;
 FVector ToePrev[2]={FVector::ZeroVector,FVector::ZeroVector};''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)

P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorEnemy.cpp'
s = io.open(P, encoding='utf-8').read()
s = sub(s, '''void ADvorEnemy::Drive(const FVector& A,const FVector& B,float Speed,float FaceOffsetDeg)
{
 BreakHold();Action=EAction::None;AttackT=-1;StaggerT=0;Alert=false;HeldBottle->SetVisibility(false);
 bDrive=true;bDriveToB=true;DriveA=A;DriveB=B;DriveSpeed=Speed;DriveFace=FaceOffsetDeg;
}''', '''void ADvorEnemy::Drive(const TArray<FVector>& Track,int32 First,float Speed,float FaceOffsetDeg)
{
 BreakHold();Action=EAction::None;AttackT=-1;StaggerT=0;Alert=false;HeldBottle->SetVisibility(false);
 bDrive=Track.Num()>1;DriveTrack=Track;DriveIdx=Track.Num()>0?FMath::Abs(First)%Track.Num():0;DriveSpeed=Speed;DriveFace=FaceOffsetDeg;
}''')
s = sub(s, ''' FVector To=(bDriveToB?DriveB:DriveA)-GetActorLocation();To.Z=0.f;
 if(To.Size()<70.f){bDriveToB=!bDriveToB;To=(bDriveToB?DriveB:DriveA)-GetActorLocation();To.Z=0.f;}''',
        ''' if(DriveTrack.Num()<2){bDrive=false;return;}
 FVector To=DriveTrack[DriveIdx]-GetActorLocation();To.Z=0.f;
 if(To.Size()<80.f){DriveIdx=(DriveIdx+1)%DriveTrack.Num();To=DriveTrack[DriveIdx]-GetActorLocation();To.Z=0.f;}''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)

P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorDebug.cpp'
s = io.open(P, encoding='utf-8').read()
a = s.index('// dvor.anim.parade <speed> [face offset] [lane length] [depth]')
b = s.index('// dvor.anim.report [reset]')
s = s[:a] + r'''// dvor.anim.parade <speed> [face offset] [length] [depth] [width]: one furry of every species runs a rectangle circuit in
// front of the hero at a fixed speed: the near lane crosses his view from left to right at Depth, the far lane comes back
// at Depth + Width (face offset 0 runs forward, 90 steps sideways, 180 backs away). Called again it only changes the speed
// and the offset of the same line. No fighting meanwhile; the foot-slide meters start from zero.
static FAutoConsoleCommandWithWorldAndArgs GAnimParade(TEXT("dvor.anim.parade"), TEXT("dvor.anim.parade <speed cm/s> [face offset deg] [length cm] [depth cm] [width cm]: every species runs a circuit across the view (animation review)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)
	{
		ADvorCharacter* P = W ? Cast<ADvorCharacter>(UGameplayStatics::GetPlayerPawn(W, 0)) : nullptr;
		if (!P) return;
		const float Speed = Args.Num() > 0 ? FCString::Atof(*Args[0]) : 330.f, Face = Args.Num() > 1 ? FCString::Atof(*Args[1]) : 0.f;
		const float Len = Args.Num() > 2 ? FCString::Atof(*Args[2]) : 1400.f, Depth = Args.Num() > 3 ? FCString::Atof(*Args[3]) : 310.f;
		const float Width = Args.Num() > 4 ? FCString::Atof(*Args[4]) : 280.f;
		TArray<ADvorEnemy*> Line;
		for (TActorIterator<ADvorEnemy> It(W); It; ++It) if (It->ActorHasTag(TEXT("DvorParade")) && !It->IsDown()) Line.Add(*It);
		const bool bNew = Line.Num() == 0;
		if (bNew)
		{
			UDvorHordeDirector* H = P->FindComponentByClass<UDvorHordeDirector>();
			if (!H) { UE_LOG(LogTemp, Warning, TEXT("DVOR_ANIM parade: no horde director on the hero")); return; }
			if (H->IsActive()) H->End(true);
			static const TCHAR* Keys[] = { TEXT("fox"), TEXT("hare"), TEXT("hyena"), TEXT("raccoon"), TEXT("cat"), TEXT("skunk"), TEXT("bear") };
			for (const TCHAR* K : Keys)
			{
				const FVector At = P->GetActorLocation() + FVector(0, 0, 400.f + 200.f * Line.Num());
				if (ADvorEnemy* E = H->SpawnNow(K, &At)) { E->Tags.AddUnique(TEXT("DvorParade")); Line.Add(E); }
			}
		}
		const FRotator Yaw(0.f, P->GetControlRotation().Yaw, 0.f);
		const FVector F = Yaw.Vector(), R = FRotationMatrix(Yaw).GetScaledAxis(EAxis::Y), O = P->GetActorLocation();
		TArray<FVector> Track;
		Track.Add(O + F * Depth - R * Len * .5f);
		Track.Add(O + F * Depth + R * Len * .5f);
		Track.Add(O + F * (Depth + Width) + R * Len * .5f);
		Track.Add(O + F * (Depth + Width) - R * Len * .5f);
		const float Around = 2.f * (Len + Width);
		for (int32 i = 0; i < Line.Num(); ++i)
		{
			if (bNew)
			{
				// spread along the circuit: find the side this one starts on
				float D = Around * i / FMath::Max(1, Line.Num());
				int32 Side = 0;
				for (; Side < 4; ++Side)
				{
					const float L = FVector::Dist(Track[Side], Track[(Side + 1) % 4]);
					if (D <= L) break;
					D -= L;
				}
				Side = FMath::Min(Side, 3);
				const FVector Dir = (Track[(Side + 1) % 4] - Track[Side]).GetSafeNormal();
				Line[i]->RelocateForTest(Track[Side] + Dir * D);
				Line[i]->SetActorRotation(Dir.Rotation());
				Line[i]->Drive(Track, Side + 1, Speed, Face);
			}
			else Line[i]->Drive(Track, Line[i]->GetDriveIndex(), Speed, Face);
			Line[i]->ResetSlide();
		}
		UE_LOG(LogTemp, Display, TEXT("DVOR_ANIM parade n=%d speed=%.0f face=%.0f len=%.0f depth=%.0f width=%.0f new=%d"), Line.Num(), Speed, Face, Len, Depth, Width, bNew ? 1 : 0);
	}));

''' + s[b:]
io.open(P, 'w', encoding='utf-8', newline='').write(s)

P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorEnemy.h'
s = io.open(P, encoding='utf-8').read()
s = sub(s, ' bool IsDriven() const { return bDrive; }', ' bool IsDriven() const { return bDrive; }\n int32 GetDriveIndex() const { return DriveIdx; }')
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('track patched')
