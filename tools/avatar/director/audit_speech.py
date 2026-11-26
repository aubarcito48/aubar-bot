"""Render reproducible local acting tests with real Kokoro and portrait playback.

Controlled answers isolate direction/rendering; Groq, microphones, speakers,
USB and connected sources are not used. Playback advances on a virtual clock.
"""
import argparse
from concurrent.futures import Future
import html
import json
from pathlib import Path
import shutil
import subprocess
import sys
import textwrap
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np
from PySide6.QtGui import QImage

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from pc.aubar_control.models.avatar.portrait import PortraitBank, PortraitPlayer
from pc.aubar_control.models.avatar.ai_avatar import safe_avatar_action
from pc.aubar_control.models.avatar.speech_policy import speech_emotion
from pc.aubar_control.services.assistant.conversation import Conversation
from pc.aubar_control.services.assistant.director.aubar_director import direct_reply
from pc.aubar_control.services.desktop.runtime import DesktopRuntime
from pc.aubar_control.services.speech import kokoro_speech
from pc.aubar_control.services.speech.tts_assets import ASSETS, MODEL_DIR

FPS = 24


class CapturedSpeech:
    """Real worker synthesis, with audio device calls replaced by capture."""
    def __init__(self, engine, now, marker):
        self.engine, self.now, self.marker = engine, now, marker
        self.future = None
        self.samples = None
        self.timeline = []
        self.motion = {}
        self.started = None

    def speak(self, text, *, volume, performance=None):
        payload = {'action': 'speak', 'text': text, 'volume': volume, 'rate': 0,
                   'playback_state': str(self.marker)}
        if performance:
            payload['segments'] = [s.payload() for s in performance]

        def capture(samples, sample_rate):
            self.samples, self.sample_rate = samples.copy(), sample_rate

        def capture_timeline():
            state = json.loads(self.marker.read_text())
            self.timeline = state['timeline']
            self.motion = state.get('motion', {})

        with patch('kokoro_onnx.Kokoro', return_value=self.engine), \
                patch('sounddevice.play', side_effect=capture), \
                patch('sounddevice.wait', side_effect=capture_timeline), \
                patch('sounddevice.stop'):
            result = kokoro_speech.execute(payload)
        if not result.get('ok'):
            raise RuntimeError('Kokoro capture failed: '+str(result.get('code')))
        self.started = self.now[0]
        self.future = Future()
        return self.future

    @property
    def playing(self):
        return self.future is not None and not self.future.done()

    @property
    def busy(self):
        return self.playing

    @property
    def speech_frame(self):
        frames = self.motion.get('frames', [])
        if not self.playing or not frames:
            return None
        index = min(len(frames)-1, int((max(0., self.now[0]-self.started)+1e-6)*FPS))
        return frames[index]

    @property
    def performance(self):
        if not self.playing:
            return None
        elapsed = self.now[0]-self.started
        for i, segment in enumerate(self.timeline):
            if segment['from'] <= elapsed < segment['until']:
                return {**segment, 'index': i, 'articulating': elapsed < segment['speech_end']}
        return None

    @property
    def articulating(self):
        segment = self.performance
        return bool(segment['articulating']) if segment else self.playing

    def advance(self):
        if self.playing and self.now[0]-self.started >= len(self.samples)/self.sample_rate:
            self.future.set_result(None)

    def stop(self):
        if self.playing:
            self.future.cancel()

    close = stop


def snapshot(data, bank, path):
    image = QImage(data, bank.width, bank.height, bank.width*4, QImage.Format.Format_RGBA8888)
    if not image.save(str(path)):
        raise RuntimeError('Cannot save screenshot')


