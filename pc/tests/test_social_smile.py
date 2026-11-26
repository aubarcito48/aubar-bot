import unittest
from unittest.mock import Mock, patch

from pc.aubar_control.models.avatar.speech_motion import plan_frames, SMILE_FRAMES, CLOSED
from pc.aubar_control.services.assistant.conversation import Conversation
from pc.aubar_control.services.assistant.director.aubar_director import AubarDirector
from pc.aubar_control.services.assistant.director.social_smile import DELIVERY
from pc.aubar_control.device.session import DeviceSession
from pc.tests import test_speech_staging as staging


class SocialSmileTests(unittest.TestCase):
    def reply(self, question, answer):
        return AubarDirector().direct(answer, Conversation().prepare(question))

    def test_greeting_and_farewell_use_one_neutral_unchanged_utterance(self):
        for question, answer in [('Hola Aubar, ¿cómo andás?', 'Hola, Nahuel. ¿Cómo andás?'),
                                 ('Chau amigo, nos vemos mañana.', 'Chau, Nahuel. ¡Hasta mañana!')]:
            reply = self.reply(question, answer)
            self.assertEqual(reply.text, answer)
            self.assertEqual(reply.action.argument, 'neutral')
            self.assertEqual(len(reply.segments), 1)
            self.assertEqual(reply.segments[0].delivery, DELIVERY)
            self.assertEqual(reply.segments[0].text, answer)
            self.assertEqual((reply.segments[0].speed, reply.segments[0].energy, reply.segments[0].pause_ms), (1., 1., 0))

    def test_literal_quoted_sensitive_and_ordinary_turns_stay_neutral(self):
        for question, answer in [
            ('Repetí: hola, Nahuel.', 'Hola, Nahuel.'),
            ('¿Qué significa "nos vemos"?', 'Nos vemos es una despedida.'),
            ('Hola, estoy triste porque murió mi perro.', 'Hola, lamento tu pérdida.'),
            ('Hola, necesito ayuda con un problema.', 'Hola, contame.'),
            ('Me gané un viaje.', '¡Qué buena noticia!'),
            ('¿Cuánto es dos más dos?', 'Son cuatro.'),
        ]:
            with self.subTest(question=question):
                self.assertFalse(self.reply(question, answer).segments)

    def test_repeated_greeting_does_not_repeat_smile(self):
        conversation = Conversation()
        request = conversation.prepare('Hola Aubar')
        conversation.commit(request, 'Hola, Nahuel.')
        reply = AubarDirector().direct('Hola otra vez.', conversation.prepare('Hola de nuevo'))
        self.assertFalse(reply.segments)

    def test_explicit_acting_keeps_priority(self):
        reply = self.reply('Respondeme triste hola', 'Hola.')
        self.assertEqual(reply.action.argument, 'sad')
        self.assertNotEqual(reply.segments[0].delivery, DELIVERY)

    def test_native_smile_retains_forward_motion_and_final_closure(self):
        activity = [True]*60+[False]*8
        frames = plan_frames(activity, smile=True)
        neutral = plan_frames(activity)
        self.assertGreater(sum(f in SMILE_FRAMES for f in frames[:30]),
                           sum(f in SMILE_FRAMES for f in neutral[:30]))
        self.assertTrue(all((b-a)%180 in (0, 1, 2) for a, b in zip(frames, frames[1:])))
        self.assertTrue(all(f in CLOSED for f in frames[-4:]))


class SmileUsbTests(unittest.TestCase):
    def test_extension_falls_back_once_on_older_firmware(self):
        session = DeviceSession()
        session._serial = Mock(is_open=True)
        with patch.object(session, '_readline', side_effect=[
            'ERR INVALID_ARGUMENT', 'OK APPLIED SPEECH on', 'OK APPLIED SPEECH on']):
            self.assertTrue(session.set_speaking(True, smile=True))
            self.assertTrue(session.set_speaking(True, smile=True))
        self.assertEqual([c.args[0] for c in session._serial.write.call_args_list],
                         [b'SPEECH smile\n', b'SPEECH on\n', b'SPEECH on\n'])
        self.assertFalse(session.smile_supported)

    def test_smile_lease_and_stop(self):
        session = DeviceSession()
        session._serial = Mock(is_open=True)
        with patch.object(session, '_readline', side_effect=[
                'OK APPLIED SPEECH smile', 'OK APPLIED SPEECH smile', 'OK APPLIED SPEECH off']):
            session.set_speaking(True, smile=True)
            session.set_speaking(True, smile=True)
            session.set_speaking(False, smile=True)
        self.assertTrue(session.smile_supported)
        self.assertEqual(session._serial.write.call_args.args[0], b'SPEECH off\n')


class SmileRuntimeTests(unittest.TestCase):
    setUp = staging.SpeechStagingTests.setUp
    tearDown = staging.SpeechStagingTests.tearDown

    def test_smile_has_no_silent_gesture_and_cancel_clears_it(self):
        request = Conversation().prepare('Hola Aubar')
        reply = AubarDirector().direct('Hola, Nahuel. ¿Cómo andás?', request)
        self.runtime.speak(reply)
        self.assertIsNone(self.runtime.pending_speech)
        self.assertTrue(self.runtime.social_smile)
        self.runtime.speech.speak.assert_called_once_with(reply.text, volume=80, performance=reply.segments)
        self.assertTrue(all(v.argument == 'neutral' for k, v in self.runtime.events if k == 'visual'))
        self.runtime.cancel()
        self.assertFalse(self.runtime.social_smile)

    def test_replay_renews_the_cue_but_next_ordinary_reply_clears_it(self):
        request = Conversation().prepare('Chau Aubar')
        reply = AubarDirector().direct('Chau, Nahuel.', request)
        self.runtime.speak(reply)
        self.assertTrue(self.runtime.social_smile)
        self.runtime.stop_voice()
        self.runtime.speak(reply)
        self.assertTrue(self.runtime.social_smile)
        self.runtime._start_speech(self.reply)
        self.assertFalse(self.runtime.social_smile)
