# Stage 40: when a strike takes only a share of the clip's bend of the back, the arms keep what they do against the chest,
# not against the ground. (The zombie scratch is recorded bent double: its arms, laid in mesh space onto an upright body,
# simply hung down and the swipe was gone.)
import io


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)


B = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
s = io.open(B + 'DvorBlendAnim.cpp', encoding='utf-8').read()
s = sub(s, '''   FTransform T=CS.GetComponentSpaceTransform(X);
   // the first five are the back, the neck and the head: a move may take only a share of their bend
   T.SetRotation(FQuat::Slerp(T.GetRotation(),CB.GetComponentSpaceTransform(X).GetRotation(),W*UpperW[I]*(I<5?FMath::Clamp(A.Lean,0.f,1.f):1.f)).GetNormalized());''',
        '''   FTransform T=CS.GetComponentSpaceTransform(X);
   const float Bend=FMath::Clamp(A.Lean,0.f,1.f);
   FQuat Want=CB.GetComponentSpaceTransform(X).GetRotation();
   if(I>=5&&Bend<.999f)
   {
    // with a straighter back the arms keep what they do against the chest, not against the ground
    const FQuat Rel=(CS.GetComponentSpaceTransform(BC.GetParentBoneIndex(X)).GetRotation()*Clip[X].GetRotation()).GetNormalized();
    Want=FQuat::Slerp(Rel,Want,Bend);
   }
   // the first five are the back, the neck and the head: a move may take only a share of their bend
   T.SetRotation(FQuat::Slerp(T.GetRotation(),Want,W*UpperW[I]*(I<5?Bend:1.f)).GetNormalized());''')
io.open(B + 'DvorBlendAnim.cpp', 'w', encoding='utf-8', newline='').write(s)
s = io.open(B + 'DvorMoves.h', encoding='utf-8').read()
s = sub(s, '''	float Lean = 1.f;                   // share of the clip's bend of the back, the neck and the head (the arms are always the clip)''',
        '''	float Lean = 1.f;                   // share of the clip's bend of the back, the neck and the head; below 1 the arms move against the chest''')
io.open(B + 'DvorMoves.h', 'w', encoding='utf-8', newline='').write(s)
print('arms ok')
