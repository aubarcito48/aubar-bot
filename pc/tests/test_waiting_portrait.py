import unittest

from pc.aubar_control.models.avatar.portrait import PortraitBank, PortraitPlayer
from pc.aubar_control.services.recognition.voice_commands import VoiceAction


class WaitingPortraitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = PortraitBank()

    def setUp(self):
        self.now = 0.
        self.player = PortraitPlayer(self.bank, lambda: self.now, animated_wait=True)

    def frame(self, when):
        self.now = when
        self.player.render()
        return self.player.frame_id

    def test_startup_and_waiting_keep_moving_without_a_request(self):
        first = self.frame(0.)
        second = self.frame(.5)
        third = self.frame(1.)
        self.assertEqual(len({first, second, third}), 3)
        self.assertEqual(self.player.scene, 'Waiting')
        self.assertIsNone(self.player.held_face)

    def test_repeated_neutral_request_does_not_restart_waiting(self):
        self.frame(.5)
        self.player.select(VoiceAction('EXPRESSION', 'neutral', 'Neutral'))
        frame = self.frame(1.)
        self.assertEqual(frame, self.bank.constants['PORTRAIT_VERTICAL']+30)

    def test_audio_clock_owns_speech_then_waiting_resumes(self):
        self.frame(.5)
        self.player.set_speech_frame(31)
        self.player.set_speaking(True)
        self.assertEqual(self.frame(4.), self.bank.constants['PORTRAIT_SPEECH']+31)
        self.player.set_speech_frame(32)
        self.player.set_speaking(False)
        self.player.select(VoiceAction('EXPRESSION', 'neutral', 'Neutral'))
        resumed = self.frame(4.)
        following = self.frame(4.5)
        self.assertEqual(resumed, self.bank.constants['PORTRAIT_VERTICAL']+6)
        self.assertNotEqual(resumed, following)
        self.assertEqual(self.player.scene, 'Waiting')
        self.assertIsNone(self.player.held_face)

    def test_cancel_returns_to_moving_wait_without_a_frozen_mouth(self):
        self.frame(.2)
        self.player.set_speaking(True)
        self.frame(.5)
        self.player.set_speech_frame(None)
        self.player.set_speaking(False)
        self.assertNotEqual(self.frame(.5), self.frame(1.))
        self.assertEqual(self.player.scene, 'Waiting')

    def test_explicit_sleep_and_look_are_still_respected(self):
        for command, identifier, scene in [('ANIMATION', 'sleeping', 'Sleeping'),
                                            ('LOOK', 'izquierda', 'Left')]:
            with self.subTest(identifier=identifier):
                self.player.select(VoiceAction(command, identifier, identifier))
                self.frame(.5)
                self.assertEqual(self.player.scene, scene)
                self.player.select(VoiceAction('EXPRESSION', 'neutral', 'Neutral'))
                self.assertEqual(self.player.scene, 'Waiting')

    def test_waiting_loop_keeps_producing_frames_at_the_seam(self):
        frames = [self.frame(tick/24) for tick in range(225, 245)]
        self.assertEqual(len(set(frames)), 20)
        self.assertTrue(all(0 <= frame < 240 for frame in frames))
