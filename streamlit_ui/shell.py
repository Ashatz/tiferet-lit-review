"""Shared Streamlit shell chrome for the lit-review UI."""

# *** imports

# ** infra
import streamlit as st
from tiferet_elements.blueprints.core import build_frame
from tiferet_elements.blueprints.streamlit import build_streamlit_binding
from tiferet_streamlit import ViewComponent

# ** app
from . import tokens as t

# *** constants

# ** constant: page_meta
PAGE_META = {
    'dashboard': ('Workspace', 'Dashboard', 'Research dashboard'),
    'themes': ('Workspace', 'Themes', 'Themes'),
    'theme_detail': ('Workspace', 'Themes', 'Theme'),
    'citations': ('Workspace', 'Citations', 'Citations'),
    'citation_detail': ('Workspace', 'Citations', 'Citation'),
    'sources': ('Library', 'Sources', 'Sources'),
    'source_detail': ('Library', 'Sources', 'Source'),
}

# ** constant: panel_sx
_PANEL_SX = {
    'bgcolor': t.COLOR_SURFACE,
    'border': f'1px solid {t.COLOR_LINE}',
    'borderRadius': t.RADIUS_LG,
    'p': 2,
}

# ** constant: primary_button_sx
_PRIMARY_BUTTON_SX = {
    'bgcolor': t.COLOR_ACCENT,
    'color': t.COLOR_ON_ACCENT,
    'textTransform': 'none',
    'fontWeight': 700,
    'borderRadius': t.RADIUS_MD,
    'minHeight': t.CONTROL_MIN_HEIGHT_PX,
    '&:hover': {'bgcolor': t.COLOR_ACCENT_HOVER},
}

# *** components

# ** component: page_header
class PageHeader(ViewComponent):
    '''Breadcrumb + title row for the main content pane.'''

    # * method: render
    def render(
            self,
            page_key: str,
            subtitle: str = '',
            action_label: str = None,
        ):
        '''
        Render the breadcrumb, title, and optional primary action label.

        :param page_key: Registered page key (see PAGE_META).
        :type page_key: str
        :param subtitle: Supporting sentence under the title.
        :type subtitle: str
        :param action_label: Optional primary CTA caption (display-only in scaffold).
        :type action_label: str
        '''

        # Resolve breadcrumb parts for this page.
        section, crumb, title = PAGE_META.get(
            page_key,
            ('Workspace', page_key, page_key.title()),
        )

        # Compose the header frame using Make ink / muted / accent tokens.
        children = [
            {
                'widget_type': 'typography',
                'props': {
                    'children': f'{section} > {crumb}',
                    'variant': 'body2',
                    'sx': {
                        'color': t.COLOR_MUTED,
                        'mb': 1,
                        'fontFamily': t.FONT_SANS,
                    },
                },
            },
            {
                'widget_type': 'box',
                'props': {
                    'sx': {
                        'display': 'flex',
                        'justifyContent': 'space-between',
                        'alignItems': 'flex-start',
                        'gap': 2,
                        'mb': 1,
                    },
                },
                'children': [
                    {
                        'widget_type': 'box',
                        'props': {'sx': {'display': 'grid', 'gap': 0.5}},
                        'children': [
                            {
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
                            },
                            {
                                'widget_type': 'typography',
                                'props': {
                                    'children': subtitle,
                                    'variant': 'body1',
                                    'sx': {
                                        'color': t.COLOR_MUTED,
                                        'fontFamily': t.FONT_SANS,
                                    },
                                },
                            },
                        ],
                    },
                ],
            },
        ]

        # Attach a display-only primary action when provided.
        if action_label:
            children[1]['children'].append(
                {
                    'widget_type': 'button',
                    'props': {
                        'children': action_label,
                        'variant': 'contained',
                        'sx': _PRIMARY_BUTTON_SX,
                    },
                }
            )

        # Mount the header frame.
        frame = build_frame(elements=[{
            'widget_type': 'box',
            'props': {'sx': {'mb': 2}},
            'children': children,
        }])
        build_streamlit_binding()(frame, key=f'{self.ctx.key}_header_{page_key}')


# ** component: stub_body
class StubBody(ViewComponent):
    '''Placeholder body for pages not yet wired to features.'''

    # * method: render
    def render(self, message: str):
        '''
        Render a stub panel.

        :param message: Short explanation of what this page will do.
        :type message: str
        '''

        # Mount a surface panel stub.
        frame = build_frame(elements=[{
            'widget_type': 'card',
            'props': {
                'sx': {
                    **_PANEL_SX,
                    'color': t.COLOR_INK,
                },
            },
            'children': [
                {
                    'widget_type': 'typography',
                    'props': {
                        'children': message,
                        'variant': 'body1',
                        'sx': {
                            'color': t.COLOR_MUTED,
                            'fontFamily': t.FONT_SANS,
                        },
                    },
                },
            ],
        }])
        build_streamlit_binding()(frame, key=f'{self.ctx.key}_stub')


# ** component: workspace_footer
class WorkspaceFooter(ViewComponent):
    '''Page footer matching the Make caption.'''

    # * method: render
    def render(self):
        '''Render the workspace footer line.'''

        st.caption('Tiferet Literature Review · Sample workspace')
