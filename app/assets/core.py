"""Lit Review Core Assets"""

# *** imports

# ** core
import logging
import os
import re
from pathlib import Path
from typing import Dict, Iterator, Optional, Pattern, Tuple

# *** constants

# ** constant: logger
logger = logging.getLogger(__name__)

# ** constant: env_filename
ENV_FILENAME = '.env'

# *** parsing

# ** regex helpers
def _make_regex(string: str, extra_flags: int = 0) -> Pattern[str]:
    return re.compile(string, re.UNICODE | extra_flags)


_multiline_whitespace = _make_regex(r'\s*', extra_flags=re.MULTILINE)
_whitespace = _make_regex(r'[^\S\r\n]*')
_export = _make_regex(r'(?:export[^\S\r\n]+)?')
_single_quoted_key = _make_regex(r"'([^']+)'")
_unquoted_key = _make_regex(r'([^=\#\s]+)')
_equal_sign = _make_regex(r'(=[^\S\r\n]*)')
_single_quoted_value = _make_regex(r"'((?:\\.|[^'\\])*)'", extra_flags=re.DOTALL)
_double_quoted_value = _make_regex(r'"((?:\\.|[^"\\])*)"', extra_flags=re.DOTALL)
_unquoted_value = _make_regex(r'([^\r\n]*)')
_inline_comment = _make_regex(r'(?<!\s)\s+#.*')
_comment = _make_regex(r'(?:[^\S\r\n]*#[^\r\n]*)?')
_end_of_line = _make_regex(r'[^\S\r\n]*(?:\r\n|\n|\r|$)')
_rest_of_line = _make_regex(r'[^\r\n]*(?:\r\n|\n|\r)?')
_double_quote_escapes = _make_regex(r'\\[\\\'"abfnrtv]')
_single_quote_escapes = _make_regex(r"\\[\\']")


class _ParseError(Exception):
    '''Internal parse failure for one statement.'''


class _Reader:
    '''Character reader over one env-file body.'''

    def __init__(self, text: str) -> None:
        self.string = text.removeprefix('\ufeff')
        self.chars = 0
        self.line = 1
        self.mark_chars = 0
        self.mark_line = 1

    def has_next(self) -> bool:
        return self.chars < len(self.string)

    def set_mark(self) -> None:
        self.mark_chars = self.chars
        self.mark_line = self.line

    def peek(self, count: int) -> str:
        return self.string[self.chars:self.chars + count]

    def advance(self, consumed: str) -> None:
        self.chars += len(consumed)
        self.line += consumed.count('\n')
        if '\r' in consumed:
            self.line += consumed.count('\r') - consumed.count('\r\n')

    def read_regex(self, regex: Pattern[str]) -> Tuple[str, ...]:
        match = regex.match(self.string, self.chars)
        if match is None:
            raise _ParseError('pattern not found')
        self.advance(match.group())
        return match.groups()


def _decode_escapes(regex: Pattern[str], string: str) -> str:
    if '\\' not in string:
        return string

    def decode_match(match: re.Match) -> str:
        return bytes(match.group(0), 'utf-8').decode('unicode-escape')

    return regex.sub(decode_match, string)


def _parse_key(reader: _Reader) -> Optional[str]:
    char = reader.peek(1)
    if char == '#':
        return None
    if char == "'":
        (key,) = reader.read_regex(_single_quoted_key)
        return key
    (key,) = reader.read_regex(_unquoted_key)
    return key


def _parse_unquoted_value(reader: _Reader) -> str:
    (part,) = reader.read_regex(_unquoted_value)
    if '#' in part:
        part = _inline_comment.sub('', part)
    return part.rstrip()


def _parse_value(reader: _Reader) -> str:
    char = reader.peek(1)
    if char == "'":
        (value,) = reader.read_regex(_single_quoted_value)
        return _decode_escapes(_single_quote_escapes, value)
    if char == '"':
        (value,) = reader.read_regex(_double_quoted_value)
        return _decode_escapes(_double_quote_escapes, value)
    if char in ('', '\n', '\r'):
        return ''
    return _parse_unquoted_value(reader)


