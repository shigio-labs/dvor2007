#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DvorAnimal.generated.h"

class UPoseableMeshComponent;
class UBoxComponent;
class UAudioComponent;
class USoundBase;

/**
 * Stage 37b: a yard animal with a skeleton (the stage 37 animals were static models that slid along the ground).
 * Three kinds, all moved by code from the reference pose - no animation assets:
 *  - a sitting cat (bonnet, tyre): watches the hero, turns its ears, never runs; it can be stroked;
 *  - a walking cat (bench): walks or trots away with a real gait when somebody rushes at it, comes back later;
 *    approached at a walk it stays and can be stroked too;
 *  - the dog on the chain: barks with its whole body at strangers; goes quiet when the hero comes close calmly,
 *    lets itself be stroked and after that only wags its tail.
 * Spawned by ADvorYardLife in place of the static stand-ins (same spot, same facing). Skeletons: tools/scripts/s37b_blender_rig.py.
 * Bones are found by name: pelvis, spine, chest, neck, head, nose (marker), earL/earR (earA/earB), tail1..4, and for the
 * walker fl/fr/hl/hr + 1..3. Every turn is given in model space about the bone's own joint; the children follow.
 */
UCLASS()
class DVOR2007_API ADvorAnimal : public AActor
{
 GENERATED_BODY()
public:
 ADvorAnimal();
 virtual void Tick(float Dt) override;
 enum EKind : uint8 { CatSit=0, CatWalk=1, Dog=2 };
 /** Take the place of a static stand-in (which is then hidden). False when the rigged mesh is not there: the stand-in stays. */
 bool Setup(uint8 InKind,AActor* StandIn,float NearDistance,bool bHasFlee,const FVector& FleeTo);
 UPROPERTY(VisibleAnywhere) TObjectPtr<UPoseableMeshComponent> Body;
 UPROPERTY(VisibleAnywhere) TObjectPtr<UBoxComponent> Touch;
 UPROPERTY(Transient) TObjectPtr<UAudioComponent> Voice;
 UPROPERTY(Transient) TMap<FName,TObjectPtr<USoundBase>> KeepSounds;
 uint8 Kind=CatSit;
 /** walking cat: 0 at home, 1 hops down, 2 walks away, 3 stays at the far spot, 4 walks back, 5 hops up */
 int32 Mode=0;
 bool bFriend=false,bPetting=false,bGone=false,bHeroInside=false;
 // counters for the automation
 int32 Sounds=0,WalkAways=0,PetCount=0,Barks=0;
 float PetTime=0.f,MaxLook=0.f,GaitTravel=0.f,MaxLegTurn=0.f;
 /** The hero is close, calm and the animal does not mind. */
 bool CanPet(const FVector& HeroAt,float HeroSpeed);
 void BeginPet();
 void EndPet();
 /** While being stroked: where the palm is and the phase of the stroke (0..1, 0 = on the head). */
 void SetHand(const FVector& PalmWorld,float Stroke);
 /** The top of the head (where a palm lands) and the direction from the head along the back, both in the world. */
 FVector HeadTop();
 FVector BackDir();
 /** Stage 37c: where a stroking palm goes over the fur: S = 0 on the top of the head .. 1 at the end of the back, with the
  *  outward normal there (marker bones pet0..pet4 and pet0n..pet4n of the stage 37c skeletons; they move with the pose). */
 bool StrokeAt(float S,FVector& OnFur,FVector& Normal);
 /** How much of that path one stroke covers: a sitting cat is stroked down to the shoulders, a standing one to the tail. */
 float StrokeSpan() const { return Kind==Dog?.5f:(Kind==CatWalk?.85f:.55f); }
 bool HasStrokePath() const { return bHasPath; }
 /** The line of the body from the head towards the tail, flat, in the world (it does not turn with the head). */
 FVector BodyBack() const { return -GetActorTransform().TransformVectorNoScale(Fwd).GetSafeNormal2D(); }
 void EndCalm();
 /** The far spot of a walking cat (the levels stream in: the point can turn up after the cat). */
 void SetAway(const FVector& To){Away=To;bHasAway=Kind==CatWalk&&Near>0.f;}
 bool IsCat() const { return Kind!=Dog; }
 /** Automation: put a walking cat somewhere / send it to a point at a walk or a trot (to look at the gait in the open). */
 void DebugPlace(const FVector& At,float WorldYaw){Home=At;HopGround=At;Mode=0;ModeT=0.f;Speed=0.f;SetActorLocation(At);HomeYaw=WorldYaw;Face(WorldYaw);}
 void DebugWalk(const FVector& To,bool bRun){Away=To;bHasAway=true;HopGround=GetActorLocation();StartMove(To,bRun,2);}
private:
 struct FLeg { int32 B[3]={INDEX_NONE,INDEX_NONE,INDEX_NONE};float Walk=0.f,Trot=0.f;bool bFront=true; };
 TArray<FTransform> RefLocal,RefCS;
 TArray<FLeg> Legs;
 int32 BPelvis=INDEX_NONE,BSpine=INDEX_NONE,BChest=INDEX_NONE,BNeck=INDEX_NONE,BHead=INDEX_NONE,BNose=INDEX_NONE,BRoot=INDEX_NONE;
 int32 BEar[2]={INDEX_NONE,INDEX_NONE};
 TArray<int32> BTail;
 FVector Fwd=FVector::ForwardVector,PitchAxis=FVector::RightVector,HeadFwd=FVector::ForwardVector,HeadSide=FVector::RightVector;
 FVector Home=FVector::ZeroVector,Away=FVector::ZeroVector,HopGround=FVector::ZeroVector,MoveFrom=FVector::ZeroVector,MoveTo=FVector::ZeroVector,Palm=FVector::ZeroVector;
 float HomeYaw=0.f,FaceYaw=0.f,FwdYaw=0.f,Near=0.f,Clock=0.f,ModeT=0.f,Speed=0.f,Gait=0.f,GaitW=0.f,Hop=0.f,BodyPitch=0.f;
 float LookYaw=0.f,LookPitch=0.f,GlanceT=2.f,GlanceYaw=0.f,GlancePitch=0.f,NoticeT=0.f;
 float EarT[2]={0.f,0.f},EarNext=3.f,EarsBack=0.f,EarsBackT=0.f,Wag=0.f,TailPhase=0.f,PetBlend=0.f,StrokePhase=0.f,PurrGain=0.f,PurrWant=0.f;
 float MeowT=8.f,HissCool=0.f,BarkT=-1.f,BarkNext=1.f,FarT=0.f,QuietT=0.f,HeadTopUp=4.5f;
 bool bHasAway=false,bGreeted=false,bTrot=false,bSniffed=false,bWhined=false,bHasPath=false;
 void ReadRig();
 void Turn(int32 Bone,const FQuat& ModelDelta);
 FQuat Pitch(float Deg) const { return FQuat(PitchAxis,FMath::DegreesToRadians(Deg)); }
 FQuat Yaw(float Deg) const { return FQuat(FVector::UpVector,FMath::DegreesToRadians(Deg)); }
 USoundBase* Keep(const TCHAR* Name);
 void Say(const TCHAR* Name,float Volume,float PitchMul=1.f,float Fall=2500.f);
 void Face(float WorldYaw);
 void StartMove(const FVector& To,bool bRun,int32 NextMode);
 void Senses(float Dt,const FVector& Hero,float Dist,float HeroSpeed,bool bBusy);
 void TickWalker(float Dt,const FVector& Hero,float Dist,float HeroSpeed);
 void TickDog(float Dt,const FVector& Hero,float Dist,float HeroSpeed);
 void Pose(float Dt,const FVector& LookAt,bool bLook);
};
