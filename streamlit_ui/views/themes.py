"""Themes list and detail page views."""

# *** imports

# ** app
from tiferet_streamlit import ViewContext

from ..shell import PageHeader, StubBody, WorkspaceFooter

# *** views

# ** view: themes_view
class ThemesView(ViewContext):
    '''Themes list stub matching themes.png.'''

    # * method: render
    def render(self):
        '''Render the themes list shell and stub body.'''

        PageHeader(ctx=self)(
            page_key='themes',
            subtitle='Develop ideas across your sources',
            action_label='+ New theme',
        )
        StubBody(ctx=self)(
            message=(
                'Themes list stub: filter + All / Without synthesis toggles will '
                'dispatch theme.list; + New theme will dispatch theme.add.'
            ),
        )
        WorkspaceFooter(ctx=self)()


# ** view: theme_detail_view
class ThemeDetailView(ViewContext):
    '''Theme detail stub (implied by list row chevrons).'''

    # * method: render
    def render(self):
        '''Render the theme detail shell and stub body.'''

        PageHeader(ctx=self)(
            page_key='theme_detail',
            subtitle='Synthesis, linked citations, and relevancy',
        )
        StubBody(ctx=self)(
            message=(
                'Theme detail stub: will dispatch theme.show / update / synthesize '
                'and theme.link / retire / weight.'
            ),
        )
        WorkspaceFooter(ctx=self)()
