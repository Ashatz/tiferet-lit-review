"""Shared Streamlit shell chrome for the lit-review UI."""

# *** imports

# ** infra
import streamlit as st
from tiferet_elements.blueprints.core import build_frame
from tiferet_elements.blueprints.streamlit import build_streamlit_binding
from tiferet_streamlit import ViewComponent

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

# ** constant: dark_sx
_DARK_PANEL = {
    'bgcolor': '#111827',
    'border': '1px solid',
    'borderColor': '#1f2937',
    'borderRadius': 2,
    'p': 2,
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

        # Compose the header frame.
        children = [
            {
                'widget_type': 'typography',
                'props': {
                    'children': f'{section} > {crumb}',
                    'variant': 'body2',
                    'sx': {'color': '#9ca3af', 'mb': 1},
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
                                    'sx': {'color': '#f9fafb', 'fontWeight': 700},
                                },
                            },
                            {
                                'widget_type': 'typography',
                                'props': {
                                    'children': subtitle,
                                    'variant': 'body1',
                                    'sx': {'color': '#9ca3af'},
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
                        'sx': {
                            'bgcolor': '#5eead4',
                            'color': '#042f2e',
                            'textTransform': 'none',
                            'fontWeight': 600,
                        },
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

        # Mount a simple card stub.
        frame = build_frame(elements=[{
            'widget_type': 'card',
            'props': {
                'sx': {
                    **_DARK_PANEL,
                    'color': '#e5e7eb',
                },
            },
            'children': [
                {
                    'widget_type': 'typography',
                    'props': {
                        'children': message,
                        'variant': 'body1',
                        'sx': {'color': '#d1d5db'},
                    },
                },
            ],
        }])
        build_streamlit_binding()(frame, key=f'{self.ctx.key}_stub')


# ** component: workspace_footer
class WorkspaceFooter(ViewComponent):
    '''Page footer matching the mockup caption.'''

    # * method: render
    def render(self):
        '''Render the workspace footer line.'''

        st.caption('Tiferet Literature Review · Sample workspace')
