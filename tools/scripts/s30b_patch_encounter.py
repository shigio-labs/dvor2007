import os
os.chdir(r'E:\dvor2007\Dvor2007\Source\Dvor2007')
def patch(p, pairs):
    c = open(p, encoding='utf-8').read()
    for old, new in pairs:
        assert old in c, (p, old[:100]); c = c.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(c)

patch('DvorPrologue.h', [
(''' void UpdateTail(float Dt);''', ''' void UpdateTail(float Dt);
 /** Stage 30b: the reference staging - hyena bent over, cat turning the orange spiral at its rear, fox and raccoon watching. */
 TWeakObjectPtr<AStaticMeshActor> Spiral;float SpiralSpin=0.f,PoseBlend=1.f;
 void UpdateEncounterPoses(float Dt,float TTurn);'''),
])

POSES = r'''void UDvorPrologue::UpdateEncounterPoses(float Dt,float TTurn)
{
 const bool Turned=bTurned;
 PoseBlend=FMath::FInterpTo(PoseBlend,Turned?0.f:1.f,Dt,Turned?10.f:3.f);
 // ~1.2 rev/s: clearly a turning spiral, never a strobe; it slows down and drops when they notice the hero.
 SpiralSpin+=Dt*360.f*1.2f*(Turned?FMath::Max(0.f,1.f-(SceneTime-TTurn)/.35f):1.f);
 ASkeletalMeshActor* Bent=nullptr;ASkeletalMeshActor* Spinner=nullptr;
 for(auto& C:EncounterActors)if(C.IsValid()){if(C->ActorHasTag(TEXT("S29Hyena")))Bent=C.Get();else if(C->ActorHasTag(TEXT("S29Cat")))Spinner=C.Get();}
 FVector Root=ViewFrom,Axis=FVector::ForwardVector;
 if(Bent)
 {
  auto* Sk=Bent->GetSkeletalMeshComponent();
  const FVector Back=-Bent->GetActorRightVector().GetSafeNormal2D();
  Root=Sk->GetBoneIndex(TEXT("Hips"))!=INDEX_NONE?Sk->GetSocketLocation(TEXT("Hips")):Bent->GetActorLocation()+FVector(0,0,95);
  Root+=Back*14.f+FVector(0,0,4.f);
  const FVector Raised=(Back*.9f+FVector::UpVector*.42f).GetSafeNormal(),Limp=(Back*.45f-FVector::UpVector*.9f).GetSafeNormal();
  Axis=FMath::Lerp(Limp,Raised,PoseBlend).GetSafeNormal();
  if(Spiral.IsValid())Spiral->SetActorLocationAndRotation(Root,FQuat(Axis,FMath::DegreesToRadians(SpiralSpin))*FQuat::FindBetweenNormals(FVector::ForwardVector,Axis));
 }
 const FVector SpiralMid=Root+Axis*24.f;
 const float TurnLook=Turned?FMath::Clamp((SceneTime-TTurn)/.10f,0.f,1.f):0.f;
 for(auto& C:EncounterActors)if(C.IsValid())
 {
  auto* Sk=C->GetSkeletalMeshComponent();auto* A=Cast<UDvorBlendAnim>(Sk->GetAnimInstance());if(!A)continue;
  const FTransform X=Sk->GetComponentTransform();
  const auto CS=[&](const FVector& W){return X.InverseTransformPosition(W);};
  // Heads: on the spiral while it turns, snapped onto the hero when they notice him.
  A->LookTarget=CS(FMath::Lerp(SpiralMid,ViewFrom,TurnLook));A->LookAlpha=FMath::Max(.75f*PoseBlend,TurnLook);
  if(C.Get()==Bent)
  {
   // Bent over almost horizontally (side-on to the hero), hands on the knees, the head hanging forward.
   A->BendForward=FVector(0,1,0);A->BendDegrees=82.f;A->BendAlpha=PoseBlend;
   for(int32 S=0;S<2;++S)
   {
    const TCHAR* Knee=S==0?TEXT("LeftLeg"):TEXT("RightLeg");
    if(Sk->GetBoneIndex(Knee)!=INDEX_NONE)A->SetHandGoal(S,Sk->GetBoneLocation(Knee,EBoneSpaces::ComponentSpace)+FVector(0,9,10),PoseBlend);
   }
   A->LookTarget=CS(FMath::Lerp(C->GetActorLocation()+C->GetActorRightVector()*130.f-FVector(0,0,10),ViewFrom,TurnLook));
   A->LookAlpha=FMath::Max(.6f*PoseBlend,TurnLook);
  }
  else if(C.Get()==Spinner)
  {
   // Leans in and turns the spiral by hand: the right hand runs a small circle around its axis, in phase.
   const FVector To=CS(Root);A->BendForward=FVector(To.X,To.Y,0.f);A->BendDegrees=20.f;A->BendAlpha=PoseBlend;
   const FVector P1=FVector::CrossProduct(Axis,FVector::UpVector).GetSafeNormal(),P2=FVector::CrossProduct(Axis,P1).GetSafeNormal();
   const float Ang=FMath::DegreesToRadians(SpiralSpin);
   A->SetHandGoal(1,CS(Root+Axis*34.f+(P1*FMath::Cos(Ang)+P2*FMath::Sin(Ang))*6.f),PoseBlend);A->HandGoals[0].Alpha=0.f;
  }
  else
  {
   // Watchers: the fox with paws together at the chest, the raccoon with hands on the belly.
   const bool Fox=C->ActorHasTag(TEXT("S29Fox"));const TCHAR* Bone=Fox?TEXT("Spine"):TEXT("Spine02");
   if(Sk->GetBoneIndex(Bone)!=INDEX_NONE)
   {
    const FVector B=Sk->GetBoneLocation(Bone,EBoneSpaces::ComponentSpace);
    const float Sx=Fox?5.f:9.f,Fy=Fox?24.f:27.f,Dz=Fox?2.f:-2.f;
    A->SetHandGoal(0,B+FVector(Sx,Fy,Dz),.9f*PoseBlend);A->SetHandGoal(1,B+FVector(-Sx,Fy,Dz),.9f*PoseBlend);
   }
  }
 }
}
void UDvorPrologue::StartTitle()'''

