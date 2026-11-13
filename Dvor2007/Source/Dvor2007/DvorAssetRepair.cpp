#include "DvorAssetRepair.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/Skeleton.h"

FString UDvorAssetRepair::InspectSkeleton(USkeletalMesh* Mesh)
{
 if(!Mesh || !Mesh->GetSkeleton())return TEXT("No mesh or skeleton");
 FString Out;
 const auto Append=[&Out](const TCHAR* Label,const FReferenceSkeleton& Ref){
  Out+=FString::Printf(TEXT("%s: %d bones\n"),Label,Ref.GetRawBoneNum());
  for(int32 I=0;I<Ref.GetRawBoneNum();++I){
   const int32 Parent=Ref.GetParentIndex(I);
   Out+=FString::Printf(TEXT("%s <- %s\n"),*Ref.GetBoneName(I).ToString(),
    Parent>=0?*Ref.GetBoneName(Parent).ToString():TEXT("ROOT"));
  }
 };
 Append(TEXT("mesh"),Mesh->GetRefSkeleton());
 Append(TEXT("skeleton"),Mesh->GetSkeleton()->GetReferenceSkeleton());
 return Out;
}

bool UDvorAssetRepair::RebuildSkeletonFromMesh(USkeletalMesh* Mesh)
{
#if WITH_EDITOR
 if(!Mesh || !Mesh->GetSkeleton() || Mesh->GetRefSkeleton().GetRawBoneNum()==0)return false;
 USkeleton* Skeleton=Mesh->GetSkeleton();
 // Refuse a destructive repair that would discard a previously used bone.
 const FReferenceSkeleton& Old=Skeleton->GetReferenceSkeleton();
 for(int32 I=0;I<Old.GetRawBoneNum();++I)
  if(Mesh->GetRefSkeleton().FindRawBoneIndex(Old.GetBoneName(I))==INDEX_NONE)return false;
 Skeleton->Modify();
 if(!Skeleton->RecreateBoneTree(Mesh))return false;
 Skeleton->PostEditChange();
 Skeleton->MarkPackageDirty();
 return true;
#else
 return false;
#endif
}
