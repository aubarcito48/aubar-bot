"""Audio activity and continuous whole-frame speech, using Aubar's own footage.

This is open/closed timing, not phoneme or viseme recognition. Source offsets
are relative to PORTRAIT_SPEECH (original video frames 36..215 at 24 fps).
Closures were visually reviewed on the decoded bank, with eyes open.
"""
import math

import numpy as np

FPS = 24
FRAME_COUNT = 180
REST_FRAME = 32
SMILE_FRAMES = frozenset((*range(38, 62), *range(76, 91), *range(156, 172)))
CLOSED = frozenset((0, 1, 25, 26, 30, 31, 32, 33, 62, 63, 88, 89, 90, 103, 104, 105,
                    110, 111, 115, 116, 125, 126, 127, 128, 129, 130, 131,
                    132, 146, 147, 148, 149, 150, 151, 152, 153))


def audio_activity(samples, sample_rate):
    """24 Hz activity; keep quiet intervals of at least two frames (~83 ms)."""
    samples = np.asarray(samples, dtype=np.float32)
    if (samples.ndim != 1 or not len(samples) or not np.isfinite(samples).all()
            or type(sample_rate) is not int or not 8000 <= sample_rate <= 96000
            or len(samples) / sample_rate > 300):
        raise ValueError('Audio de habla inválido.')
    count = math.ceil(len(samples) * FPS / sample_rate)
    rms = np.array([np.sqrt(np.mean(samples[int(i*sample_rate/FPS):
                                            min(len(samples), max(int(i*sample_rate/FPS)+1, int((i+1)*sample_rate/FPS)))] ** 2))
                    for i in range(count)])
    threshold = max(1e-5, min(.003, float(np.quantile(rms, .9)) * .025))
    active = (rms > threshold).tolist()
    # A one-frame dip is usually within a word; avoid chatter on tiny dips.
    for i in range(1, count-1):
        if not active[i] and active[i-1] and active[i+1]:
            active[i] = True
    return active


def plan_frames(activity, *, smile=False):
    """Bounded beam search: native forward steps, small skips and quiet holds.

    Lookahead comes from planning the complete audio before playback. Never
    select an unrelated pose or reverse the video to reach a mouth shape.
    """
    if not activity or len(activity) > FPS*300 or any(type(x) is not bool for x in activity):
        raise ValueError('Actividad de habla inválida.')
    # (source frame, consecutive holds, frames since last skip).
    # Short words need a shorter native opening/closure than long sentences.
    # Pick the entry phase before playback, preferring the resting pose.
    entry = 33 if smile else REST_FRAME
    states = {(frame, 0, 4): .15*min(abs(frame-entry), FRAME_COUNT-abs(frame-entry))
              for frame in sorted(CLOSED)}
    history = []
    for tick, active in enumerate(activity):
        candidates = {}
        for state, cost in states.items():
            source, held, run = state
            for step in (0, 1, 2):
                if (step == 0 and active and held >= 2) or (step == 2 and run < 4):
                    continue
                frame = (source+step) % FRAME_COUNT
                closed = frame in CLOSED
                emission = (1.2 if closed else 0.) if active else (0. if closed else 8.)
                # A gentle preference, subordinate to mouth closure. One brief
                # native smiling passage, then the unchanged forward policy.
                if smile and tick < 30 and active and frame not in SMILE_FRAMES:
                    emission += .5
                transition = .45 if step == 2 else .7 if step == 0 and active else 0.
                key = (frame, min(2, held+1) if step == 0 else 0, 0 if step == 2 else min(4, run+1))
                score = cost + emission + transition
                if key not in candidates or score < candidates[key][0]:
                    candidates[key] = (score, state)
        ordered = sorted(candidates, key=lambda key: candidates[key][0])
        # Retain alternatives at each source position: cost-only pruning can
        # discard the slower path that reaches a closure at the next pause.
        by_source = {}
        for key in ordered:
            by_source.setdefault(key[0], key)
        best = list(dict.fromkeys((*by_source.values(), *ordered[:96])))
        history.append({key: candidates[key][1] for key in best})
        states = {key: candidates[key][0] for key in best}
    state = min(states, key=lambda key: states[key] +
                (16. if not activity[-1] and key[0] not in CLOSED else 0.))
    result = []
    for layer in reversed(history):
        result.append(state[0])
        state = layer[state]
    return result[::-1]


def speech_motion(samples, sample_rate, *, smile=False):
    return {'fps': FPS, 'frames': plan_frames(audio_activity(samples, sample_rate), smile=smile)}
