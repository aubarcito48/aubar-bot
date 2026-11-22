"""Explicit owner commands to open a fixed social website."""
import re
import webbrowser


SITES = {
    'instagram': ('Instagram', 'https://www.instagram.com/'),
    'x': ('X', 'https://x.com/'),
    'facebook': ('Facebook', 'https://www.facebook.com/'),
    'linkedin': ('LinkedIn', 'https://www.linkedin.com/'),
    'tiktok': ('TikTok', 'https://www.tiktok.com/'),
    'twitch': ('Twitch', 'https://www.twitch.tv/'),
}
ALIASES = {
    'ig': 'instagram', 'instagram': 'instagram',
    'x': 'x', 'twitter': 'x',
    'fb': 'facebook', 'facebook': 'facebook',
    'linkedin': 'linkedin', 'linked in': 'linkedin',
    'tiktok': 'tiktok', 'tik tok': 'tiktok', 'twitch': 'twitch',
}


def match_social_command(text):
    aliases = '|'.join(re.escape(alias) for alias in ALIASES)
    match = re.fullmatch(
        r'(?:aubar[,.:]?\s+)?(?:por favor[, ]+)?'
        r'(?:(?:pod[eé]s|puedes)\s+)?'
        r'(?:abr[ií]|abre|abrir|abrime|[aá]breme)\s+'
        r'('+aliases+r')(?:\s+por favor)?[.!]?',
        ' '.join(text.strip().split()), flags=re.I)
    return ALIASES[match[1].lower()] if match else None


def open_social(site, *, opener=None, cancel_event=None):
    if site not in SITES:
        return 'La red social solicitada no está configurada.', None
    if cancel_event is not None and cancel_event.is_set():
        return 'Apertura cancelada.', None
    name, url = SITES[site]
    try:
        opened = (opener or webbrowser.open_new_tab)(url)
    except Exception:
        opened = False
    if not opened:
        return 'No se pudo abrir '+name+'. Revisá el navegador predeterminado de Windows.', None
    return 'Listo, amigo.', 'Listo, amigo.'
