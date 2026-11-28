"""Local synthesis/playback helper; optionally reused until idle or stopped.

Only JSON is written to stdout. No network, shell commands or audio files.
"""
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from pc.aubar_control.services.speech.tts_assets import ASSETS, MODEL_DIR, VOICE
from pc.aubar_control.services.speech.speech_pronunciation import pronunciation_language, speech_speed
from pc.aubar_control.models.avatar.ai_avatar import parse_segments
from pc.aubar_control.models.avatar.speech_motion import speech_motion
from pc.aubar_control.services.speech.spoken_text import spoken_text


def execute(request, engine_cache=None):
    if not isinstance(request,dict) or request.get('action') not in ('voices','speak'):
        return {'ok':False,'code':'INVALID_REQUEST'}
    if any(not (MODEL_DIR/name).is_file() or (MODEL_DIR/name).stat().st_size!=size
           for name,size,_ in ASSETS):
        return {'ok':False,'code':'MODEL_MISSING'}
    if request['action']=='voices':
        return {'ok':True,'voices':[VOICE]}
    text=request.get('text')
    volume=request.get('volume');rate=request.get('rate')
    if (not isinstance(text,str) or not text.strip() or len(text)>2000 or '\x00' in text
        or type(volume) is not int or not 0<=volume<=100
        or type(rate) is not int or not -10<=rate<=10):
        return {'ok':False,'code':'INVALID_REQUEST'}
    try:
        segments=parse_segments(request['segments'],text) if 'segments' in request else ()
    except (ValueError,TypeError):
        return {'ok':False,'code':'INVALID_REQUEST'}
    # Validate the original plan first so its text still matches the reply.
    # Only synthesis receives cleaned prose; the chat and acting stay intact.
    text=spoken_text(text)
    spoken_segments=[(segment,spoken_text(segment.text)) for segment in segments]
    spoken_segments=[(segment,fragment) for segment,fragment in spoken_segments if fragment]
    if not text or (segments and not spoken_segments):
        return {'ok':False,'code':'INVALID_REQUEST'}
    try:
        from kokoro_onnx import Kokoro
        import sounddevice as sd
    except ImportError:
        return {'ok':False,'code':'DEPENDENCY_MISSING'}
    # Model/tokenizer libraries may log; stdout must remain a single JSON result.
    with redirect_stdout(sys.stderr):
        engine = engine_cache.get('engine') if engine_cache is not None else None
        if engine is None:
            engine = Kokoro(str(MODEL_DIR/ASSETS[0][0]),str(MODEL_DIR/ASSETS[1][0]))
            if engine_cache is not None:
                engine_cache['engine'] = engine
        timeline=[]
        if segments:
            import numpy as np
            parts=[];offset=0
            for segment,fragment in spoken_segments:
                samples,sample_rate=engine.create(fragment,voice=VOICE['id'],
                    speed=max(.5,min(2.0,speech_speed(rate)*segment.speed)),lang=pronunciation_language(fragment))
                spoken=len(samples)/sample_rate
                pause=segment.pause_ms/1000
                parts.append(np.clip(samples*segment.energy,-.98,.98))
                parts.append(np.zeros(round(sample_rate*pause),dtype=np.float32))
                timeline.append({'from':offset,'speech_end':offset+spoken,'until':offset+spoken+pause,
                    'avatar_type':'animation' if segment.action.command=='ANIMATION' else 'expression',
                    'avatar_id':segment.action.argument,'delivery':segment.delivery})
                offset+=spoken+pause
            samples=np.concatenate(parts)
        else:
            samples,sample_rate=engine.create(text,voice=VOICE['id'],
                speed=speech_speed(rate),lang=pronunciation_language(text))
        import numpy as np
        # Give the final closure a short, audible-silence tail rather than
        # cutting to another pose as soon as the last sound ends.
        samples = np.concatenate((samples, np.zeros(round(sample_rate*.12), dtype=np.float32)))
        smile = bool(segments and segments[0].delivery == 'social-smile'
                     and segments[0].action.argument == 'neutral')
        motion = speech_motion(samples, sample_rate, smile=smile)
        try:
            sd.play(samples*(volume/100),sample_rate)
            marker = request.get('playback_state')
            if marker:
                started = time.monotonic()
                Path(marker).write_text(json.dumps({'start': started,
                    'end': started + len(samples)/sample_rate,'timeline':timeline,
                    'motion': motion}), encoding='utf-8')
            sd.wait()
        finally:
            sd.stop()
            if request.get('playback_state'):
                Path(request['playback_state']).write_text('{}', encoding='utf-8')
    return {'ok':True,'voice':VOICE}


def serve(input_stream, output_stream):
    # Keep only one local model, never request text or audio, between turns.
    engine_cache = {}
    for line in input_stream:
        try:
            response = execute(json.loads(line), engine_cache)
        except Exception:
            engine_cache.clear()
            response = {'ok': False, 'code': 'SPEECH_FAILED'}
        print(json.dumps(response, ensure_ascii=False), file=output_stream, flush=True)


def main():
    if '--persistent' in sys.argv[1:]:
        serve(sys.stdin, sys.stdout)
        return 0
    try:
        response=execute(json.load(sys.stdin))
    except Exception:
        response={'ok':False,'code':'SPEECH_FAILED'}
    print(json.dumps(response,ensure_ascii=False),flush=True)
    return 0 if response.get('ok') else 1


if __name__=='__main__':
    raise SystemExit(main())