def _parse_binding(reader: _Reader) -> Tuple[Optional[str], Optional[str], bool, int]:
    reader.set_mark()
    start_line = reader.mark_line
    try:
        reader.read_regex(_multiline_whitespace)
        start_line = reader.line
        if not reader.has_next():
            return None, None, False, start_line
        reader.read_regex(_export)
        key = _parse_key(reader)
        reader.read_regex(_whitespace)
        if reader.peek(1) == '=':
            (equal_sign,) = reader.read_regex(_equal_sign)
            if len(equal_sign) > 1 and reader.peek(1) == '#':
                value: Optional[str] = ''
            else:
                value = _parse_value(reader)
        else:
            value = None
        reader.read_regex(_comment)
        reader.read_regex(_end_of_line)
        return key, value, False, start_line
    except _ParseError:
        reader.read_regex(_rest_of_line)
        return None, None, True, start_line


def _parse_env_text(text: str) -> Iterator[Tuple[Optional[str], Optional[str], bool, int]]:
    reader = _Reader(text)
    while reader.has_next():
        yield _parse_binding(reader)


# *** functions

# ** function: resolve_env_filename
def resolve_env_filename(suffix: Optional[str] = None) -> str:
    '''
    Build the env filename for an optional suffix.

    :param suffix: Optional environment key such as ``dev``, ``qa``, or ``prod``.
    :type suffix: Optional[str]
    :return: ``.env`` or ``.env.<suffix>``.
    :rtype: str
    :raises ValueError: If the suffix contains ``/``, ``\\``, or ``..``.
    '''

    # Treat a missing or blank suffix as the unsuffixed file.
    if suffix is None:
        return ENV_FILENAME
    stripped = suffix.strip()
    if not stripped:
        return ENV_FILENAME

    # Reject suffixes that would leave the target directory.
    if '/' in stripped or '\\' in stripped or '..' in stripped:
        raise ValueError(f'Invalid env suffix: {stripped}')

    # Keep the stripped suffix as given.
    return f'{ENV_FILENAME}.{stripped}'


# ** function: read_env_file
def read_env_file(
        suffix: Optional[str] = None,
        directory: Optional[str] = None,
    ) -> Dict[str, str]:
    '''
    Read environment variables from a .env file.

    Malformed statements are skipped with a warning. Names with no value are
    omitted, matching ``load_dotenv``. File contents are never logged.

    :param suffix: Optional environment key such as ``dev``, ``qa``, or ``prod``.
    :type suffix: Optional[str]
    :param directory: Directory that holds the file. Defaults to the process cwd.
    :type directory: Optional[str]
    :return: Mapping of names to values from the file. Empty when the file is missing.
    :rtype: Dict[str, str]
    '''

    # Resolve the single file this call is allowed to read.
    filename = resolve_env_filename(suffix)
    path = Path(directory or os.getcwd()) / filename

    # A missing file is a normal empty result.
    if not path.is_file():
        if path.exists():
            raise OSError(f'Env path is not a file: {path}')
        return {}

    # Parse with the standard library. Last assignment wins, then omit names
    # whose final value is missing, matching load_dotenv.
    text = path.read_text(encoding='utf-8')
    parsed: Dict[str, Optional[str]] = {}
    for key, value, error, line in _parse_env_text(text):
        if error:
            logger.warning('Could not parse statement starting at line %s', line)
            continue
        if key is None:
            continue
        parsed[key] = value
    return {key: value for key, value in parsed.items() if value is not None}


# ** function: read_env
def read_env(
        suffix: Optional[str] = None,
        directory: Optional[str] = None,
    ) -> Dict[str, str]:
    '''
    Read all environment variables from the process and from the .env file.

    Process values win when a name exists in both places. This function does
    not mutate ``os.environ``.

    :param suffix: Optional environment key passed through to ``read_env_file``.
    :type suffix: Optional[str]
    :param directory: Directory passed through to ``read_env_file``.
    :type directory: Optional[str]
    :return: Combined mapping. Process values win on a name clash.
    :rtype: Dict[str, str]
    '''

    # Start with file values, then overlay a copy of the process environment.
    values = read_env_file(suffix=suffix, directory=directory)
    values.update(os.environ)
    return values
