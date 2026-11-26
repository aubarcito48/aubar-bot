import unittest

import numpy as np

from pc.aubar_control.models.avatar.ai_avatar import normalize_reply
from pc.aubar_control.models.avatar.portrait import PortraitBank, PortraitPlayer
from pc.aubar_control.models.avatar.speech_clips import SpeechClips
from pc.aubar_control.services.assistant.conversation import Conversation
from pc.aubar_control.services.assistant.director.aubar_director import AubarDirector
from pc.aubar_control.services.recognition.voice_commands import VoiceAction


QUESTION = ('Hola Aubar, ¿cómo andás?\n'
            'Aubar repetí enojado: Esto no está bien. Habíamos quedado en otra cosa.\n'
            'Chau amigo, nos vemos mañana.')
ANSWER = ('Hola, ando bien, gracias. ¿Y vos?\n'
          'Esto no está bien. Habíamos quedado en otra cosa.\n'
          'Chau, nos vemos mañana.')


class NaturalAngerTests(unittest.TestCase):
    def test_mixed_request_acts_only_its_literal_target(self):
        reply = AubarDirector().direct(ANSWER, Conversation().prepare(QUESTION))
        self.assertEqual(reply.text, ANSWER)
        self.assertEqual([s.action.argument for s in reply.segments], ['neutral', 'angry', 'neutral'])
        self.assertEqual(reply.segments[1].text, 'Esto no está bien. Habíamos quedado en otra cosa.')
        self.assertEqual(reply.action.argument, 'neutral')
        self.assertEqual(normalize_reply(reply).text, ANSWER)

    def test_unmatched_or_ambiguous_target_abstains_from_global_anger(self):
        for answer in ['Hola. No cumpliste lo acordado. Chau.',
                       ANSWER+' Esto no está bien. Habíamos quedado en otra cosa.']:
            reply = AubarDirector().direct(answer, Conversation().prepare(QUESTION))
            self.assertEqual(reply.action.argument, 'neutral')
            self.assertFalse(reply.segments)

    def test_plain_single_emotional_request_is_preserved(self):
        reply = AubarDirector().direct('Esto no está bien.', Conversation().prepare('Repetí enojado: Esto no está bien.'))
        self.assertEqual(reply.action.argument, 'angry')

    def test_multiple_literal_instructions_do_not_color_the_whole_reply(self):
        question = QUESTION+'\nRepetí enojado: Otra cosa.'
        reply = AubarDirector().direct(ANSWER, Conversation().prepare(question))
        self.assertEqual(reply.action.argument, 'neutral')
        self.assertFalse(reply.segments)

    def test_angry_clip_has_no_loop_or_discontinuous_source_selection(self):
        clips = SpeechClips(172, 320)
        frames, fps = clips.get('angry')
        self.assertEqual(len(frames), 89)
        for tick in range(89):
            self.assertEqual(clips.frame('angry', tick/fps+1e-6)[0], tick)
        self.assertIsNone(clips.frame('angry', 89/fps))
        self.assertIsNone(clips.frame('angry', 20.))

    def test_late_anger_segment_gets_own_clock_then_returns_to_normal(self):
        bank = PortraitBank()
        now = [0.]
        player = PortraitPlayer(bank, lambda: now[0])
        player.set_speaking(True)
        player.set_speech_frame(40)
        now[0] = 8.
        player.select(VoiceAction('ANIMATION', 'angry', 'Enojo'))
        now[0] = 8.5
        player.render()
        self.assertEqual(player.speech_mode, 'clip')
        self.assertEqual(player.frame_id, 12)
        self.assertEqual(player.speech_started, 0.)
        for time in [12., 12.3, 16., 20.]:
            now[0] = time
            player.render()
            self.assertEqual(player.speech_mode, 'neutral')
        self.assertFalse(player.speech_fallback)
        np.testing.assert_array_equal(player.pixels, bank.arrays['PALETTE'][bank.decode(bank.constants['PORTRAIT_SPEECH']+40)])
