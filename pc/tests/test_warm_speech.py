from concurrent.futures import ThreadPoolExecutor
import json
import subprocess
import sys
from threading import Event
import time
import unittest

from pc.aubar_control.services.speech.warm_worker import WarmWorker, WorkerError


HELPER = '''
import json, os, sys, time
for line in sys.stdin:
    request = json.loads(line)
    if request.get('exit'):
        sys.exit(1)
    if request.get('malformed'):
        print('bad response', flush=True)
        continue
    time.sleep(request.get('delay', 0))
    print(json.dumps({'ok': True, 'pid': os.getpid(), 'text': request.get('text')}), flush=True)
'''


class WarmSpeechTests(unittest.TestCase):
    def setUp(self):
        self.children = []
        def spawn(*args, **kwargs):
            child = subprocess.Popen(*args, **kwargs)
            self.children.append(child)
            return child
        executable = sys.executable.replace('pythonw.exe', 'python.exe')
        self.worker = WarmWorker(lambda: [executable, '-X', 'utf8', '-u', '-c', HELPER], spawn, idle_seconds=30)

    def tearDown(self):
        self.worker.close()
        for child in self.children:
            child.wait(timeout=3)

    def request(self, payload, timeout=3, cancel=None):
        return json.loads(self.worker.request(payload, timeout, cancel))

    def test_two_requests_reuse_child_and_keep_unicode(self):
        first = self.request({'text': '¡Hola, amigo!'})
        second = self.request({'text': '¿Cómo andás?'})
        self.assertEqual(first['pid'], second['pid'])
        self.assertEqual(second['text'], '¿Cómo andás?')
        self.assertEqual(len(self.children), 1)

    def test_idle_process_is_released_and_restarted(self):
        self.worker.idle_seconds = .05
        first = self.request({})
        self.children[0].wait(timeout=3)
        second = self.request({})
        self.assertNotEqual(first['pid'], second['pid'])

    def test_expired_timer_cannot_end_a_new_idle_period(self):
        self.request({})
        generation = self.worker.generation
        self.request({})
        self.worker._expire(self.children[0], generation)
        self.assertIsNone(self.children[0].poll())

    def test_timeout_reaps_child_then_next_request_recovers(self):
        with self.assertRaisesRegex(WorkerError, 'tiempo de espera'):
            self.request({'delay': 10}, timeout=.05)
        self.assertIsNotNone(self.children[0].poll())
        self.assertTrue(self.request({})['ok'])

    def test_cancel_stops_active_child_and_next_request_recovers(self):
        self.request({})
        cancel = Event()
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(self.request, {'delay': 10}, 3, cancel)
            deadline = time.monotonic() + 2
            while not self.worker.active and time.monotonic() < deadline:
                time.sleep(.005)
            self.assertTrue(self.worker.active)
            self.worker.stop(cancel)
            with self.assertRaises(WorkerError):
                future.result(timeout=3)
        self.assertTrue(cancel.is_set())
        self.assertIsNotNone(self.children[0].poll())
        self.assertTrue(self.request({})['ok'])

    def test_unrelated_cancel_does_not_stop_current_request(self):
        self.request({})
        self.worker.stop(Event())
        self.assertIsNone(self.children[0].poll())

    def test_crash_and_malformed_response_release_helper(self):
        for payload in ({'exit': True}, {'malformed': True}):
            with self.subTest(payload=payload):
                with self.assertRaises(WorkerError):
                    self.request(payload)
                self.assertIsNotNone(self.children[-1].poll())
                self.assertTrue(self.request({})['ok'])

    def test_close_releases_idle_helper_and_rejects_requests(self):
        self.request({})
        self.worker.close()
        self.children[0].wait(timeout=3)
        with self.assertRaisesRegex(WorkerError, 'cerrado'):
            self.request({})

    def test_pre_cancelled_request_never_starts_process(self):
        cancel = Event()
        cancel.set()
        with self.assertRaises(WorkerError):
            self.request({}, cancel=cancel)
        self.assertEqual(self.children, [])

    def test_close_interrupts_active_request_and_reaps_helper(self):
        self.request({})
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(self.request, {'delay': 10})
            deadline = time.monotonic() + 2
            while not self.worker.active and time.monotonic() < deadline:
                time.sleep(.005)
            self.assertTrue(self.worker.active)
            self.worker.close()
            with self.assertRaises(WorkerError):
                future.result(timeout=3)
        self.assertIsNotNone(self.children[0].poll())
