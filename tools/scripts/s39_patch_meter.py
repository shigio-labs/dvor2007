# Stage 39: (1) the slide meter also keeps a "steady" reading (straight, even pace: no turn, no speed change), because a
# standing foot always pivots while the body turns; (2) a body in a frenzy breaks into the run as soon as it is faster
# than its walk (a chase must look like a run, with shorter steps if need be).
import io


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:80], s.count(old))
    return s.replace(old, new)


P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorEnemy.h'
s = io.open(P, encoding='utf-8').read()
s = sub(s, ''' float SlideDist=0.f,PlantTime=0.f,SlideMoveTime=0.f,SlideTravel=0.f;
 float GetSlide() const { return PlantTime>.05f?SlideDist/PlantTime:0.f; }                      // cm/s
 float GetSlideSpeed() const { return SlideMoveTime>.05f?SlideTravel/SlideMoveTime:0.f; }     // cm/s of the body meanwhile
 void ResetSlide(){SlideDist=PlantTime=SlideMoveTime=SlideTravel=0.f;}''',
        ''' float SlideDist=0.f,PlantTime=0.f,SlideMoveTime=0.f,SlideTravel=0.f;
 /** The same while the body goes straight at an even pace (a standing foot pivots whenever the body turns). */
 float SteadyDist=0.f,SteadyPlant=0.f,SteadyTime=0.f,SteadyTravel=0.f;
 float GetSlide() const { return PlantTime>.05f?SlideDist/PlantTime:0.f; }                      // cm/s
 float GetSlideSpeed() const { return SlideMoveTime>.05f?SlideTravel/SlideMoveTime:0.f; }     // cm/s of the body meanwhile
 float GetSteadySlide() const { return SteadyPlant>.05f?SteadyDist/SteadyPlant:0.f; }
 float GetSteadySpeed() const { return SteadyTime>.05f?SteadyTravel/SteadyTime:0.f; }
 void ResetSlide(){SlideDist=PlantTime=SlideMoveTime=SlideTravel=SteadyDist=SteadyPlant=SteadyTime=SteadyTravel=0.f;}''')
s = sub(s, ''' float DriveSpeed=0.f,DriveFace=0.f,ToeLow[2]={1e6f,1e6f},ToeLowT[2]={0.f,0.f},FloorPrev=0.f;''',
        ''' float DriveSpeed=0.f,DriveFace=0.f,ToeLow[2]={1e6f,1e6f},ToeLowT[2]={0.f,0.f},FloorPrev=0.f,MeterYaw=0.f,MeterSpeed=0.f,SteadyT=0.f;''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)

P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorEnemy.cpp'
s = io.open(P, encoding='utf-8').read()
s = sub(s, ''' const bool bCount=bToeValid&&bMeasure&&ActualSpeed>40.f;
 for(int32 S=0;S<2;++S)
 {
  const FVector P=Body->GetSocketLocation(Toes[S]);const float Z=P.Z-Floor;
  ToeLow[S]=FMath::Min(ToeLow[S]+Dt*3.f,Z);
  ToeLowT[S]=Z<ToeLow[S]+1.8f?ToeLowT[S]+Dt:0.f;
  if(bCount&&ToeLowT[S]>.06f){SlideDist+=FVector::Dist2D(P,ToePrev[S]);PlantTime+=Dt;}
  ToePrev[S]=P;
 }
 if(bCount){SlideMoveTime+=Dt;SlideTravel+=ActualSpeed*Dt;}
 FloorPrev=Floor;bToeValid=true;''', ''' const bool bCount=bToeValid&&bMeasure&&ActualSpeed>40.f;
 // steady: no turn and no change of pace for a third of a second
 const float YawNow=GetActorRotation().Yaw,Turn=FMath::Abs(FMath::FindDeltaAngleDegrees(MeterYaw,YawNow))/Dt;
 const bool bEven=Turn<20.f&&FMath::Abs(ActualSpeed-MeterSpeed)<ActualSpeed*.06f+6.f;
 SteadyT=bEven?SteadyT+Dt:0.f;MeterYaw=YawNow;MeterSpeed=FMath::FInterpTo(MeterSpeed,ActualSpeed,Dt,4.f);
 const bool bSteady=bCount&&SteadyT>.35f;
 for(int32 S=0;S<2;++S)
 {
  const FVector P=Body->GetSocketLocation(Toes[S]);const float Z=P.Z-Floor;
  ToeLow[S]=FMath::Min(ToeLow[S]+Dt*3.f,Z);
  ToeLowT[S]=Z<ToeLow[S]+1.8f?ToeLowT[S]+Dt:0.f;
  if(bCount&&ToeLowT[S]>.06f)
  {
   const float D=FVector::Dist2D(P,ToePrev[S]);
   SlideDist+=D;PlantTime+=Dt;
   if(bSteady){SteadyDist+=D;SteadyPlant+=Dt;}
  }
  ToePrev[S]=P;
 }
 if(bCount){SlideMoveTime+=Dt;SlideTravel+=ActualSpeed*Dt;}
 if(bSteady){SteadyTime+=Dt;SteadyTravel+=ActualSpeed*Dt;}
 FloorPrev=Floor;bToeValid=true;''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)

