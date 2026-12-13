"""Lit Review Streamlit UI Blueprints"""

# *** imports

# ** core
from typing import Any, Dict, Type

# ** app
from app.blueprints import build_app
from tiferet_streamlit import Page, Theme, ViewContext, build_streamlit_app

from .views import (
    CitationDetailView,
    CitationsView,
    DashboardView,
    SourceDetailView,
    SourcesView,
    ThemeDetailView,
    ThemesView,
)

# *** constants

# ** constant: interface_id
INTERFACE_ID = 'lit_review_streamlit_ui'

# ** constant: app_config_file
APP_CONFIG_FILE = 'streamlit_ui/assets/app.yml'

# ** constant: custom_css
CUSTOM_CSS = '''
/* Dark workspace chrome aligned with the Figma Make mockups. */
[data-testid="stSidebar"] {
    background-color: #0b1220;
    border-right: 1px solid #1f2937;
}
[data-testid="stSidebar"] * {
    color: #e5e7eb;
}
[data-testid="stAppViewContainer"] {
    background-color: #020617;
}
header[data-testid="stHeader"] {
    background: rgba(2, 6, 23, 0.85);
}
div[data-testid="stToolbar"] {
    visibility: hidden;
    height: 0;
}
'''

# *** functions

# ** function: build_ui_theme
def build_ui_theme() -> Theme:
    '''
    Build the dark workspace theme from the mockup palette.

    :return: A tiferet-streamlit Theme for native + CSS styling.
    :rtype: Theme
    '''

    # Return the dark teal-accent theme.
    return Theme(
        base='dark',
        primary_color='#5eead4',
        background_color='#020617',
        secondary_background_color='#0b1220',
        text_color='#f9fafb',
        font='sans serif',
        custom_css=CUSTOM_CSS,
    )


# ** function: build_page_map
def build_page_map() -> Dict[str, Type[ViewContext]]:
    '''
    Map Streamlit routes to ViewContext classes.

    :return: Route-to-view mapping for StreamlitApp.
    :rtype: Dict[str, Type[ViewContext]]
    '''

    # Register shell pages; detail routes exist as stubs for later wiring.
    return {
        'dashboard': DashboardView,
        'themes': ThemesView,
        'theme_detail': ThemeDetailView,
        'citations': CitationsView,
        'citation_detail': CitationDetailView,
        'sources': SourcesView,
        'source_detail': SourceDetailView,
    }


# ** function: build_page_configs
def build_page_configs() -> list:
    '''
    Build Page domain objects with nav titles and icons.

    :return: Page configs for Streamlit multipage navigation.
    :rtype: list
    '''

    # Titles/icons mirror the mockup sidebar (detail routes stay out of nav).
    return [
        Page(
            route='dashboard',
            title='Dashboard',
            icon=':material/dashboard:',
            view_module_path='streamlit_ui.views.dashboard',
            view_class_name='DashboardView',
            layout='wide',
        ),
        Page(
            route='themes',
            title='Themes',
            icon=':material/layers:',
            view_module_path='streamlit_ui.views.themes',
            view_class_name='ThemesView',
            layout='wide',
        ),
        Page(
            route='citations',
            title='Citations',
            icon=':material/format_quote:',
            view_module_path='streamlit_ui.views.citations',
            view_class_name='CitationsView',
            layout='wide',
        ),
        Page(
            route='sources',
            title='Sources',
            icon=':material/description:',
            view_module_path='streamlit_ui.views.sources',
            view_class_name='SourcesView',
            layout='wide',
        ),
    ]


# *** blueprints

# ** blueprint: build_streamlit_session
def build_streamlit_session(app_config: str = None) -> Any:
    '''
    Build the lit-review app session used by Streamlit views.

    Uses ``app.blueprints.build_app`` so feature dispatch runs through
    ``LitReviewFeatureContext`` the same way the CLI and Flask API do.

    :param app_config: Unused; reserved for surface-local session YAML later.
    :type app_config: str
    :return: The wired lit-review ``AppSessionContext``.
    :rtype: Any
    '''

    # Reuse the main app session composition (store-backed features).
    return build_app()


# ** blueprint: build_streamlit_ui
def build_streamlit_ui(
        app_config: str = APP_CONFIG_FILE,
        session: Any = None,
    ) -> None:
    '''
    Build and run the Streamlit multipage UI.

    :param app_config: Surface config path (documented; session uses app/).
    :type app_config: str
    :param session: Optional pre-built app session; built when omitted.
    :type session: Any
    :return: None.
    :rtype: None
    '''

    # Build or reuse the lit-review session context.
    session = session or build_streamlit_session(app_config=app_config)

    # Run StreamlitApp with the dark theme and page configs.
    build_streamlit_app(
        interface_id=INTERFACE_ID,
        page_configs=build_page_configs(),
        theme=build_ui_theme(),
        app=session,
    )
