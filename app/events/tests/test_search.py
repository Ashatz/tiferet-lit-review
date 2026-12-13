"""Lit Review Workspace Search Event Tests"""

# *** imports

# ** infra
import pytest
from unittest import mock

# ** app
from tiferet import DomainEvent
from tiferet.assets import TiferetError

from app.domain.search import DEFAULT_SEARCH_LIMIT, SEARCH_KIND_SOURCE
from app.events.search import (
    INVALID_SEARCH_LIMIT_ID,
    INVALID_SEARCH_QUERY_ID,
    QueryWorkspace,
)
from app.interfaces.abstract import AbstractService
from app.interfaces.citation import CitationService
from app.interfaces.source import SourceService
from app.interfaces.theme import ThemeService
from app.mappers.abstract import AbstractAggregate
from app.mappers.citation import CitationAggregate
from app.mappers.source import SourceAggregate
from app.mappers.theme import ThemeAggregate

# *** fixtures

# ** fixture: source
@pytest.fixture
def source() -> SourceAggregate:
    '''
    Build a searchable source.

    :return: A source aggregate.
    :rtype: SourceAggregate
    '''

    # Return a source whose title matches the sample query.
    source = SourceAggregate(
        id='source-1',
        medium='pdf',
        year=2020,
        title='MLIR: A Compiler Infrastructure',
        overview_note='Operations are the unit.',
    )
    source.add_author('Lattner, C.')
    return source


# ** fixture: citation
@pytest.fixture
def citation() -> CitationAggregate:
    '''
    Build a searchable citation.

    :return: A citation aggregate.
    :rtype: CitationAggregate
    '''

    # Return a citation whose excerpt matches a different query.
    return CitationAggregate(
        id='citation-1',
        source_id='source-1',
        locator='4-4',
        excerpt='Dialects lower toward LLVM IR.',
        title='Lowering path',
    )


# ** fixture: theme
@pytest.fixture
def theme() -> ThemeAggregate:
    '''
    Build a searchable theme.

    :return: A theme aggregate.
    :rtype: ThemeAggregate
    '''

    # Return a theme whose synthesis mentions the sample query.
    return ThemeAggregate(
        id='theme-1',
        name='Universal IR',
        synthesized_description='MLIR unifies intermediate representations.',
    )


# ** fixture: abstract
@pytest.fixture
def abstract() -> AbstractAggregate:
    '''
    Build a searchable abstract.

    :return: An abstract aggregate.
    :rtype: AbstractAggregate
    '''

    # Return an abstract whose body mentions the sample query.
    return AbstractAggregate(
        id='abstract-1',
        name='IR brief',
        body='A short brief about MLIR dialects.',
    )


# ** fixture: dependencies
@pytest.fixture
def dependencies(source, citation, theme, abstract) -> dict:
    '''
    Build mocked workspace services for QueryWorkspace.

    :param source: The sample source.
    :type source: SourceAggregate
    :param citation: The sample citation.
    :type citation: CitationAggregate
    :param theme: The sample theme.
    :type theme: ThemeAggregate
    :param abstract: The sample abstract.
    :type abstract: AbstractAggregate
    :return: DomainEvent dependency map.
    :rtype: dict
    '''

    # Mock each project-scoped list collaborator.
    source_service = mock.Mock(spec=SourceService)
    citation_service = mock.Mock(spec=CitationService)
    theme_service = mock.Mock(spec=ThemeService)
    abstract_service = mock.Mock(spec=AbstractService)
    source_service.list.return_value = [source]
    citation_service.list.return_value = [citation]
    theme_service.list.return_value = [theme]
    abstract_service.list.return_value = [abstract]
    return {
        'source_service': source_service,
        'citation_service': citation_service,
        'theme_service': theme_service,
        'abstract_service': abstract_service,
    }

# *** tests

# ** test: test_query_workspace_groups_case_insensitive_hits
def test_query_workspace_groups_case_insensitive_hits(dependencies):
    '''
    QueryWorkspace returns typed hits grouped by kind with a limit.

    :param dependencies: The mocked service map.
    :type dependencies: dict
    '''

    # Search for a token that appears in source, theme, and abstract fields.
    result = DomainEvent.handle(
        QueryWorkspace,
        dependencies=dependencies,
        q='mlir',
    )

    # Hits are grouped and each row carries kind/id/title/snippet.
    assert result.limit == DEFAULT_SEARCH_LIMIT
    assert [hit.id for hit in result.sources] == ['source-1']
    assert result.sources[0].kind == SEARCH_KIND_SOURCE
    assert 'MLIR' in result.sources[0].title
    assert result.sources[0].snippet
    assert [hit.id for hit in result.themes] == ['theme-1']
    assert [hit.id for hit in result.abstracts] == ['abstract-1']
    assert result.citations == []


# ** test: test_query_workspace_accepts_cli_query_alias
def test_query_workspace_accepts_cli_query_alias(dependencies, citation):
    '''
    The CLI ``query`` alias searches the same way as HTTP ``q``.

    :param dependencies: The mocked service map.
    :type dependencies: dict
    :param citation: The sample citation.
    :type citation: CitationAggregate
    '''

    # Search with the CLI parameter name for a citation excerpt match.
    result = DomainEvent.handle(
        QueryWorkspace,
        dependencies=dependencies,
        query='llvm',
        limit='1',
    )

    # The citation group is populated and the string limit is accepted.
    assert result.limit == 1
    assert [hit.id for hit in result.citations] == [citation.id]
    assert result.sources == []


# ** test: test_query_workspace_rejects_blank_query
def test_query_workspace_rejects_blank_query(dependencies):
    '''
    A blank search query raises INVALID_SEARCH_QUERY.

    :param dependencies: The mocked service map.
    :type dependencies: dict
    '''

    # Execute with whitespace-only q.
    with pytest.raises(TiferetError) as exc_info:
        DomainEvent.handle(
            QueryWorkspace,
            dependencies=dependencies,
            q='   ',
        )

    # Assert the structured error without calling list collaborators.
    assert exc_info.value.error_code == INVALID_SEARCH_QUERY_ID
    dependencies['source_service'].list.assert_not_called()


# ** test: test_query_workspace_rejects_invalid_limit
def test_query_workspace_rejects_invalid_limit(dependencies):
    '''
    A non-positive limit raises INVALID_SEARCH_LIMIT.

    :param dependencies: The mocked service map.
    :type dependencies: dict
    '''

    # Execute with an invalid limit string.
    with pytest.raises(TiferetError) as exc_info:
        DomainEvent.handle(
            QueryWorkspace,
            dependencies=dependencies,
            q='mlir',
            limit='0',
        )

    # Assert the structured error.
    assert exc_info.value.error_code == INVALID_SEARCH_LIMIT_ID
