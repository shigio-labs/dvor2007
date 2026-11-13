exec(open(r'E:\dvor2007\fix\s25_code.py',encoding='utf-8').read().split("edit('DvorKnockable.h'")[0])
edit('DvorDrivableCar.cpp','\t\tBodyParts[i]->SetStaticMesh(Ms);','\t\tBodyParts[i]->SetCollisionEnabled(ECollisionEnabled::NoCollision);\n\t\tBodyParts[i]->SetStaticMesh(Ms);')
edit('DvorDrivableCar.cpp','\t\tWheelParts[i]->SetStaticMesh(WM);','\t\tWheelParts[i]->SetCollisionEnabled(ECollisionEnabled::NoCollision);CapParts[i]->SetCollisionEnabled(ECollisionEnabled::NoCollision);\n\t\tWheelParts[i]->SetStaticMesh(WM);')
edit('DvorAutoPilot.cpp','\tif (X.Op == TEXT("reserve"))', '''
 if(X.Op==TEXT("measure_start")){BeginMeasure(X.S);NextWp();return;}
 if(X.Op==TEXT("measure_stop")){EndMeasure();NextWp();return;}
 if(X.Op==TEXT("walk_to")){
  const FVector Goal(X.A,X.B,L.Z);const float Dist=FVector::Dist2D(L,Goal);
  if(Step==0){IFrom=L;Num.Add(TEXT("route_cm"),0);Step=1;}
  Num.FindOrAdd(TEXT("route_cm"))+=FVector::Dist2D(L,IFrom);IFrom=L;
  PC->SetControlRotation((Goal-L).Rotation());P->DvorTestKey(TEXT("W"),true);
  if(Dist<24||StepT>(X.C>0?X.C:30)){
   P->DvorTestKey(TEXT("W"),false);
   HRecord(Id+TEXT("route_")+X.S,Dist<24,FString::Printf(TEXT("distance_m=%.2f seconds=%.2f remaining_cm=%.1f walk_speed=%.0f"),Num[TEXT("route_cm")]/100,StepT,Dist,P->GetCharacterMovement()->MaxWalkSpeed));
   NextWp();
  }return;
 }
 if(X.Op==TEXT("prop_spawn")){
  auto* A=W->SpawnActor<AStaticMeshActor>(FVector(X.A,X.B,X.C),FRotator::ZeroRotator);auto* C=A->GetStaticMeshComponent();
  C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));C->SetWorldScale3D(FVector(.25f));C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
  if(X.X==TEXT("break"))A->Tags.Add(TEXT("Breakable"));
  auto* K=W->SpawnActorDeferred<ADvorKnockable>(ADvorKnockable::StaticClass(),ADvorKnockable::SpawnXf(C));K->SetupFrom(C,8);
  UGameplayStatics::FinishSpawningActor(K,ADvorKnockable::SpawnXf(C));K->SetActorLabel(X.S);K->Activate();NextWp();return;
 }
 if(X.Op==TEXT("s25_check")){
  auto* C=FindCar(TEXT(""));bool Pass=false;FString Detail;
  if(X.S==TEXT("held")){Pass=P->HeldProp!=nullptr;Detail=FString::Printf(TEXT("held=%s picked=%d"),*GetNameSafe(P->HeldProp),P->PropsPicked);}
  if(X.S==TEXT("thrown")){Pass=P->PropsThrown>=X.A;Detail=FString::FromInt(P->PropsThrown);}
  if(X.S==TEXT("prop_hits")){int N=0;for(TActorIterator<ADvorKnockable> It(W);It;++It)N+=It->ImpactHits;Pass=N>=X.A;Detail=FString::FromInt(N);}
  if(X.S==TEXT("finisher")){Pass=P->Finishers>=X.A;Detail=FString::FromInt(P->Finishers);}
  if(C){
   if(X.S==TEXT("car_attacked")){Pass=C->EnemyHits>=X.A;Detail=FString::Printf(TEXT("hits=%d hp=%.1f door=%.1f torn=%d"),C->EnemyHits,C->Health,C->DoorHealth,C->bDoorTorn);}
   if(X.S==TEXT("door_torn")){Pass=C->bDoorTorn;Detail=FString::FromInt(C->bDoorTorn);}
   if(X.S==TEXT("smoking")){Pass=C->Health<120&&C->EngineSmoke.Num()>0&&C->EngineSmoke[0]->IsVisible();Detail=FString::SanitizeFloat(C->Health);}
   if(X.S==TEXT("cockpit")){Pass=C->IsFirstPerson()==(X.A>0);Detail=FString::FromInt(C->IsFirstPerson());}
   if(X.S==TEXT("driver")){Pass=C->DriverVisual&&C->DriverVisual->IsVisible()&&C->DriverVisual->GetSkeletalMeshAsset();Detail=FString::FromInt(Pass);}
   if(X.S==TEXT("car_blood")){Pass=C->BloodMarks>=X.A;Detail=FString::FromInt(C->BloodMarks);}
  }
  HRecord(Id+X.S,Pass,Detail);NextWp();return;
 }
 if(X.Op==TEXT("test_grab")){if(auto* E=Cast<ADvorEnemy>(DvorFindLabel(W,X.S)))P->BeginGrab(E);NextWp();return;}
 if(X.Op==TEXT("test_car_hit")){if(auto* C=FindCar(TEXT("")))C->ReceiveImpact(X.A,C->GetDriverDoorWorld(),FVector::ZeroVector,P);NextWp();return;}
 if (X.Op == TEXT("reserve"))''')
print('test and collision fixes applied')
