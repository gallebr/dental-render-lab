"""Render a narration from an episode manifest with no paid services."""
import json,pathlib,subprocess as sp,sys,math
d=json.loads(pathlib.Path(sys.argv[1]).read_text());out=pathlib.Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
lines=[s['narration'] for s in d['scenes']];sec=d['scene_seconds'];engine='Kokoro em_alex'
def run(cmd,**kw):return sp.run(cmd,check=True,**kw)
try:
    from kokoro import KPipeline
    import soundfile as sf,numpy as np
    p=KPipeline(lang_code='e')
    for i,line in enumerate(lines):
        audio=[x.audio.numpy() if hasattr(x.audio,'numpy') else x.audio for x in p(line,voice='em_alex')]
        sf.write(out/f'raw{i}.wav',np.concatenate(audio),24000)
except Exception as e:
    print('Kokoro fallback:',e);engine='Piper es_MX-claude-high'
    run(['/tmp/voice/bin/python','-m','piper.download_voices','es_MX-claude-high'],cwd='/tmp')
    for i,line in enumerate(lines):
        run(['/tmp/voice/bin/python','-m','piper','-m','/tmp/es_MX-claude-high.onnx','-f',str(out/f'raw{i}.wav')],input=line,text=True)
timing=[]
for i,line in enumerate(lines):
    src=out/f'raw{i}.wav'
    length=float(sp.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(src)]))
    rate=max(.85,length/(sec-.38))
    if rate>1.65:raise ValueError(f'Scene {i+1} narration too long; shorten script instead of clipping')
    run(['ffmpeg','-v','error','-y','-i',str(src),'-af',f'atempo={rate},loudnorm=I=-16:TP=-1.5:LRA=7,adelay=100,apad','-t',str(sec),'-ar','48000','-ac','1',str(out/f'voice{i}.wav')])
    timing.append({'scene':i+1,'start':i*sec,'end':(i+1)*sec,'raw_seconds':length,'tempo':rate})
(out/'audio-list.txt').write_text(''.join(f"file 'voice{i}.wav'\n" for i in range(len(lines))))
run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(out/'audio-list.txt'),'-c:a','pcm_s16le',str(out/'narration.wav')])
(out/'voice-report.json').write_text(json.dumps({'engine':engine,'timing':timing,'note':'Accent and subjective quality not validated; captions timed by scene, not word alignment'},indent=2))
