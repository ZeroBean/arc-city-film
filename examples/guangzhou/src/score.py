"""Instrumental base score in F. sound.py fits it to the final Guangzhou cut."""
import numpy as np
import scipy.signal as sp
import scipy.ndimage as ndi
import soundfile as sf
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'build/base'
out.mkdir(parents=True,exist_ok=True)
R=48000
N=502*R//25
g=np.random.default_rng(120860)
pi=np.pi
tau=2*pi
voice,strings,bass,percussion,near,hall=np.zeros((6,N,2))
def line(sec):return np.arange(round(sec*R))/R
def hz(key):return 440*2**((key-69)/12)
def norm(x):return x/np.sqrt(np.mean(x*x)+1e-13)
def clip(x):return np.clip(x,0.,1.)
def rise(x):u=clip(x);return u*u*(3-2*u)
def filt(x,a,b):
    cut=[a,b] if a and b else (a or b)
    ftype='bandpass' if a and b else ('high' if a else 'low')
    return sp.sosfilt(sp.butter(2,cut,ftype,fs=R,output='sos'),x,axis=0)
def noise(t,a=None,b=None):return norm(filt(g.standard_normal(len(t)+500),a,b)[500:])
def lay(bus,at,x,gain,pan=0,room=.5,far=.3):
    j=round(at*R)
    angle=(pan+1)*pi/4
    y=(x*gain)[:,None]*np.array([np.cos(angle),np.sin(angle)])[None,:]*np.sqrt(2)
    if j<0:y=y[-j:];j=0
    y=y[:N-j]
    bus[j:j+len(y)]+=y
    near[j:j+len(y)]+=y*room
    hall[j:j+len(y)]+=y*far
def sing(at,midi,dur,level,pan=0,open_=1.,send=.66,vowel=0):
    # A sung detached syllable, glottal excitation plus a moving vocal envelope.
    t=line(dur+.082)
    u=t/dur
    f=hz(midi)
    bright=clip((f-363)/275)
    attack=g.uniform(.039,.051)*(dur/.185)**.34
    release=.059+.018*bright
    a=rise(t/attack)
    b=rise((dur+.024-t)/release)
    arc=rise(t/(.075+bright*.02))*rise((dur+.059-t)/.124)
    mouth=arc*.84+.16
    env=a*b*(.5+.5*np.sin(pi*clip(u+.08)))*np.exp(-1.03*u)
    env*=1+.045*noise(t,None,52)
    vibr=(27+11*bright)*np.sin(t*tau*g.uniform(5.6,6.45)+g.uniform(.6,2.48))
    # Short attacks start on the consonant breath and settle on the vowel.
    cents=(105+g.uniform(-21,18))*np.exp(-t/.022)-34*rise((u-.76)/.21)
    cents+=vibr+6.8*noise(t,None,37)+g.uniform(-4,4)
    ph=tau*np.cumsum(f*2**(cents/1200))/R
    ph+=.011*noise(t,125,3800)
    # Formant frequency and bandwidth vary with jaw opening, lip rounding and pitch.
    F1=513+(.95+.16*vowel)*228*mouth*open_+54*bright
    F2=1025+158*open_*mouth+82*bright+96*vowel
    F3=2660+vowel*175-235*bright+80*mouth
    F4=3460-70*bright+160*mouth+90*vowel
    F5=4290-105*bright+120*vowel
    if midi>=80:F1=.7*F1+.3*f
    y=0
    for h in range(1,int(10100/f)+1):
        fh=f*h
        # Parallel formants are smooth in frequency to preserve a lyrical legato within each syllable.
        def peak(center,width):return 1/(1+((fh-center)/width)**2)
        low=peak(F1,160)*1.13+peak(F2,171)*1.7+.36
        high=peak(F3,197)*.44+peak(F4,290)*1.08+peak(F5,280)*.71
        voicing=(low+high*(.3+.7*mouth)*open_)*h**(-1.03-.18*(1-mouth))
        if h==1:voicing*=1.26+.19*bright
        if h==2:voicing*=1.24-.20*bright
        if h==3:voicing*=1.37-.40*bright
        if h>3:voicing*=.72**(h-3)+peak(F4,304)*1.3+peak(7300,780)*.8
        if h>3:voicing*=1.22*(1-.38*bright)*mouth*b
        if h==2:voicing*=.85
        if h==3:voicing*=1.187-.974*bright
        if h==1:voicing*=.98+.28*bright
        y+=voicing*np.sin(h*ph+g.normal(.1,.32)+h*.15)
    y=norm(y*env)*np.sqrt(dur/(dur+.082))
    # Air before the vowel. Subtle intake of breath audible in the pauses.
    air=(noise(t,710,1350)*.94+noise(t,2050,4100)*.37+noise(t,5200,8400)*.16)
    y+=air*(.042*env+(.166+.04*bright)*rise(t/.007)*np.exp(-t/.027)+.011*rise((u-.6)/.15)*b)
    lay(voice,at,y,level,pan,.81,send)
