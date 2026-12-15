"""Decode and check picture/sound lengths, actual hard cuts, and intrashot luminance."""
import subprocess as sp, numpy as np, json, sys, pathlib
p=pathlib.Path(sys.argv[1])
info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',p]))
v,a=info['streams']
assert v['codec_name']=='h264' and v['nb_frames']=='500' and a['codec_name']=='aac'
assert int(a['sample_rate'])==48000 and a['channels']==2 and v['r_frame_rate']=='25/1'
assert all(abs(float(st['duration'])-20)<.001 for st in [a,v])
frames=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-xerror','-i',p,'-vf','scale=320:180:flags=area','-pix_fmt','rgb24','-f','rawvideo','-']),np.uint8).reshape(-1,180,320,3)
assert len(frames)==500
delta=np.abs(np.diff(frames.astype(np.int16),axis=0)).mean((1,2,3))
cuts=np.sort(np.argsort(delta)[-37:])+1
rows=json.loads((p.parent/'时间线.json').read_text())['shots']
expected=[s['入帧'] for s in rows[1:]]
print(p, v['width'],v['height'],v['nb_frames'],a['duration'],'s')
print('actual',cuts.tolist())
print('least cut delta',delta[cuts-1].min(),'peak within',np.delete(delta,cuts-1).max())
print('mean brightness range',min(frames.mean((1,2,3))),max(frames.mean((1,2,3))))
assert list(cuts)==expected
assert min(frames.mean((1,2,3)))>15
s=sp.check_output(['ffmpeg','-v','error','-xerror','-i',p,'-vn','-ac','2','-ar','48000','-f','f32le','-'])
audio=np.frombuffer(s,dtype=np.float32)
assert (960000<=len(audio)//2<=961024) and max(abs(audio))<1. and np.std(audio)>.03
print('decoded samples per ch',len(audio)//2,'peak',np.max(np.abs(audio)),'rms',audio.std(),'PASS')
