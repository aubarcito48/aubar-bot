import unittest
from unittest.mock import patch

import numpy as np

from pc.aubar_control.services.assistant.director.aubar_director import direct_reply, requested_action
from pc.aubar_control.models.avatar.portrait import PortraitBank, PortraitPlayer
from pc.aubar_control.services.recognition.voice_commands import VoiceAction
from pc.aubar_control.models.avatar.speech_clips import SpeechClips


class ActingQuestionsTests(unittest.TestCase):
    def test_question_uses_requested_catalog_pose(self):
        question = 'aubar decime curioso a la izquierda como estoy y vos como estas'
        with patch('pc.aubar_control.services.assistant.director.aubar_director.predict_style') as model:
            reply = direct_reply('No sé cómo estás. Yo estoy listo para charlar.', question).reply
        model.assert_not_called()
        self.assertEqual(reply.action.argument, 'curious-left')
        self.assertEqual(reply.text, 'No sé cómo estás. Yo estoy listo para charlar.')

    def test_quoted_pose_is_not_an_acting_instruction(self):
        self.assertIsNone(requested_action('repetí "curioso a la izquierda"'))

    def test_answer_while_looking(self):
        for direction, identifier in [('arriba', 'upward-side-glance'),
                                       ('abajo', 'downward-gaze'),
                                       ('a la izquierda', 'attentive-left'),
                                       ('a la derecha', 'far-right-glance')]:
            self.assertEqual(requested_action('respondeme mirando '+direction+' qué es Python')[0].argument,
                             identifier)

    def test_directional_catalog_variants(self):
        for phrase, identifier in [('curioso izquierda', 'curious-left'),
                                   ('curioso hacia la izquierda', 'curious-left'),
                                   ('enojado a la izquierda', 'angry-left')]:
            self.assertEqual(requested_action('decime '+phrase+' cómo estás')[0].argument, identifier)


class DirectionalSpeechTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = PortraitBank()

    def test_directional_gesture_returns_to_original_front_speech(self):
        for identifier, scene in [('curious-left', 'Left'), ('far-right-glance', 'Right'),
                                  ('upward-side-glance', 'Up'), ('downward-gaze', 'Down')]:
            with self.subTest(scene=scene):
                now = [0.]
                player = PortraitPlayer(self.bank, clock=lambda:now[0], legacy_speech=False)
                player.select(VoiceAction('EXPRESSION', identifier, identifier))
                now[0] = 1.05
                player.render()
                self.assertEqual(player.scene, scene)
                player.set_speaking(True)
                now[0] += .5
                player.render()
                self.assertEqual(player.scene, 'Front')
                self.assertTrue(np.array_equal(player.pixels, self.bank.arrays['PALETTE'][
                    self.bank.decode(player.frame_id)]), 'Must use the unmodified original speech frame')
                player.set_speaking(False)
                now[0] = 3
                player.render()
                self.assertEqual(player.scene, 'Front')
                self.assertTrue(np.array_equal(player.pixels, self.bank.arrays['PALETTE'][
                    self.bank.decode(self.bank.frame('Front', 2.5))]))

    def test_direction_change_during_speech_stays_front(self):
        player = PortraitPlayer(self.bank, legacy_speech=False)
        player.set_speaking(True)
        player.select(VoiceAction('EXPRESSION', 'curious-left', 'Curioso'))
        self.assertEqual(player.scene, 'Front')

    def test_surprise_and_other_emotions_use_full_face_speech(self):
        for identifier in self.bank.expressions:
            with self.subTest(identifier=identifier):
                now = [0.]
                player = PortraitPlayer(self.bank, clock=lambda:now[0], legacy_speech=False)
                player.speech_clips = SpeechClips(self.bank.width, self.bank.height, 'tmp/no-legacy-clips')
                player.select(VoiceAction('EXPRESSION', identifier, identifier))
                player.render()
                player.set_speaking(True)
                now[0] = .6
                player.render()
                first = player.pixels.copy()
                now[0] = 1.2
                player.render()
                second = player.pixels.copy()
                expected = self.bank.arrays['PALETTE'][self.bank.decode(player.frame_id)]
                self.assertTrue(np.array_equal(second, expected))
                self.assertEqual(player.scene, 'Surprised' if identifier == 'sorprendido' else 'Front')
                if identifier == 'sorprendido':
                    now[0] = 1.6
                    player.render()
                    self.assertEqual(player.scene, 'Front')
                # Movement must include eyes/head rather than just a mouth patch.
                self.assertTrue((first[:125] != second[:125]).any())
