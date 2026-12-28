"""Render the four original 15 s cues. Requires NumPy, SciPy and SoundFile."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt
import soundfile as sf

RATE = 48000
LENGTH = 15
# (chord changes in seconds, MIDI notes), solo entries (onset, pitch, length).
# Each scene is scored to the cut. Edit these lists, then rerun score.py.
CUES = {
    "canopy": (
        [(0,[43,55,59,62]),(2.45,[48,55,62,64]),(4.6,[40,52,55,62]),
         (7.3,[38,50,57,60]),(9.85,[48,55,59,64]),(12.2,[43,55,59,62,69])],
        [(0.25,71,.3),(.67,74,.29),(1.06,79,.69),(2.25,76,.25),(2.7,74,.68),
         (3.5,71,.57),(5.5,67,.76),(6.5,64,.43),(7.83,62,1.33),
         (9.97,72,.26),(10.33,76,.34),(10.74,79,.4),(11.16,83,.64),
         (12.2,81,.32),(12.75,79,1.14),(13.37,86,.37)]),
    "quay": (
        [(0,[41,53,57,60,67]),(2.3,[45,55,60,64]),(4.7,[38,53,57,60]),
         (7.4,[43,53,58,62]),(9.92,[46,53,57,62]),(12.45,[41,53,57,60,67])],
        [(.12,72,.35),(.66,76,.65),(1.65,74,.37),(2.6,69,.85),(3.75,67,.4),
         (5.32,65,.71),(6.36,69,.36),(7.46,70,1.23),(9,67,.42),
         (10.07,74,.63),(10.95,77,.52),(11.8,76,.36),(12.48,72,1.1),(13.15,69,.83)]),
    "crystal": (
        [(0,[33,45,52,59]),(3.2,[36,52,55,62]),(6.2,[41,48,57,64]),
         (9.9,[40,50,55,59]),(12.15,[33,45,52,60,64])],
        [(1.42,76,.78),(2.8,71,.7),(4.37,67,1.3),(5.92,69,1.2),
         (7.8,72,.5),(8.65,76,1.15),(10.41,74,.84),(11.6,71,.62),(12.6,69,1.57)]),
    "shrine": (
        [(0,[38,45,57]),(4.72,[41,48,57,65]),(7.33,[43,50,57,62]),
         (10,[36,48,55,62]),(12,[38,45,57,64])],
        [(.47,62,1.5),(2.4,69,.45),(3.46,67,.94),(5.02,72,.73),(5.84,74,1.17),
         (7.35,81,.58),(8.19,79,1.0),(10.7,74,.89),(12.02,69,.98),(12.64,64,.8)])
}


def render(key, out):
    if out.exists():
        raise FileExistsError(f'Choose a new --out path to keep {out}')
    rng = np.random.default_rng(312)
    cue = np.zeros((LENGTH*RATE, 2))
    chords, solo = CUES[key]

    def note(at, midi, sustain, gain, voice, pan):
        start = int(at*RATE)
        n = min(len(cue)-start, int((sustain+1.8)*RATE))
        t = np.arange(n)/RATE
        hz = 440*2**((midi-69)/12)
        phase = 2*np.pi*hz*t
        release = np.exp(-np.maximum(0,t-sustain)*3.4)
        if voice == 'bow':
            # Slow ensemble swell with opposing detuning, panned across the chord.
            y = sum(np.sin(phase*d+.11*np.sin(t*29))/3 for d in [.996,1,1.004])
            y += .21*np.sin(phase*2.001)+.08*np.sin(phase*3.002)
            y *= (1-np.exp(-3.5*t))*release
        elif voice == 'air':
            vibrato = .18*np.sin(t*31)*(1-np.exp(-4*t))
            y = np.sin(phase+vibrato)+.17*np.sin(2*phase+vibrato)
            y *= (1-np.exp(-18*t))*np.exp(-.72*t)*release**3
        else:
            ratios = {'wood':[1,4.02,9.8], 'keys':[1,2.001,3.01,4.04],
                      'bell':[1,2.01,3.94,6.11], 'pluck':[1,2,3,4,6]}[voice]
            decay = {'wood':4.8,'keys':1.3,'bell':1.68,'pluck':2.52}[voice]
            y = sum(np.sin(phase*r)*np.exp(-decay*t*(1+i*.9))/(1+1.5*i)
                    for i,r in enumerate(ratios))
            y *= (1-np.exp(-650*t))*release
        cue[start:start+n] += gain*y[:,None]*np.sqrt([1-pan,pan])

    for i,(at,chord) in enumerate(chords):
        span = (chords[i+1][0] if i+1<len(chords) else 13.65)-at
        for j,pitch in enumerate(chord):
            note(at+.019*j,pitch,span,.115 if j else .17,'bow',.5 if not j else .2+.15*j)
        if key != 'shrine':
            for j,pitch in enumerate(chord):
                note(at+.34*j,pitch+12,1.0,.145 if j else .23,
                     'wood' if key=='canopy' else 'keys',.28+.08*j)
    for i,(at,pitch,span) in enumerate(solo):
        voice = {'canopy':'air','quay':'bell','crystal':'keys','shrine':'pluck'}[key]
        note(at,pitch,span,.30 if voice=='air' else .4,voice,.49+.07*np.sin(i))
        if key=='canopy':
            note(at,pitch-12,.71,.31,'wood',.65)
        elif key=='quay' and at>9:
            note(at+.12,pitch-12,.8,.16,'air',.33)
        elif key=='crystal':
            note(at+.026,pitch-12,span,.17,'keys',.33)
        elif key=='shrine' and 4<at<10:
            note(at+.18,pitch-12,span,.14,'air',.6)
    # Diffuse stereo tails with a little pre-delay. Preserve the leading attack.
    for side in range(2):
        t = np.arange(2*RATE)/RATE
        tail = rng.normal(size=t.size)*np.exp(-t*3.2)*(t>.023)
        tail = sosfilt(butter(2,4100,fs=RATE,output='sos'),tail)
        tail /= np.linalg.norm(tail)
        cue[:,side] += .24*fftconvolve(cue[:,side],tail)[:len(cue)]
    cue[-RATE:] *= np.linspace(1,0,RATE)[:,None]**2
    sf.write(out, .85*cue/np.max(np.abs(cue)), RATE, subtype='PCM_16')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('study',type=Path,nargs='?',default=Path(__file__).parent)
    parser.add_argument('--out',type=Path,default=Path('new-score.flac'))
    args = parser.parse_args()
    render(json.loads((args.study/'study.json').read_text(encoding='utf8'))['key'],args.out)
