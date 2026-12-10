"""Check the identity sent through both text and spoken-response request paths."""
import json
import unittest
from unittest.mock import Mock

from pc.aubar_control.config.settings import GroqConfig
from pc.aubar_control.services.assistant.conversation import ASSISTANT_IDENTITY, Conversation
from pc.aubar_control.services.assistant.groq_client import GroqClient


class AssistantIdentityTests(unittest.TestCase):
    def payload_for(self, question, *, spoken=False, conversation=None):
        response = Mock(status=200)
        response.read1.side_effect = [json.dumps({'choices': [{
            'finish_reason': 'stop', 'message': {'content': 'Sí, soy Aubar.'},
        }]}).encode(), b'']
        connection = Mock()
        connection.getresponse.return_value = response
        client = GroqClient(connection_factory=Mock(return_value=connection))
        client._complete_once(GroqConfig(api_key='fixture-key'),
                              (conversation or Conversation()).prepare(question) if spoken else question,
                              content_only=spoken)
        return json.loads(connection.request.call_args.kwargs['body'])['messages']

    def test_same_identity_reaches_plain_text_and_spoken_paths(self):
        for spoken in (False, True):
            for question in ('Aubar, ¿cómo estás?', '¿Cómo te llamás?', 'vos sos aubar'):
                with self.subTest(spoken=spoken, question=question):
                    messages = self.payload_for(question, spoken=spoken)
                    self.assertEqual(messages[0]['role'], 'developer')
                    self.assertTrue(messages[0]['content'].startswith(ASSISTANT_IDENTITY))
                    self.assertEqual(messages[-1], {'role': 'user', 'content': question})

    def test_identity_remains_authoritative_after_mistaken_assistant_history(self):
        conversation = Conversation()
        previous = conversation.prepare('Aubar, ¿cómo estás?')
        conversation.commit(previous, '¿Quién es Aubar?')
        messages = self.payload_for('vos sos Aubar', spoken=True, conversation=conversation)
        self.assertTrue(messages[0]['content'].startswith(ASSISTANT_IDENTITY))
        self.assertEqual(messages[-2], {'role': 'assistant', 'content': '¿Quién es Aubar?'})
        self.assertEqual(messages[-1], {'role': 'user', 'content': 'vos sos Aubar'})


if __name__ == '__main__':
    unittest.main()
