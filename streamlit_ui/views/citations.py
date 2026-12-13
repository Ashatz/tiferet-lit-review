"""Citations list and detail page views."""

# *** imports

# ** app
from tiferet_streamlit import ViewContext

from ..shell import PageHeader, StubBody, WorkspaceFooter

# *** views

# ** view: citations_view
class CitationsView(ViewContext):
    '''Citations list stub matching citations.png.'''

    # * method: render
    def render(self):
        '''Render the citations list shell and stub body.'''

        PageHeader(ctx=self)(
            page_key='citations',
            subtitle='Find passages and connect them to themes.',
            action_label='+ Capture passage',
        )
        StubBody(ctx=self)(
            message=(
                'Citations list stub: filter + All / Unlinked toggles will dispatch '
                'citation.list; capture will dispatch citation.add.'
            ),
        )
        WorkspaceFooter(ctx=self)()


# ** view: citation_detail_view
class CitationDetailView(ViewContext):
    '''Citation detail stub (implied by list row chevrons).'''

    # * method: render
    def render(self):
        '''Render the citation detail shell and stub body.'''

        PageHeader(ctx=self)(
            page_key='citation_detail',
            subtitle='Passage, locator, and theme linkages',
        )
        StubBody(ctx=self)(
            message=(
                'Citation detail stub: will dispatch citation.show / update / render '
                'and theme.link.'
            ),
        )
        WorkspaceFooter(ctx=self)()
