import os,json,subprocess,hashlib
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.ndimage import gaussian_filter1d

OUT=Path('D:/dvor2007_work/auto/s31'); OUT.mkdir(exist_ok=True,parents=True)
os.environ['HF_HOME']=str(OUT/'hf_cache')
os.environ['TEMP']=os.environ['TMP']='D:/dvor2007_work/tmp'
src=Path('C:/Users/pauul/Downloads/sasha_hello.mp3')
wav=OUT/'Sasha_Hello.wav'
subprocess.run(['ffmpeg','-y','-v','error','-i',str(src),'-ac','1','-ar','48000','-c:a','pcm_s16le',str(wav)],check=True)
y,sr=sf.read(wav)
from faster_whisper import WhisperModel
model=WhisperModel('base',device='cpu',compute_type='int8',cpu_threads=6,download_root=str(OUT/'hf_cache'))
segments,info=model.transcribe(str(wav),language='ru',beam_size=5,word_timestamps=True,vad_filter=False,initial_prompt='О, привет! Там что, дождь? Блин, а я зонт дома забыла…')
words=[dict(text=w.word.strip(),start=round(w.start,3),end=round(w.end,3),probability=round(w.probability,3)) for s in segments for w in s.words]
hop=sr//60
rms=np.array([np.sqrt(np.mean(y[i:i+hop]**2)) for i in range(0,len(y),hop)])
env=np.clip((rms-.007)/max(np.percentile(rms,92)-.007,.01),0,1)
env=gaussian_filter1d(env,.65)
# The envelope is speech energy, not a claim of phoneme recognition. Word cues supply rounding/width.
report=dict(duration=len(y)/sr,peak_db=float(20*np.log10(max(np.abs(y)))),rms_db=float(20*np.log10(np.sqrt(np.mean(y*y)))),rate=sr,sha256=hashlib.sha256(src.read_bytes()).hexdigest(),words=words,envelope_hz=60,envelope=[round(float(v),4) for v in env])
(OUT/'audio_analysis.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='envelope'},ensure_ascii=True),flush=True)
