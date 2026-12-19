"""Lit Review Citation Domain Tests"""

# *** imports

# ** app
from app.mappers.citation import CitationAggregate

# *** tests

# ** test: test_new_citation_is_active_and_never_updated
def test_new_citation_is_active_and_never_updated():
    '''
    A newly captured citation is active and has no updated_at stamp.
    '''

    # Construct a default citation with no lifecycle overrides.
    citation = CitationAggregate(
        source_id='source-1',
        locator='4-4',
        excerpt='Operations are the unit.',
    )

    # Capture starts active; last-updated stays absent until a mutation.
    assert citation.is_active is True
    assert citation.updated_at is None
    assert isinstance(citation.created_at, int)

# ** test: test_deactivate_and_activate_flip_flag_and_stamp_updated_at
def test_deactivate_and_activate_flip_flag_and_stamp_updated_at():
    '''
    Deactivate and activate flip is_active and stamp unix updated_at.
    '''

    # Start from an active citation.
    citation = CitationAggregate(
        source_id='source-1',
        locator='4-4',
        excerpt='Operations are the unit.',
    )

    # Deactivate records inactive state and a unix last-updated stamp.
    assert citation.deactivate() is True
    assert citation.is_active is False
    assert isinstance(citation.updated_at, int)
    deactivated_at = citation.updated_at

    # Activate restores the citation and stamps a new last-updated time.
    assert citation.activate() is True
    assert citation.is_active is True
    assert isinstance(citation.updated_at, int)
    assert citation.updated_at >= deactivated_at

# ** test: test_deactivate_and_activate_are_idempotent
def test_deactivate_and_activate_are_idempotent():
    '''
    Repeating deactivate or activate does not restamp updated_at.
    '''

    # Deactivate once, then again.
    citation = CitationAggregate(
        source_id='source-1',
        locator='4-4',
        excerpt='Operations are the unit.',
    )
    citation.deactivate()
    stamped = citation.updated_at
    assert citation.deactivate() is False
    assert citation.is_active is False
    assert citation.updated_at == stamped

    # Activate once, then again.
    citation.activate()
    restamped = citation.updated_at
    assert citation.activate() is False
    assert citation.is_active is True
    assert citation.updated_at == restamped

# ** test: test_legacy_missing_lifecycle_fields_default_active
def test_legacy_missing_lifecycle_fields_default_active():
    '''
    A stored row without is_active or updated_at reads as active and never updated.
    '''

    # Validate a legacy payload that predates the lifecycle fields.
    citation = CitationAggregate.model_validate({
        'source_id': 'source-1',
        'locator': '4-4',
        'excerpt': 'Operations are the unit.',
        'created_at': 1700000000,
        'updated_at': 0,
    })

    # Missing flag is active; stored 0 updated_at is absent.
    assert citation.is_active is True
    assert citation.updated_at is None
