"""Sources list and detail page views."""

# *** imports

# ** app
from tiferet_streamlit import ViewContext

from ..shell import PageHeader, StubBody, WorkspaceFooter

# *** views

# ** view: sources_view
class SourcesView(ViewContext):
    '''Sources list stub matching sources.png.'''

    # * method: render
    def render(self):
        '''Render the sources list shell and stub body.'''

        PageHeader(ctx=self)(
            page_key='sources',
            subtitle='Manage the works behind your evidence.',
            action_label='+ Add source',
        )
        StubBody(ctx=self)(
            message=(
                'Sources list stub: filter will dispatch source.list; '
                '+ Add source will dispatch source.add.'
            ),
        )
        WorkspaceFooter(ctx=self)()


# ** view: source_detail_view
class SourceDetailView(ViewContext):
    '''Source detail stub (implied by list row chevrons).'''

    # * method: render
    def render(self):
        '''Render the source detail shell and stub body.'''

        PageHeader(ctx=self)(
            page_key='source_detail',
            subtitle='Bibliographic record, overview note, and document',
        )
        StubBody(ctx=self)(
            message=(
                'Source detail stub: will dispatch source.update / attach / download '
                'and citation.list for this source.'
            ),
        )
        WorkspaceFooter(ctx=self)()
