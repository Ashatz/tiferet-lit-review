"""Shared Streamlit + tiferet-elements rendering helpers."""

# *** imports

# ** core
from typing import Any, Callable, List, Optional

# ** infra
import streamlit as st
from tiferet_elements.blueprints.core import build_frame
from tiferet_elements.blueprints.streamlit import build_streamlit_binding

# ** app
from . import tokens as t

# *** constants

# ** constant: binding
_BINDING = None

# *** functions

# ** function: binding
def binding():
    '''Return a process-wide Streamlit elements binding.'''

    global _BINDING
    if _BINDING is None:
        _BINDING = build_streamlit_binding()
    return _BINDING


# ** function: mount
def mount(elements: list, key: str) -> Any:
    '''Build and mount a tiferet-elements frame.'''

    return binding()(build_frame(elements=elements), key=key)


# ** function: panel_sx
def panel_sx(**extra) -> dict:
    '''Surface panel sx matching Make ``panel``.'''

    style = {
        'bgcolor': t.COLOR_SURFACE,
        'border': f'1px solid {t.COLOR_LINE}',
        'borderRadius': t.RADIUS_LG,
        'p': 2,
        'color': t.COLOR_INK,
    }
    style.update(extra)
    return style


# ** function: primary_sx
def primary_sx() -> dict:
    '''Primary button sx.'''

    return {
        'bgcolor': t.COLOR_ACCENT,
        'color': t.COLOR_ON_ACCENT,
        'textTransform': 'none',
        'fontWeight': 700,
        'borderRadius': t.RADIUS_MD,
        'minHeight': f'{t.CONTROL_MIN_HEIGHT_PX}px',
        '&:hover': {'bgcolor': t.COLOR_ACCENT_HOVER},
    }


# ** function: secondary_sx
def secondary_sx() -> dict:
    '''Secondary button sx.'''

    return {
        'bgcolor': t.COLOR_SURFACE,
        'color': t.COLOR_INK,
        'border': f'1px solid {t.COLOR_CONTROL}',
        'textTransform': 'none',
        'fontWeight': 600,
        'borderRadius': t.RADIUS_MD,
        'minHeight': f'{t.CONTROL_MIN_HEIGHT_PX}px',
        '&:hover': {'bgcolor': t.COLOR_HOVER},
    }


