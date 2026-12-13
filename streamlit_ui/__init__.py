"""Lit Review Streamlit UI Package"""

# *** exports

# Keep imports lazy so ``streamlit_ui.compat`` can patch tiferet-streamlit's
# declared tiferet floor before blueprints pull that package in.

__all__ = ['StreamlitUi']


# ** function: __getattr__
def __getattr__(name: str):
    '''Resolve ``StreamlitUi`` lazily on first attribute access.'''

    # Export the blueprint under the FlaskApi-style alias.
    if name == 'StreamlitUi':
        from .blueprints import build_streamlit_ui
        return build_streamlit_ui

    # Reject unknown attributes.
    raise AttributeError(f'module {__name__!r} has no attribute {name!r}')
