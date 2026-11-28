"""Desktop playback of the ESP32's existing indexed frame bank.

No generated replacement artwork, downloads or Qt dependency. Geometry, palette,
frame offsets, catalog routes and speech faces are read from the firmware files.
Full-face emotional clips have priority. Without one, compatible expressions use
the historical firmware mouth composition; unsupported emotions retain their pose.
"""
from collections import OrderedDict
from copy import copy
from pathlib import Path
import re
import time
import zlib

import numpy as np

from ...paths import PROJECT_ROOT
from .catalog import CATALOG
from .speech_clips import SpeechClips
from .speech_policy import speech_emotion, is_spoken_reaction
from .speech_motion import REST_FRAME, CLOSED


class PortraitBank:
    def __init__(self, folder=None):
        folder = Path(folder or PROJECT_ROOT/'firmware/KirbyPantalla')
        header = (folder/'src/portrait/portrait_assets.h').read_text(encoding='utf-8')
        self.constants = {name: int(value, 0) for name, value in re.findall(
            r'\b(PORTRAIT_[A-Z_]+)\s*=\s*(0x[0-9a-fA-F]+|\d+)', header)}
        self.width = self.constants['PORTRAIT_WIDTH']
        self.height = self.constants['PORTRAIT_HEIGHT']
        self.count = self.constants['PORTRAIT_FRAME_COUNT']
        self.blob = (folder/'portrait_assets.dat').read_bytes()
        self.arrays = {}
        for key in ('DELTA', 'OFFSETS', 'LENGTHS', 'PALETTE'):
            match = re.search(r'PORTRAIT_'+key+r'\[\]\s*=\s*\{([^}]+)\}', header)
            if match is None:
                raise ValueError('El banco de Aubar no tiene sus tablas completas.')
            self.arrays[key] = np.array([int(v.strip(), 0) for v in match[1].split(',') if v.strip()], dtype=np.uint32)
        if any(len(self.arrays[k]) != self.count for k in ('DELTA', 'OFFSETS', 'LENGTHS')):
            raise ValueError('Las tablas del retrato no coinciden.')
        self.cache = OrderedDict()
        routes = (folder/'src/portrait/portrait_routes.h').read_text(encoding='utf-8')
        expressions = re.search(r'poses\[\]\s*=\s*\{([^}]+)\}', routes)[1]
        animations = re.search(r'scenes\[\]\s*=\s*\{([^}]+)\}', routes)[1]
        self.expressions = dict(zip((v['id'] for v in CATALOG['expressions']), re.findall(r'PortraitScene::(\w+)', expressions)))
        self.animations = dict(zip((v['id'] for v in CATALOG['animations']), re.findall(r'PortraitScene::(\w+)', animations)))
        enum = (folder/'src/avatar/avatar_data.h')
        # Explicit C++ expression overrides use enum names; order is catalog order.
        if not enum.exists():
            enum = folder/'src/avatar/avatar_types.h'
        enum_text = '\n'.join(p.read_text(encoding='utf-8') for p in (folder/'src/avatar').glob('*.h'))
        ids = re.search(r'enum class AvatarExpressionId[^\{]*\{([^}]+)\}', enum_text)
        names = [v.strip().split('=')[0].strip() for v in ids[1].split(',')] if ids else []
        lookup = dict(zip(names, (v['id'] for v in CATALOG['expressions'])))
        expression_section = routes.split('constexpr PortraitScene portraitAnimationScene')[0]
        for cases, scene in re.findall(r'((?:case AvatarExpressionId::\w+:\s*)+)return PortraitScene::(\w+);', expression_section):
            for name in re.findall(r'AvatarExpressionId::(\w+)', cases):
                if name in lookup:
                    self.expressions[lookup[name]] = scene
        rig = (folder/'src/portrait/portrait_speech_face.h').read_text(encoding='utf-8')
        self.faces = {}
        for cases, frame, x, y in re.findall(r'((?:case PortraitScene::\w+:\s*)+)return\s*\{([^,]+),(\d+),(\d+)\};', rig):
            for scene in re.findall(r'PortraitScene::(\w+)', cases):
                self.faces[scene] = (self.number(frame), int(x), int(y))

    def number(self, expression):
        return sum(self.constants[p.strip()] if p.strip() in self.constants else int(p.strip(), 0)
                   for p in expression.split('+'))

    def decode(self, frame):
        if not 0 <= frame < self.count:
            raise ValueError('Cuadro fuera del banco del retrato.')
        if frame in self.cache:
            self.cache.move_to_end(frame)
            return self.cache[frame]
        key = frame
        while self.arrays['DELTA'][key]:
            key -= 1
        pixels = None
        for index in range(key, frame+1):
            if index in self.cache:
                pixels = self.cache[index]
                continue
            offset, size = int(self.arrays['OFFSETS'][index]), int(self.arrays['LENGTHS'][index])
            raw = zlib.decompress(self.blob[offset:offset+size])
            if len(raw) != self.width*self.height:
                raise ValueError('Cuadro del retrato incompleto.')
            decoded = np.frombuffer(raw, dtype=np.uint8).reshape(self.height, self.width)
            pixels = np.bitwise_xor(pixels, decoded) if self.arrays['DELTA'][index] else decoded.copy()
            pixels.setflags(write=False)
            self.cache[index] = pixels
            while len(self.cache) > 32:
                self.cache.popitem(last=False)
        return pixels

    def frame(self, scene, elapsed):
        tick = int(max(0, elapsed)*24)
        c = self.constants
        fixed = {'Front': ('STILLS', 0), 'Computer': ('STILLS', 1), 'Thinking': ('STILLS', 2),
                 'Sleeping': ('STILLS', 3), 'MouthHalf': ('STILLS', 4), 'MouthOpen': ('STILLS', 5), 'Smile': ('VERTICAL', 222)}
        if scene in fixed:
            group, offset = fixed[scene]
            return c['PORTRAIT_'+group]+offset
        if scene in ('IdleVideo', 'SearchVideo'):
            return c['PORTRAIT_VERTICAL' if scene == 'IdleVideo' else 'PORTRAIT_HORIZONTAL']+tick % 240
        loops = {'ListeningVideo': ('VERTICAL', 0, 90), 'HappyVideo': ('VERTICAL', 192, 47),
                 'UpVideo': ('VERTICAL', 108, 36), 'Laughing': ('GESTURES', 128, 40),
                 'Excited': ('GESTURES', 172, 24), 'Playful': ('GESTURES', 204, 20), 'Celebrate': ('GESTURES', 172, 36)}
        if scene in loops:
            group, base, span = loops[scene]
            phase = tick % (span*2)
            return c['PORTRAIT_'+group]+base+(phase if phase <= span else 2*span-phase)
        poses = {'Left': ('VERTICAL', 90, -18), 'Right': ('VERTICAL', 24, 18),
                 'Down': ('VERTICAL', 178, -22), 'Up': ('VERTICAL', 108, 18),
                 'Suspicious': ('EMOTIONS', 16, 24), 'Confused': ('EMOTIONS', 64, 24),
                 'Angry': ('EMOTIONS', 96, 16), 'Sad': ('EMOTIONS', 136, 24),
                 'Scared': ('EMOTIONS', 168, 24), 'Shy': ('EMOTIONS', 208, 14),
                 'Bored': ('GESTURES', 20, 24), 'Surprised': ('GESTURES', 56, 32),
                 'Proud': ('GESTURES', 100, 20), 'Joyful': ('GESTURES', 188, 16)}
        group, base, end = poses.get(scene, ('STILLS', 0, 0))
        return c['PORTRAIT_'+group]+base+min(tick, abs(end))*(1 if end >= 0 else -1)


