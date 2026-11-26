import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from pc.aubar_control.models.avatar.portrait import PortraitBank, PortraitPlayer
from pc.aubar_control.models.avatar.speech_clips import SpeechClips
from pc.aubar_control.services.assistant.conversation import Conversation
from pc.aubar_control.services.assistant.director.aubar_director import AubarDirector
from pc.aubar_control.services.recognition.voice_commands import VoiceAction


class SuppliedEmotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = PortraitBank()

    def test_supplied_angry_footage_keeps_native_motion_across_audio_pause(self):
        now = [0.]
        player = PortraitPlayer(self.bank, lambda: now[0])
        player.select(VoiceAction('ANIMATION', 'angry', 'Enojo'))
        player.set_speaking(True)
        player.set_speech_frame(40)  # open-mouth activity in neutral clock
        now[0] = .4
        player.render()
        self.assertEqual(player.speech_mode, 'clip')
        expected = player.speech_clips.frame('angry', .4)[1]
        np.testing.assert_array_equal(player.pixels, expected)
        player.set_speech_frame(32)  # reviewed closed frame: an audio pause
        now[0] = .6
        player.render()
        np.testing.assert_array_equal(player.pixels, player.speech_clips.frame('angry', .6)[1])

    def test_social_clip_is_brief_then_resolves_to_original_speech(self):
        now = [0.]
        player = PortraitPlayer(self.bank, lambda: now[0])
        player.set_social_smile(True)
        player.set_speech_frame(40)
        player.set_speaking(True)
        now[0] = .1
        player.render()
        now[0] = .5
        player.render()
        self.assertEqual(player.speech_mode, 'clip')
        now[0] = 1.7
        player.render()
        now[0] = 2.
        player.render()
        self.assertEqual(player.speech_mode, 'neutral')
        np.testing.assert_array_equal(player.pixels,
            self.bank.arrays['PALETTE'][self.bank.decode(self.bank.constants['PORTRAIT_SPEECH']+40)])
        player.set_speaking(False)
        player.set_social_smile(False)
        player.set_speech_frame(None)
        player.set_speaking(True)
        now[0] = 2.4
        player.render()
        self.assertEqual(player.speech_mode, 'neutral')

    def test_missing_social_clip_preserves_neutral_speech(self):
        with TemporaryDirectory() as folder:
            player = PortraitPlayer(self.bank, speech_clips=SpeechClips(172, 320, folder))
            player.set_social_smile(True)
            player.set_speaking(True)
            player.render()
            self.assertEqual(player.speech_mode, 'neutral')

    def test_repeat_with_explicit_anger_selects_the_supplied_emotion(self):
        request = Conversation().prepare('Aubar repetí enojado: Esto no está bien.')
        reply = AubarDirector().direct('Esto no está bien.', request)
        self.assertEqual(reply.action.argument, 'angry')
        self.assertEqual(reply.text, 'Esto no está bien.')

    def test_bank_has_additional_sources_without_reordering_neutral_frames(self):
        self.assertEqual(self.bank.constants['PORTRAIT_SPEECH'], 486)
        self.assertEqual(self.bank.constants['PORTRAIT_SPEECH_COUNT'], 180)
        self.assertEqual(self.bank.constants['PORTRAIT_ANGRYSPEECH_COUNT'], 89)
        self.assertEqual(self.bank.constants['PORTRAIT_SOCIALSPEECH_COUNT'], 41)
        self.assertLessEqual(len(self.bank.blob), 11900000)