# ** function: inject_workspace_css
def inject_workspace_css() -> None:
    '''Inject Make-aligned layout CSS for the single-page shell.'''

    st.markdown(
        f'''
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
html, body, [data-testid="stAppViewContainer"], .stMarkdown, .stText, .stCaption {{
  font-family: {t.FONT_SANS};
  color: {t.COLOR_INK};
}}
[data-testid="stAppViewContainer"] {{
  background: {t.COLOR_CANVAS};
}}
[data-testid="stSidebar"] {{
  display: none;
}}
header[data-testid="stHeader"] {{
  background: {t.COLOR_RAIL};
  border-bottom: 1px solid {t.COLOR_LINE};
}}
div[data-testid="stToolbar"] {{ visibility: hidden; height: 0; }}
h1, h2, h3 {{
  font-family: {t.FONT_DISPLAY} !important;
  letter-spacing: -0.02em;
}}
.lr-shell {{
  display: grid;
  grid-template-columns: {t.SIDEBAR_WIDTH_PX}px minmax(0, 1fr);
  min-height: 100vh;
}}
.lr-rail {{
  background: {t.COLOR_RAIL};
  border-right: 1px solid {t.COLOR_LINE};
  padding: 0 0 1.25rem 0;
}}
.lr-main {{
  min-width: 0;
}}
.lr-top {{
  background: {t.COLOR_RAIL};
  border-bottom: 1px solid {t.COLOR_LINE};
  min-height: {t.HEADER_MIN_HEIGHT_PX}px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0 1.75rem;
  max-width: {t.CONTENT_MAX_WIDTH_PX}px;
  margin: 0 auto;
}}
.lr-content {{
  max-width: {t.CONTENT_MAX_WIDTH_PX}px;
  margin: 0 auto;
  padding: 1.5rem 1.75rem 2.5rem;
}}
.lr-brand {{
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 1.1rem 1.25rem;
  min-height: {t.BRAND_BAR_HEIGHT_PX}px;
}}
.lr-brand-mark {{
  width: 2.5rem;
  height: 2.5rem;
  border-radius: {t.RADIUS_MD};
  border: 1px solid {t.COLOR_ACCENT}73;
  background: {t.COLOR_ACCENT_WELL};
  color: {t.COLOR_ACCENT};
  display: grid;
  place-items: center;
  font-weight: 700;
}}
.lr-brand-title {{
  font-family: {t.FONT_DISPLAY};
  font-size: 1.5rem;
  font-weight: 700;
  line-height: 1;
}}
.lr-brand-sub {{
  color: {t.COLOR_MUTED};
  font-size: 0.875rem;
  margin-top: 0.25rem;
}}
.lr-nav-group {{
  color: {t.COLOR_MUTED};
  font-family: {t.FONT_MONO};
  font-size: 0.875rem;
  font-weight: 500;
  letter-spacing: 0.04em;
  padding: 0 1.25rem;
  margin: 1rem 0 0.5rem;
}}
.lr-nav button {{
  width: 100% !important;
}}
.lr-hero {{
  position: relative;
  overflow: hidden;
  border-radius: {t.RADIUS_LG};
  border: 1px solid {t.HERO_BORDER};
  background: linear-gradient(90deg, {t.HERO_FROM}, {t.HERO_VIA}, {t.HERO_TO});
  padding: 1.75rem 2rem;
  margin-bottom: 1.25rem;
}}
.lr-hero h1 {{
  font-size: clamp(2rem, 4vw, 3rem);
  margin: 0;
}}
.lr-eyebrow {{
  color: {t.COLOR_ACCENT};
  font-family: {t.FONT_MONO};
  font-size: 0.875rem;
  letter-spacing: 0.12em;
  font-weight: 500;
  margin-bottom: 0.6rem;
}}
.lr-muted {{ color: {t.COLOR_MUTED}; }}
.lr-panel {{
  background: {t.COLOR_SURFACE};
  border: 1px solid {t.COLOR_LINE};
  border-radius: {t.RADIUS_LG};
  padding: 1rem 1.25rem;
}}
.lr-row {{
  display: flex;
  gap: 0.85rem;
  align-items: center;
  width: 100%;
  text-align: left;
  border: 0;
  border-top: 1px solid {t.COLOR_LINE};
  background: transparent;
  color: {t.COLOR_INK};
  padding: 0.85rem 0.25rem;
  cursor: pointer;
}}
.lr-row:hover {{ background: {t.COLOR_HOVER}; }}
.lr-mark {{
  width: 2.75rem;
  height: 2.75rem;
  border-radius: {t.RADIUS_MD};
  display: grid;
  place-items: center;
  flex-shrink: 0;
  border: 1px solid currentColor;
  border-color: color-mix(in srgb, currentColor 20%, transparent);
  font-size: 0.75rem;
  font-weight: 700;
}}
.lr-badge {{
  display: inline-block;
  border-radius: {t.RADIUS_BADGE};
  background: {t.COLOR_AMBER_WELL};
  color: {t.COLOR_AMBER_INK};
  font-family: {t.FONT_MONO};
  font-size: 0.75rem;
  font-weight: 500;
  padding: 0.25rem 0.5rem;
}}
.lr-metric {{
  background: {t.COLOR_SURFACE};
  border: 1px solid {t.COLOR_LINE};
  border-radius: {t.RADIUS_LG};
  padding: 0.9rem 1rem;
}}
.lr-metric .n {{
  font-family: {t.FONT_MONO};
  font-size: 1.7rem;
  font-weight: 600;
}}
.lr-footer {{
  margin-top: 1.75rem;
  border-top: 1px solid {t.COLOR_LINE};
  padding-top: 1rem;
  color: {t.COLOR_MUTED};
  font-size: 0.875rem;
}}
div[data-testid="stButton"] > button {{
  border-radius: {t.RADIUS_MD};
  min-height: {t.CONTROL_MIN_HEIGHT_PX}px;
  font-weight: 600;
}}
div[data-testid="stButton"] > button[kind="primary"] {{
  background: {t.COLOR_ACCENT};
  color: {t.COLOR_ON_ACCENT};
  border: 0;
}}
div[data-testid="stTextInput"] input,
div[data-testid="stTextArea"] textarea,
div[data-testid="stSelectbox"] > div {{
  background: {t.COLOR_CANVAS} !important;
  color: {t.COLOR_INK} !important;
  border-radius: {t.RADIUS_MD} !important;
}}
</style>
        ''',
        unsafe_allow_html=True,
    )


# ** function: elements_header
def elements_header(
        key: str,
        title: str,
        subtitle: str = '',
        breadcrumb: str = '',
    ) -> None:
    '''Mount a title block via tiferet-elements.'''

    children = []
    if breadcrumb:
        children.append({
            'widget_type': 'typography',
            'props': {
                'children': breadcrumb,
                'variant': 'body2',
                'sx': {'color': t.COLOR_MUTED, 'mb': 1, 'fontFamily': t.FONT_SANS},
            },
        })
    children.append({
        'widget_type': 'typography',
        'props': {
            'children': title,
            'variant': 'h4',
            'sx': {
                'color': t.COLOR_INK,
                'fontWeight': 600,
                'fontFamily': t.FONT_DISPLAY,
                'letterSpacing': '-0.02em',
            },
        },
    })
    if subtitle:
        children.append({
            'widget_type': 'typography',
            'props': {
                'children': subtitle,
                'variant': 'body1',
                'sx': {'color': t.COLOR_MUTED, 'mt': 1, 'fontFamily': t.FONT_SANS},
            },
        })
    mount([{
        'widget_type': 'box',
        'props': {'sx': {'mb': 1}},
        'children': children,
    }], key=key)
