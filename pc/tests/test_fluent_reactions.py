import unittest
from unittest.mock import patch

from pc.tests import test_speech_staging as staging
from pc.aubar_control.models.avatar.ai_avatar import AvatarReply
from pc.aubar_control.models.avatar.portrait import PortraitBank, PortraitPlayer
from pc.aubar_control.services.assistant.director.aubar_director import direct_reply
from pc.aubar_control.services.recognition.voice_commands import VoiceAction


class FluentRuntimeTests(unittest.TestCase):
    setUp = staging.SpeechStagingTests.setUp
    tearDown = staging.SpeechStagingTests.tearDown

    def test_surprise_starts_synthesis_without_silent_gesture(self):
        action = VoiceAction('ANIMATION', 'surprised', 'Sorpresa')
        self.runtime.speak(AvatarReply('¡Wow! Qué sorpresa. ¿Adónde vas?', action))
        self.assertIsNone(self.runtime.pending_speech)
        self.runtime.speech.speak.assert_called_once()
        self.assertEqual(self.runtime.events[0][1].argument, 'neutral')
        segment = self.runtime.speech.speak.call_args.kwargs['performance'][0]
        self.assertEqual(segment.action, action)

    def test_playback_timeline_drives_reaction_then_front(self):
        self.runtime.inbox.tick.return_value = None
        self.runtime.speech.articulating = True
        self.runtime.speech.performance = dict(index=0, avatar_type='animation', avatar_id='surprised', delivery='Sorpresa')
        events = self.runtime.tick()
        self.assertIn(('visual', VoiceAction('ANIMATION', 'surprised', 'Sorpresa')), events)
        self.runtime.speech.performance = dict(index=1, avatar_type='expression', avatar_id='neutral', delivery='Natural')
        events = self.runtime.tick()
        self.assertTrue(any(kind == 'visual' and value.argument == 'neutral' for kind, value in events))

    def test_replay_resets_the_segment_identity(self):
        self.runtime.performance_key = (0, 'animation', 'surprised')
        self.runtime.speak(AvatarReply('¡Wow!', VoiceAction('ANIMATION', 'surprised', 'Sorpresa')))
        self.assertIsNone(self.runtime.performance_key)


class FluentDirectionTests(unittest.TestCase):
    def test_contextual_surprise_ends_after_first_thought_without_changing_words(self):
        text = '¡Wow! Ganaste un viaje. ¿Adónde vas?'
        with patch('pc.aubar_control.services.assistant.director.contextual_director.contextual_action',
                   return_value=('ANIMATION:surprised', .9, True)):
            reply = direct_reply(text, 'Me gané un viaje').reply
        self.assertEqual(reply.text, text)
        self.assertEqual([s.text for s in reply.segments], ['¡Wow!', 'Ganaste un viaje. ¿Adónde vas?'])
        self.assertEqual([s.action.argument for s in reply.segments], ['surprised', 'neutral'])

    def test_surprise_without_punctuation_still_preserves_text(self):
        text = 'Qué sorpresa tan linda'
        with patch('pc.aubar_control.services.assistant.director.contextual_director.contextual_action',
                   return_value=('ANIMATION:surprised', .9, True)):
            reply = direct_reply(text, 'Me gané un viaje').reply
        self.assertEqual(' '.join(s.text for s in reply.segments), text)

    def test_spoken_surprise_settles_to_front_even_in_long_opening(self):
        now = [0.]
        player = PortraitPlayer(PortraitBank(), lambda: now[0])
        player.set_speaking(True)
        player.select(VoiceAction('ANIMATION', 'surprised', 'Sorpresa'))
        now[0] = .7
        player.render()
        self.assertEqual(player.speech_mode, 'reaction')
        self.assertEqual(player.scene, 'Surprised')
        now[0] = 1.5
        player.render()
        self.assertEqual(player.scene, 'Front')
        self.assertEqual(player.speech_emotion, 'neutral')
        self.assertEqual(player.speech_mode, 'neutral')
