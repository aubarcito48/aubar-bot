import unittest
import numpy as np
from unittest.mock import MagicMock, patch
from types import SimpleNamespace

from pc.aubar_control.services.speech.spoken_text import spoken_text
from pc.aubar_control.services.speech import kokoro_speech


class SpokenTextTests(unittest.TestCase):
    def test_portfolio_response(self):
        self.assertEqual(spoken_text(
            'Proyectos:\n1. **PintaEbook** – Plataforma de libros.\n'
            '2. **Aubar Bot** - Asistente de escritorio.'),
            'Proyectos, PintaEbook, Plataforma de libros. Aubar Bot, Asistente de escritorio.')

    def test_other_display_formatting(self):
        self.assertEqual(spoken_text('## Opciones\n- **Hola**\n* _amigo_\n'
                                     '> Mirá [mi portfolio](https://example.com).\n---'),
                         'Opciones Hola amigo Mirá mi portfolio.')

    def test_meaningful_punctuation(self):
        text = '¿Todo bien? ¡Sí! ESP-32, -5 grados, 12:30 y 3.14.'
        self.assertEqual(spoken_text(text), text)

    def test_plain_and_expressive_synthesis_receive_clean_text(self):
        for expressive in (False, True):
            with self.subTest(expressive=expressive):
                engine = MagicMock()
                engine.create.return_value = (np.zeros(2400, dtype=np.float32), 24000)
                request = {'action': 'speak', 'text': '**Hola**: amigo — bien.',
                           'volume': 100, 'rate': 0}
                if expressive:
                    request['segments'] = [{
                        'text': request['text'], 'avatar_type': 'expression',
                        'avatar_id': 'neutral', 'delivery': 'natural',
                        'speed': 1, 'energy': 1, 'pause_ms': 100}]
                modules = {'kokoro_onnx': SimpleNamespace(Kokoro=MagicMock(return_value=engine)),
                           'sounddevice': MagicMock()}
                model_dir = MagicMock()
                (model_dir / 'model').stat.return_value.st_size = 1
                with patch.object(kokoro_speech, 'ASSETS', [('model', 1, ''), ('voices', 1, '')]), \
                     patch.object(kokoro_speech, 'MODEL_DIR', model_dir), patch.dict('sys.modules', modules):
                    self.assertTrue(kokoro_speech.execute(request)['ok'])
                self.assertEqual(engine.create.call_args.args[0], 'Hola, amigo, bien.')
                self.assertEqual(request['text'], '**Hola**: amigo — bien.')

    def test_format_only_is_not_synthesized(self):
        with patch.object(kokoro_speech, 'ASSETS', []):
            self.assertEqual(kokoro_speech.execute({
                'action': 'speak', 'text': '**: — **', 'volume': 100, 'rate': 0}),
                {'ok': False, 'code': 'INVALID_REQUEST'})

    def test_warm_synthesis_loads_model_once_for_two_replies(self):
        engine = MagicMock()
        engine.create.return_value = (np.zeros(2400, dtype=np.float32), 24000)
        constructor = MagicMock(return_value=engine)
        modules = {'kokoro_onnx': SimpleNamespace(Kokoro=constructor), 'sounddevice': MagicMock()}
        cache = {}
        model_dir = MagicMock()
        (model_dir / 'model').stat.return_value.st_size = 1
        with patch.object(kokoro_speech, 'ASSETS', [('model', 1, ''), ('voices', 1, '')]), \
             patch.object(kokoro_speech, 'MODEL_DIR', model_dir), patch.dict('sys.modules', modules):
            for text in ('Hola.', 'Todo bien.'):
                self.assertTrue(kokoro_speech.execute(
                    {'action': 'speak', 'text': text, 'volume': 100, 'rate': 0}, cache)['ok'])
        constructor.assert_called_once()
        self.assertEqual(engine.create.call_count, 2)
