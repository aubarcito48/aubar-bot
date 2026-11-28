from concurrent.futures import Future
from dataclasses import replace
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from pc.aubar_control.models.avatar.ai_avatar import AvatarReply, PerformanceSegment
from pc.aubar_control.models.avatar.catalog import requires_front_speech, EXPRESSIONS, ANIMATIONS
from pc.aubar_control.models.avatar.speech_policy import speech_action
from pc.aubar_control.services.desktop.runtime import DesktopRuntime
from pc.aubar_control.services.recognition.voice_commands import VoiceAction


class SpeechStagingTests(unittest.TestCase):
    def setUp(self):
        self.runtime = DesktopRuntime(
            session=SimpleNamespace(connected=False, close=Mock()),
            ai=Mock(), speech=Mock(), recognizer=Mock(), capture=Mock(),
            automatic=Mock(), inbox=Mock(),
            config_loader=lambda:SimpleNamespace(config=None, message='test'))
        self.runtime.speech.speak.return_value = Future()
        self.runtime.events.clear()
        self.action = VoiceAction('EXPRESSION', 'curious-left', 'Curioso izquierda')
        self.reply = AvatarReply('Estoy listo para charlar.', self.action)
        self.now = 0.
        self.clock = patch('pc.aubar_control.services.desktop.runtime.time.monotonic', side_effect=lambda:self.now)
        self.clock.start()

    def tearDown(self):
        self.runtime.close()
        self.clock.stop()

    def test_gesture_center_then_speech(self):
        runtime = self.runtime
        runtime.speak(self.reply)
        self.assertTrue(runtime.busy)
        self.assertEqual(runtime.events[0], ('visual', self.action))
        self.now = .9
        runtime._advance_speech()
        runtime.speech.speak.assert_not_called()
        self.now = 1.1
        runtime._advance_speech()
        self.assertEqual(runtime.events[-1][1].argument, 'neutral')
        runtime.speech.speak.assert_not_called()
        self.now = 1.4
        runtime._advance_speech()
        runtime.speech.speak.assert_called_once_with(self.reply.text, volume=80, performance=None)
        self.assertIsNone(runtime.pending_speech)

    def test_cancel_during_gesture_or_center_never_speaks_later(self):
        for stage_time in (0., 1.1):
            with self.subTest(stage_time=stage_time):
                self.now = 0.
                self.runtime.speak(self.reply)
                self.now = stage_time
                self.runtime._advance_speech()
                self.runtime.cancel()
                self.now = 10.
                self.runtime._advance_speech()
                self.runtime.speech.speak.assert_not_called()
                self.assertFalse(self.runtime.busy)

    def test_performance_keeps_words_and_prosody_but_speaks_front(self):
        segment = PerformanceSegment(self.reply.text, self.action, 'curioso', .9, .8, 120)
        self.runtime.speak(replace(self.reply, segments=(segment,)))
        self.now = 1.1
        self.runtime._advance_speech()
        self.now = 1.4
        self.runtime._advance_speech()
        spoken = self.runtime.speech.speak.call_args.kwargs['performance'][0]
        self.assertEqual(spoken, replace(segment, action=speech_action(self.action)))

    def test_ordinary_speech_starts_without_gesture_delay(self):
        self.runtime.speak(replace(self.reply, action=VoiceAction('EXPRESSION', 'neutral', 'Neutral')))
        self.runtime.speech.speak.assert_called_once()
        self.assertIsNone(self.runtime.pending_speech)

    def test_sustained_emotions_skip_the_separate_gesture(self):
        for identifier in ('angry', 'sad', 'happy', 'curious', 'suspicious', 'proud', 'shy', 'playful'):
            action = VoiceAction('ANIMATION', identifier, identifier)
            self.assertFalse(requires_front_speech(action))
        for identifier in ('surprised', 'sleeping', 'celebrate', 'scared', 'thinking'):
            self.assertTrue(requires_front_speech(VoiceAction('ANIMATION', identifier, identifier)))

    def test_angry_speech_retains_emotion_without_staging_delay(self):
        self.runtime.speech_visual_available = lambda emotion: True
        reply = replace(self.reply, action=VoiceAction('ANIMATION', 'angry', 'Enojo'))
        self.runtime.speak(reply)
        self.assertIsNone(self.runtime.pending_speech)
        self.assertEqual(self.runtime.events[0][1].argument, 'angry')
        self.runtime.speech.speak.assert_called_once()

    def test_missing_angry_footage_keeps_a_cue_and_reports_the_limitation(self):
        reply = replace(self.reply, action=VoiceAction('ANIMATION', 'angry', 'Enojo'))
        self.runtime.speak(reply)
        self.assertEqual(self.runtime.events[0][1].argument, 'angry')
        self.runtime.speech.speak.assert_not_called()
        self.now = 1.1
        self.runtime._advance_speech()
        self.now = 1.4
        self.runtime._advance_speech()
        self.assertIn('Falta el video', self.runtime.events[-1][1])
        self.assertEqual([v for k, v in self.runtime.events if k == 'visual'][-1].argument, 'angry')

    def test_reported_surprise_request_reacts_then_speaks_normally(self):
        from pc.aubar_control.services.assistant.director.aubar_director import direct_reply
        reply = direct_reply('Estoy bien, gracias. ¿Cómo estás?',
                             'aubar Sorpresa izquierda hablame sobre como estas y pregunta como estoy').reply
        self.assertEqual(reply.action.argument, 'surprised-left')
        self.runtime.speak(reply)
        self.now = 1.3
        self.runtime._advance_speech()
        self.runtime.speech.speak.assert_not_called()
        self.now = 1.6
        self.runtime._advance_speech()
        self.assertEqual(self.runtime.events[-1][1].argument, 'neutral')
        self.now = 1.9
        self.runtime._advance_speech()
        spoken = self.runtime.speech.speak.call_args
        self.assertEqual(spoken.args, (reply.text,))
        self.assertEqual(spoken.kwargs['performance'][0].action.argument, 'curious')
        self.runtime._complete('speech', None, reply)
        self.assertIn(('speaking', False), self.runtime.events)
        self.assertEqual(self.runtime.events[-2][1].argument, 'neutral')

    def test_statement_finishes_in_neutral_instead_of_frozen_emotion(self):
        self.runtime._complete('speech', None, self.reply)
        self.assertEqual(self.runtime.events[-2][1].argument, 'neutral')

    def test_preparing_changes_to_speaking_only_when_audio_starts(self):
        runtime = self.runtime
        runtime.inbox.tick.return_value = None
        runtime.speech.speech_frame = None
        runtime.speech.performance = None
        runtime.speech.articulating = False
        runtime.speech.playing = False
        runtime._start_speech(self.reply)
        self.assertNotIn(('status', 'Hablando…'), runtime.tick())
        runtime.speech.playing = True
        self.assertIn(('status', 'Hablando…'), runtime.tick())
        # An articulation pause must not restart or repeat the playback status.
        self.assertNotIn(('status', 'Hablando…'), runtime.tick())
        runtime.speech.speak.return_value.set_result(None)
        self.assertIn(('status', 'Listo para conversar'), runtime.tick())
