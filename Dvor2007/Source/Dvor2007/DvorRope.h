#pragma once
#include "CoreMinimal.h"

class UProceduralMeshComponent;
class UMaterialInterface;
class USceneComponent;
class AActor;

/**
 * Stage 38: rope built at run time - a round tube swept along a path.
 * The lashings of the captive scene (wrists, chest with the chair back, ankles with the chair legs) are wound from the real
 * places of the body, the hands and the chair, so they sit on them whatever the pose is; the lashing of the wrists is
 * rebuilt every frame (it follows the first-person hands).
 * UV: U runs round the rope (0..1), V along it in circumferences (so the braid of M_S38_Rope has square cells whatever the
 * thickness is).
 */
struct DVOR2007_API FDvorRopeMesh
{
 TArray<FVector> V;
 TArray<int32> I;
 TArray<FVector> N;
 TArray<FVector2D> UV;
 TArray<FVector> Tan;
 /** cm of rope laid so far (all pieces). */
 float Length=0.f;
 int32 Pieces=0;
 void Reset();
 /** A tube along Path. Radius in cm, Sides round the rope. bKeepCount: every point of the path makes a ring (the number
  *  of vertices then depends only on the number of points - needed for a section that is updated in place). */
 void AddTube(const TArray<FVector>& Path,float Radius,int32 Sides=8,bool bKeepCount=false);
 /** Creates the section, or updates it in place when the number of vertices did not change. */
 void Apply(UProceduralMeshComponent* C,int32 Section,UMaterialInterface* Mat) const;
};

namespace DvorRope
{
 /** Turns of rope round a rounded box. Frame: centre; X = the axis the turns step along, Y and Z = across.
  *  HalfY / HalfZ: the box the rope lies ON (its own radius is added here), Corner: rounding of that box.
  *  Pitch: step along X per turn, cm. Wobble 0..1: how uneven the turns are (a hand-wound lashing). */
 void Coil(TArray<FVector>& Out,const FTransform& Frame,float HalfY,float HalfZ,float Corner,float Turns,float Pitch,float RopeR,
  float StartTurn=0.f,int32 Seed=1,float Wobble=.35f,int32 StepsPerTurn=36);
 /** A free end: leaves Start along Dir and sags toward Down under its own weight; Length in cm. */
 void Tail(TArray<FVector>& Out,const FVector& Start,const FVector& Dir,float Length,const FVector& Down=FVector(0.f,0.f,-1.f),float Sag=.7f,int32 Steps=10);
 /** A tight overhand knot at At: a lump of two crossed loops; Axis = the rope's direction there, Up = where the lump sticks out. */
 void Knot(FDvorRopeMesh& Mesh,const FVector& At,const FVector& Axis,const FVector& Up,float RopeR);
 UProceduralMeshComponent* MakeComponent(AActor* Owner,USceneComponent* Parent,const TCHAR* Name);
 /** M_S38_Rope (braided cord with a blue tracer thread); a plain light material when the asset is missing. */
 UMaterialInterface* Material();
}
