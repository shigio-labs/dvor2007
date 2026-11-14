#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DvorRope.h"
#include "DvorCaptiveRig.generated.h"

class ADvorCharacter;
class UProceduralMeshComponent;

/**
 * Stage 38: the hero tied to his own desk chair, seen in first person on his own body.
 *  - the body (SK_Player) sits on the chair: hips on the seat, the back against the slats, the shins at the front legs;
 *    the head and the arms of the body are hidden (the eyes are the camera, the arms are the first-person arms);
 *  - the wrists are tied together in the lap: the first-person arms are held there every frame;
 *  - rope (his own clothes line from the balcony): a lashing round both wrists with cinch turns between them, turns over
 *    the thighs and under the seat, round the belly and round the chest with the chair back, round each shin with its
 *    chair leg - all with knots and free ends. The body, the eyes and the ropes rock and fall with the chair;
 *  - when the chair breaks the ropes go slack and are left on the floor among the pieces as loose coils.
 * The numbers of the pose are console variables (dvor.captive.*), so the scene is fitted by looking at it.
 */
UCLASS()
class DVOR2007_API UDvorCaptiveRig : public UActorComponent
{
 GENERATED_BODY()
public:
 UDvorCaptiveRig();
 virtual void TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Fn) override;
 enum ELash : int32 { Wrists=0, Thighs, Belly, Chest, ShinL, ShinR, LashCount };
 /** Seats the hero and winds the ropes. Upright = the chair standing on the floor (place + rotation; the scale of the
  *  model is ignored), FacingYaw = where the tied man and his chair look. */
 bool Begin(ADvorCharacter* Hero,const FTransform& Upright,float FacingYaw);
 /** Every frame while he is tied. Now = the chair as it stands this frame (rocking, falling); Look = his look relative to
  *  FacingYaw (pitch, yaw). bCamera: the rig also places the camera (off while the fall cut owns it). Strain 0..1: he
  *  pulls at the ropes (the wrists twist, the fingers clench). */
 void Update(float Dt,const FTransform& Now,const FRotator& Look,bool bCamera,float Strain);
 /** The chair broke under him: the body is no longer drawn, the ropes drop to the floor. */
 void Release();
 /** Takes everything away (the scene starts again). */
 void End();
 bool IsBound() const { return bBound; }
 /** The seated eye of this frame and the eye of the upright chair (targets for the captors' looks and the needle). */
 FVector EyeNow() const { return Eye; }
 FVector EyeUpright() const { return Eye0; }
 FVector NeckUpright() const { return Neck0; }
 /** The chair's front in the world (unit, flat) as the rig seats the hero. */
 FVector Front() const { return FrontDir; }
 // ---- for the automation
 /** 1 when the middle of that lashing is inside the frame of the hero's own view this frame. */
 bool InView(int32 Lash) const;
 /** Seconds each lashing has been inside the frame so far. */
 float SeenSeconds[LashCount]={0.f,0.f,0.f,0.f,0.f,0.f};
 float RopeLength=0.f,WristGap=0.f,WristRopeError=0.f,MaxWristRopeError=0.f,BodySeenSeconds=0.f;
 int32 Lashings=0,LooseCoils=0;
private:
 struct FRig { FVector Hip=FVector(0,0,88.5f),Eye=FVector(0,9,152),Neck=FVector(0,3,145),Knee=FVector(14.2f,0,51.8f),Ankle=FVector(17.3f,0,14.5f); float Thigh=37.2f,Shin=37.3f,HipX=9.8f; bool bOk=false; };
 void ReadRig();
 void BuildStatic();
 void BuildWrists();
 FVector LashCentre(int32 Lash) const;
 TWeakObjectPtr<ADvorCharacter> Hero;
 FRig Rig;
 UPROPERTY(Transient) TObjectPtr<UProceduralMeshComponent> Rope[6];   // one per ELash
 FDvorRopeMesh WristMesh;
 // the upright scene (world): where the chair stands, the body on it, its eye
 FTransform Chair0=FTransform::Identity,Move=FTransform::Identity,Body0=FTransform::Identity,Lash0[LashCount];
 FVector FrontDir=FVector::ForwardVector,SideDir=FVector::RightVector;
 FVector Eye0=FVector::ZeroVector,Neck0=FVector::ZeroVector,Eye=FVector::ZeroVector,Lap0=FVector::ZeroVector;
 float Facing=0.f,FloorZ=0.f,ThighTurn=0.f,ShinTurn=0.f,Clock=0.f,StrainSm=0.f;
 bool bBound=false,bBonesHidden=false,bHeadHidden=false,bWristsLaid=false;
 // loose coils after the break
 struct FLoose { FTransform From=FTransform::Identity,To=FTransform::Identity; float T=0.f,Len=.5f,Delay=0.f; bool bOn=false; };
 FLoose Loose[LashCount];
};
