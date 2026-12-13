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

# *** functions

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

    # Locate the installed distribution without importing the package.
    try:
        dist = distribution('tiferet-streamlit')
    except PackageNotFoundError:
        return False

    # Find assets/constants.py among distribution files.
    for relative in dist.files or ():
        if str(relative).replace('\\', '/').endswith(
            'tiferet_streamlit/assets/constants.py'
        ):
            path = Path(dist.locate_file(relative))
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

    # No constants file found in the distribution metadata.
    return False


# *** exec

# Allow ``python -m streamlit_ui.compat`` during local install.
if __name__ == '__main__':
    changed = relax_tiferet_streamlit_pin()
    print(
        'tiferet-streamlit pin relaxed'
        if changed
        else 'tiferet-streamlit pin already compatible or package missing'
    )
