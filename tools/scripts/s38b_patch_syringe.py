# Stage 38b, source patch (run once): the doctor holds the syringe in his paw.
# The author: "он укол держит очень криво". The syringe and the vial were hung at fixed offsets from the WRIST joint in the
# puppet's own axes (12 cm ahead, 7 up), whatever the paw was doing, so the syringe floated beside the paw. Now:
#  - the paw's own frame is taken from the skeleton (its long line = the forearm's line of the reference pose, its palm =
#    the side that looks down there);
#  - the right paw is turned on purpose: it points up while the doctor shows the syringe, at the hero's neck when he brings
#    it, and shows the hero its back (the rig has no fingers to close: a paw seen from the back with a syringe coming out of
#    it past the finger tips reads as a grip);
#  - the syringe lies along the palm, the needle past the finger tips; the vial stands on the left palm and goes into the
#    pocket when the doctor is done with it (it used to hang at the hip by the wrist).
import sys
sys.path.insert(0, 'D:/dvor2007_work/scripts')
from s37b_patch import sub

sub('DvorPrologue.h', [
    ('  FVector SmL=FVector::ZeroVector,SmR=FVector::ZeroVector,SmLook=FVector::ZeroVector; bool bSm=false,bWalking=false; };\n',
     '  FVector SmL=FVector::ZeroVector,SmR=FVector::ZeroVector,SmLook=FVector::ZeroVector; bool bSm=false,bWalking=false;\n'
     '  // stage 38b: the paws in the hand bones\' own frames (0 left, 1 right) and where the scene points them now\n'
     '  FVector PawAxis[2]={FVector::ForwardVector,FVector::ForwardVector},PawPalm[2]={FVector::UpVector,FVector::UpVector};\n'
     '  FVector SmAim[2]={FVector::ZeroVector,FVector::ZeroVector},SmPalm[2]={FVector::ZeroVector,FVector::ZeroVector}; bool bPaw=false; };\n'),
    (' float ChairFacingError=0.f;\n',
     ' float ChairFacingError=0.f;\n'
     ' // stage 38b (autotest): the syringe in the doctor\'s paw - how far its middle is from the wrist joint (cm), how far the\n'
     ' // point of the needle is from the hero\'s neck (cm) and how far off it the needle points (degrees); -1 = no syringe\n'
     ' float SyringeGrip=-1.f,NeedleNeck=-1.f,NeedleAim=-1.f,SyringeOffPaw=-1.f;\n'),
])
sub('DvorPrologue.cpp', [
    # cvars + the paw frame helper
    (' // the cat with the consent form: how long it walks and where it stops, from the chair along the hero\'s look / to his right\n',
     ' // stage 38b: the syringe in the doctor\'s paw (fitted in the game; the paw of a generated rig has no finger bones)\n'
     ' static TAutoConsoleVariable<float> CvSyrAlong(TEXT("dvor.syringe.along"),15.f,TEXT("Captive doctor: the middle of the syringe, cm from the wrist along the paw"));\n'
     ' static TAutoConsoleVariable<float> CvSyrOut(TEXT("dvor.syringe.out"),4.f,TEXT("Captive doctor: the syringe off the line of the paw toward the palm, cm"));\n'
     ' static TAutoConsoleVariable<float> CvSyrSide(TEXT("dvor.syringe.side"),0.f,TEXT("Captive doctor: the syringe across the palm, cm"));\n'
     ' static TAutoConsoleVariable<float> CvSyrPalm(TEXT("dvor.syringe.palm"),1.f,TEXT("Captive doctor: which side of the paw is the palm (1 = the side that looks down in the reference pose, -1 = the other)"));\n'
     ' static TAutoConsoleVariable<float> CvSyrRoll(TEXT("dvor.syringe.roll"),0.f,TEXT("Captive doctor: extra turn of the right paw about its own line, degrees"));\n'
     ' static TAutoConsoleVariable<float> CvVialAlong(TEXT("dvor.syringe.vialalong"),11.f,TEXT("Captive doctor: the vial, cm from the left wrist along the paw"));\n'
     ' static TAutoConsoleVariable<float> CvVialOut(TEXT("dvor.syringe.vialout"),6.f,TEXT("Captive doctor: the middle of the vial above the left palm, cm"));\n'
     ' // The paw in the hand bone\'s own frame: its long line is the forearm\'s line of the reference pose, its palm the side\n'
     ' // that looks down there (arms spread, palms to the floor).\n'
     ' bool PawFrame(const USkeletalMeshComponent* M,bool bRight,FVector& Axis,FVector& Palm)\n'
     ' {\n'
     '  const USkeletalMesh* SM=M?M->GetSkeletalMeshAsset():nullptr;if(!SM)return false;\n'
     '  const FReferenceSkeleton& RS=SM->GetRefSkeleton();\n'
     '  const int32 H=RS.FindBoneIndex(bRight?TEXT("RightHand"):TEXT("LeftHand")),A=RS.FindBoneIndex(bRight?TEXT("RightForeArm"):TEXT("LeftForeArm"));\n'
     '  if(H==INDEX_NONE||A==INDEX_NONE)return false;\n'
     '  auto Ref=[&RS](int32 I){FTransform T=FTransform::Identity;for(;I!=INDEX_NONE;I=RS.GetParentIndex(I))T=T*RS.GetRefBonePose()[I];return T;};\n'
     '  const FTransform HT=Ref(H),AT=Ref(A);\n'
     '  const FVector Along=(HT.GetLocation()-AT.GetLocation()).GetSafeNormal();\n'
     '  const FVector Down=(FVector(0,0,-1)-Along*(FVector(0,0,-1)|Along)).GetSafeNormal();\n'
     '  if(Along.IsNearlyZero()||Down.IsNearlyZero())return false;\n'
     '  Axis=HT.GetRotation().UnrotateVector(Along).GetSafeNormal();Palm=HT.GetRotation().UnrotateVector(Down).GetSafeNormal();\n'
     '  return true;\n'
     ' }\n'
     ' // the cat with the consent form: how long it walks and where it stops, from the chair along the hero\'s look / to his right\n'),
    # measure the paws when the puppets are staged
    ('  if(auto* B=Cast<UDvorBlendAnim>(M->GetAnimInstance()))B->ClearHandGoals();\n  Puppets.Add(Pp);\n',
     '  if(auto* B=Cast<UDvorBlendAnim>(M->GetAnimInstance()))B->ClearHandGoals();\n'
     '  Pp.bPaw=PawFrame(M,false,Pp.PawAxis[0],Pp.PawPalm[0])&&PawFrame(M,true,Pp.PawAxis[1],Pp.PawPalm[1]);\n'
     '  if(Pp.Species==TEXT("raccoon"))UE_LOG(LogTemp,Display,TEXT("DVOR_CAPTIVE paw raccoon ok=%d axisR=%s palmR=%s axisL=%s palmL=%s"),Pp.bPaw?1:0,\n'
     '   *Pp.PawAxis[1].ToCompactString(),*Pp.PawPalm[1].ToCompactString(),*Pp.PawAxis[0].ToCompactString(),*Pp.PawPalm[0].ToCompactString());\n'
     '  Puppets.Add(Pp);\n'),
    # the hand goals: the doctor's paws are turned on purpose
    ('  B->SetHandGoal(0,X.InverseTransformPosition(Pp.SmL),1.f,&CPL);\n'
     '  B->SetHandGoal(1,X.InverseTransformPosition(Pp.SmR),1.f,&CPR);\n',
     '  FQuat PawQ[2];const FQuat* PawRot[2]={nullptr,nullptr};\n'
     '  const float PalmSign=CvSyrPalm.GetValueOnGameThread()<0.f?-1.f:1.f;\n'
     '  if(Raccoon&&Pp.bPaw)\n'
     '  {\n'
     '   // stage 38b: where the paws point (Aim) and where their palms look (Palm), in the world.\n'
     '   //  right: upright while he draws the serum and shows the syringe, its back to the hero; up and ahead while he walks\n'
     '   //         in; at the neck, palm down, when the needle comes;\n'
     '   //  left:  palm up under the vial; then down at the hip; then forward to steady the shoulder.\n'
     '   FVector Aim[2],Palm[2];\n'
     '   Aim[1]=Up*.95f+F*.28f-R*.06f;Palm[1]=-F*.55f-R*.83f;\n'
     '   Aim[0]=F*.62f+R*.72f+Up*.18f;Palm[0]=Up;\n'
     '   if(RT>11.f){Aim[0]=-Up*.9f+F*.35f;Palm[0]=R;}\n'
     '   if(RT>19.f){Aim[1]=Up*.72f+F*.68f;Palm[1]=-R*.9f-F*.3f;}\n'
     '   if(RT>19.f+NeedleWalk)\n'
     '   {\n'
     '    const float N=Ease((RT-19.f-NeedleWalk)/(NeedleSeconds-NeedleWalk-.5f));\n'
     '    const FVector ToNeck=(Neck-Pp.SmR).GetSafeNormal();\n'
     '    Aim[1]=FMath::Lerp(Aim[1],ToNeck,FMath::Min(1.f,N*1.6f));Palm[1]=FMath::Lerp(Palm[1],-Up*.92f-R*.3f,FMath::Min(1.f,N*1.6f));\n'
     '    Aim[0]=FMath::Lerp(Aim[0],F*.9f-Up*.25f,N*.6f);Palm[0]=FMath::Lerp(Palm[0],-Up,N*.6f);\n'
     '   }\n'
     '   for(int32 S=0;S<2;++S)\n'
     '   {\n'
     '    if(Pp.SmAim[S].IsNearlyZero()){Pp.SmAim[S]=Aim[S].GetSafeNormal();Pp.SmPalm[S]=Palm[S].GetSafeNormal();}\n'
     '    Pp.SmAim[S]=FMath::VInterpTo(Pp.SmAim[S],Aim[S].GetSafeNormal(),Dt,5.f).GetSafeNormal();\n'
     '    Pp.SmPalm[S]=FMath::VInterpTo(Pp.SmPalm[S],Palm[S].GetSafeNormal(),Dt,5.f).GetSafeNormal();\n'
     '    const FVector AimC=X.GetRotation().UnrotateVector(Pp.SmAim[S]).GetSafeNormal(),PalmC=X.GetRotation().UnrotateVector(Pp.SmPalm[S]).GetSafeNormal();\n'
     '    PawQ[S]=FRotationMatrix::MakeFromXZ(AimC,PalmC).ToQuat()*FRotationMatrix::MakeFromXZ(Pp.PawAxis[S],Pp.PawPalm[S]*PalmSign).ToQuat().Inverse();\n'
     '    if(S==1)PawQ[S]=FQuat(AimC,FMath::DegreesToRadians(CvSyrRoll.GetValueOnGameThread()))*PawQ[S];\n'
     '    PawQ[S].Normalize();PawRot[S]=&PawQ[S];\n'
     '   }\n'
     '  }\n'
     '  B->SetHandGoal(0,X.InverseTransformPosition(Pp.SmL),1.f,&CPL,PawRot[0]);\n'
     '  B->SetHandGoal(1,X.InverseTransformPosition(Pp.SmR),1.f,&CPR,PawRot[1]);\n'),
    # the props sit in the paws
    ('   const FQuat PropQ=FRotationMatrix::MakeFromXZ(F,FVector::UpVector).ToQuat();\n'
     '   if(Syringe.IsValid())Syringe->SetActorLocationAndRotation(M->GetSocketLocation(TEXT("RightHand"))+F*12.f+R*2.f+FVector(0,0,7),PropQ*FQuat(FVector::RightVector,FMath::DegreesToRadians(RT>19.f+NeedleWalk?-70.f:-18.f)));\n'
     '   if(Vial.IsValid())Vial->SetActorLocationAndRotation(M->GetSocketLocation(TEXT("LeftHand"))+F*3.f+FVector(0,0,3),PropQ);\n',
     '   // stage 38b: the syringe lies along the right palm, the needle past the finger tips, its scale to whoever sees the\n'
     '   // palm; the vial stands on the left palm until he is done with it, then it is in his pocket.\n'
     '   const FTransform HR=M->GetSocketTransform(TEXT("RightHand")),HL=M->GetSocketTransform(TEXT("LeftHand"));\n'
     '   const FVector AxR=HR.GetRotation().RotateVector(Pp.PawAxis[1]).GetSafeNormal(),PaR=HR.GetRotation().RotateVector(Pp.PawPalm[1]*PalmSign).GetSafeNormal();\n'
     '   const FVector AxL=HL.GetRotation().RotateVector(Pp.PawAxis[0]).GetSafeNormal(),PaL=HL.GetRotation().RotateVector(Pp.PawPalm[0]*PalmSign).GetSafeNormal();\n'
     '   if(Syringe.IsValid())\n'
     '   {\n'
     '    const FVector At=HR.GetLocation()+AxR*CvSyrAlong.GetValueOnGameThread()+PaR*CvSyrOut.GetValueOnGameThread()+FVector::CrossProduct(PaR,AxR)*CvSyrSide.GetValueOnGameThread();\n'
     '    Syringe->SetActorLocationAndRotation(At,FRotationMatrix::MakeFromZX(AxR,PaR).ToQuat());\n'
     '    const FVector Tip=At+AxR*8.f;\n'
     '    SyringeGrip=float(FVector::Dist(At,HR.GetLocation()));NeedleNeck=float(FVector::Dist(Tip,Neck));\n'
     '    NeedleAim=FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(float(AxR|(Neck-Tip).GetSafeNormal()),-1.f,1.f)));\n'
     '    // how far the syringe is from the line of the paw (it must lie on the paw, not beside it)\n'
     '    SyringeOffPaw=float(FVector::Dist(At,HR.GetLocation()+AxR*((At-HR.GetLocation())|AxR)));\n'
     '   }\n'
     '   if(Vial.IsValid())\n'
     '   {\n'
     '    const bool bInPaw=!Captive||RT<11.7f;\n'
     '    Vial->SetActorHiddenInGame(!bInPaw);\n'
     '    if(bInPaw)Vial->SetActorLocationAndRotation(HL.GetLocation()+AxL*CvVialAlong.GetValueOnGameThread()+PaL*CvVialOut.GetValueOnGameThread(),FRotationMatrix::MakeFromZX(PaL,AxL).ToQuat());\n'
     '   }\n'),
    (' Syringe=Make(true);Vial=Make(false);\n',
     ' Syringe=Make(true);Vial=Make(false);\n'
     ' if(Syringe.IsValid())Syringe->Tags.Add(TEXT("DvorCaptiveSyringe"));\n'
     ' SyringeGrip=NeedleNeck=NeedleAim=SyringeOffPaw=-1.f;\n'),
])
sub('DvorAutoPilot.cpp', [
    # the report camera can look at a tagged actor: X = "@Tag [FOV]", A B C = the offset of the camera from it
    ('  TArray<FString> T;X.X.ParseIntoArrayWS(T);\n'
     '  const FVector Pos(X.A,X.B,X.C);\n'
     '  const FVector At=T.Num()>2?FVector(FCString::Atof(*T[0]),FCString::Atof(*T[1]),FCString::Atof(*T[2])):P->GetActorLocation();\n'
     '  auto* A=W->SpawnActor<ACameraActor>(Pos,(At-Pos).Rotation());\n'
     '  A->GetCameraComponent()->SetFieldOfView(T.Num()>3?FCString::Atof(*T[3]):60.f);A->GetCameraComponent()->bConstrainAspectRatio=false;\n',
     '  // stage 38b: X = "@Tag [FOV]" looks at the first actor with that tag; A, B, C are then the offset of the camera from it\n'
     '  TArray<FString> T;X.X.ParseIntoArrayWS(T);\n'
     '  FVector Pos(X.A,X.B,X.C);\n'
     '  FVector At=T.Num()>2?FVector(FCString::Atof(*T[0]),FCString::Atof(*T[1]),FCString::Atof(*T[2])):P->GetActorLocation();\n'
     '  float CamFov=T.Num()>3?FCString::Atof(*T[3]):60.f;\n'
     '  if(T.Num()>0&&T[0].StartsWith(TEXT("@")))\n'
     '  {\n'
     '   const FName Tag(*T[0].RightChop(1));\n'
     '   for(TActorIterator<AActor> It(W);It;++It)if(It->ActorHasTag(Tag)){At=It->GetActorLocation();break;}\n'
     '   Pos=At+FVector(X.A,X.B,X.C);CamFov=T.Num()>1?FCString::Atof(*T[1]):60.f;\n'
     '  }\n'
     '  auto* A=W->SpawnActor<ACameraActor>(Pos,(At-Pos).Rotation());\n'
     '  A->GetCameraComponent()->SetFieldOfView(CamFov);A->GetCameraComponent()->bConstrainAspectRatio=false;\n'),
    ('   else if(K==TEXT("s38_sheet_cm")||K==TEXT("s38_sheet_off"))\n',
     '   else if(K==TEXT("s38_syringe_grip"))N=S?S->SyringeGrip:-1;else if(K==TEXT("s38_syringe_off"))N=S?S->SyringeOffPaw:-1;\n'
     '   else if(K==TEXT("s38_needle_neck"))N=S?S->NeedleNeck:-1;else if(K==TEXT("s38_needle_aim"))N=S?S->NeedleAim:-1;\n'
     '   else if(K==TEXT("s38_raccoon_t"))N=S?S->GetRaccoonT():-1;\n'
     '   else if(K==TEXT("s38_fin_prompt"))N=P->MeleeKit?P->MeleeKit->FinisherPrompt():-1;\n'
     '   else if(K==TEXT("s38_fin_hp"))N=P->MeleeKit?P->MeleeKit->FrontEnemyHealth():-1;\n'
     '   else if(K==TEXT("s38_sheet_cm")||K==TEXT("s38_sheet_off"))\n'),
])
sub('DvorPrologue.h', [
    (' float GetChairFacing() const { return ChairFacing; }\n',
     ' float GetChairFacing() const { return ChairFacing; }\n'
     ' float GetRaccoonT() const { return RaccoonT; }     // stage 38b (autotest): the doctor\'s own clock\n'),
])
