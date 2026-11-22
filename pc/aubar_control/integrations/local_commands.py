"""Plan explicit local actions before executing any of them."""
from dataclasses import dataclass
from functools import lru_cache
import re

from .social import match_social_command, open_social
from .whatsapp import match_open_command, open_whatsapp_desktop, open_whatsapp_web
from .youtube import match_youtube_command, open_youtube


@dataclass(frozen=True)
class LocalAction:
    kind: str
    target: object


def _clauses(text):
    """Keep separators inside quoted titles as part of the title."""
    spans = []
    start = 0
    quote = None
    for match in re.finditer(r'["«»]|\s+y\s+|[,;]\s*(?:y\s+)?|[.!]\s+', text, re.I):
        token = match[0]
        if token in ('"', '«', '»'):
            if quote is None and token != '»':
                quote = '»' if token == '«' else '"'
            elif token == quote:
                quote = None
        elif quote is None:
            spans.append((start, match.start()))
            start = match.end()
    spans.append((start, len(text)))
    return spans


def match_local_commands(text, *, previous_query=''):
    text = ' '.join(text.strip().split())
    text = re.sub(r'^(?:aubar|au\s+bar)[,.:]?\s+', '', text, flags=re.I)
    spans = _clauses(text)

    @lru_cache(maxsize=None)
    def plan(index, query, youtube_context, opening_context):
        if index == len(spans):
            return ()
        for end in range(index + 1, len(spans) + 1):
            phrase = text[spans[index][0]:spans[end-1][1]].strip()
            social = match_social_command(phrase)
            whatsapp = match_open_command(phrase)
            if opening_context:
                social = social or match_social_command('abrí '+phrase)
                whatsapp = whatsapp or match_open_command('abrí '+phrase)
            youtube = match_youtube_command(phrase, previous_query=query)
            if youtube is None and youtube_context:
                youtube = match_youtube_command('abrí youtube y '+phrase, previous_query=query)
            if youtube is None and opening_context and re.fullmatch(r'you\s*tube[.!]?', phrase, re.I):
                youtube = match_youtube_command('abrí youtube')
            if social:
                action = LocalAction('social', social)
            elif whatsapp:
                action = LocalAction('whatsapp', whatsapp)
            elif youtube:
                # A search matcher accepts arbitrary titles. Do not let it
                # swallow another explicit opening command in a later clause.
                if any(match_social_command(text[a:b].strip()) or
                       match_open_command(text[a:b].strip()) or
                       re.match(r'^(?:abr[ií]|abre|abrir|abrime)\s+', text[a:b].strip(), re.I)
                       for a, b in spans[index+1:end]):
                    continue
                action = LocalAction('youtube', youtube)
            else:
                continue
            is_youtube = action.kind == 'youtube'
            next_query = (action.target.query or query) if is_youtube else query
            rest = plan(end, next_query, is_youtube,
                        not is_youtube or action.target.operation == 'open')
            if rest is not None:
                return (action,) + rest
        return None

    actions = plan(0, previous_query or '', False, False)
    if actions is None:
        return None
    merged = []
    for action in actions:
        if merged and action.kind == merged[-1].kind == 'youtube':
            previous = merged[-1].target
            if (previous.operation == 'open' and action.target.operation in ('search', 'play') or
                previous.operation == 'search' and action.target.operation == 'play' and
                previous.query == action.target.query):
                merged[-1] = action
                continue
        merged.append(action)
    return tuple(merged)


def run_local_commands(actions, *, cancel_event=None):
    errors = []
    last_query = ''
    for action in actions:
        if cancel_event is not None and cancel_event.is_set():
            return ('Operación cancelada.', None), last_query
        if action.kind == 'social':
            result = open_social(action.target, cancel_event=cancel_event)
        elif action.kind == 'whatsapp':
            opener = open_whatsapp_web if action.target == 'web' else open_whatsapp_desktop
            result = opener(cancel_event=cancel_event)
        else:
            result = open_youtube(action.target, cancel_event=cancel_event)
            if result[1] and action.target.query:
                last_query = action.target.query
        if not result[1]:
            errors.append(result[0])
    if errors:
        return (' '.join(errors), None), last_query
    return ('Listo, amigo.', 'Listo, amigo.'), last_query
