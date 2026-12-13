"""Lit Review Workspace Search Mappers"""

# *** imports

# ** app
from tiferet.mappers.core import Aggregate

from ..domain.search import SearchHit, WorkspaceSearchResult

# *** mappers

# ** mapper: search_hit_aggregate
class SearchHitAggregate(SearchHit, Aggregate):
    '''
    Mutable aggregate for a SearchHit.
    '''


# ** mapper: workspace_search_result_aggregate
class WorkspaceSearchResultAggregate(WorkspaceSearchResult, Aggregate):
    '''
    Mutable aggregate for a grouped WorkspaceSearchResult.
    '''
