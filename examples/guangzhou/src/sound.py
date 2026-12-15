"""Guangzhou, a 500-frame mix. The score is the original local composition.
All spot sounds below are generated as resonating modes and noise fields."""
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal as sp

root = Path(__file__).resolve().parents[1]
out = root/'build/audio'
out.mkdir(parents=True, exist_ok=True)
master, R = sf.read(root/'build/base/score.wav', always_2d=True)
assert R == 48000 and master.shape == (502 * (R // 25), 2)
music = sp.resample_poly(master, 500, 502, axis=0, window=('kaiser', 10.0))
N = 20 * R
assert music.shape == (N, 2)
rng = np.random.default_rng(20261215)
tau = np.pi*2
fx = np.zeros_like(music)


def time(sec):
    return np.arange(round(sec*R)) / R


def ease(u):
    u = np.clip(u, 0, 1)
    return u*u*(3 - 2*u)


def band(t, lo, hi):
    sos = sp.butter(3, [lo, hi], btype='bandpass', fs=R, output='sos')
    z = sp.sosfilt(sos, rng.standard_normal(len(t) + 1600))[1600:]
    return z / max(z.std(), 1.e-9)


def place(at, wave, pan, gain):
    i = round(R*at)
    width = np.sqrt([1.-pan, 1.+pan])
    fx[i:i+len(wave)] += gain * wave[:, None] * width


def shell(at, f, gain, damping, pan, dry=1.):
    # Close doublets give the earthen body a slow beating after the impact.
    t = time(min(1.68, 20.-at))
    y = np.zeros_like(t)
    for partial, amp, decay in [(1., 1, .284), (1.0026, .39, .223),
                                (1.93, .54, .102), (2.75, .34, .057),
                                (4.023, .26, .036), (5.51, .113, .022)]:
        y += amp * np.sin(tau*(partial*f*t + .011)) * np.exp(-t/(decay*damping))
    contact = band(t, 1050, 9900)*np.exp(-t/.0024)
    contact += .42*band(t, 380, 1790)*np.exp(-t/.006)
    y += dry*.91*contact
    place(at, y*ease(t/.00048)*ease((t[-1]-t)/.05), pan, gain)


# Stereo wash on the first horizon. A close stream replaces the open water.
for side in [-1, 1]:
    t = time(1.53)
    wash = .88*band(t, 110, 368)+.67*band(t, 490, 1950)+.31*band(t, 2200, 6000)
    swell = .42+.47*np.exp(-((t-.66-.14*side)/.245)**2)+.12*band(t, 1.6, 7)
    place(0., wash*swell*ease(t/.042)*ease((1.52-t)/.4), side*.73, .012)
t = time(.92)
s = .61*band(t, 470, 1630)+.74*band(t, 1600, 5500)+.22*band(t, 5700, 9900)
s *= ease(t/.132)*ease((.92-t)/.24)*np.clip(.8+.2*band(t, 5, 19), .2, 1.4)
place(1.178, s, .11, .011)
# Air bubbles pinched off by two different-sized moving water surfaces.
for left, right, count, freq, width, level in [(.048, 1.25, 104, 760, .76, .012),
                                               (1.255, 2.056, 208, 1550, .17, .014)]:
    for _ in range(count):
        dt = rng.random()
        t = time(.059)
        f = freq*rng.lognormal(0, .48)*(1+.22*dt)
        osc = np.sin(tau*f*(t+.11*(t-.005*(1-np.exp(-t/.005)))))
        z = osc*np.exp(-t/(.0046*np.sqrt(900/f)))*ease(t/.00051)
        place(left+(right-left)*dt, z, rng.uniform(-width, width),
              level*rng.uniform(.24, 1.17)*np.sin(np.pi*dt)**.47)
shell(2.104, 1398., .039, .65, .18, .71)
shell(2.151, 1401., .009, .48, .22, .37)


# Two struck courses answer the score quietly, leaving the melody exposed.
def strings(at, key, strength, pan):
    t = time(1.19)
    f = 440*2**((key-69)/12)*502/500
    tone = np.zeros_like(t)
    for detune in (.9987, 1.0013):
        for k in range(1, 10):
            env = np.exp(-t*(2.3+1.09*k))
            phase = tau*f*k*detune*np.sqrt(1+.00021*k*k)*t + rng.uniform(-.05, .05)
            tone += np.sin(phase)*env*np.sin(k*.72)/(k**.82)
    tone += .41*band(t, 1370, 6100)*np.exp(-t/.006)
    place(at, tone*ease(t/.0017)*ease((t[-1]-t)/.16), pan, strength)


for event in [(5.89, 74, .022, -.23), (6.157, 69, .017, .31),
              (8.722, 74, .019, -.21), (8.822, 77, .011, .22),
              (17.277, 65, .027, -.19), (17.858, 74, .016, .13),
              (18.174, 72, .012, -.22)]:
    strings(*event)


# Muted grace note, resonant skin, one lighter rim reply.
def drum(at, f, gain, pan):
    t = time(.70)
    u = t+.026*(1-np.exp(-t/.041))
    skin = sum(amt*np.sin(tau*f*k*u)*np.exp(-t/q) for k, amt, q in
               [(1., 1., .115), (1.596, .58, .093), (2.137, .44, .075), (2.91, .32, .051)])
    skin += .32*band(t, 108, 880)*np.exp(-t/.034)
    skin += .41*band(t, 1240, 6530)*np.exp(-t/.008)
    place(at, skin*ease(t/.0012)*ease((.7-t)/.07), pan, gain)


drum(9.374, 149., .041, -.16)
drum(9.440, 114., .114, .03)
drum(9.754, 136., .061, .15)

# The grain rebounds once. The second contact excites the same bowl.
shell(16.540, 1049., .084, .99, -.014, 1.1)
shell(16.614, 1049., .029, .74, .022, .92)
# Dry brush following the calligraphic strokes, then just the rim's ring.
for at, dur, gain, pan in [(17.274, .34, .009, -.14), (17.516, .40, .006, .12)]:
    t = time(dur)
    z = .75*band(t, 1630, 4340)+.54*band(t, 3500, 9800)
    z *= np.clip(.77+band(t, 16, 89)*.27, .09, 1.28)
    place(at, z*np.sin(np.pi*t/dur)**1.34, pan, gain)
shell(18.238, 1049., .022, 1.23, .12, .08)
# Short early reflections of the close sounds, without sending the score twice.
ambience = np.zeros_like(fx)
for seconds, gain in [(.0121, .136), (.0278, .087), (.0582, .069), (.0881, .045), (.115, .021)]:
    j = round(R*seconds)
    ambience[j:] += fx[:-j, ::-1]*gain
t = time(20)
# Retain the actual cadence, pull the choir back as the grain drops.
duck = 1-.57*ease((t-15.906)/.156)*ease((17.28-t)/.46)
audio = music*duck[:,None] + fx + ambience
audio *= ease((20.-t)/.08)[:,None]
audio *= min(1., .823 / np.max(abs(audio)))
assert np.isfinite(audio).all() and audio.shape == (960000, 2)
sf.write(out/'score.wav', audio, R, subtype='PCM_24')
print('duration', len(audio)/R, 'peak dBFS', 20*np.log10(abs(audio).max()),
      'RMS dBFS', 10*np.log10((audio**2).mean()))
