import unittest

import numpy as np

from pc.aubar_control.models.avatar.portrait import PortraitBank, PortraitPlayer
from pc.aubar_control.services.recognition.voice_commands import VoiceAction


class PortraitTransitionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = PortraitBank()

    def setUp(self):
        self.now = 0.
        self.player = PortraitPlayer(self.bank, lambda: self.now, animated_wait=True)
        self.player.render()

    def action(self, name):
        self.player.select(VoiceAction('ANIMATION', name, name))

    def advance(self, seconds):
        self.now += seconds
        self.player.render()

    def test_repeated_animation_does_not_restart_its_motion(self):
        self.action('happy')
        self.advance(.6)
        started = self.player.started
        self.action('happy')
        self.assertEqual(self.player.started, started)

    def test_transition_keeps_sampling_outgoing_motion(self):
        self.advance(.5)
        self.action('sad')
        outgoing = self.player.outgoing
        self.assertIsNotNone(outgoing)
        self.advance(.05)
        first = outgoing.frame_id
        self.advance(.06)
        self.assertNotEqual(first, outgoing.frame_id)
        self.assertIsNone(outgoing.outgoing)

    def test_interruption_starts_at_the_exact_visible_image(self):
        self.action('happy')
        self.advance(.08)
        visible = self.player.pixels.copy()
        self.action('sad')
        self.player.render()
        np.testing.assert_array_equal(self.player.pixels, visible)
        self.assertIsNone(self.player.outgoing.outgoing)

    def test_ending_a_transition_releases_the_outgoing_sampler(self):
        self.action('happy')
        self.advance(1.)
        self.assertIsNone(self.player.outgoing)
        expected = self.bank.arrays['PALETTE'][self.bank.decode(self.player.frame_id)]
        np.testing.assert_array_equal(self.player.pixels, expected)

    def test_speech_start_preserves_visible_image_and_audio_frame(self):
        self.advance(2.)
        visible = self.player.pixels.copy()
        self.player.set_speech_frame(31)
        self.player.set_speaking(True)
        self.player.render()
        np.testing.assert_array_equal(self.player.pixels, visible)
        self.assertEqual(self.player.frame_id, self.bank.constants['PORTRAIT_SPEECH']+31)

    def test_nearby_native_look_uses_the_original_in_between_frames(self):
        self.advance(2.5)
        before = self.player.frame_id
        self.player.select(VoiceAction('LOOK', 'izquierda', 'Izquierda'))
        self.assertIsNotNone(self.player.native_bridge)
        self.player.render()
        self.assertEqual(self.player.frame_id, before)
        self.assertIsNone(self.player.outgoing)
        self.advance(1/24)
        self.assertLessEqual(abs(self.player.frame_id-before), 1)

    def test_retargeting_a_native_look_keeps_its_current_position(self):
        self.advance(2.5)
        self.player.select(VoiceAction('LOOK', 'izquierda', 'Izquierda'))
        self.advance(.08)
        before = self.player.pixels.copy()
        self.player.select(VoiceAction('LOOK', 'derecha', 'Derecha'))
        self.player.render()
        np.testing.assert_array_equal(self.player.pixels, before)

    def test_native_look_lands_and_holds_without_replaying_the_gesture(self):
        self.advance(2.5)
        self.player.select(VoiceAction('LOOK', 'izquierda', 'Izquierda'))
        self.advance(1.)
        goal = self.bank.constants['PORTRAIT_VERTICAL']+72
        self.assertEqual(self.player.frame_id, goal)
        self.assertIsNone(self.player.native_bridge)
        self.advance(1/24)
        self.assertEqual(self.player.frame_id, goal)