def mix565(source, target, weight):
    source = np.asarray(source, dtype=np.uint32)
    target = np.asarray(target, dtype=np.uint32)
    r = ((source >> 11)*(256-weight)+(target >> 11)*weight) >> 8
    g = (((source >> 5)&63)*(256-weight)+((target >> 5)&63)*weight) >> 8
    b = ((source&31)*(256-weight)+(target&31)*weight) >> 8
    return (r << 11) | (g << 5) | b


class PortraitPlayer:
    # Historical rigs from portrait_speech_face.h. Curiosity keeps its original
    # animated pose, which has no mouth rig; diagnostics must expose that limit.
    EMOTIONAL_SCENES = {
        'angry': 'Angry', 'sad': 'Sad', 'suspicious': 'Suspicious',
        'shy': 'Shy', 'proud': 'Proud', 'playful': 'Playful',
        'bored': 'Bored', 'happy': 'Joyful', 'curious': 'UpVideo',
    }

    def __init__(self, bank=None, clock=time.monotonic, speech_clips=None, legacy_speech=True,
                 animated_wait=False):
        self.bank = bank or PortraitBank()
        self.clock = clock
        self.animated_wait = animated_wait
        self.scene = 'Waiting' if animated_wait else 'Front'
        self.started = clock()
        self.waiting_started = self.started
        self.waiting_paused_at = None
        self.speech_started = self.started
        self.speaking = False
        self.speech_emotion = 'neutral'
        self.speech_clips = speech_clips or SpeechClips(self.bank.width, self.bank.height)
        self.speech_fallback = False
        self.legacy_speech = legacy_speech
        self.speech_mode = 'idle'
        self.previous = None
        self.outgoing = None
        self._pending_outgoing = None
        self._sampling = False
        self.native_bridge = None
        self.pixels = None
        self.signature = None
        self.frame_id = 0
        self.held_face = None if animated_wait else self.bank.constants['PORTRAIT_SPEECH'] + REST_FRAME
        self.reaction_started = None
        self.speech_frame = None
        self.social_smile = False
        self.clip_active = False
        self.clip_started = self.started

    def set_social_smile(self, enabled):
        self.social_smile = bool(enabled)

    def set_speech_frame(self, frame):
        if frame is not None and (type(frame) is not int or not 0 <= frame < self.bank.constants['PORTRAIT_SPEECH_COUNT']):
            raise ValueError('Cuadro de habla fuera de rango.')
        self.speech_frame = frame
        if frame is None:
            self.held_face = None

    def can_speak_emotion(self, emotion):
        return (self.speech_clips.get(emotion) is not None or
                self.legacy_speech and emotion in self.EMOTIONAL_SCENES)

    def _speech_scene(self, emotion):
        if self.legacy_speech and self.speech_clips.get(emotion) is None:
            return self.EMOTIONAL_SCENES.get(emotion, 'Front')
        return 'Front'

    def select(self, action):
        if action.command == 'EXPRESSION':
            scene = self.bank.expressions.get(action.argument, 'Front')
        elif action.command == 'ANIMATION':
            scene = self.bank.animations.get(action.argument, 'Front')
        elif action.command == 'LOOK':
            scene = {'izquierda': 'Left', 'derecha': 'Right', 'centro': 'Front'}[action.argument]
        elif action.command == 'MODE':
            scene = 'IdleVideo' if action.argument == 'auto' else 'Front'
        else:
            return
        if action.look:
            scene = {'izquierda': 'Left', 'derecha': 'Right', 'centro': 'Front'}[action.look]
        reaction = is_spoken_reaction(action)
        emotion = 'neutral' if reaction else speech_emotion(action)
        if self.animated_wait and not self.speaking and scene == 'Front' and emotion == 'neutral':
            scene = 'Waiting'
            if self.scene == scene:
                return  # Repeated neutral events must not restart the waiting loop.
        if (not self.speaking and self.held_face is not None and self.scene == scene == 'Front'
                and emotion == 'neutral' and not reaction):
            return
        self.reaction_started = self.clock() if reaction else None
        if self.speaking:
            scene = 'Surprised' if reaction else self._speech_scene(emotion)
            if self.scene == scene and self.speech_emotion == emotion:
                return
        elif (self.animated_wait and self.scene == scene and self.speech_emotion == emotion
              and not reaction):
            return
        self._capture_outgoing()
        native_bridge = self._native_route(scene) if self.animated_wait and not self.speaking else None
        self.speech_emotion = emotion
        self.clip_started = self.clock()
        self.held_face = None
        self.scene = scene
        self.clip_active = self.speaking and self.speech_clips.get(emotion) is not None
        self._transition()
        self.native_bridge = native_bridge
        if native_bridge is not None:
            self.previous = self.outgoing = None

    def _native_route(self, scene):
        # A shared source has real in-between poses. Traverse those rather than
        # dissolving two distant faces. Explicit dialogue still owns its clock.
        targets = {'Left': 72, 'Right': 42, 'Down': 156, 'Up': 126,
                   'ListeningVideo': 0, 'HappyVideo': 192, 'UpVideo': 108,
                   'IdleVideo': 0}
        base = self.bank.constants['PORTRAIT_VERTICAL']
        if not base <= self.frame_id < base+240 or self.speaking:
            return None
        position = self.native_bridge[0] if self.native_bridge else float(self.frame_id-base)
        if self.scene == 'Waiting' and position >= 234:
            return None  # The loop seam displays its opening, not this raw frame.
        if scene == 'Waiting':
            target = min((6, 90, 179), key=lambda value: abs(value-position))
        else:
            target = targets.get(scene)
        if target is None or abs(target-position) > 48:
            return None
        return [position, float(target), self.clock()]

    def _capture_outgoing(self):
        if not self.animated_wait or self._sampling or self.pixels is None:
            return
        # Keep the old scene's clocks, but never retain a chain of transitions.
        sampler = copy(self)
        sampler.outgoing = sampler._pending_outgoing = sampler.previous = None
        sampler.signature = None
        sampler._sampling = True
        self._pending_outgoing = sampler

    def _transition(self):
        self.previous = self.pixels.copy() if self.pixels is not None else None
        self.outgoing, self._pending_outgoing = self._pending_outgoing, None
        self.started = self.clock()
        self.signature = None

    def set_speaking(self, value):
        value = bool(value)
        if value != self.speaking:
            self._capture_outgoing()
            self.native_bridge = None
            self.speaking = value
            if value:
                if self.animated_wait:
                    self.waiting_paused_at = self.clock()
                self.held_face = None
                self.scene = 'Surprised' if self.reaction_started is not None else self._speech_scene(self.speech_emotion)
                self.speech_started = self.clock()
                self.clip_started = self.speech_started
            elif self.animated_wait and self.speech_emotion == 'neutral':
                self.scene = 'Waiting'
                self.held_face = None
            elif self.legacy_speech and self.speech_emotion != 'neutral':
                face = self.bank.faces.get(self.scene)
                self.held_face = face[0] if face else None
            elif self.speech_frame is not None and self.speech_emotion == 'neutral':
                self.held_face = self.bank.constants['PORTRAIT_SPEECH'] + self.speech_frame
            if not value and self.waiting_paused_at is not None:
                # Dialogue finishes facing the viewer. Re-enter at the native
                # front-facing opening, not at a sideways pose from before it.
                self.waiting_started = self.clock()
                self.waiting_paused_at = None
            self.clip_active = self.speaking and self.speech_clips.get(self.speech_emotion) is not None
            self._transition()

    def render(self):
        now, bank = self.clock(), self.bank
        elapsed = now-self.started
        reaction = self.speaking and self.reaction_started is not None and now-self.reaction_started < 1.35
        if self.speaking and self.reaction_started is not None and not reaction:
            self._capture_outgoing()
            self.reaction_started = None
            self.scene = 'Front'
            self._transition()
            elapsed = 0.
        clip_name = ('social-smile' if self.social_smile and self.speech_emotion == 'neutral'
                     and now-self.speech_started < 1.65 else self.speech_emotion)
        clip = self.speech_clips.frame(clip_name, now-self.clip_started) if self.speaking and not reaction else None
        # The angry source resolves once. Continuing the reply uses the normal
        # talking track rather than wrapping or dropping back to a mouth patch.
        resolved = (self.speaking and self.speech_emotion == 'angry'
                    and self.speech_clips.get('angry') is not None and clip is None)
        effective_emotion = 'neutral' if resolved else self.speech_emotion
        if clip is not None and self.speech_frame in CLOSED and clip_name == 'social-smile':
            clip = self.speech_clips.frame(clip_name, 0.)
        active = clip is not None
        if active != self.clip_active:
            self._capture_outgoing()
            self.clip_active = active
            self._transition()
            elapsed = 0.
        face = (bank.faces.get(self.scene) if self.speaking and self.legacy_speech
                and effective_emotion != 'neutral' and clip is None else None)
        pose = (self.speaking and self.legacy_speech and effective_emotion != 'neutral'
                and clip is None and face is None and self.scene != 'Front')
        self.speech_mode = ('reaction' if reaction else 'clip' if clip is not None else 'composite' if face else
                            'pose' if pose else 'neutral' if self.speaking else 'idle')
        self.speech_fallback = self.speech_mode == 'neutral' and effective_emotion != 'neutral'
        waiting_seam = None
        native_mix = None
        if reaction:
            frame = bank.frame('Surprised', now-self.reaction_started)
        elif clip is not None:
            frame, target = clip
        elif self.speaking and not pose:
            count = bank.constants['PORTRAIT_SPEECH_COUNT']
            phase = (self.speech_frame if self.speech_frame is not None and effective_emotion == 'neutral'
                     else (REST_FRAME + int((now-self.speech_started)*24)) % count)
            frame = bank.constants['PORTRAIT_SPEECH']+phase
        elif self.native_bridge is not None:
            position, goal, updated = self.native_bridge
            distance = goal-position
            step = min(abs(distance), max(0., now-updated)*24)
            position += step if distance >= 0 else -step
            self.native_bridge = [position, goal, now]
            base = bank.constants['PORTRAIT_VERTICAL']
            frame = base+int(position)
            native_mix = (base+min(239, int(position)+1), round((position % 1)*256))
            if abs(position-goal) < 1e-6:
                self.native_bridge = None
                settled_pose = self.scene in ('Left', 'Right', 'Down', 'Up')
                self.started = now-1. if settled_pose else now
                elapsed = 1. if settled_pose else 0.
                if self.scene == 'Waiting':
                    self.waiting_started = now-((int(goal)-6) % 234)/24
        elif self.animated_wait and self.scene == 'Waiting':
            # Use the original complete vertical movement. Overlap its six
            # closing frames with the six opening frames instead of a hard cut.
            phase = int(max(0., now-self.waiting_started)*24) % 234
            base = bank.constants['PORTRAIT_VERTICAL']
            frame = base+phase+6
            if phase >= 228:
                waiting_seam = (base+phase-228, round((phase-227)*256/6))
        else:
            frame = self.held_face if self.held_face is not None else bank.frame(self.scene, elapsed)
        progress = min(1., max(0., elapsed)/.220)
        if self.animated_wait:
            progress = progress*progress*(3-2*progress)
        blend = min(256, int(progress*256)) if self.previous is not None else 256
        signature = (self.scene, self.speech_emotion, self.speech_mode, frame, blend, native_mix)
        if signature == self.signature:
            return None
        if clip is None:
            palette = bank.arrays['PALETTE']
            indices = bank.decode(frame)
            target = palette[bank.decode(face[0]) if face else indices].copy()
            if native_mix is not None:
                next_frame, weight = native_mix
                target = mix565(target, palette[bank.decode(next_frame)], weight)
            if waiting_seam is not None:
                next_frame, weight = waiting_seam
                target = mix565(target, palette[bank.decode(next_frame)], weight)
            if face:
                # Preserve the firmware's approved anchoring and 4-pixel feather.
                _, x, y = face
                yy, xx = np.mgrid[-10:11, -15:16]
                edge = np.minimum(16-np.abs(xx), 11-np.abs(yy))
                weight = np.minimum(256, edge*64).astype(np.uint32)
                target[y-10:y+11, x-15:x+16] = mix565(
                    target[y-10:y+11, x-15:x+16], palette[indices[132:153, 75:106]], weight)
        source = self.previous
        if blend != 256 and self.outgoing is not None:
            self.outgoing.render()
            # An interrupted blend begins at the exact visible pixels, then
            # recovers the outgoing native motion without an instantaneous cut.
            release = min(1., max(0., elapsed)/.100)
            release = release*release*(3-2*release)
            source = mix565(source, self.outgoing.pixels, round(release*256))
        if blend == 256:
            self.outgoing = None
        self.pixels = mix565(source, target, blend) if blend != 256 else target
        rgba = np.empty((bank.height, bank.width, 4), dtype=np.uint8)
        rgba[..., 0] = ((self.pixels >> 11)*255//31)
        rgba[..., 1] = (((self.pixels >> 5)&63)*255//63)
        rgba[..., 2] = ((self.pixels&31)*255//31)
        rgba[..., 3] = (255 if bank.constants.get('PORTRAIT_OPAQUE', 0) else
                        np.where(self.pixels == bank.constants['PORTRAIT_BACKGROUND'], 0, 255))
        self.signature, self.frame_id = signature, frame
        return rgba.tobytes()