def space(bus,seconds,start,amount,color):
    t=line(seconds)
    field=np.zeros_like(bus)
    for ch in [0,1]:
        z=noise(t,175,color)*np.exp(-t*6.908/seconds)
        z+=noise(t,100,1900)*np.exp(-t*5.9/seconds)*.67
        z*=rise(t/.023)
        z/=np.linalg.norm(z)
        for delay,gain in [(.001,.31),(.009,.24),(.017,.22),(.025,.15),(.031,.12),(.043,.115),(.067,.11),(.081,.09)]:
            z[int((delay+g.uniform(0,.005))*R)]+=gain*g.choice([1,-1])
        z=np.pad(z,(int(start*R),0))
        x=bus[:,ch]*.7+bus[:,1-ch]*.3
        field[:,ch]=sp.fftconvolve(x,z)[:N]
    return field*amount

# The cuts drive the entire acceleration. The tune expands into a four-note response.
cuts=[.10,1.28,2.32,3.36,3.80,4.04,4.28,4.80,5.40,5.92,6.48,7.08,7.6,
      8.16,8.76,9.08,9.48,9.80,10.24,10.72,11.04,11.44,11.76,12.08,12.52,
      12.80,13.04,13.36,13.68,13.96,14.28,14.52,14.80,15.08,15.36,15.60,15.80,16.]
notes=[65,74,69,65,72,74,69,67,65,74,72,69,67,65, 74,72,69,67,65,72,74,77,74,
       69,67,65,69,72,74,72,69,67,69,74,77,79,77,72]
for i,(at,k) in enumerate(zip(cuts,notes)):
    dur=.198 if i<4 else .179 if i<15 else .164 if i<31 else .131
    level=.117 if i<7 else .098 if i<15 else .094 if i<25 else .075
    if i==37: dur=.184;level=.117
    sing(at+.008+g.uniform(-.006,.009),k,dur,level*g.uniform(.925,1.06),.065*np.sin(i*2),.92 if k<=72 else .77,.61,g.uniform(-.26,.28))
for at,k in [(1.829,72),(2.856,67),(5.118,69),(6.18,67),(7.345,72),(7.883,69)]:
    sing(at,k,.165,.087,.067,.86,.6)
for at,k,v in [(16.845,62,.010),(16.984,65,.013),(17.107,69,.014),(17.228,72,.020)]:
    sing(at,k,.103,v,.24,.49,.48)
for at,k,v in [(17.36,65,.105),(17.93,74,.05),(18.25,72,.053),(18.60,69,.054),(18.957,67,.053),(19.37,65,.056)]:
    sing(at,k,.19,v*.69,-.05,.82,.80)
# Orchestral basses and a sine pedal, entering under the second call.
t=line(20.08)
low=hz(29)
p=tau*low*t+.098*np.sin(tau*t*.62)
pad=np.interp(t,[0,.44,1.32,2.35,4.14,6.5,8.77,10,12.96,14.84,15.84,16.025,17.31,17.39,18.97,19.28,19.68,20.08],
              [0,0,.006,.019,.059,.102,.201,.273,.312,.237,.165,0,0,.114,.105,.068,0,0])
for f,k,loc in [(1.,.97,0),(2.,.122,.08),(3.,.127,-.10),(4.,.038,.24),(5.,.038,-.41),(7.,.016,.22)]:
    lay(bass,0,(np.sin(p*f)*.82+np.sin(p*f*1.00069+.21)*.18)*pad,k,loc,.065,.016)
def bow(at,notes,duration,amount,attack=.3,release=.34,short=False):
    t=line(duration)
    y=np.zeros((2,len(t)))
    for j,key in enumerate(notes):
        f=hz(key)
        for a in range(2 if short else 4):
            width=.0029+.00085*(a%2)
            pan=(-1 if a%2==0 else 1)*(.22 if a<2 else .77)
            offset=g.uniform(.0,.018)
            phase0=g.uniform(0,tau)
            tone=f*(1.+g.normal(0,width))
            phase=tau*t*tone+tone/440*(g.uniform(.20,.51)*np.sin(t*tau*g.uniform(4.46,6.33)+phase0)+g.uniform(.4,.9)*np.sin(t*tau*.69+phase0))
            # A tilted saw spectrum with soft body formants.
            z=np.zeros_like(t)
            color=g.uniform(.91,1.34)
            for i in range(1,min(15,int(10200/f))):
                resonance=.74+.56*np.exp(-((f*i-504)/157)**2)+.68*np.exp(-((f*i-2580)/687)**2)
                z+=np.sin(phase*i+g.uniform(-.9,.9))*resonance/(i**color)
            z+=noise(t,1900,6000)*.029
            env=rise((t-offset)/attack)*rise((duration-t)/release)
            env*=.94+.06*np.sin(t*tau*g.uniform(1.8,2.7)+phase0)
            if short:env*=np.exp(-t/(duration*.53))
            y[0]+=z*env*np.cos(pi*.25*(1+pan))
            y[1]+=z*env*np.sin(pi*.25*(1+pan))
    y=norm(y)
    for ch in (0,1):lay(strings,at,y[ch],amount*.71,-1+2*ch,.56,.72)
