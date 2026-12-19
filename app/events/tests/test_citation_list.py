"""Lit Review Citation List Theme-Count Filter Tests"""

# *** imports

# ** infra
import pytest
from unittest import mock

# ** app
from tiferet import DomainEvent
from tiferet.assets import TiferetError

from app.events.citation import (
    INVALID_THEME_COUNT_FILTER_ID,
    ListCitationsForSource,
)
from app.interfaces.citation import CitationService
from app.interfaces.linkage import LinkageService
from app.mappers.citation import CitationAggregate
from app.mappers.linkage import LinkageAggregate

# *** fixtures

# ** fixture: citations
@pytest.fixture
def citations() -> list:
    '''
    Build three citations with distinct ids.

    :return: Citation aggregates.
    :rtype: list
    '''

    # Return unlinked, singly linked, and doubly linked candidates.
    return [
        CitationAggregate(
            id='unlinked',
            source_id='source-1',
            locator='1-1',
            excerpt='Unlinked excerpt.',
        ),
        CitationAggregate(
            id='one-theme',
            source_id='source-1',
            locator='2-2',
            excerpt='One theme excerpt.',
        ),
        CitationAggregate(
            id='two-themes',
            source_id='source-2',
            locator='3-3',
            excerpt='Two themes excerpt.',
        ),
    ]


# ** fixture: linkages
@pytest.fixture
def linkages() -> list:
    '''
    Build active and retired linkages for the sample citations.

    :return: Linkage aggregates.
    :rtype: list
    '''

    # one-theme has one active link; two-themes has two active and one retired.
    return [
        LinkageAggregate(citation_id='one-theme', theme_id='theme-a'),
        LinkageAggregate(citation_id='two-themes', theme_id='theme-a'),
        LinkageAggregate(citation_id='two-themes', theme_id='theme-b'),
        LinkageAggregate(
            citation_id='two-themes',
            theme_id='theme-c',
            retired_at=1700000000,
        ),
    ]


# ** fixture: dependencies
@pytest.fixture
def dependencies(citations, linkages) -> dict:
    '''
    Build mocked citation and linkage services.

    :param citations: The sample citations.
    :type citations: list
    :param linkages: The sample linkages.
    :type linkages: list
    :return: DomainEvent dependency map.
    :rtype: dict
    '''

    # Mock list collaborators used by ListCitationsForSource.
    citation_service = mock.Mock(spec=CitationService)
    linkage_service = mock.Mock(spec=LinkageService)
    citation_service.list.return_value = list(citations)
    linkage_service.list.return_value = list(linkages)
    return {
        'citation_service': citation_service,
        'linkage_service': linkage_service,
    }

# *** tests

# ** test: test_list_citations_default_skips_linkage_lookup
def test_list_citations_default_skips_linkage_lookup(dependencies, citations):
    '''
    With no theme-count filters, list behavior is unchanged and cheap.

    :param dependencies: The mocked service map.
    :type dependencies: dict
    :param citations: The sample citations.
    :type citations: list
    '''

    # List without theme-count filters.
    result = DomainEvent.handle(
        ListCitationsForSource,
        dependencies=dependencies,
    )

    # Every active citation is returned and linkages are not consulted.
    assert result == citations
    dependencies['linkage_service'].list.assert_not_called()

# ** test: test_list_citations_default_excludes_inactive
def test_list_citations_default_excludes_inactive(dependencies, citations):
    '''
    Default list hides deactivated citations; include_inactive returns them.

    :param dependencies: The mocked service map.
    :type dependencies: dict
    :param citations: The sample citations.
    :type citations: list
    '''

    # Deactivate one stored citation.
    citations[0].deactivate()

    # Default list drops the inactive row.
    default_result = DomainEvent.handle(
        ListCitationsForSource,
        dependencies=dependencies,
    )
    assert [citation.id for citation in default_result] == ['one-theme', 'two-themes']

    # include_inactive returns the inactive row, still marked is_active=False.
    inclusive = DomainEvent.handle(
        ListCitationsForSource,
        dependencies=dependencies,
        include_inactive=True,
    )
    assert [citation.id for citation in inclusive] == [
        'unlinked',
        'one-theme',
        'two-themes',
    ]
    assert inclusive[0].is_active is False
    assert inclusive[1].is_active is True


# ** test: test_list_citations_theme_count_eq_zero_is_unlinked
def test_list_citations_theme_count_eq_zero_is_unlinked(dependencies):
    '''
    theme_count_eq=0 returns citations with no active theme linkages.

    :param dependencies: The mocked service map.
    :type dependencies: dict
    '''

    # Filter to unlinked citations.
    result = DomainEvent.handle(
        ListCitationsForSource,
        dependencies=dependencies,
        theme_count_eq=0,
    )

    # Only the citation with no active themes remains.
    assert [citation.id for citation in result] == ['unlinked']


# ** test: test_list_citations_theme_count_range_and_source_filter
def test_list_citations_theme_count_range_and_source_filter(dependencies):
    '''
    Theme-count predicates combine, and source_id still filters first.

    :param dependencies: The mocked service map.
    :type dependencies: dict
    '''

    # Restrict to source-1 and require at least one active theme.
    dependencies['citation_service'].list.return_value = [
        citation
        for citation in dependencies['citation_service'].list.return_value
        if citation.source_id == 'source-1'
    ]
    result = DomainEvent.handle(
        ListCitationsForSource,
        dependencies=dependencies,
        source_id='source-1',
        theme_count_gte=1,
        theme_count_lte=1,
    )

    # source_id is forwarded and the range keeps the singly linked row.
    dependencies['citation_service'].list.assert_called_once_with(
        source_id='source-1',
    )
    assert [citation.id for citation in result] == ['one-theme']


# ** test: test_list_citations_theme_count_gt_ignores_retired
def test_list_citations_theme_count_gt_ignores_retired(dependencies):
    '''
    Retired linkages do not count toward theme_count filters.

    :param dependencies: The mocked service map.
    :type dependencies: dict
    '''

    # two-themes has two active themes despite a retired third linkage.
    result = DomainEvent.handle(
        ListCitationsForSource,
        dependencies=dependencies,
        theme_count_gt='1',
    )

    # Only the doubly linked citation matches.
    assert [citation.id for citation in result] == ['two-themes']


# ** test: test_list_citations_rejects_invalid_theme_count_filter
def test_list_citations_rejects_invalid_theme_count_filter(dependencies):
    '''
    A negative theme-count filter raises INVALID_THEME_COUNT_FILTER.

    :param dependencies: The mocked service map.
    :type dependencies: dict
    '''

    # Execute with an invalid filter value.
    with pytest.raises(TiferetError) as exc_info:
        DomainEvent.handle(
            ListCitationsForSource,
            dependencies=dependencies,
            theme_count_eq=-1,
        )

    # Assert the structured error before listing citations.
    assert exc_info.value.error_code == INVALID_THEME_COUNT_FILTER_ID
    dependencies['citation_service'].list.assert_not_called()
