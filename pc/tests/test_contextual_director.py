"""Local pilot regressions, including situations used during calibration."""
import unittest
from unittest.mock import patch

from pc.aubar_control.config.settings import GroqConfig
from pc.aubar_control.services.assistant.conversation import Conversation, Message
from pc.aubar_control.services.assistant.director.aubar_director import AubarDirector, direct_reply
from pc.aubar_control.services.assistant.director.contextual_director import contextual_action, event_text
from pc.aubar_control.services.assistant.director.director_encoder import FOLDER
from pc.aubar_control.services.assistant.groq_client import GroqClient


class ContextRoutingTests(unittest.TestCase):
    def test_explicit_request_precedes_context_model(self):
        with patch('pc.aubar_control.services.assistant.director.contextual_director.contextual_action') as model:
            reply = direct_reply('Hola.', 'decime triste hola').reply
        model.assert_not_called()
        self.assertEqual(reply.action.argument, 'sad')

    def test_unavailable_context_model_is_neutral(self):
        with patch('pc.aubar_control.services.assistant.director.contextual_director.contextual_action',
                   side_effect=OSError('model unavailable')):
            reply = direct_reply('Te escucho.', 'Tengo una noticia.').reply
        self.assertEqual(reply.action.argument, 'neutral')
        self.assertEqual(reply.text, 'Te escucho.')

    def test_conversation_reaches_local_director(self):
        request = Conversation().prepare('Te cuento una novedad.')
        with patch('pc.aubar_control.services.assistant.director.aubar_director.direct_reply') as direct:
            AubarDirector().direct('Contame.', request)
        direct.assert_called_once_with('Contame.', request.question, request.messages, contextual=False)

    def test_text_generation_is_still_one_remote_call(self):
        request = Conversation().prepare('Tengo una noticia.')
        client = GroqClient()
        with patch.object(client, '_complete_once', return_value='Contame.') as remote, \
             patch('pc.aubar_control.services.assistant.director.contextual_director.contextual_action',
                   return_value=('ANIMATION:curious', .8, True)):
            reply = client.complete(GroqConfig('test-placeholder'), request)
        remote.assert_called_once()
        self.assertEqual(reply.text, 'Contame.')
        self.assertEqual(reply.action.argument, 'neutral')

    def test_explicit_negation_does_not_react_as_good_news(self):
        with patch('pc.aubar_control.services.assistant.director.contextual_director.encode_many') as encode:
            self.assertEqual(contextual_action('No gané el viaje.', 'Entendido.')[0], 'EXPRESSION:neutral')
        encode.assert_not_called()

    def test_new_topic_does_not_inherit_previous_event(self):
        messages = (Message('user', 'Mi mascota murió.'), Message('assistant', 'Lo siento.'),
                    Message('user', 'Al final aprobé el examen.'))
        self.assertEqual(event_text(messages[-1].content, messages), messages[-1].content)


@unittest.skipUnless((FOLDER/'model.onnx').is_file(), 'Local semantic assets not installed')
class LocalContextBehaviorTests(unittest.TestCase):
    def test_contextual_situation_regressions(self):
        cases = [
            ('aprobé con 7 hoy', '¡Felicitaciones por aprobar! ¿Cómo te sentís ahora?', 'ANIMATION:celebrate'),
            ('¡Acabo de ganar un viaje a Japón de casualidad!', '¡Qué sorpresa! ¿Cuándo viajás?', 'ANIMATION:surprised'),
            ('Mi perrita falleció ayer.', 'Lamento mucho tu pérdida. Estoy acá para escucharte.', 'ANIMATION:sad'),
            ('Me echaron del trabajo esta mañana.', 'Siento que estés pasando por eso. Podemos pensar juntos qué hacer.', 'ANIMATION:sad'),
            ('Estoy armando algo nuevo para mi taller.', '¿Qué estás preparando? Contame más.', 'ANIMATION:curious'),
            ('¿Qué es una variable en programación?', 'Una variable permite guardar un valor para usarlo después.', 'EXPRESSION:neutral'),
            ('¿Cuánto es 18 por 3?', 'Son 54.', 'EXPRESSION:neutral'),
            ('No gané un viaje, era un chiste.', 'Entiendo, entonces no hay ningún premio.', 'EXPRESSION:neutral'),
            ('Terminé la carrera, hoy me dieron el título.', '¡Felicitaciones por recibirte! Qué gran logro.', 'ANIMATION:celebrate'),
        ]
        for question, answer, expected in cases:
            with self.subTest(question=question):
                self.assertEqual(contextual_action(question, answer)[0], expected)

    def test_same_message_has_different_reactions_with_history(self):
        question, answer = 'Sí, al final pasó.', 'Contame cómo fue.'
        for topic, expected in [
            ('Me voy a recibir de ingeniero.', 'ANIMATION:celebrate'),
            ('Mi mascota está muy enferma y podría fallecer.', 'ANIMATION:sad'),
        ]:
            with self.subTest(topic=topic):
                messages = (Message('user', topic), Message('assistant', 'Contame.'), Message('user', question))
                self.assertEqual(contextual_action(question, answer, messages)[0], expected)

    def test_all_original_words_survive_local_direction(self):
        text = '¡Felicitaciones por recibirte! ¿Cómo vas a festejar?'
        reply = direct_reply(text, 'Hoy recibí mi diploma.').reply
        self.assertEqual(reply.text, text)
        if reply.segments:
            self.assertEqual(' '.join(segment.text for segment in reply.segments), text)
