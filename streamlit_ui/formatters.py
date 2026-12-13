"""Display formatters for lit-review domain objects."""

# *** imports

# ** core
from typing import Any, Iterable, List, Optional
import hashlib
import re

# ** app
from . import tokens as t

# *** constants

# ** constant: medium_labels
MEDIUM_LABELS = {
    'book': 'Book',
    'pdf': 'PDF',
    'presentation': 'Presentation',
    'web': 'Web',
}

# ** constant: medium_keys
MEDIUM_KEYS = {label: key for key, label in MEDIUM_LABELS.items()}

# *** functions

# ** function: medium_label
def medium_label(medium: str) -> str:
    '''Map a domain medium key to the Make UI label.'''

    return MEDIUM_LABELS.get((medium or '').lower(), medium or '')


# ** function: medium_key
def medium_key(label: str) -> str:
    '''Map a Make UI medium label to the domain key.'''

    return MEDIUM_KEYS.get(label, (label or '').lower())


# ** function: author_line
def author_line(source: Any) -> str:
    '''Join source authors for list/detail subtitles.'''

    authors = getattr(source, 'authors', None) or []
    names = [
        getattr(author, 'display_name', str(author))
        for author in authors
    ]
    return ' & '.join(names) if names else 'Unknown author'


# ** function: source_subtitle
def source_subtitle(source: Any) -> str:
    '''Build ``Author · Year · Medium`` for source rows.'''

    return (
        f'{author_line(source)} · {getattr(source, "year", "")} · '
        f'{medium_label(getattr(source, "medium", ""))}'
    )


# ** function: format_locator_display
def format_locator_display(locator: str, medium: str = 'book') -> str:
    '''
    Format a stored locator for display (e.g. ``48-50`` → ``pp. 48–50``).

    :param locator: Stored locator value.
    :type locator: str
    :param medium: Source medium key.
    :type medium: str
    :return: Display locator string.
    :rtype: str
    '''

    value = (locator or '').strip()
    if not value:
        return ''

    key = (medium or 'book').lower()
    match = re.fullmatch(r'(\d+)-(\d+)', value)
    if match and key in ('book', 'pdf'):
        start, end = match.group(1), match.group(2)
        if start == end:
            return f'p. {start}'
        return f'pp. {start}–{end}'
    if match and key == 'presentation':
        start, end = match.group(1), match.group(2)
        if start == end:
            return f'Slide {start}'
        return f'Slides {start}–{end}'
    return value


# ** function: parse_locator_input
def parse_locator_input(raw: str, medium: str = 'book') -> str:
    '''
    Normalize a user-entered locator toward the stored convention.

    Accepts ``48-50``, ``pp. 48–50``, ``p. 35``, ``35``, etc.

    :param raw: User input.
    :type raw: str
    :param medium: Source medium key.
    :type medium: str
    :return: Stored locator string.
    :rtype: str
    '''

    text = (raw or '').strip()
    if not text:
        return text

    key = (medium or 'book').lower()
    # Strip common prefixes and normalize dashes.
    cleaned = re.sub(
        r'^(pp?\.?|slides?)\s*',
        '',
        text,
        flags=re.IGNORECASE,
    )
    cleaned = cleaned.replace('–', '-').replace('—', '-').replace(' ', '')
    match = re.fullmatch(r'(\d+)(?:-(\d+))?', cleaned)
    if match and key in ('book', 'pdf', 'presentation'):
        start = match.group(1)
        end = match.group(2) or start
        return f'{start}-{end}'
    return text


# ** function: theme_tone
def theme_tone(theme_id: str) -> int:
    '''
    Derive a stable UI-only tone index (0–3) from a theme id.

    Tone is not stored on the domain; it only colors Mark icons.

    :param theme_id: Theme identifier.
    :type theme_id: str
    :return: Tone index into ``tokens.TONE_WELLS``.
    :rtype: int
    '''

    digest = hashlib.sha1((theme_id or '').encode('utf-8')).hexdigest()
    return int(digest[:8], 16) % len(t.TONE_WELLS)


# ** function: tone_colors
def tone_colors(index: int) -> tuple:
    '''Return ``(well, ink)`` colors for a tone index.'''

    return t.TONE_WELLS[index % len(t.TONE_WELLS)]


# ** function: when
def when(timestamp: int) -> str:
    '''Format an activity unix timestamp like the Make ``when()`` helper.'''

    import time

    now = int(time.time())
    elapsed = max(0, now - int(timestamp or 0))
    if elapsed < 60:
        return 'Just now'
    if elapsed < 3600:
        return f'{elapsed // 60}m ago'
    if elapsed < 86400:
        return f'{elapsed // 3600}h ago'
    if elapsed < 172800:
        return 'Yesterday'
    return time.strftime('%b %-d', time.localtime(timestamp))


# ** function: filter_text
def filter_text(needle: str, fields: Iterable[str]) -> bool:
    '''Case-insensitive substring filter across fields.'''

    query = (needle or '').strip().lower()
    if not query:
        return True
    haystack = ' '.join(str(field or '') for field in fields).lower()
    return query in haystack
