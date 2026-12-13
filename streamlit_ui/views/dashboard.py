"""Dashboard page view."""

# *** imports

# ** app
from tiferet_streamlit import ViewContext

from ..shell import PageHeader, StubBody, WorkspaceFooter

# *** views

# ** view: dashboard_view
class DashboardView(ViewContext):
    '''Research dashboard stub matching the PDF hero layout.'''

    # * method: render
    def render(self):
        '''Render the dashboard shell and stub panels.'''

        # Page chrome.
        PageHeader(ctx=self)(
            page_key='dashboard',
            subtitle='Capture evidence, connect it to themes, and pick up where you left off.',
            action_label='+ Capture passage',
        )

        # Stub body until Phase 5 wires list aggregates.
        StubBody(ctx=self)(
            message=(
                'Dashboard stub: summary cards, themes preview, needs attention, '
                'and recent activity will dispatch theme.list, citation.list, '
                'source.list, and activity.list.'
            ),
        )
        WorkspaceFooter(ctx=self)()
