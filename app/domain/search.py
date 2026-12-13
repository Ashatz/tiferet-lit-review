"""Lit Review Workspace Search Domain Model"""

# *** imports

# ** core
from typing import List

# ** infra
from pydantic import Field

# ** app
from tiferet.domain.core import DomainObject

# *** constants

# ** constant: search_kind_source
SEARCH_KIND_SOURCE = 'source'

# ** constant: search_kind_citation
SEARCH_KIND_CITATION = 'citation'

# ** constant: search_kind_theme
SEARCH_KIND_THEME = 'theme'

# ** constant: search_kind_abstract
SEARCH_KIND_ABSTRACT = 'abstract'

# ** constant: default_search_limit
DEFAULT_SEARCH_LIMIT = 50

# ** constant: max_search_limit
MAX_SEARCH_LIMIT = 200

# ** constant: search_snippet_radius
SEARCH_SNIPPET_RADIUS = 60

# *** models

# ** model: search_hit
class SearchHit(DomainObject):
    '''
    One typed match from a workspace text search.
    '''

    # * attribute: kind
    kind: str = Field(
        ...,
        description='The entity kind: source, citation, theme, or abstract.',
    )

    # * attribute: id
    id: str = Field(
        ...,
        description='The matched entity identifier.',
    )

    # * attribute: title
    title: str = Field(
        ...,
        description='A short display title for the matched entity.',
    )

    # * attribute: snippet
    snippet: str = Field(
        ...,
        description='A short case-preserving excerpt around the match.',
    )


# ** model: workspace_search_result
class WorkspaceSearchResult(DomainObject):
    '''
    Grouped workspace search hits for one project-scoped query.
    '''

    # * attribute: limit
    limit: int = Field(
        ...,
        description='The per-kind hit cap applied to this search.',
    )

    # * attribute: sources
    sources: List[SearchHit] = Field(
        default_factory=list,
        description='Source hits, up to limit.',
    )

    # * attribute: citations
    citations: List[SearchHit] = Field(
        default_factory=list,
        description='Citation hits, up to limit.',
    )

    # * attribute: themes
    themes: List[SearchHit] = Field(
        default_factory=list,
        description='Theme hits, up to limit.',
    )

    # * attribute: abstracts
    abstracts: List[SearchHit] = Field(
        default_factory=list,
        description='Abstract hits, up to limit.',
    )