P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorBlendAnim.cpp'
s = io.open(P, encoding='utf-8').read()
s = sub(s, '''  G=FMath::Pow(G,Tr.GaitBias);
''', '''  G=FMath::Pow(G,Tr.GaitBias);
  // in a frenzy the body breaks into the run as soon as it is faster than its walk: shorter steps, but a run
  G=FMath::Max(G,FMath::Clamp((Frenzy-.4f)/.3f,0.f,1.f)*.92f*FMath::Clamp((S-Sw*1.05f)/(Sw*.22f),0.f,1.f));
''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)

P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorDebug.cpp'
s = io.open(P, encoding='utf-8').read()
s = sub(s, '''		float Slide = 0.f, Body = 0.f; int32 N = 0;''', '''		float Slide = 0.f, Body = 0.f, St = 0.f, StBody = 0.f; int32 N = 0, NS = 0;''')
s = sub(s, '''				UE_LOG(LogTemp, Display, TEXT("DVOR_ANIM %s species=%s body=%.0f slide=%.1f ratio=%.1f planted=%.1f gait=%.2f rate=%.2f stride=%.2f natural=%.0f layer=%.2f state=%s"),
					*E->GetActorNameOrLabel(), *FDvorLoco::SpeciesOf(M), V, S, V > 1.f ? 100.f * S / V : 0.f, E->PlantTime,''',
        '''				if (E->SteadyPlant > .3f) { St += E->GetSteadySlide(); StBody += E->GetSteadySpeed(); ++NS; }
				UE_LOG(LogTemp, Display, TEXT("DVOR_ANIM %s species=%s body=%.0f slide=%.1f ratio=%.1f planted=%.1f steady=%.1f at %.0f (%.1fs) gait=%.2f rate=%.2f stride=%.2f natural=%.0f layer=%.2f state=%s"),
					*E->GetActorNameOrLabel(), *FDvorLoco::SpeciesOf(M), V, S, V > 1.f ? 100.f * S / V : 0.f, E->PlantTime, E->GetSteadySlide(), E->GetSteadySpeed(), E->SteadyPlant,''')
s = sub(s, '''		UE_LOG(LogTemp, Display, TEXT("DVOR_ANIM summary n=%d slide=%.1f body=%.0f ratio=%.1f"), N, N ? Slide / N : 0.f, N ? Body / N : 0.f, Body > 1.f ? 100.f * Slide / Body : 0.f);''',
        '''		UE_LOG(LogTemp, Display, TEXT("DVOR_ANIM summary n=%d slide=%.1f body=%.0f ratio=%.1f | steady n=%d slide=%.1f body=%.0f ratio=%.1f"), N, N ? Slide / N : 0.f, N ? Body / N : 0.f, Body > 1.f ? 100.f * Slide / Body : 0.f,
			NS, NS ? St / NS : 0.f, NS ? StBody / NS : 0.f, StBody > 1.f ? 100.f * St / StBody : 0.f);''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)

P = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorAutoPilot.cpp'
s = io.open(P, encoding='utf-8').read()
s = sub(s, '''        else if(K==TEXT("anim_slide")||K==TEXT("anim_ratio")||K==TEXT("anim_n")||K==TEXT("anim_sets")){''',
        '''        else if(K==TEXT("anim_steady")||K==TEXT("anim_steady_ratio")){
          // stage 39: foot slide while the body goes straight at an even pace
          float Slide=0,Body=0;int32 Cnt=0;
          for(TActorIterator<ADvorEnemy> It(W);It;++It){
            if(It->IsDown()||(Arg==TEXT("parade")&&!It->ActorHasTag(TEXT("DvorParade")))||It->SteadyPlant<=.5f)continue;
            Slide+=It->GetSteadySlide();Body+=It->GetSteadySpeed();++Cnt;
          }
          const float N=K==TEXT("anim_steady")?(Cnt?Slide/Cnt:-1.f):(Body>1.f?100.f*Slide/Body:-1.f);
          b=N>=X.A&&N<=X.B;D=FString::Printf(TEXT("%s=%.1f expected %.1f..%.1f (enemies %d, body %.0f cm/s, slide %.1f cm/s)"),*K,N,X.A,X.B,Cnt,Cnt?Body/Cnt:0.f,Cnt?Slide/Cnt:0.f);
        }
        else if(K==TEXT("anim_slide")||K==TEXT("anim_ratio")||K==TEXT("anim_n")||K==TEXT("anim_sets")){''')
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('meter patched')