patch('DvorPrologue.cpp', [
(''' const FVector Stand(560,-4635,92);const FVector Look(610,-4850,128);''',
 ''' const FVector Stand(560,-4635,92);const FVector Look(585,-4905,92); // the bent-over hyena: whole group in frame, 2.5-3.5 m away'''),
('''  const FString Path=(Species==TEXT("fox")||Species==TEXT("hyena"))
   ?FString::Printf(TEXT("/Game/Dvor2007/Prologue29/A_%s_Gadget29"),*Species)
   :FString::Printf(TEXT("/Game/Dvor2007/Characters/Furries/%s/S24/A_%s_idle_anim"),*Species,*Species);
  if(auto* A=Cast<UDvorBlendAnim>(M->GetAnimInstance()))A->PlayClip(LoadObject<UAnimSequence>(nullptr,*Path),true,.8f,.25f);''',
 '''  // Base: the calm idle; the staged pose (bend, hands, heads) is layered on top procedurally (see UpdateEncounterPoses).
  const FString Path=FString::Printf(TEXT("/Game/Dvor2007/Characters/Furries/%s/S24/A_%s_idle_anim"),*Species,*Species);
  if(auto* A=Cast<UDvorBlendAnim>(M->GetAnimInstance()))A->PlayClip(LoadObject<UAnimSequence>(nullptr,*Path),true,.7f,.25f);'''),
(''' if(!Tail.IsValid())Tail=SpawnProp(TEXT("/Game/Dvor2007/Prologue30/SM_S30_FluffyTail.SM_S30_FluffyTail"),FTransform(ViewFrom),false,TEXT("S30Tail"));
 if(Tail.IsValid()){Tail->SetActorHiddenInGame(false);Tail->GetStaticMeshComponent()->SetCastShadow(true);TailSpin=0.f;TailDroop=0.f;UpdateTail(0.f);}
 UE_LOG(LogTemp,Display,TEXT("DVOR_STORY encounter started cast=%d tail=%d holder=%s"),EncounterActors.Num(),Tail.IsValid()?1:0,*GetNameSafe(TailHolder.Get()));''',
 ''' // Reference clip: the orange foam spiral sticks out behind the bent-over one and is turned by hand.
 if(Tail.IsValid())Tail->SetActorHiddenInGame(true);
 if(!Spiral.IsValid())Spiral=SpawnProp(TEXT("/Game/Dvor2007/Prologue30/SM_S30_Spiral.SM_S30_Spiral"),FTransform(ViewFrom),false,TEXT("S30Spiral"));
 if(Spiral.IsValid()){Spiral->SetActorHiddenInGame(false);Spiral->GetStaticMeshComponent()->SetCastShadow(true);}
 PoseBlend=1.f;SpiralSpin=0.f;UpdateEncounterPoses(0.f,3.4f);
 UE_LOG(LogTemp,Display,TEXT("DVOR_STORY encounter started cast=%d spiral=%d"),EncounterActors.Num(),Spiral.IsValid()?1:0);'''),
(''' constexpr float TTurn=2.8f,TLunge=4.3f,THit=4.65f,TBlack=5.0f,TTitle=5.6f;
 if(Stage==EDvorPrologue::Encounter&&SceneTime<.5f)Black=1.f-Ease(SceneTime/.45f);
 if(SceneCamera.IsValid()){
  FRotator R=ViewRotation;FVector L=ViewFrom+ViewRotation.Vector()*22.f*Ease(SceneTime/TLunge);''',
 ''' constexpr float TTurn=3.4f,TLunge=4.9f,THit=5.25f,TBlack=5.6f,TTitle=6.2f; // unhurried: ~2.5 s of the turning spiral
 if(Stage==EDvorPrologue::Encounter&&SceneTime<.9f)Black=1.f-Ease(SceneTime/.8f);
 if(SceneCamera.IsValid()){
  FRotator R=ViewRotation;FVector L=ViewFrom+ViewRotation.Vector()*30.f*Ease(SceneTime/TLunge); // slow step in'''),
(''' // The tail twirls (readable ~1.3 rev/s, no strobing) until the group notices the hero, then drops.
 if(bTurned)TailDroop=FMath::Min(1.f,TailDroop+Dt/.35f);
 UpdateTail(Dt);''', ''' UpdateEncounterPoses(Dt,TTurn);'''),
(''' if(SceneTime>3.7f&&SceneTime-Dt<=3.7f)Say(TEXT("Командир"),TEXT("Гражданин, это не то, о чём вы…"),1.6f);''',
 ''' if(SceneTime>TTurn+.9f&&SceneTime-Dt<=TTurn+.9f)Say(TEXT("Командир"),TEXT("Гражданин, это не то, о чём вы…"),1.6f);'''),
(''' if(Tail.IsValid())Tail->SetActorHiddenInGame(true);
}''', ''' if(Tail.IsValid())Tail->SetActorHiddenInGame(true);
 if(Spiral.IsValid())Spiral->SetActorHiddenInGame(true);
 for(auto& C:EncounterActors)if(C.IsValid())if(auto* A=Cast<UDvorBlendAnim>(C->GetSkeletalMeshComponent()->GetAnimInstance()))
 {A->ClearHandGoals();A->BendAlpha=0.f;A->LookAlpha=0.f;}
}'''),
('''void UDvorPrologue::StartTitle()''', POSES),
])
print('prologue ok')
