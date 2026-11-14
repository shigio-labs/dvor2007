#include "DvorRope.h"
#include "ProceduralMeshComponent.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "GameFramework/Actor.h"

namespace
{
 // A point on the outline of a rounded box (half sizes A x B, corner radius C): S = turns round it (the fraction is used),
 // starting in the middle of the +Y side and going toward +Z.
 FVector2D RopeOutline(float A,float B,float C,float S)
 {
  C=FMath::Clamp(C,.01f,FMath::Min(A,B));
  const float SideZ=B-C,SideY=A-C,Arc=.5f*PI*C;
  const float Total=4.f*SideZ+4.f*SideY+4.f*Arc;
  float D=FMath::Frac(S)*Total;
  auto Corner=[C](float Cy,float Cz,float From,float Along){const float Ang=From+Along/C;return FVector2D(Cy+C*FMath::Cos(Ang),Cz+C*FMath::Sin(Ang));};
  if(D<SideZ)return FVector2D(A,D);
  D-=SideZ;
  if(D<Arc)return Corner(SideY,SideZ,0.f,D);
  D-=Arc;
  if(D<2.f*SideY)return FVector2D(SideY-D,B);
  D-=2.f*SideY;
  if(D<Arc)return Corner(-SideY,SideZ,.5f*PI,D);
  D-=Arc;
  if(D<2.f*SideZ)return FVector2D(-A,SideZ-D);
  D-=2.f*SideZ;
  if(D<Arc)return Corner(-SideY,-SideZ,PI,D);
  D-=Arc;
  if(D<2.f*SideY)return FVector2D(-SideY+D,-B);
  D-=2.f*SideY;
  if(D<Arc)return Corner(SideY,-SideZ,1.5f*PI,D);
  D-=Arc;
  return FVector2D(A,-SideZ+D);
 }
}

void FDvorRopeMesh::Reset()
{
 V.Reset();I.Reset();N.Reset();UV.Reset();Tan.Reset();Length=0.f;Pieces=0;
}

void FDvorRopeMesh::AddTube(const TArray<FVector>& PathIn,float Radius,int32 Sides,bool bKeepCount)
{
 TArray<FVector> P;P.Reserve(PathIn.Num());
 for(const FVector& X:PathIn)if(bKeepCount||P.Num()==0||FVector::DistSquared(P.Last(),X)>.01f)P.Add(X);
 const int32 Np=P.Num();if(Np<2)return;
 Sides=FMath::Clamp(Sides,3,24);
 const int32 Base=V.Num(),Ring=Sides+1;
 const float Circ=2.f*PI*FMath::Max(.05f,Radius);
 FVector PrevT=(P[1]-P[0]).GetSafeNormal();if(PrevT.IsNearlyZero())PrevT=FVector::ForwardVector;
 FVector Nrm,Bin;PrevT.FindBestAxisVectors(Nrm,Bin);
 const FVector FirstT=PrevT;
 float Len=Length;
 for(int32 K=0;K<Np;++K)
 {
  FVector T=(K==0?P[1]-P[0]:(K==Np-1?P[K]-P[K-1]:P[K+1]-P[K-1])).GetSafeNormal();
  if(T.IsNearlyZero())T=PrevT;
  // the cross-section is carried along the path without twisting (the braid of the material must not spin on the bends)
  Nrm=FQuat::FindBetweenNormals(PrevT,T).RotateVector(Nrm);
  Nrm=(Nrm-T*(Nrm|T)).GetSafeNormal();
  if(Nrm.IsNearlyZero())T.FindBestAxisVectors(Nrm,Bin);
  Bin=FVector::CrossProduct(T,Nrm);
  PrevT=T;
  if(K>0)Len+=FVector::Dist(P[K],P[K-1]);
  for(int32 J=0;J<Ring;++J)
  {
   float Sn,Cs;FMath::SinCos(&Sn,&Cs,2.f*PI*J/Sides);
   const FVector R=Nrm*Cs+Bin*Sn;
   V.Add(P[K]+R*Radius);N.Add(R);UV.Add(FVector2D(float(J)/Sides,Len/Circ));Tan.Add(Bin*Cs-Nrm*Sn);
  }
 }
 // the engine's front faces: cross(B-A, C-A) looks away from the outside
 auto Tri=[this](int32 A,int32 B,int32 C,const FVector& Out)
 {
  if((FVector::CrossProduct(V[B]-V[A],V[C]-V[A])|Out)>0.)Swap(B,C);
  I.Add(A);I.Add(B);I.Add(C);
 };
 for(int32 K=0;K<Np-1;++K)for(int32 J=0;J<Sides;++J)
 {
  const int32 A=Base+K*Ring+J,B=A+1,C=A+Ring,D=C+1;
  const FVector Out=N[A]+N[B];
  Tri(A,C,B,Out);Tri(B,C,D,Out);
 }
 // rounded ends
 for(int32 End=0;End<2;++End)
 {
  const int32 K=End==0?0:Np-1;
  const FVector Out=End==0?-FirstT:PrevT;
  const int32 Centre=V.Num();
  // (copies first: an array must not be given one of its own elements while it grows)
  const float EndV=float(UV[Base+K*Ring].Y);const FVector EndTan=Tan[Base+K*Ring];
  V.Add(P[K]+Out*Radius*.45f);N.Add(Out);UV.Add(FVector2D(.5f,EndV));Tan.Add(EndTan);
  for(int32 J=0;J<Sides;++J)Tri(Centre,Base+K*Ring+J,Base+K*Ring+J+1,Out);
 }
 Length=Len;++Pieces;
}