bow(3.15,[60,65,69,77],2.78,.014,1.17,.99)
bow(4.42,[50,57,65,72],3.45,.019,1.32,1.31)
bow(6.63,[48,55,60,67,77],2.91,.023,1.01,.74)
bow(8.38,[43,50,57,62,70],2.80,.030,.36,.77)
bow(10.17,[48,55,59,62,67],2.76,.033,.8,.6)
bow(12.14,[41,48,57,65,72],2.61,.043,.35,.56)
bow(13.84,[43,55,58,62,67,77],1.63,.045,.31,.45)
bow(15.07,[48,55,62,67,72,79],.925,.065,.25,.044)
bow(17.322,[41,48,53,57,60,65],2.24,.008,.105,.44)
for i,at in enumerate(cuts[14:37]):
    span=cuts[i+15]-at
    key=[50,57,53,50,48,55,53,48,46,53,48,53,41,48,53,57,43,55,50,58,48,55,60][i]
    level=.021+.036*(i/22)**1.7
    bow(at-.008,[key,key+12],span*.93,level,.026,.085,True)
    if i>=8:bow(at+span*.40,[key+19,key+24],span*.55,level*.64,.023,.048,True)
# Cymbal air, muted bass drum and body of bow attacks.
def roll(at,duration,amp,cutoff=15400):
    t=line(duration)
    for pan in [-.77,.77]:
        z=noise(t,5000,cutoff)*.35+noise(t,2200,6900)*.48+noise(t,510,2300)*.31
        z*=rise(t/(duration*.93))**1.9*rise((duration-t)/.059)
        lay(percussion,at,z,amp*.56,pan,.47,.15)
def floor(at,gain,mid,bright):
    t=line(.84)
    q=tau*(mid*t+74*.024*(1-np.exp(-t/.024))+29*.10*(1-np.exp(-t/.10)))
    z=(np.sin(q)*1.18+.54*np.sin(q*1.509+.13)+.22*np.sin(q*2.12+.55))*np.exp(-t/.149)
    z+=noise(t,50,460)*.44*np.exp(-t/.071)+noise(t,480,4210)*.16*bright*np.exp(-t/.015)
    z*=rise(t/.0025)*rise((.84-t)/.117)
    lay(percussion,at,z,gain,0,.39,.28)
def stroke(at,gain,pan):
    t=line(.163)
    z=noise(t,160,875)*np.exp(-t/.029)+noise(t,2900,8350)*.64*np.exp(-t/.019)+noise(t,700,3900)*.53*np.exp(-t/.038)
    z+=np.sin(t*tau*251)*.67*np.exp(-t/.021)
    lay(percussion,at,z*rise(t/.002)*rise((.163-t)/.022),gain,pan,.46,.41)
for a,d,v in [(2.36,2.31,.009),(5.22,1.53,.013),(7.48,1.33,.022),(9.65,1.10,.015),(11.63,1.47,.019),(13.08,1.76,.029),(14.26,1.73,.075)]:roll(a,d,v)
for i,at in enumerate([4.28,6.48,8.76,9.48,10.24,11.04,11.76,12.52,13.04,13.68,14.28,14.8,15.36,15.60,15.8,17.34]):
    floor(at,.044+min(i,13)*.007 if i!=15 else .124,g.uniform(59,78) if i!=15 else 45,1.15 if i<15 else .4)
for i,at in enumerate(cuts[15:37]):
    v=.012+.068*(i/21)**2.6
    stroke(at+.007,v,.32*(-1)**i)
    if i>11:stroke(at+.094,v*.36,-.49)
# Hold the last high syllable in the room as the band stops.
drop=1-rise((t-15.975)/.061)+rise((t-17.273)/.05)
damp=1-.64*rise((t-16.073)/.349)+.64*rise((t-16.59)/.421)
rev=space(near,.69,.014,.197,7800)+space(hall,2.28,.027,.342,6200)
voice=voice-(.58*rise((t-17.56)/.2))[:,None]*filt(voice,780,None)
mix=voice+rev*damp[:,None]+(strings*.79+percussion+bass)*drop[:,None]
mix=filt(mix,23,16000)
mix*=1.10
mix=np.tanh(mix*1.43)*.92
p=ndi.maximum_filter1d(np.max(np.abs(mix),axis=1),size=int(.018*R))
mix*=ndi.uniform_filter1d(np.minimum(1,.866/(p+1e-7)),size=int(.009*R))[:,None]
mix*=rise((20.08-t)/.37)[:,None]
sf.write(out/'score.wav',mix,R,subtype='PCM_24')
print('frames',len(mix),'duration',len(mix)/R,'RMS dB',20*np.log10(np.sqrt(np.mean(mix*mix))),'peak dB',20*np.log10(abs(mix).max()))
