"""Lit Review Core Assets Tests"""

# *** imports

# ** core
import os

# ** infra
import pytest

# ** app
from app.assets.core import read_env, read_env_file

# *** helpers

# ** helper: write_env
def write_env(directory, name, body):
    '''
    Write a synthetic env file under a temporary directory.

    :param directory: Temporary directory that will hold the file.
    :param name: File name to write.
    :param body: File body.
    :return: The written path.
    '''

    path = directory / name
    path.write_text(body, encoding='utf-8')
    return path


# *** tests

# ** test: test_read_env_file_reads_unsuffixed_file
def test_read_env_file_reads_unsuffixed_file(tmp_path):
    '''
    A missing or empty suffix reads ``.env``.
    '''

    write_env(tmp_path, '.env', 'FROM_FILE=file-value\n')
    write_env(tmp_path, '.env.dev', 'FROM_FILE=dev-value\n')

    assert read_env_file(directory=str(tmp_path)) == {'FROM_FILE': 'file-value'}
    assert read_env_file(suffix='', directory=str(tmp_path)) == {'FROM_FILE': 'file-value'}
    assert read_env_file(suffix='  ', directory=str(tmp_path)) == {'FROM_FILE': 'file-value'}


# ** test: test_read_env_file_reads_suffixed_file_only
def test_read_env_file_reads_suffixed_file_only(tmp_path):
    '''
    A suffix reads one matching file and does not fall back to ``.env``.
    '''

    write_env(tmp_path, '.env', 'FROM_FILE=file-value\n')
    write_env(tmp_path, '.env.dev', 'FROM_FILE=dev-value\n')
    write_env(tmp_path, '.env.qa', 'FROM_FILE=qa-value\n')
    write_env(tmp_path, '.env.prod', 'FROM_FILE=prod-value\n')

    assert read_env_file(suffix='dev', directory=str(tmp_path)) == {'FROM_FILE': 'dev-value'}
    assert read_env_file(suffix='qa', directory=str(tmp_path)) == {'FROM_FILE': 'qa-value'}
    assert read_env_file(suffix='prod', directory=str(tmp_path)) == {'FROM_FILE': 'prod-value'}
    assert read_env_file(suffix='staging', directory=str(tmp_path)) == {}


# ** test: test_invalid_suffix_raises
@pytest.mark.parametrize('suffix', ['dev/qa', 'dev\\qa', '..', '../dev', 'dev..qa'])
def test_invalid_suffix_raises(suffix):
    '''
    A suffix with ``/``, ``\\``, or ``..`` raises ValueError.
    '''

    with pytest.raises(ValueError, match='Invalid env suffix'):
        read_env_file(suffix=suffix)
    with pytest.raises(ValueError, match='Invalid env suffix'):
        read_env(suffix=suffix)


# ** test: test_missing_file_returns_empty_or_process_copy
def test_missing_file_returns_empty_or_process_copy(tmp_path, monkeypatch):
    '''
    A missing file yields ``{}`` from the file reader and a process copy from ``read_env``.
    '''

    monkeypatch.setenv('PROCESS_ONLY', 'process-value')
    before = dict(os.environ)

    assert read_env_file(directory=str(tmp_path)) == {}
    combined = read_env(directory=str(tmp_path))

    assert combined['PROCESS_ONLY'] == 'process-value'
    assert os.environ == before
    combined['PROCESS_ONLY'] = 'mutated'
    assert os.environ['PROCESS_ONLY'] == 'process-value'


# ** test: test_read_env_process_wins
def test_read_env_process_wins(tmp_path, monkeypatch):
    '''
    ``read_env`` overlays process values on file values and passes the suffix through.
    '''

    write_env(tmp_path, '.env.dev', 'SHARED=from-file\nFILE_ONLY=file-only\n')
    monkeypatch.setenv('SHARED', 'from-process')
    monkeypatch.delenv('FILE_ONLY', raising=False)

    combined = read_env(suffix='dev', directory=str(tmp_path))

    assert combined['SHARED'] == 'from-process'
    assert combined['FILE_ONLY'] == 'file-only'
    assert os.environ['SHARED'] == 'from-process'


# ** test: test_malformed_lines_are_skipped
def test_malformed_lines_are_skipped(tmp_path, caplog):
    '''
    Bad statements warn and are skipped; later valid lines still load.
    '''

    write_env(
        tmp_path,
        '.env',
        '\n'.join([
            '=empty-key',
            'GOOD=kept',
            'a: b',
            'ALSO=ok',
            '',
        ]),
    )

    with caplog.at_level('WARNING'):
        values = read_env_file(directory=str(tmp_path))

    assert values == {'GOOD': 'kept', 'ALSO': 'ok'}
    assert 'Could not parse statement starting at line' in caplog.text
    assert 'empty-key' not in caplog.text
    assert 'kept' not in caplog.text


# ** test: test_bare_name_is_omitted
def test_bare_name_is_omitted(tmp_path):
    '''
    A name with no equals sign is omitted; ``NAME=`` stays as an empty string.
    '''

    write_env(tmp_path, '.env', 'NO_VALUE\nEMPTY=\nSET=yes\nLATER=from-file\nLATER\n')

    assert read_env_file(directory=str(tmp_path)) == {'EMPTY': '', 'SET': 'yes'}


# ** test: test_unclosed_quote_is_dropped
def test_unclosed_quote_is_dropped(tmp_path, caplog):
    '''
    An unclosed quote drops that statement and continues with the next line.
    '''

    write_env(tmp_path, '.env', 'BROKEN="unclosed\nNEXT=ok\n')

    with caplog.at_level('WARNING'):
        values = read_env_file(directory=str(tmp_path))

    assert values == {'NEXT': 'ok'}
    assert 'Could not parse statement starting at line 1' in caplog.text
    assert 'unclosed' not in caplog.text


# ** test: test_comments_export_and_unusual_names
def test_comments_export_and_unusual_names(tmp_path):
    '''
    Full-line comments and export prefixes are ignored; unusual names are kept.
    '''

    write_env(
        tmp_path,
        '.env',
        '\n'.join([
            '# ignore this',
            'export EXPORTED=from-export',
            '123=numeric-name',
            'FOO-BAR=hyphen-name',
            'INLINE=keep # comment',
            'HASH=keep#hash',
            '',
        ]),
    )

    assert read_env_file(directory=str(tmp_path)) == {
        'EXPORTED': 'from-export',
        '123': 'numeric-name',
        'FOO-BAR': 'hyphen-name',
        'INLINE': 'keep',
        'HASH': 'keep#hash',
    }
