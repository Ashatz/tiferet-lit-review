"""Lit Review Streamlit UI Blueprints"""

# *** imports

# ** core
from typing import Any, Dict, Type

# ** app
from app.blueprints import build_app
from tiferet_streamlit import Page, Theme, ViewContext, build_streamlit_app

from . import tokens as t
from .views import WorkspaceView

# *** constants

# ** constant: interface_id
INTERFACE_ID = 'lit_review_streamlit_ui'

# ** constant: app_config_file
APP_CONFIG_FILE = 'streamlit_ui/assets/app.yml'

# ** constant: custom_css
CUSTOM_CSS = f'''
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
html, body, [data-testid="stAppViewContainer"] {{
    font-family: {t.FONT_SANS};
    color: {t.COLOR_INK};
    background-color: {t.COLOR_CANVAS};
}}
[data-testid="stSidebar"] {{
    display: none;
}}
header[data-testid="stHeader"] {{
    background: {t.COLOR_RAIL};
}}
div[data-testid="stToolbar"] {{
    visibility: hidden;
    height: 0;
}}
h1, h2, h3 {{
    font-family: {t.FONT_DISPLAY};
}}
'''

# *** functions

# ** function: build_ui_theme
def build_ui_theme() -> Theme:
    '''Build the dark workspace theme from Figma Make tokens.'''

    return Theme(
        base='dark',
        primary_color=t.COLOR_ACCENT,
        background_color=t.COLOR_CANVAS,
        secondary_background_color=t.COLOR_RAIL,
        text_color=t.COLOR_INK,
        font='sans serif',
        custom_css=CUSTOM_CSS,
    )


# ** function: build_page_map
def build_page_map() -> Dict[str, Type[ViewContext]]:
    '''Map Streamlit routes to ViewContext classes.'''

    return {
        'workspace': WorkspaceView,
    }


# ** function: build_page_configs
def build_page_configs() -> list:
    '''Build Page domain objects for the single workspace shell.'''

    return [
        Page(
            route='workspace',
            title='Tiferet',
            icon=':material/hub:',
            view_module_path='streamlit_ui.views.workspace',
            view_class_name='WorkspaceView',
            layout='wide',
        ),
    ]


# *** blueprints

# ** blueprint: build_streamlit_session
def build_streamlit_session(app_config: str = None) -> Any:
    '''Build the lit-review app session used by Streamlit views.'''

    return build_app()


# ** blueprint: build_streamlit_ui
def build_streamlit_ui(
        app_config: str = APP_CONFIG_FILE,
        session: Any = None,
    ) -> None:
    '''Build and run the Streamlit workspace UI.'''

    session = session or build_streamlit_session(app_config=app_config)
    build_streamlit_app(
        interface_id=INTERFACE_ID,
        page_configs=build_page_configs(),
        theme=build_ui_theme(),
        app=session,
    )
