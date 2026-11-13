from pathlib import Path
import json
d=json.loads(Path('D:/dvor2007_work/auto/s31/audio_analysis.json').read_text('utf8'))
a=[round(v*255) for v in d['envelope']]
lines=[','.join(str(v) for v in a[i:i+24]) for i in range(0,len(a),24)]
text='''#pragma once
// Generated from the user-provided sasha_hello.mp3, decoded without timing or pitch changes.
// 60 Hz smoothed RMS envelope. This is amplitude-driven speech with hand-authored word shapes.
// Source SHA256: '''+d['sha256']+'''
namespace SashaHello31 {
constexpr float Duration='''+str(d['duration'])+'''f;
constexpr uint8 Energy[]={
'''+',\n'.join(lines)+'''
};
inline float Envelope(float Time) {
 if(Time<0.f||Time>=Duration)return 0.f;
 constexpr int32 Count=UE_ARRAY_COUNT(Energy);
 const float Frame=Time*60.f;const int32 I=FMath::Clamp(FMath::FloorToInt(Frame),0,Count-1);
 return FMath::Lerp(float(Energy[I]),float(Energy[FMath::Min(I+1,Count-1)]),Frame-I)/255.f;
}
}
'''
Path('E:/dvor2007/Dvor2007/Source/Dvor2007/SashaHelloTiming.h').write_text(text,encoding='utf8')
