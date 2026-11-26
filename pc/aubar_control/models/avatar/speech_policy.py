"""Acting intent is independent of a pose's head direction and available footage."""
from ...services.recognition.voice_commands import VoiceAction


EXPRESSION_EMOTIONS = {
    'contento': 'happy', 'enojado': 'angry', 'angry-left': 'angry',
    'angry-brows': 'angry', 'curious-left': 'curious',
    'skeptical-left': 'suspicious', 'skeptical-right': 'suspicious',
    'suspicious-right': 'suspicious', 'joyful-down-right': 'happy',
    'playful-right': 'playful', 'shy-downward': 'shy',
}
SUSTAINED = frozenset(('angry', 'sad', 'happy', 'curious', 'suspicious',
                       'proud', 'shy', 'playful', 'bored'))
# These reactions resolve into a milder conversational attitude.
AFTER_REACTION = {'excited': 'happy', 'celebrate': 'happy',
                  'surprised': 'curious', 'confused': 'curious'}
DIRECTIONAL = frozenset((
    'upward-side-glance', 'downward-gaze', 'skeptical-right',
    'wide-downward-gaze', 'surprised-left', 'curious-left',
    'asymmetric-down-right', 'attentive-left', 'joyful-down-right',
    'skeptical-left', 'far-right-glance', 'angry-left', 'playful-right',
    'asymmetric-up-left', 'gentle-downward-gaze', 'wide-down-left',
    'suspicious-right', 'shy-downward', 'uneasy-left',
))


def is_spoken_reaction(action):
    return ((action.command == 'ANIMATION' and action.argument == 'surprised') or
            (action.command == 'EXPRESSION' and action.argument == 'sorprendido')) and action.look is None


def playback_action(action):
    return action if is_spoken_reaction(action) else speech_action(action)


def speech_emotion(action):
    if action.command == 'EXPRESSION':
        if action.argument in ('sorprendido', 'surprised-left'):
            return 'curious'
        return EXPRESSION_EMOTIONS.get(action.argument, 'neutral')
    if action.command == 'ANIMATION':
        if action.argument in SUSTAINED:
            return action.argument
        return AFTER_REACTION.get(action.argument, 'neutral')
    return 'neutral'


def speech_action(action):
    emotion = speech_emotion(action)
    if emotion == 'neutral':
        return VoiceAction('EXPRESSION', 'neutral', 'Neutral')
    return VoiceAction('ANIMATION', emotion, emotion)


def needs_gesture(action):
    if action.look is not None or action.command == 'LOOK':
        return True
    if action.command == 'EXPRESSION':
        return action.argument in DIRECTIONAL or action.argument not in (
            'neutral', 'contento', 'enojado', 'angry-brows')
    if action.command == 'ANIMATION':
        return action.argument not in SUSTAINED | {'idle', 'listening', 'waking'}
    return False
