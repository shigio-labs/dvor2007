#pragma once
#include "Components/PoseableMeshComponent.h"
// Seated pose sampled by bone name: imported idle and mesh have different root layouts.
inline void ApplyDvorDriverPose(UPoseableMeshComponent* Mesh) {
 Mesh->SetBoneTransformByName(TEXT("hips"),FTransform(FQuat(-0.61063439f,-0.24089679f,0.27412045f,0.70281744f),FVector(0.00000f,0.00000f,57.00000f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("spine02"),FTransform(FQuat(-0.65946490f,-0.22132990f,0.24153240f,0.67659533f),FVector(1.15589f,-1.31896f,69.56446f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("spine01"),FTransform(FQuat(-0.74469626f,-0.17922398f,0.17212205f,0.61941928f),FVector(1.59890f,-1.49068f,82.24180f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("spine"),FTransform(FQuat(-0.81703246f,-0.13495924f,0.09525387f,0.55242252f),FVector(0.89696f,0.71040f,95.10677f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("neck"),FTransform(FQuat(-0.80531675f,-0.14333178f,0.10384648f,0.56580639f),FVector(-0.18161f,4.01492f,103.79213f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("head"),FTransform(FQuat(-0.82705283f,-0.01696488f,0.03390017f,0.56084460f),FVector(-0.98875f,6.28406f,110.49389f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("head_end"),FTransform(FQuat(0.82705265f,0.01696496f,-0.03390001f,-0.56084478f),FVector(-0.74593f,15.30923f,133.13035f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("headfront"),FTransform(FQuat(-0.03169976f,0.12104300f,0.99213362f,-0.00381617f),FVector(-0.98766f,16.70410f,107.91298f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("leftshoulder"),FTransform(FQuat(-0.14826216f,0.17962036f,0.72624189f,0.64678246f),FVector(4.20523f,3.43095f,98.69568f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("leftarm"),FTransform(FQuat(-0.09586614f,0.48752272f,0.80874139f,0.31475174f),FVector(20.57499f,5.06047f,97.55608f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("leftforearm"),FTransform(FQuat(-0.11439582f,-0.30695787f,0.93392038f,-0.14311957f),FVector(36.67419f,13.78378f,78.10034f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("lefthand"),FTransform(FQuat(-0.16042109f,-0.43272319f,0.88710076f,-0.00824248f),FVector(27.88816f,33.84103f,92.17144f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("rightshoulder"),FTransform(FQuat(-0.07280646f,-0.24125947f,-0.52354228f,0.81387746f),FVector(-3.48160f,1.03310f,99.58183f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("rightarm"),FTransform(FQuat(0.18726607f,-0.14079843f,-0.93282259f,0.27376854f),FVector(-17.98672f,-6.17926f,97.38958f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("rightforearm"),FTransform(FQuat(0.08904672f,0.19345669f,-0.96641523f,-0.14382887f),FVector(-30.83740f,16.55961f,87.14275f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("righthand"),FTransform(FQuat(0.07038821f,0.20638326f,-0.93483859f,-0.28022888f),FVector(-24.49015f,39.59260f,97.55542f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("leftupleg"),FTransform(FQuat(-0.94695276f,0.03606086f,-0.31624904f,-0.04434692f),FVector(7.07184f,6.80632f,47.85942f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("leftleg"),FTransform(FQuat(-0.81560647f,-0.16297190f,-0.25076902f,-0.49531928f),FVector(10.65758f,43.78071f,45.58242f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("leftfoot"),FTransform(FQuat(-0.91847277f,-0.01172389f,-0.39436719f,-0.02729098f),FVector(10.00023f,60.99410f,12.01150f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("lefttoebase"),FTransform(FQuat(-0.01801371f,0.35352844f,-0.93486154f,0.02696429f),FVector(10.00002f,76.75131f,11.07426f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("rightupleg"),FTransform(FQuat(-0.96275449f,-0.03391106f,-0.26803121f,-0.01063572f),FVector(-7.38856f,-6.70949f,47.69398f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("rightleg"),FTransform(FQuat(-0.86993515f,-0.12718014f,-0.27264872f,-0.39076939f),FVector(-9.62557f,30.73285f,46.24289f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("rightfoot"),FTransform(FQuat(-0.98120612f,-0.01953076f,-0.11572382f,-0.15317029f),FVector(-9.93219f,55.51715f,18.20308f)),EBoneSpaces::ComponentSpace);
 Mesh->SetBoneTransformByName(TEXT("righttoebase"),FTransform(FQuat(0.37557149f,0.20413214f,-0.86799854f,0.25269485f),FVector(-9.97720f,70.43354f,13.42416f)),EBoneSpaces::ComponentSpace);
 Mesh->RefreshBoneTransforms(); }
