from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from pc.aubar_control.models.avatar.portrait import PortraitBank, PortraitPlayer
from pc.aubar_control.models.avatar.speech_clips import SpeechClips
from pc.aubar_control.models.avatar.speech_policy import speech_emotion, speech_action, needs_gesture
from pc.aubar_control.services.recognition.voice_commands import VoiceAction
from pc.aubar_control.services.assistant.director.aubar_director import direct_reply


def action(kind, identifier):
    return VoiceAction(kind, identifier, identifier)


class EmotionalPolicyTests(unittest.TestCase):
    def test_centering_keeps_emotion_but_not_head_direction(self):
        for identifier, expected in [('angry-left', 'angry'), ('curious-left', 'curious'),
                                     ('skeptical-right', 'suspicious'), ('joyful-down-right', 'happy')]:
            pose = action('EXPRESSION', identifier)
            self.assertTrue(needs_gesture(pose))
            self.assertEqual(speech_action(pose), action('ANIMATION', expected))

    def test_reactions_subside_and_task_states_do_not_become_emotions(self):
        for identifier, expected in [('surprised', 'curious'), ('confused', 'curious'),
                                     ('celebrate', 'happy'), ('excited', 'happy'),
                                     ('scared', 'neutral'), ('sleeping', 'neutral'),
                                     ('thinking', 'neutral'), ('laughing', 'neutral')]:
            self.assertEqual(speech_emotion(action('ANIMATION', identifier)), expected)

    def test_explicit_angry_and_sad_requests_have_delivery_controls(self):
        for style in ('enojado', 'triste'):
            reply = direct_reply('Hoy quiero hablar con vos.', f'Aubar respondeme {style} cómo estás').reply
            self.assertEqual(reply.segments[0].text, reply.text)
            self.assertNotEqual(reply.segments[0].speed, 1.)
            self.assertNotEqual(reply.segments[0].energy, 1.)


class SpeechClipTests(unittest.TestCase):
    def test_missing_corrupt_and_wrong_geometry_use_fallback(self):
        with TemporaryDirectory() as folder:
            clips = SpeechClips(3, 2, folder)
            self.assertIsNone(clips.frame('sad', 0))
            Path(folder, 'angry.npz').write_bytes(b'bad archive')
            self.assertIsNone(clips.frame('angry', 0))
            np.savez(Path(folder, 'happy.npz'), frames=np.zeros((2, 4, 3), dtype=np.uint16), fps=24.)
            self.assertIsNone(clips.frame('happy', 0))
            self.assertEqual(set(clips.errors), {'angry', 'happy'})

    def test_complete_frames_loop_forward_at_declared_fps(self):
        with TemporaryDirectory() as folder:
            frames = np.arange(18, dtype=np.uint16).reshape(3, 2, 3)
            np.savez(Path(folder, 'happy.npz'), frames=frames, fps=10.)
            clips = SpeechClips(3, 2, folder)
            for elapsed, expected in [(0., 0), (.11, 1), (.21, 2), (.31, 0)]:
                index, pixels = clips.frame('happy', elapsed)
                self.assertEqual(index, expected)
                np.testing.assert_array_equal(pixels, frames[expected])
            self.assertIsNone(clips.frame('sleeping', 0.))

    def test_object_arrays_and_nonfinite_fps_are_rejected(self):
        with TemporaryDirectory() as folder:
            np.savez(Path(folder, 'sad.npz'), frames=np.zeros((2, 2, 3), dtype=object), fps=24.)
            np.savez(Path(folder, 'angry.npz'), frames=np.zeros((2, 2, 3), dtype=np.uint16), fps=np.nan)
            clips = SpeechClips(3, 2, folder)
            self.assertIsNone(clips.get('sad'))
            self.assertIsNone(clips.get('angry'))


class EmotionalPortraitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = PortraitBank()

    def test_historical_faces_keep_all_pixels_outside_the_mouth(self):
        for emotion, scene in [('angry', 'Angry'), ('sad', 'Sad'),
                               ('suspicious', 'Suspicious'), ('shy', 'Shy'),
                               ('happy', 'Joyful'), ('proud', 'Proud'),
                               ('playful', 'Playful'), ('bored', 'Bored')]:
            with self.subTest(emotion=emotion), TemporaryDirectory() as folder:
                now = [0.]
                player = PortraitPlayer(self.bank, lambda: now[0], SpeechClips(self.bank.width, self.bank.height, folder))
                player.select(action('ANIMATION', emotion))
                player.set_speaking(True)
                now[0] = .7
                player.render()
                first = player.pixels.copy()
                face, x, y = self.bank.faces[scene]
                mask = np.ones(first.shape, dtype=bool)
                mask[y-10:y+11, x-15:x+16] = False
                expected = self.bank.arrays['PALETTE'][self.bank.decode(face)]
                np.testing.assert_array_equal(first[mask], expected[mask])
                now[0] = 1.2
                player.render()
                np.testing.assert_array_equal(player.pixels[mask], expected[mask])
                self.assertTrue(np.any(first[~mask] != player.pixels[~mask]))
                self.assertEqual(player.speech_mode, 'composite')
                self.assertFalse(player.speech_fallback)

    def test_curiosity_retains_historical_animation_but_reports_no_lip_articulation(self):
        now = [0.]
        player = PortraitPlayer(self.bank, lambda: now[0])
        player.select(action('ANIMATION', 'curious'))
        player.set_speaking(True)
        now[0] = .7
        player.render()
        self.assertEqual(player.scene, 'UpVideo')
        self.assertEqual(player.speech_mode, 'pose')
        self.assertFalse(player.speech_fallback)
        self.assertEqual(player.frame_id, self.bank.frame('UpVideo', .7))

    def test_pause_closes_mouth_without_replaying_the_emotion_entrance(self):
        now = [0.]
        player = PortraitPlayer(self.bank, lambda: now[0])
        player.speech_clips = SpeechClips(self.bank.width, self.bank.height, 'tmp/no-legacy-clips')
        player.select(action('ANIMATION', 'angry'))
        player.set_speaking(True)
        now[0] = .7
        player.render()
        player.set_speaking(False)
        now[0] = 1.
        player.render()
        face = self.bank.faces['Angry'][0]
        self.assertEqual(player.frame_id, face)
        np.testing.assert_array_equal(player.pixels, self.bank.arrays['PALETTE'][self.bank.decode(face)])
        player.select(action('EXPRESSION', 'neutral'))
        now[0] = 1.4
        player.render()
        self.assertIsNone(player.held_face)
        self.assertEqual(player.frame_id, self.bank.frame('Front', .4))

    def test_emotion_change_does_not_restart_speech_and_neutral_clears_composition(self):
        now = [0.]
        player = PortraitPlayer(self.bank, lambda: now[0])
        player.speech_clips = SpeechClips(self.bank.width, self.bank.height, 'tmp/no-legacy-clips')
        player.select(action('ANIMATION', 'sad'))
        player.set_speaking(True)
        now[0] = .7
        player.render()
        player.select(action('ANIMATION', 'angry'))
        now[0] = 1.2
        player.render()
        self.assertEqual(player.scene, 'Angry')
        self.assertEqual(player.speech_mode, 'composite')
        self.assertEqual(player.speech_started, 0.)
        player.select(action('EXPRESSION', 'neutral'))
        now[0] = 1.6
        player.render()
        self.assertEqual(player.speech_mode, 'neutral')
        np.testing.assert_array_equal(player.pixels, self.bank.arrays['PALETTE'][self.bank.decode(player.frame_id)])

    def test_full_face_clip_is_preserved_without_patches(self):
        now = [0.]
        with TemporaryDirectory() as folder:
            frames = np.full((3, self.bank.height, self.bank.width), 12345, dtype=np.uint16)
            frames[1] = 23456
            np.savez(Path(folder, 'angry.npz'), frames=frames, fps=10.)
            player = PortraitPlayer(self.bank, lambda: now[0], SpeechClips(self.bank.width, self.bank.height, folder))
            player.select(action('ANIMATION', 'angry'))
            player.set_speaking(True)
            now[0] = .11
            player.render()
            np.testing.assert_array_equal(player.pixels, frames[1])
            self.assertFalse(player.speech_fallback)
            # Repeated timeline cues must not restart playback or crossfades.
            started = player.started
            player.select(action('ANIMATION', 'angry'))
            self.assertEqual(player.started, started)
            player.select(action('EXPRESSION', 'neutral'))
            now[0] = .8
            player.render()
            self.assertEqual(player.speech_emotion, 'neutral')
            np.testing.assert_array_equal(player.pixels, self.bank.arrays['PALETTE'][self.bank.decode(player.frame_id)])

    def test_unavailable_emotion_is_reported_without_deforming_native_speech(self):
        now = [0.]
        with TemporaryDirectory() as folder:
            player = PortraitPlayer(self.bank, lambda: now[0], SpeechClips(self.bank.width, self.bank.height, folder), legacy_speech=False)
            player.select(action('ANIMATION', 'sad'))
            player.set_speaking(True)
            now[0] = .6
            player.render()
            self.assertEqual(player.speech_emotion, 'sad')
            self.assertTrue(player.speech_fallback)
            np.testing.assert_array_equal(player.pixels, self.bank.arrays['PALETTE'][self.bank.decode(player.frame_id)])
