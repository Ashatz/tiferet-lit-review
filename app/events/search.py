"""Lit Review Workspace Search Events"""

# *** imports

# ** core
from typing import Iterable, List, Optional, Sequence

# ** app
from tiferet import DomainEvent

from ..domain.search import (
    DEFAULT_SEARCH_LIMIT,
    MAX_SEARCH_LIMIT,
    SEARCH_KIND_ABSTRACT,
    SEARCH_KIND_CITATION,
    SEARCH_KIND_SOURCE,
    SEARCH_KIND_THEME,
    SEARCH_SNIPPET_RADIUS,
)
from ..interfaces.abstract import AbstractService
from ..interfaces.citation import CitationService
from ..interfaces.source import SourceService
from ..interfaces.theme import ThemeService
from ..mappers.abstract import AbstractAggregate
from ..mappers.citation import CitationAggregate
from ..mappers.search import SearchHitAggregate, WorkspaceSearchResultAggregate
from ..mappers.source import SourceAggregate
from ..mappers.theme import ThemeAggregate

# *** constants

# ** constant: invalid_search_query_id
INVALID_SEARCH_QUERY_ID = 'INVALID_SEARCH_QUERY'

# ** constant: invalid_search_limit_id
INVALID_SEARCH_LIMIT_ID = 'INVALID_SEARCH_LIMIT'

# *** events

# ** event: query_workspace
class QueryWorkspace(DomainEvent):
    '''
    Case-insensitive text search across a project's searchable entities.
    '''

    # * attribute: source_service
    source_service: SourceService

    # * attribute: citation_service
    citation_service: CitationService

    # * attribute: theme_service
    theme_service: ThemeService

    # * attribute: abstract_service
    abstract_service: AbstractService

    # * init
    def __init__(self,
            source_service: SourceService,
            citation_service: CitationService,
            theme_service: ThemeService,
            abstract_service: AbstractService,
        ) -> None:
        '''
        Initialize the QueryWorkspace event.

        :param source_service: The source service dependency.
        :type source_service: SourceService
        :param citation_service: The citation service dependency.
        :type citation_service: CitationService
        :param theme_service: The theme service dependency.
        :type theme_service: ThemeService
        :param abstract_service: The abstract service dependency.
        :type abstract_service: AbstractService
        '''

        # Store the project-scoped catalog services used for search.
        self.source_service = source_service
        self.citation_service = citation_service
        self.theme_service = theme_service
        self.abstract_service = abstract_service

    # * method: execute
    def execute(self,
            q: Optional[str] = None,
            query: Optional[str] = None,
            limit: Optional[object] = None,
            **kwargs,
        ) -> WorkspaceSearchResultAggregate:
        '''
        Search sources, citations, themes, and abstracts for a text query.

        :param q: The search text from HTTP ``?q=``.
        :type q: Optional[str]
        :param query: Alternate CLI name for the same search text.
        :type query: Optional[str]
        :param limit: Optional per-kind hit cap; defaults to 50.
        :type limit: Optional[object]
        :param kwargs: Additional keyword arguments.
        :type kwargs: dict
        :return: Grouped typed search hits with the applied limit.
        :rtype: WorkspaceSearchResultAggregate
        '''

        # Prefer HTTP ``q``; fall back to CLI ``query``.
        raw_query = q if q is not None else query
        search_text = '' if raw_query is None else str(raw_query).strip()
        self.verify(
            bool(search_text),
            INVALID_SEARCH_QUERY_ID,
            message='Search query q must be a non-empty string.',
        )

        # Resolve and validate the per-kind hit cap.
        resolved_limit = _parse_search_limit(self, limit)
        needle = search_text.lower()

        # Search each entity kind independently up to the shared limit.
        sources = _search_sources(self.source_service.list(), needle, resolved_limit)
        citations = _search_citations(
            self.citation_service.list(),
            needle,
            resolved_limit,
        )
        themes = _search_themes(self.theme_service.list(), needle, resolved_limit)
        abstracts = _search_abstracts(
            self.abstract_service.list(),
            needle,
            resolved_limit,
        )

        # Return the grouped result envelope.
        return WorkspaceSearchResultAggregate(
            limit=resolved_limit,
            sources=sources,
            citations=citations,
            themes=themes,
            abstracts=abstracts,
        )


