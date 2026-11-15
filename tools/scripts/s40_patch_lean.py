# Stage 40: a strike may take only a share of the clip's bend of the back (the zombie scratch folds the body in two, which
# reads as a bow on an upright furry next to the hero); the body never comes closer than two bodies and a forearm.
import io


def sub(s, old, new, n=1):
    assert s.count(old) == n, (old[:90], s.count(old))
    return s.replace(old, new)


B = 'E:/dvor2007/Dvor2007/Source/Dvor2007/'
s = io.open(B + 'DvorMoves.h', encoding='utf-8').read()
s = sub(s, '''	float Pelvis = .6f;                 // share of the clip's pelvis (crouch, turn) that goes into the body
''', '''	float Pelvis = .6f;                 // share of the clip's pelvis (crouch, turn) that goes into the body
	float Lean = 1.f;                   // share of the clip's bend of the back (the arms and the head are always the clip)
''')
io.open(B + 'DvorMoves.h', 'w', encoding='utf-8', newline='').write(s)

s = io.open(B + 'DvorMoves.cpp', encoding='utf-8').read()
s = sub(s, '''			if (M.Seq && !M.Next) M.End = FMath::Min(M.End, float(M.Seq->GetPlayLength()) - .01f);
''', '''			if (M.Seq && !M.Next) M.End = FMath::Min(M.End, float(M.Seq->GetPlayLength()) - .01f);
			// the zombie scratch folds the body in two and the hook dives: on an upright furry half of that is plenty
			if (FCString::Stricmp(R.Key, TEXT("scratch")) == 0) M.Lean = .45f;
			else if (FCString::Stricmp(R.Key, TEXT("hook")) == 0) M.Lean = .8f;
''')
s = sub(s, '''		M.Reach = PawReach(M.Seq, M.Contact, BC);
		S->Strikes.Add(M);''', '''		M.Reach = PawReach(M.Seq, M.Contact, BC) - (1.f - M.Lean) * 25.f;   // a straighter back reaches less far
		S->Strikes.Add(M);''')
io.open(B + 'DvorMoves.cpp', 'w', encoding='utf-8', newline='').write(s)

s = io.open(B + 'DvorBlendAnim.h', encoding='utf-8').read()
s = sub(s, ''' struct FAct { const UAnimSequence* Seq=nullptr; float Time=0.f,Weight=0.f,Legs=0.f,Pelvis=.6f,RefTime=0.f; bool bAdditive=false; };''',
        ''' struct FAct { const UAnimSequence* Seq=nullptr; float Time=0.f,Weight=0.f,Legs=0.f,Pelvis=.6f,Lean=1.f,RefTime=0.f; bool bAdditive=false; };''')
s = sub(s, '''  *  Pelvis: share of the clip's pelvis (crouch, turn) that goes into the body.
''', '''  *  Pelvis: share of the clip's pelvis (crouch, turn) that goes into the body. Lean: share of its bend of the back.
''')
io.open(B + 'DvorBlendAnim.h', 'w', encoding='utf-8', newline='').write(s)

s = io.open(B + 'DvorBlendAnim.cpp', encoding='utf-8').read()
s = sub(s, '''   T.SetRotation(FQuat::Slerp(T.GetRotation(),CB.GetComponentSpaceTransform(X).GetRotation(),W*UpperW[I]).GetNormalized());''',
        '''   // the first three are the back: a move may take only a share of its bend
   T.SetRotation(FQuat::Slerp(T.GetRotation(),CB.GetComponentSpaceTransform(X).GetRotation(),W*UpperW[I]*(I<3?FMath::Clamp(A.Lean,0.f,1.f):1.f)).GetNormalized());''')
io.open(B + 'DvorBlendAnim.cpp', 'w', encoding='utf-8', newline='').write(s)

s = io.open(B + 'DvorEnemy.cpp', encoding='utf-8').read()
s = sub(s, '''  Slot.Seq=M->At(Clip,Slot.Time);Slot.Weight=W;Slot.Legs=M->Legs;Slot.Pelvis=M->Pelvis;Slot.bAdditive=M->bAdditive;''',
        '''  Slot.Seq=M->At(Clip,Slot.Time);Slot.Weight=W;Slot.Legs=M->Legs;Slot.Pelvis=M->Pelvis;Slot.Lean=M->Lean;Slot.bAdditive=M->bAdditive;''')
s = sub(s, '''FMath::Max(M->Reach+HeroR-6.f,HeroR+50.f)''', '''FMath::Max(M->Reach+HeroR-6.f,HeroR+62.f)''')
io.open(B + 'DvorEnemy.cpp', 'w', encoding='utf-8', newline='').write(s)
print('lean ok')
