"""Small, opt-in conversational boundary cue; never a general emotion model."""
import re
from dataclasses import replace

from ...recognition.voice_commands import normalize
from ....models.avatar.ai_avatar import PerformanceSegment

DELIVERY = 'social-smile'
GREETING = r'^(?:hola|buen dia|buenos dias|buenas tardes|buenas noches|buenas|hey|hello|hi)\b'
FAREWELL = r'\b(?:chau|chao|adios|hasta luego|hasta manana|hasta pronto|nos vemos|me despido|me voy a dormir|bye|goodbye|see you)\b'


def social_reply(reply, question, messages=()):
    if reply.segments or reply.action.argument != 'neutral':
        return reply
    cue = normalize(question)
    cue = re.sub(r'^(?:aubar|kirby)\s+', '', cue)
    # This pilot abstains on long mixed requests and never interprets acting,
    # literal quotations, or explanations about greetings as a social exchange.
    if len(cue) > 160 or re.search(
            r'\b(?:repeti|repite|repeat|literal|deci|decime|dime|say|frase|texto|'
            r'traduce|traduci|translate|explica|explicame|significa|sin sonrisa|sin sonreir|'
            r'triste|mal|muerte|murio|fallecio|enfermo|enferma|dolor|problema|ayuda)\b', cue):
        return reply
    answer = normalize(reply.text)
    greeting = bool(re.match(GREETING, cue) and re.match(GREETING, answer))
    # Do not smile on a passing "nos vemos" inside a longer request.
    farewell = bool(re.search(FAREWELL, cue) and re.search(FAREWELL, answer)
                    and len(cue.split()) <= 16)
    previous = [normalize(m.content) for m in messages[:-1] if m.role == 'user']
    if greeting and previous and re.match(GREETING, previous[-1]):
        greeting = False
    if not greeting and not farewell:
        return reply
    segment = PerformanceSegment(reply.text, reply.action, DELIVERY)
    return replace(reply, segments=(segment,))