def run_case(case, conversation, engine, bank, out, ffmpeg, legacy_speech=True):
    import soundfile as sf
    request = conversation.prepare(case['question'])
    decision = direct_reply(case['answer'], case['question'], request.messages)
    reply = decision.reply
    conversation.commit(request, reply.text)
    now = [0.]
    player = PortraitPlayer(bank, lambda: now[0], legacy_speech=legacy_speech)
    speech = CapturedSpeech(engine, now, out/(case['id']+'.playback.json'))
    inbox = Mock()
    inbox.tick.return_value = None
    runtime = DesktopRuntime(
        session=SimpleNamespace(connected=False, close=Mock()), ai=Mock(),
        speech=speech, recognizer=Mock(), capture=Mock(), automatic=Mock(), inbox=inbox,
        config_loader=lambda: SimpleNamespace(config=None, message='audit'),
        speech_visual_available=player.can_speak_emotion)
    frames, events = [], []
    active = fallback = 0
    modes = {}
    before = during = None
    last = player.render()
    try:
        with patch('pc.aubar_control.services.desktop.runtime.time.monotonic', side_effect=lambda: now[0]):
            runtime.events.clear()
            runtime.speak(reply)
            for tick in range(90*FPS):
                now[0] = tick/FPS
                speech.advance()
                for kind, value in runtime.tick():
                    if kind == 'visual':
                        player.select(value)
                        events.append({'at': now[0], 'type': kind, 'action': value.command+':'+value.argument})
                    elif kind == 'speaking':
                        player.set_speaking(value)
                    elif kind == 'speech_frame':
                        player.set_speech_frame(value)
                    elif kind == 'social_smile':
                        player.set_social_smile(value)
                    elif kind == 'error':
                        raise RuntimeError(value)
                last = player.render() or last
                frames.append(last)
                if speech.started is None and (runtime.pending_speech is None or
                                               runtime.pending_speech[2] == 'gesture'):
                    before = last
                if speech.articulating:
                    active += 1
                    fallback += int(player.speech_fallback)
                    modes[player.speech_mode] = modes.get(player.speech_mode, 0)+1
                    if now[0]-speech.started >= .6 and during is None:
                        during = last
                if speech.started is not None and not speech.playing and now[0] >= speech.started+len(speech.samples)/speech.sample_rate+.6:
                    break
            else:
                raise RuntimeError('Virtual playback did not finish')
    finally:
        runtime.close()
        speech.marker.unlink(missing_ok=True)
    stem = case['id']
    snapshot(before or frames[0], bank, out/(stem+'-gesture.png'))
    snapshot(during or frames[-1], bank, out/(stem+'-speech.png'))
    sf.write(out/(stem+'.wav'), speech.samples, speech.sample_rate, subtype='PCM_16')
    actual = reply.action.command+':'+reply.action.argument
    kind, identifier = case['expected'].split(':')
    expected_action, invalid = safe_avatar_action(kind, identifier)
    assert not invalid
    wanted = speech_emotion(expected_action)
    route_ok = actual == case['expected']
    verdict = ('FALLO DE SELECCION' if not route_ok else
               'FALTA HABLA EMOCIONAL' if wanted != 'neutral' and fallback else
               'POSE SIN ARTICULACION LABIAL' if modes.get('pose') else
               'COMPOSICION ANTERIOR; REVISAR BOCA' if modes.get('composite') else
               'SIN FALLBACK EMOCIONAL; REVISAR ACTUACION')
    caption = '\n\n'.join((stem, textwrap.fill(case['question'], 45),
        'Respuesta fija de prueba:\n'+textwrap.fill(case['answer'].replace('\n', ' '), 45),
        'Seleccion: '+actual, 'Habla esperada: '+wanted, verdict,
        'Audio: Kokoro local. Sin Groq.\nReloj virtual; reproductor real.'))
    caption_path = out/(stem+'.txt')
    # FFmpeg treats CRLF as two line breaks on this Windows build.
    caption_path.write_bytes(caption.encode('utf-8'))
    vf = ('scale=360:640:flags=lanczos,pad=960:640:0:0:color=0x101925,'
          'drawtext=fontfile=font.ttf:textfile='+caption_path.name+
          ':expansion=none:fontcolor=white:fontsize=18:x=380:y=20:line_spacing=5')
    log = out/(stem+'.ffmpeg.log')
    with log.open('wb') as stderr:
        process = subprocess.Popen([str(ffmpeg), '-hide_banner', '-loglevel', 'error', '-y',
            '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{bank.width}x{bank.height}',
            '-r', str(FPS), '-i', 'pipe:0', '-itsoffset', str(speech.started), '-i', stem+'.wav',
            '-vf', vf, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-af', 'apad', '-t', str(len(frames)/FPS), '-movflags', '+faststart', stem+'.mp4'],
            cwd=out, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=stderr)
        try:
            for frame in frames:
                process.stdin.write(frame)
            process.stdin.close()
            if process.wait(timeout=60):
                raise RuntimeError('FFmpeg failed; see '+str(log))
        except BaseException:
            process.kill()
            process.wait()
            raise
    log.unlink(missing_ok=True)
    return {**case, 'actual': actual, 'origin': decision.origin,
            'routing_passed': route_ok, 'expected_speech_emotion': wanted,
            'articulating_frames': active, 'neutral_fallback_frames': fallback,
            'speech_modes': modes,
            'articulation_unavailable_frames': modes.get('pose', 0),
            'visual_continuity_failed': bool(wanted != 'neutral' and fallback),
            'verdict': verdict, 'speech_start_seconds': speech.started,
            'duration_seconds': round(len(frames)/FPS, 3), 'video': stem+'.mp4',
            'gesture_image': stem+'-gesture.png', 'speech_image': stem+'-speech.png',
            'timeline': speech.timeline, 'visual_events': events}


def write_report(results, out):
    summary = {'cases': len(results), 'routing_passed': sum(r['routing_passed'] for r in results),
               'visual_continuity_failed': sum(r['visual_continuity_failed'] for r in results),
               'cases_without_lip_articulation': sum(bool(r.get('articulation_unavailable_frames')) for r in results),
               'cases_using_historical_composition': sum(bool(r.get('speech_modes', {}).get('composite')) for r in results),
               'method': 'Real local director, runtime, portrait and Kokoro worker; controlled answers; virtual playback clock; no Groq, hardware or live UI.',
               'limits': 'No automatic judgement of naturalness, emotional intonation or phoneme sync. Routing passes are not visual quality passes.',
               'results': results}
    (out/'results.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    cards = []
    for row in results:
        esc = html.escape
        cards.append(f'<article><h2>{esc(row["id"])} — {esc(row["verdict"])}</h2>'
            f'<p>{esc(row["question"])}</p><p>Selección: {esc(row["actual"])}. '
            f'Esperada: {esc(row["expected"])}. Origen: {esc(row["origin"])}.</p>'
            f'<p>Cuadros de habla con fallback neutral: {row["neutral_fallback_frames"]} / {row["articulating_frames"]}.</p>'
            f'<p>Modo de habla: {esc(str(row.get("speech_modes", {})))}. '
            f'Cuadros sin articulación labial: {row.get("articulation_unavailable_frames", 0)}.</p>'
            f'<figure><img src="{row["gesture_image"]}"><figcaption>Antes de hablar</figcaption></figure>'
            f'<figure><img src="{row["speech_image"]}"><figcaption>Durante el habla</figcaption></figure>'
            f'<video controls preload="none" src="{row["video"]}"></video></article>')
    doc = ('<!doctype html><html lang="es"><meta charset="utf-8"><title>Pruebas de Aubar</title>'
           '<style>body{background:#101925;color:#e8edf3;font:17px system-ui;max-width:1100px;margin:30px auto;padding:20px}'
           'article{border-top:1px solid #536475;padding:20px 0}figure{display:inline-block;margin:10px}img{height:320px}'
           'video{display:block;width:100%;max-width:960px}a{color:#73dccb}</style>'
           f'<h1>Pruebas automatizadas de Aubar</h1><p>{len(results)} casos. '
           f'{summary["routing_passed"]} selecciones correctas. '
           f'{summary["visual_continuity_failed"]} casos pierden la emoción durante el habla.</p>'
           '<p>Respuestas fijas para aislar el problema visual. Director, reproductor y voz Kokoro reales; '
           'reproducción con reloj virtual. Sin llamadas a Groq, micrófono, altavoces, USB ni captura de la ventana.</p>'
           '<p>La ausencia de fallback no demuestra actuación natural ni sincronización fonética. '
           'La composición anterior sostiene una pose y anima la región de la boca; '
           'el modo pose conserva la animación pero no articula los labios. '
           'Las reacciones breves necesitan revisión visual.</p>'
           '<p><a href="todas-las-pruebas.mp4">Video completo</a> · <a href="results.json">Resultados JSON</a></p>'+
           ''.join(cards)+'</html>')
    (out/'index.html').write_text(doc, encoding='utf-8')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ffmpeg', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--limit', type=int)
    parser.add_argument('--neutral-speech', action='store_true', help='Compare with the previous neutral full-face fallback')
    args = parser.parse_args()
    out, ffmpeg = args.out.resolve(), args.ffmpeg.resolve()
    out.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(Path('C:/Windows/Fonts/arial.ttf'), out/'font.ttf')
    from kokoro_onnx import Kokoro
    engine = Kokoro(str(MODEL_DIR/ASSETS[0][0]), str(MODEL_DIR/ASSETS[1][0]))
    bank = PortraitBank()
    cases = json.loads(Path(__file__).with_name('speech_audit_cases.json').read_text(encoding='utf-8'))
    if args.limit:
        cases = cases[:args.limit]
    results, conversations = [], {}
    for case in cases:
        print('Testing '+case['id'], flush=True)
        conversation = conversations.setdefault(case.get('conversation', case['id']), Conversation())
        results.append(run_case(case, conversation, engine, bank, out, ffmpeg, not args.neutral_speech))
        write_report(results, out)
        print(results[-1]['verdict'], flush=True)
    (out/'concat.txt').write_text(''.join("file '"+r['video']+"'\n" for r in results), encoding='utf-8')
    subprocess.run([str(ffmpeg), '-hide_banner', '-loglevel', 'error', '-y',
        '-f', 'concat', '-safe', '0', '-i', 'concat.txt', '-c', 'copy',
        '-movflags', '+faststart', 'todas-las-pruebas.mp4'], cwd=out, check=True, timeout=60)
    summary = write_report(results, out)
    print(json.dumps({k:v for k,v in summary.items() if k != 'results'}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
