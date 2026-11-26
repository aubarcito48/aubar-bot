import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from pc.aubar_control.models.avatar.portrait import PortraitBank, PortraitPlayer
from pc.aubar_control.models.avatar.speech_motion import audio_activity, plan_frames, CLOSED, REST_FRAME
from pc.aubar_control.services.assistant.conversation import Conversation
from pc.aubar_control.services.assistant.director.aubar_director import AubarDirector
from pc.aubar_control.services.recognition.voice_commands import VoiceAction
from pc.aubar_control.services.speech.speech import KokoroBackend


class AudioMotionTests(unittest.TestCase):
    def test_real_audio_pauses_drive_closed_frames_and_forward_motion(self):
        rate = 24000
        tone = (.1*np.sin(np.arange(rate)*2*np.pi*180/rate)).astype(np.float32)
        samples = np.concatenate((np.zeros(rate//5), tone, np.zeros(rate//2), tone, np.zeros(rate//4)))
        active = audio_activity(samples, rate)
        frames = plan_frames(active)
        self.assertEqual(len(frames), len(active))
        quiet = [f in CLOSED for f, speaking in zip(frames, active) if not speaking]
        self.assertGreater(sum(quiet)/len(quiet), .95)
        self.assertTrue(all((b-a) % 180 in (0, 1, 2) for a, b in zip(frames, frames[1:])))
        self.assertTrue(all(f in CLOSED for f in frames[-4:]))
        self.assertTrue(any(f not in CLOSED for f, speaking in zip(frames, active) if speaking))

    def test_long_reply_uses_forward_wraps_instead_of_reversing(self):
        frames = plan_frames([True]*24*20 + [False]*12)
        self.assertTrue(any(b < a for a, b in zip(frames, frames[1:])))
        self.assertTrue(all((b-a) % 180 in (0, 1, 2) for a, b in zip(frames, frames[1:])))

    def test_silence_stays_closed_without_chatter(self):
        self.assertEqual(plan_frames(audio_activity(np.zeros(24000), 24000)), [REST_FRAME]*24)

    def test_short_and_fractional_frame_audio_are_safe(self):
        for samples, rate in [(np.zeros(1), 24000), (np.zeros(1838), 22050)]:
            self.assertTrue(plan_frames(audio_activity(samples, rate)))
        for samples in [[], [float('nan')], [[0.]]]:
            with self.assertRaises(ValueError):
                audio_activity(samples, 24000)

    def test_short_word_can_open_and_resolve_to_a_closed_mouth(self):
        # A short word must use a native phase that can close in time,
        # rather than being trapped in a long run of open-mouth footage.
        frames = plan_frames([True]*16 + [False]*4)
        self.assertTrue(any(f not in CLOSED for f in frames[:16]))
        self.assertTrue(all(f in CLOSED for f in frames[-4:]))


class NeutralPortraitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = PortraitBank()

    def test_audio_frame_controls_pose_and_rest_survives_end(self):
        now = [0.]
        player = PortraitPlayer(self.bank, lambda: now[0])
        player.set_speech_frame(31)
        player.set_speaking(True)
        now[0] = 2.
        player.render()
        self.assertEqual(player.frame_id, self.bank.constants['PORTRAIT_SPEECH']+31)
        player.set_speech_frame(32)
        player.render()
        player.set_speaking(False)
        player.select(VoiceAction('EXPRESSION', 'neutral', 'Neutral'))
        now[0] = 3.
        player.render()
        self.assertEqual(player.frame_id, self.bank.constants['PORTRAIT_SPEECH']+32)
        player.set_speech_frame(None)
        player.render()
        self.assertEqual(player.frame_id, self.bank.frame('Front', 1.))

    def test_fallback_motion_does_not_reverse_after_one_cycle(self):
        now = [0.]
        player = PortraitPlayer(self.bank, lambda: now[0])
        player.set_speaking(True)
        for tick in (190, 191, 192):
            now[0] = tick/24
            player.render()
            self.assertEqual(player.frame_id-self.bank.constants['PORTRAIT_SPEECH'], (REST_FRAME+tick)%180)

    def test_original_background_does_not_key_out_matching_dark_pixels(self):
        # Real image colors can coincide with the old transparency key.
        # An opaque bank must retain those pixels; cutout exports keep keying.
        palette = np.full(256, self.bank.constants['PORTRAIT_BACKGROUND'], dtype=np.uint32)
        for opaque, alpha in ((1, 255), (0, 0)):
            with patch.dict(self.bank.constants, PORTRAIT_OPAQUE=opaque), \
                 patch.dict(self.bank.arrays, PALETTE=palette):
                player = PortraitPlayer(self.bank)
                pixels = np.frombuffer(player.render(), dtype=np.uint8).reshape(320, 172, 4)
                self.assertTrue(np.all(pixels[..., 3] == alpha))


class ProductionConversationTests(unittest.TestCase):
    def test_personal_news_no_longer_invokes_automatic_emotion_model(self):
        request = Conversation().prepare('¡Me gané un viaje!')
        with patch('pc.aubar_control.services.assistant.director.contextual_director.contextual_action') as emotion:
            reply = AubarDirector().direct('¡Qué buena noticia! ¿Adónde vas?', request)
        emotion.assert_not_called()
        self.assertEqual(reply.action.argument, 'neutral')
        self.assertEqual(reply.text, '¡Qué buena noticia! ¿Adónde vas?')


class PlaybackClockTests(unittest.TestCase):
    def test_current_frame_and_canceled_or_invalid_metadata(self):
        with TemporaryDirectory() as folder:
            backend = KokoroBackend()
            backend._playback_state = Path(folder)/'playback.json'
            state = {'start': 10., 'end': 12., 'motion': {'fps': 24, 'frames': [31, 32, 33]}}
            backend._playback_state.write_text(json.dumps(state))
            with patch('pc.aubar_control.services.speech.speech.time.monotonic', return_value=10.05):
                self.assertEqual(backend.speech_frame, 32)
            with patch('pc.aubar_control.services.speech.speech.time.monotonic', return_value=13.):
                self.assertIsNone(backend.speech_frame)
            for invalid in [None, {'fps': 24, 'frames': [True]}, {'fps': 24, 'frames': [180]}]:
                state['motion'] = invalid
                backend._playback_state.write_text(json.dumps(state))
                with patch('pc.aubar_control.services.speech.speech.time.monotonic', return_value=10.):
                    self.assertIsNone(backend.speech_frame)