# *** functions

# ** function: _parse_search_limit
def _parse_search_limit(event: DomainEvent, value: Optional[object]) -> int:
    '''
    Parse a positive search limit, or return the default when absent.

    :param event: The calling event used to raise structured errors.
    :type event: DomainEvent
    :param value: The raw limit from CLI or HTTP.
    :type value: Optional[object]
    :return: A positive integer limit capped at MAX_SEARCH_LIMIT.
    :rtype: int
    '''

    # Absent or blank limit keeps the default cap.
    if value is None or (isinstance(value, str) and not value.strip()):
        return DEFAULT_SEARCH_LIMIT

    # Bool is an int subclass; reject it before numeric coercion.
    event.verify(
        not isinstance(value, bool),
        INVALID_SEARCH_LIMIT_ID,
        message=f'Search limit {value!r} must be a positive integer.',
        limit=value,
    )

    # Accept ints and digit strings from query params.
    try:
        if isinstance(value, int):
            parsed = value
        else:
            parsed = int(str(value).strip())
    except (TypeError, ValueError):
        event.verify(
            False,
            INVALID_SEARCH_LIMIT_ID,
            message=f'Search limit {value!r} must be a positive integer.',
            limit=value,
        )
        return DEFAULT_SEARCH_LIMIT

    # Zero and negatives are invalid; oversize values are capped.
    event.verify(
        parsed >= 1,
        INVALID_SEARCH_LIMIT_ID,
        message=f'Search limit {value!r} must be a positive integer.',
        limit=value,
    )
    return min(parsed, MAX_SEARCH_LIMIT)


# ** function: _first_match
def _first_match(fields: Sequence[Optional[str]], needle: str) -> Optional[str]:
    '''
    Return the first field whose lowercased text contains needle.

    :param fields: Candidate text fields in priority order.
    :type fields: Sequence[Optional[str]]
    :param needle: The lowercased search text.
    :type needle: str
    :return: The original field text that matched, or None.
    :rtype: Optional[str]
    '''

    # Walk fields in the caller-defined priority order.
    for field in fields:
        if field and needle in field.lower():
            return field
    return None


# ** function: _snippet
def _snippet(text: str, needle: str) -> str:
    '''
    Build a short snippet centered on the first case-insensitive match.

    :param text: The matched source text.
    :type text: str
    :param needle: The lowercased search text.
    :type needle: str
    :return: A compact snippet string.
    :rtype: str
    '''

    # Locate the first match; fall back to a head truncate when absent.
    lower = text.lower()
    index = lower.find(needle)
    if index < 0:
        compact = ' '.join(text.split())
        if len(compact) <= SEARCH_SNIPPET_RADIUS * 2:
            return compact
        return compact[: SEARCH_SNIPPET_RADIUS * 2].rstrip() + '…'

    # Expand a window around the match and mark truncation with ellipses.
    start = max(0, index - SEARCH_SNIPPET_RADIUS)
    end = min(len(text), index + len(needle) + SEARCH_SNIPPET_RADIUS)
    piece = ' '.join(text[start:end].split())
    prefix = '…' if start > 0 else ''
    suffix = '…' if end < len(text) else ''
    return f'{prefix}{piece}{suffix}'


# ** function: _hit
def _hit(kind: str, entity_id: str, title: str, matched_text: str, needle: str) -> SearchHitAggregate:
    '''
    Build a typed search hit from a matched field.

    :param kind: The entity kind token.
    :type kind: str
    :param entity_id: The matched entity id.
    :type entity_id: str
    :param title: The display title.
    :type title: str
    :param matched_text: The field text that matched.
    :type matched_text: str
    :param needle: The lowercased search text.
    :type needle: str
    :return: A search hit aggregate.
    :rtype: SearchHitAggregate
    '''

    # Title falls back to id when the entity has no better label.
    display_title = title.strip() if title and title.strip() else entity_id
    return SearchHitAggregate(
        kind=kind,
        id=entity_id,
        title=display_title,
        snippet=_snippet(matched_text, needle),
    )


