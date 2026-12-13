"""Unit tests for Streamlit UI display formatters."""

# *** imports

# ** app
from streamlit_ui.formatters import (
    filter_text,
    format_locator_display,
    medium_key,
    medium_label,
    parse_locator_input,
    theme_tone,
)

# *** tests

# ** test: test_medium_round_trip
def test_medium_round_trip():
    '''Make labels map to domain keys and back.'''

    assert medium_key('Book') == 'book'
    assert medium_label('pdf') == 'PDF'
    assert medium_label('presentation') == 'Presentation'


# ** test: test_parse_and_format_page_locator
def test_parse_and_format_page_locator():
    '''Page locators accept Make-style input and format for display.'''

    assert parse_locator_input('pp. 48–50', 'book') == '48-50'
    assert parse_locator_input('p. 35', 'pdf') == '35-35'
    assert parse_locator_input('48-50', 'book') == '48-50'
    assert format_locator_display('48-50', 'book') == 'pp. 48–50'
    assert format_locator_display('35-35', 'pdf') == 'p. 35'


# ** test: test_parse_slide_locator
def test_parse_slide_locator():
    '''Presentation locators normalize to slide ranges.'''

    assert parse_locator_input('Slides 4–6', 'presentation') == '4-6'
    assert format_locator_display('4-6', 'presentation') == 'Slides 4–6'


# ** test: test_theme_tone_stable
def test_theme_tone_stable():
    '''UI-only tone is stable for a given theme id.'''

    assert theme_tone('situated-and-distributed-cognition') == theme_tone(
        'situated-and-distributed-cognition'
    )
    assert 0 <= theme_tone('learning-transfer') <= 3


# ** test: test_filter_text
def test_filter_text():
    '''Case-insensitive substring filter matches across fields.'''

    assert filter_text('cog', ['Distributed Cognition', 'note'])
    assert not filter_text('zzz', ['Distributed Cognition'])
    assert filter_text('', ['anything'])
