"""Unit tests for tiferet-streamlit install-time compat helpers."""

# *** imports

# ** core
from pathlib import Path

# ** app
from streamlit_ui import compat

# *** tests

# ** test: test_tracked_commands_patch_rewrites_probe
def test_tracked_commands_patch_rewrites_probe(tmp_path, monkeypatch):
    '''The Streamlit 1.68+ probe falls back when tracked_commands is absent.'''

    page = tmp_path / 'page.py'
    page.write_text(
        "def _page_config_can_precede_first_streamlit_call():\n"
        "    ctx = object()\n"
        "    return not ctx.tracked_commands\n",
        encoding='utf-8',
    )

    monkeypatch.setattr(
        compat,
        '_tiferet_streamlit_file',
        lambda suffix: page if suffix.endswith('page.py') else None,
    )

    assert compat.patch_streamlit_tracked_commands() is True
    text = page.read_text(encoding='utf-8')
    assert 'tracked_commands' in text
    assert "getattr(ctx, 'tracked_commands', None)" in text
    assert "has_script_started" in text
    assert compat.patch_streamlit_tracked_commands() is False


# ** test: test_apply_compat_patches_keys
def test_apply_compat_patches_keys():
    '''Compat entrypoint reports both known patches.'''

    results = compat.apply_compat_patches()
    assert set(results) == {'tiferet_pin', 'tracked_commands'}
