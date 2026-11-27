"""Conservative, per-face temporal continuity and a global alert cooldown."""
import math


def overlap(a, b):
    x = max(a[0], b[0]); y = max(a[1], b[1])
    w = max(0, min(a[0]+a[2], b[0]+b[2])-x)
    h = max(0, min(a[1]+a[3], b[1]+b[3])-y)
    intersection = w*h
    return intersection / max(1, a[2]*a[3]+b[2]*b[3]-intersection)


class AlertPolicy:
    def __init__(self, duration=2.0, samples=5, cooldown=30.0, max_gap=.8, target='unknown'):
        if target not in ('unknown', 'known'): raise ValueError('Estado de señal inválido.')
        self.target = target
        self.duration, self.samples, self.cooldown, self.max_gap = duration, samples, cooldown, max_gap
        self.tracks = []
        self.last_alert = -math.inf
        self.previous = -math.inf

    def update(self, observations, now, *, armed, enrolled):
        if not armed or not enrolled or now < self.previous or now-self.previous > self.max_gap:
            self.tracks = []
        self.previous = now
        if not armed or not enrolled:
            return False
        if self.target == 'known' and any(face.status != 'known' for face in observations):
            observations = []  # A mixed or uncertain scene must not produce a green signal.
        # Match ALL face states first so a known/uncertain face interrupts a track.
        old = list(self.tracks)
        self.tracks = []
        for face in observations:
            candidates = [(overlap(face.box, t['box']), i) for i, t in enumerate(old)]
            score, index = max(candidates, default=(0, -1))
            previous = old.pop(index) if score >= .3 else None
            if face.status != self.target:
                continue
            if self.target == 'known' and previous and previous['label'] != face.label:
                previous = None
            track = dict(box=face.box, start=previous['start'] if previous else now,
                         count=previous['count']+1 if previous else 1, label=face.label)
            self.tracks.append(track)
        should_alert = any(t['count'] >= self.samples and now-t['start'] >= self.duration for t in self.tracks)
        if should_alert and now-self.last_alert >= self.cooldown:
            self.last_alert = now
            return True
        return False
