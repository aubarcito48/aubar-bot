import unittest
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock, patch

from pc.aubar_control.integrations.local_commands import (
    LocalAction, match_local_commands, run_local_commands,
)
from pc.aubar_control.integrations.youtube import YouTubeAction
from pc.aubar_control.services.desktop.runtime import DesktopRuntime


class LocalCommandsTests(unittest.TestCase):
    def test_reported_sequence(self):
        self.assertEqual(match_local_commands(
            'abri x, abri youtube y busca mcr venom y reproduci el segundo video'), (
                LocalAction('social', 'x'),
                LocalAction('youtube', YouTubeAction('play', 'mcr venom', 2)),
            ))

    def test_opening_lists(self):
        self.assertEqual(match_local_commands('Aubar, abrí ig, x y fb'), (
            LocalAction('social', 'instagram'), LocalAction('social', 'x'),
            LocalAction('social', 'facebook')))
        self.assertEqual(match_local_commands('abrí wsp, wsp web, linkedin, tiktok y twitch'), (
            LocalAction('whatsapp', 'desktop'), LocalAction('whatsapp', 'web'),
            LocalAction('social', 'linkedin'), LocalAction('social', 'tiktok'),
            LocalAction('social', 'twitch')))

    def test_search_does_not_swallow_other_actions(self):
        self.assertEqual(match_local_commands('buscá en youtube mcr venom y abrí x'), (
            LocalAction('youtube', YouTubeAction('search', 'mcr venom')),
            LocalAction('social', 'x')))

    def test_titles_and_followups(self):
        for title in ['"Earth, Wind y Fire"', 'Earth Wind y Fire', '«abrí x y abrí fb»']:
            with self.subTest(title=title):
                self.assertEqual(match_local_commands(
                    'abrí youtube y buscá '+title+' y reproducí el segundo video'), (
                        LocalAction('youtube', YouTubeAction('play', title, 2)),))
        self.assertEqual(match_local_commands('reproducí el tercero', previous_query='mcr venom'), (
            LocalAction('youtube', YouTubeAction('play', 'mcr venom', 3)),))

    def test_standalone_regressions(self):
        for phrase, action in [
            ('abrir youtube', LocalAction('youtube', YouTubeAction('open'))),
            ('abrí wsp', LocalAction('whatsapp', 'desktop')),
            ('abrí wsp web', LocalAction('whatsapp', 'web')),
            ('abrir instagram', LocalAction('social', 'instagram')),
            ('buscá en youtube de mcr venom reproducí el primer video',
             LocalAction('youtube', YouTubeAction('play', 'mcr venom'))),
        ]:
            with self.subTest(phrase=phrase):
                self.assertEqual(match_local_commands(phrase), (action,))

    def test_validate_whole_request_before_execution(self):
        for phrase in ['no abras x', '¿qué es instagram?', 'abrí x y borrá mis archivos',
                       'abrí wsp y enviá un mensaje a alguien']:
            with self.subTest(phrase=phrase):
                self.assertIsNone(match_local_commands(phrase))

    def test_execute_in_order_and_confirm_once(self):
        actions = match_local_commands(
            'abrí wsp web y abrí x y abrí youtube y buscá mcr venom y reproducí el segundo video')
        calls = []
        def record(name):
            def launch(*args, **kwargs):
                calls.append((name, args))
                return 'details', 'details'
            return launch
        with patch('pc.aubar_control.integrations.local_commands.open_whatsapp_web', side_effect=record('wsp')), \
             patch('pc.aubar_control.integrations.local_commands.open_social', side_effect=record('social')), \
             patch('pc.aubar_control.integrations.local_commands.open_youtube', side_effect=record('youtube')):
            self.assertEqual(run_local_commands(actions), (('Listo, amigo.', 'Listo, amigo.'), 'mcr venom'))
        self.assertEqual(calls, [('wsp', ()), ('social', ('x',)),
                                ('youtube', (YouTubeAction('play', 'mcr venom', 2),))])

    def test_cancel_stops_remaining_actions(self):
        cancel = Event()
        def first(*args, **kwargs):
            cancel.set()
            return 'done', 'done'
        with patch('pc.aubar_control.integrations.local_commands.open_social', side_effect=first) as launch:
            result, _ = run_local_commands(match_local_commands('abrí x y fb'), cancel_event=cancel)
        self.assertIsNone(result[1])
        launch.assert_called_once()

    def test_partial_failure_is_not_success(self):
        with patch('pc.aubar_control.integrations.local_commands.open_social',
                   side_effect=[('No se pudo abrir X.', None), ('done', 'done')]) as launch:
            result, _ = run_local_commands(match_local_commands('abrí x y fb'))
        self.assertEqual(result, ('No se pudo abrir X.', None))
        self.assertEqual(launch.call_count, 2)

    def test_runtime_routes_locally_and_speaks_once(self):
        runtime = DesktopRuntime.__new__(DesktopRuntime)
        runtime.jobs = {}
        runtime.recording = False
        runtime.closed = False
        runtime.events = []
        runtime.last_youtube_query = ''
        runtime.stop_voice = Mock()
        runtime.automatic = SimpleNamespace(pause=Mock())
        runtime.worker = Mock()
        runtime.worker.submit.side_effect = lambda function: function
        runtime.revision = 0
        runtime.voice = True
        runtime.speak = Mock()
        with patch('pc.aubar_control.services.desktop.runtime.run_local_commands',
                   return_value=(('done', 'done'), 'mcr venom')) as execute:
            self.assertTrue(runtime.send('abrí x, abrí youtube y buscá mcr venom y reproducí el segundo video'))
            self.assertTrue(runtime.busy)
            function, _, _ = runtime.jobs['local_commands']
            runtime._complete('local_commands', function(), None)
        execute.assert_called_once()
        self.assertEqual(runtime.last_youtube_query, 'mcr venom')
        self.assertEqual([value for kind, value in runtime.events if kind == 'assistant'], ['Listo, amigo.'])
        runtime.speak.assert_called_once()
        self.assertEqual(runtime.speak.call_args.args[0].text, 'Listo, amigo.')


if __name__ == '__main__':
    unittest.main()
