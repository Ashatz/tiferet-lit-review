"""Install-time / startup pin relax for tiferet-streamlit."""

# *** imports

# ** core
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path

# *** constants

# ** constant: declared_tiferet_requirement_old
DECLARED_TIFERET_REQUIREMENT_OLD = "DECLARED_TIFERET_REQUIREMENT = 'tiferet>=2.1.1'"

# ** constant: declared_tiferet_requirement_new
DECLARED_TIFERET_REQUIREMENT_NEW = (
    "DECLARED_TIFERET_REQUIREMENT = 'tiferet>=2.0.3,<2.1'"
)

# ** constant: tracked_commands_snippet
TRACKED_COMMANDS_SNIPPET = 'return not ctx.tracked_commands'

# ** constant: tracked_commands_patch
TRACKED_COMMANDS_PATCH = (
    "tracked = getattr(ctx, 'tracked_commands', None)\n"
    "    if tracked is not None:\n"
    "        return not tracked\n"
    "    return not getattr(ctx, 'has_script_started', False)"
)

# *** functions

# ** function: _tiferet_streamlit_file
def _tiferet_streamlit_file(suffix: str) -> Path | None:
    '''
    Locate a file inside the installed tiferet-streamlit distribution.

    :param suffix: Path ending under the package (forward slashes).
    :type suffix: str
    :return: Absolute path, or None when missing.
    :rtype: Path | None
    '''

    try:
        dist = distribution('tiferet-streamlit')
    except PackageNotFoundError:
        return None

    for relative in dist.files or ():
        if str(relative).replace('\\', '/').endswith(suffix):
            return Path(dist.locate_file(relative))
    return None


# ** function: relax_tiferet_streamlit_pin
def relax_tiferet_streamlit_pin() -> bool:
    '''
    Rewrite tiferet-streamlit 1.0.1's declared tiferet floor to match lit-review.

    ``tiferet-streamlit==1.0.1`` asserts ``tiferet>=2.1.1`` on import, while
    ``tiferet-lit-review`` pins ``tiferet>=2.0.3,<2.1``. After a ``--no-deps``
    install, this patch (idempotent) lets the UI import without upgrading
    Tiferet past the lit-review pin.

    :return: True when the installed constants file was rewritten.
    :rtype: bool
    '''

    path = _tiferet_streamlit_file('tiferet_streamlit/assets/constants.py')
    if path is None:
        return False

    text = path.read_text(encoding='utf-8')
    if DECLARED_TIFERET_REQUIREMENT_OLD not in text:
        return False
    path.write_text(
        text.replace(
            DECLARED_TIFERET_REQUIREMENT_OLD,
            DECLARED_TIFERET_REQUIREMENT_NEW,
        ),
        encoding='utf-8',
    )
    return True


# ** function: patch_streamlit_tracked_commands
def patch_streamlit_tracked_commands() -> bool:
    '''
    Soften tiferet-streamlit's page-config probe for Streamlit 1.68+.

    Streamlit 1.68 removed ``ScriptRunContext.tracked_commands``. The probe in
    ``tiferet_streamlit.contexts.page`` still reads that attribute; fall back to
    ``has_script_started`` when it is missing.

    :return: True when the installed page context was rewritten.
    :rtype: bool
    '''

    path = _tiferet_streamlit_file('tiferet_streamlit/contexts/page.py')
    if path is None:
        return False

    text = path.read_text(encoding='utf-8')
    if TRACKED_COMMANDS_SNIPPET not in text:
        return False
    path.write_text(
        text.replace(TRACKED_COMMANDS_SNIPPET, TRACKED_COMMANDS_PATCH),
        encoding='utf-8',
    )
    return True


# ** function: apply_compat_patches
def apply_compat_patches() -> dict:
    '''
    Apply all known install-time patches for tiferet-streamlit.

    :return: Map of patch name → whether the file was rewritten.
    :rtype: dict
    '''

    return {
        'tiferet_pin': relax_tiferet_streamlit_pin(),
        'tracked_commands': patch_streamlit_tracked_commands(),
    }


# *** exec

# Allow ``python -m streamlit_ui.compat`` during local install.
if __name__ == '__main__':
    results = apply_compat_patches()
    for name, changed in results.items():
        print(
            f'{name}: patched'
            if changed
            else f'{name}: already compatible or package missing'
        )