# ** function: _search_sources
def _search_sources(sources: Iterable[SourceAggregate],
        needle: str,
        limit: int,
    ) -> List[SearchHitAggregate]:
    '''
    Collect source hits whose bibliographic fields contain needle.

    :param sources: Sources in the current project.
    :type sources: Iterable[SourceAggregate]
    :param needle: The lowercased search text.
    :type needle: str
    :param limit: Maximum hits to return.
    :type limit: int
    :return: Matching source hits.
    :rtype: List[SearchHitAggregate]
    '''

    # Scan sources until the per-kind cap is filled.
    hits: List[SearchHitAggregate] = []
    for source in sources:
        if len(hits) >= limit:
            break
        author_text = ' '.join(
            author.display_name for author in (source.authors or [])
            if author.display_name
        )
        matched = _first_match(
            [
                source.title,
                author_text,
                source.overview_note,
                source.container_title,
                source.publisher,
                source.source_url,
                source.medium,
                source.id,
            ],
            needle,
        )
        if matched is None:
            continue
        hits.append(
            _hit(
                SEARCH_KIND_SOURCE,
                source.id,
                source.title or source.id,
                matched,
                needle,
            )
        )
    return hits


# ** function: _search_citations
def _search_citations(citations: Iterable[CitationAggregate],
        needle: str,
        limit: int,
    ) -> List[SearchHitAggregate]:
    '''
    Collect citation hits whose evidence fields contain needle.

    :param citations: Citations in the current project.
    :type citations: Iterable[CitationAggregate]
    :param needle: The lowercased search text.
    :type needle: str
    :param limit: Maximum hits to return.
    :type limit: int
    :return: Matching citation hits.
    :rtype: List[SearchHitAggregate]
    '''

    # Scan citations until the per-kind cap is filled. Inactive citations
    # stay out of default discovery, matching citation.list.
    hits: List[SearchHitAggregate] = []
    for citation in citations:
        if len(hits) >= limit:
            break
        if not citation.is_active:
            continue
        matched = _first_match(
            [
                citation.title,
                citation.excerpt,
                citation.context_note,
                citation.locator,
                citation.id,
            ],
            needle,
        )
        if matched is None:
            continue
        title = citation.title or citation.locator or citation.id
        hits.append(
            _hit(SEARCH_KIND_CITATION, citation.id, title, matched, needle)
        )
    return hits


# ** function: _search_themes
def _search_themes(themes: Iterable[ThemeAggregate],
        needle: str,
        limit: int,
    ) -> List[SearchHitAggregate]:
    '''
    Collect theme hits whose name or synthesis contains needle.

    :param themes: Themes in the current project.
    :type themes: Iterable[ThemeAggregate]
    :param needle: The lowercased search text.
    :type needle: str
    :param limit: Maximum hits to return.
    :type limit: int
    :return: Matching theme hits.
    :rtype: List[SearchHitAggregate]
    '''

    # Scan themes until the per-kind cap is filled.
    hits: List[SearchHitAggregate] = []
    for theme in themes:
        if len(hits) >= limit:
            break
        matched = _first_match(
            [
                theme.name,
                theme.synthesized_description,
                theme.id,
            ],
            needle,
        )
        if matched is None:
            continue
        hits.append(
            _hit(
                SEARCH_KIND_THEME,
                theme.id,
                theme.name or theme.id,
                matched,
                needle,
            )
        )
    return hits


# ** function: _search_abstracts
def _search_abstracts(abstracts: Iterable[AbstractAggregate],
        needle: str,
        limit: int,
    ) -> List[SearchHitAggregate]:
    '''
    Collect abstract hits whose name or body contains needle.

    :param abstracts: Abstracts in the current project.
    :type abstracts: Iterable[AbstractAggregate]
    :param needle: The lowercased search text.
    :type needle: str
    :param limit: Maximum hits to return.
    :type limit: int
    :return: Matching abstract hits.
    :rtype: List[SearchHitAggregate]
    '''

    # Scan abstracts until the per-kind cap is filled.
    hits: List[SearchHitAggregate] = []
    for abstract in abstracts:
        if len(hits) >= limit:
            break
        matched = _first_match(
            [
                abstract.name,
                abstract.body,
                abstract.id,
            ],
            needle,
        )
        if matched is None:
            continue
        hits.append(
            _hit(
                SEARCH_KIND_ABSTRACT,
                abstract.id,
                abstract.name or abstract.id,
                matched,
                needle,
            )
        )
    return hits