void FDvorRopeMesh::Apply(UProceduralMeshComponent* C,int32 Section,UMaterialInterface* Mat) const
{
 if(!C)return;
 TArray<FProcMeshTangent> T;T.Reserve(Tan.Num());
 for(const FVector& X:Tan)T.Add(FProcMeshTangent(X,false));
 const TArray<FColor> NoColour;
 const FProcMeshSection* Old=C->GetProcMeshSection(Section);
 if(Old&&V.Num()>0&&Old->ProcVertexBuffer.Num()==V.Num()&&Old->ProcIndexBuffer.Num()==I.Num())
 {
  C->UpdateMeshSection(Section,V,N,UV,NoColour,T);
  return;
 }
 if(V.Num()==0){C->ClearMeshSection(Section);return;}
 C->CreateMeshSection(Section,V,I,N,UV,NoColour,T,false);
 if(Mat)C->SetMaterial(Section,Mat);
}

void DvorRope::Coil(TArray<FVector>& Out,const FTransform& Frame,float HalfY,float HalfZ,float Corner,float Turns,float Pitch,float RopeR,
 float StartTurn,int32 Seed,float Wobble,int32 StepsPerTurn)
{
 const int32 Steps=FMath::Max(2,FMath::CeilToInt(Turns*StepsPerTurn));
 const float Ph=float(Seed)*1.618f;
 for(int32 K=0;K<=Steps;++K)
 {
  const float T=Turns*K/Steps;
  // a hand-wound lashing: the turns do not lie at equal steps and not all equally tight
  const float W1=.6f*FMath::Sin(T*2.3f+Ph)+.4f*FMath::Sin(T*5.1f+Ph*1.7f);
  const float W2=FMath::Sin(T*3.7f+Ph*2.3f);
  const float Grow=1.f+.035f*Wobble*W2;
  const FVector2D Q=RopeOutline((HalfY+RopeR)*Grow,(HalfZ+RopeR)*Grow,Corner+RopeR,StartTurn+T);
  Out.Add(Frame.TransformPositionNoScale(FVector((T-.5f*Turns)*Pitch+Wobble*Pitch*.42f*W1,Q.X,Q.Y)));
 }
}

void DvorRope::Tail(TArray<FVector>& Out,const FVector& Start,const FVector& Dir,float Length,const FVector& Down,float Sag,int32 Steps)
{
 Steps=FMath::Max(2,Steps);
 FVector D=Dir.GetSafeNormal(),P=Start;
 const FVector G=Down.GetSafeNormal();
 Out.Add(P);
 for(int32 K=0;K<Steps;++K)
 {
  D=(D+G*(Sag*2.4f/Steps)).GetSafeNormal();
  P+=D*(Length/Steps);
  Out.Add(P);
 }
}

void DvorRope::Knot(FDvorRopeMesh& Mesh,const FVector& At,const FVector& Axis,const FVector& Up,float RopeR)
{
 const FVector X=Axis.GetSafeNormal();
 FVector Z=(Up-X*(Up|X)).GetSafeNormal();if(Z.IsNearlyZero()){FVector Tmp;X.FindBestAxisVectors(Z,Tmp);}
 const FVector Y=FVector::CrossProduct(Z,X);
 // two crossed tight loops: a lump one and a half ropes high
 for(int32 Loop=0;Loop<2;++Loop)
 {
  const FVector Lx=Loop==0?X:Y,Ly=Loop==0?Y:X;
  TArray<FVector> Pts;
  Coil(Pts,FTransform(FRotationMatrix::MakeFromXY(Lx,Ly).ToQuat(),At+Z*RopeR*(.9f+.55f*Loop)),RopeR*.55f,RopeR*.45f,RopeR*.4f,1.5f,RopeR*1.5f,RopeR,.13f*Loop,7+Loop,.2f,18);
  Mesh.AddTube(Pts,RopeR,7);
 }
}

UProceduralMeshComponent* DvorRope::MakeComponent(AActor* Owner,USceneComponent* Parent,const TCHAR* Name)
{
 if(!Owner)return nullptr;
 auto* C=NewObject<UProceduralMeshComponent>(Owner,Name);
 C->bUseAsyncCooking=false;
 C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
 C->SetGenerateOverlapEvents(false);
 C->SetCanEverAffectNavigation(false);
 C->SetCastShadow(true);
 C->bReceivesDecals=false;
 C->SetMobility(EComponentMobility::Movable);
 if(Parent)C->SetupAttachment(Parent);
 C->RegisterComponent();
 if(!Parent){C->SetUsingAbsoluteLocation(true);C->SetUsingAbsoluteRotation(true);C->SetUsingAbsoluteScale(true);}
 return C;
}

UMaterialInterface* DvorRope::Material()
{
 static TWeakObjectPtr<UMaterialInterface> Cached;
 if(Cached.IsValid())return Cached.Get();
 UMaterialInterface* M=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/Prologue38/M_S38_Rope.M_S38_Rope"));
 if(!M)
 {
  // the asset is missing: a plain light cord
  if(auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Dvor2007/Materials/Instances/MI_Col_CigPaper.MI_Col_CigPaper")))
  {
   auto* Mid=UMaterialInstanceDynamic::Create(Base,GetTransientPackage());
   Mid->SetVectorParameterValue(TEXT("Tint"),FLinearColor(.55f,.52f,.46f));
   Mid->AddToRoot();
   M=Mid;
  }
  UE_LOG(LogTemp,Warning,TEXT("DVOR_ROPE material M_S38_Rope is missing, using a plain one"));
 }
 Cached=M;
 return M;
}
