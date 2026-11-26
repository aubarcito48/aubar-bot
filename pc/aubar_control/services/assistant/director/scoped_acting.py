"""Scope a literal acting instruction in a mixed multi-line chat request.

No word rewriting or guessed emotional boundaries. If the literal target is
not found in the generated answer, return neutral instead of acting the whole
greeting/explanation/farewell by accident.
"""
import re

from ....models.avatar.ai_avatar import AvatarReply, PerformanceSegment, safe_avatar_action
from ...recognition.voice_commands import normalize


def scoped_reply(text, question, action):
    lines = [line.strip() for line in question.splitlines() if line.strip()]
    if len(lines) < 2:
        return None
    acting = [line for line in lines if re.search(r'\b(?:repeti|repite|repeat)\b', normalize(line))]
    if not acting:
        return None
    neutral = safe_avatar_action('EXPRESSION', 'neutral')[0]
    if len(acting) != 1 or ':' not in acting[0]:
        return AvatarReply(text, neutral)
    target = acting[0].split(':', 1)[1].strip().strip('"«»“”')
    if not target:
        return AvatarReply(text, neutral)
    pattern = r'\s+'.join(re.escape(word) for word in target.split())
    matches = list(re.finditer(pattern, text, flags=re.IGNORECASE))
    if len(matches) != 1:
        return AvatarReply(text, neutral)
    match = matches[0]
    # Avoid selecting an exact phrase occurring only inside a longer word.
    if ((match.start() and text[match.start()-1].isalnum()) or
            (match.end() < len(text) and text[match.end()].isalnum())):
        return AvatarReply(text, neutral)
    segments = []
    for fragment, gesture in ((text[:match.start()].strip(), neutral),
                               (text[match.start():match.end()].strip(), action),
                               (text[match.end():].strip(), neutral)):
        if fragment:
            segments.append(PerformanceSegment(fragment, gesture, 'Actuación por frase'))
    return AvatarReply(text, segments[0].action, False, tuple(segments))
