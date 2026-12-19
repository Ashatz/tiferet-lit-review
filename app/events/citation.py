"""Lit Review Citation Events"""

# *** imports

# ** core
from collections import defaultdict
from typing import Callable, Dict, List, Optional, Set

# ** app
from tiferet import DomainEvent
from tiferet.assets.error import COMMAND_PARAMETER_REQUIRED_ID

from ..domain.activity import (
    CITATION_ACTIVATED_ACTION,
    CITATION_ADDED_ACTION,
    CITATION_DEACTIVATED_ACTION,
    CITATION_SUBJECT_TYPE,
    CITATION_UPDATED_ACTION,
)
from ..domain.citation import (
    ALLOWED_CITATION_TYPES,
    CITATION_TYPE_DEFAULT,
    CITATION_TYPE_LINK,
    parse_citation_link_pointer,
)
from ..domain.source import is_valid_locator
from ..interfaces.activity import ActivityService
from ..interfaces.citation import CitationService
from ..interfaces.linkage import LinkageService
from ..interfaces.project import ProjectService
from ..interfaces.source import SourceService
from ..mappers.activity import ActivityAggregate
from ..mappers.citation import CitationAggregate
from ..mappers.source import SourceAggregate
from .activity import record_activity
from .source import SOURCE_NOT_FOUND_ID

# *** constants

# ** constant: citation_not_found_id
CITATION_NOT_FOUND_ID = 'CITATION_NOT_FOUND'

# ** constant: invalid_locator_id
INVALID_LOCATOR_ID = 'INVALID_LOCATOR'

# ** constant: citation_link_origin_not_found_id
CITATION_LINK_ORIGIN_NOT_FOUND_ID = 'CITATION_LINK_ORIGIN_NOT_FOUND'

# ** constant: invalid_citation_type_id
INVALID_CITATION_TYPE_ID = 'INVALID_CITATION_TYPE'

# ** constant: invalid_citation_link_pointer_id
INVALID_CITATION_LINK_POINTER_ID = 'INVALID_CITATION_LINK_POINTER'

# ** constant: citation_link_immutable_id
CITATION_LINK_IMMUTABLE_ID = 'CITATION_LINK_IMMUTABLE'

# ** constant: invalid_theme_count_filter_id
INVALID_THEME_COUNT_FILTER_ID = 'INVALID_THEME_COUNT_FILTER'

# *** functions

# ** function: normalize_citation_type
def normalize_citation_type(citation_type: Optional[str] = None) -> str:
    '''
    Coerce a missing or blank citation type to default.

    :param citation_type: The requested citation type, if any.
    :type citation_type: Optional[str]
    :return: ``default`` or the stripped requested type.
    :rtype: str
    '''

    # Omit or blank type keeps today's default capture shape.
    if citation_type is None or not str(citation_type).strip():
        return CITATION_TYPE_DEFAULT

    # Return the caller-supplied type for later allow-list checking.
    return str(citation_type).strip()

# ** function: load_origin_citation
def load_origin_citation(
        event: DomainEvent,
        pointer: str,
        project_service: Optional[ProjectService],
        get_project_dependency: Optional[Callable],
    ) -> CitationAggregate:
    '''
    Load the origin default citation named by a live pointer.

    :param event: The calling event, used to raise structured errors.
    :type event: DomainEvent
    :param pointer: The stored ``project_id:citation_id`` excerpt.
    :type pointer: str
    :param project_service: The catalog project service.
    :type project_service: Optional[ProjectService]
    :param get_project_dependency: Factory for a project-scoped get_dependency.
    :type get_project_dependency: Optional[Callable]
    :return: The origin citation aggregate.
    :rtype: CitationAggregate
    '''

    # Reject a malformed pointer before opening any origin store.
    try:
        origin_project_id, origin_citation_id = parse_citation_link_pointer(pointer)
    except ValueError:
        event.raise_error(
            INVALID_CITATION_LINK_POINTER_ID,
            message=(
                'A link citation excerpt must be exactly '
                f'project_id:citation_id; got {pointer!r}.'
            ),
            excerpt=pointer,
        )

    # Origin resolve requires the catalog and a project-scoped store getter.
    event.verify(
        project_service is not None and get_project_dependency is not None,
        CITATION_LINK_ORIGIN_NOT_FOUND_ID,
        message=f'Citation link origin not found: {pointer}.',
        pointer=pointer,
    )

    # Origin project must exist in the catalog.
    project = project_service.get(origin_project_id)
    event.verify(
        project is not None,
        CITATION_LINK_ORIGIN_NOT_FOUND_ID,
        message=f'Citation link origin not found: {pointer}.',
        pointer=pointer,
        origin_project_id=origin_project_id,
    )

    # Load the origin citation from that project's store.
    origin_getter = get_project_dependency(project.id, project.h5_file)
    origin_citation_service = origin_getter('citation_service')
    origin = origin_citation_service.get(origin_citation_id)
    event.verify(
        origin is not None and origin.type == CITATION_TYPE_DEFAULT,
        CITATION_LINK_ORIGIN_NOT_FOUND_ID,
        message=f'Citation link origin not found: {pointer}.',
        pointer=pointer,
        origin_project_id=origin_project_id,
        origin_citation_id=origin_citation_id,
    )

    # Return the verified default origin citation.
    return origin

# ** function: citation_for_read
def citation_for_read(
        event: DomainEvent,
        citation: CitationAggregate,
        project_service: Optional[ProjectService] = None,
        get_project_dependency: Optional[Callable] = None,
    ) -> CitationAggregate:
    '''
    Return a display citation with origin excerpt/locator overlaid for links.

    The overlay is not persisted. Local title and context_note stay local.

    :param event: The calling event, used to raise structured errors.
    :type event: DomainEvent
    :param citation: The stored local citation.
    :type citation: CitationAggregate
    :param project_service: The catalog project service.
    :type project_service: Optional[ProjectService]
    :param get_project_dependency: Factory for a project-scoped get_dependency.
    :type get_project_dependency: Optional[Callable]
    :return: The stored citation, or an unsaved origin-resolved copy.
    :rtype: CitationAggregate
    '''

    # Default citations already carry local evidence text.
    if not citation.is_link:
        return citation

    # Overlay origin excerpt and locator without writing them onto the local row.
    origin = load_origin_citation(
        event,
        citation.excerpt,
        project_service,
        get_project_dependency,
    )

    # Origin passage is default-shaped evidence; callers restore type for show.
    return CitationAggregate(
        id=citation.id,
        source_id=origin.source_id,
        locator=origin.locator,
        excerpt=origin.excerpt,
        context_note=citation.context_note,
        title=citation.title,
        type=CITATION_TYPE_DEFAULT,
        created_at=citation.created_at,
        updated_at=citation.updated_at,
        is_active=citation.is_active,
    )

# ** function: source_for_read
def source_for_read(
        event: DomainEvent,
        citation: CitationAggregate,
        source_service: SourceService,
        project_service: Optional[ProjectService] = None,
        get_project_dependency: Optional[Callable] = None,
    ) -> SourceAggregate:
    '''
    Resolve the Source used to render or display a citation.

    :param event: The calling event, used to raise structured errors.
    :type event: DomainEvent
    :param citation: The stored local citation.
    :type citation: CitationAggregate
    :param source_service: The current project's source service.
    :type source_service: SourceService
    :param project_service: The catalog project service.
    :type project_service: Optional[ProjectService]
    :param get_project_dependency: Factory for a project-scoped get_dependency.
    :type get_project_dependency: Optional[Callable]
    :return: The local source, or the origin source for a link citation.
    :rtype: SourceAggregate
    '''

    # Default citations resolve Source in the current project store.
    if not citation.is_link:
        source = source_service.get(citation.source_id)
        event.verify(
            source is not None,
            SOURCE_NOT_FOUND_ID,
            message=f'Source not found: {citation.source_id}.',
            id=citation.source_id,
        )
        return source

    # Link citations follow the pointer to the origin project's Source.
    origin = load_origin_citation(
        event,
        citation.excerpt,
        project_service,
        get_project_dependency,
    )
    origin_project_id, _ = parse_citation_link_pointer(citation.excerpt)
    project = project_service.get(origin_project_id)
    origin_getter = get_project_dependency(project.id, project.h5_file)
    origin_source_service = origin_getter('source_service')
    source = origin_source_service.get(origin.source_id)
    event.verify(
        source is not None,
        CITATION_LINK_ORIGIN_NOT_FOUND_ID,
        message=f'Citation link origin not found: {citation.excerpt}.',
        pointer=citation.excerpt,
        origin_source_id=origin.source_id,
    )

    # Return the origin bibliographic record.
    return source

# *** events

# ** event: citation_event
class CitationEvent(DomainEvent):
    '''
    Base event providing the shared CitationService dependency.
    '''

    # * attribute: citation_service
    citation_service: CitationService

    # * init
    def __init__(self, citation_service: CitationService) -> None:
        '''
        Initialize the CitationEvent.

        :param citation_service: The citation service dependency.
        :type citation_service: CitationService
        '''

        # Set the citation service dependency.
        self.citation_service = citation_service

# ** event: add_citation
class AddCitation(CitationEvent):
    '''
    Add a new Citation, verifying its parent source and locator shape.
    '''

    # * attribute: source_service
    source_service: SourceService

    # * attribute: activity_service
    activity_service: ActivityService

    # * init
    def __init__(self,
            citation_service: CitationService,
            source_service: SourceService,
            activity_service: ActivityService,
        ) -> None:
        '''
        Initialize the AddCitation event.

        :param citation_service: The citation service dependency.
        :type citation_service: CitationService
        :param source_service: The source service dependency, used to verify
            the parent source and resolve its locator convention.
        :type source_service: SourceService
        :param activity_service: The activity service dependency.
        :type activity_service: ActivityService
        '''

        # Initialize the shared citation service dependency.
        super().__init__(citation_service)

        # Set the source service dependency.
        self.source_service = source_service

        # Set the activity service dependency.
        self.activity_service = activity_service

    # * method: execute
    @DomainEvent.parameters_required(['excerpt'])
    def execute(self,
            excerpt: str,
            source_id: Optional[str] = None,
            locator: Optional[str] = None,
            context_note: Optional[str] = None,
            title: Optional[str] = None,
            type: Optional[str] = None,
            project_service: Optional[ProjectService] = None,
            get_project_dependency: Optional[Callable] = None,
            **kwargs,
        ) -> CitationAggregate:
        '''
        Add a new citation.

        :param excerpt: Evidence text, or a live ``project_id:citation_id`` pointer.
        :type excerpt: str
        :param source_id: The local source identifier; required for default type.
        :type source_id: Optional[str]
        :param locator: The local locator; required for default type.
        :type locator: Optional[str]
        :param context_note: An optional surrounding-context note.
        :type context_note: Optional[str]
        :param title: An optional researcher-authored label for this citation.
        :type title: Optional[str]
        :param type: Citation type; omit or ``default`` keeps local capture.
        :type type: Optional[str]
        :param project_service: The catalog project service, used for link origins.
        :type project_service: Optional[ProjectService]
        :param get_project_dependency: Factory for a project-scoped get_dependency.
        :type get_project_dependency: Optional[Callable]
        :param kwargs: Additional keyword arguments.
        :type kwargs: dict
        :return: The created citation aggregate.
        :rtype: CitationAggregate
        '''

        # Classify the capture shape; unknown types are rejected before save.
        citation_type = normalize_citation_type(type)
        self.verify(
            citation_type in ALLOWED_CITATION_TYPES,
            INVALID_CITATION_TYPE_ID,
            message=(
                f'Unknown citation type {citation_type!r}; '
                f'allowed values are {ALLOWED_CITATION_TYPES}.'
            ),
            type=citation_type,
        )

        # A link citation stores a live pointer and does not require local source.
        if citation_type == CITATION_TYPE_LINK:
            load_origin_citation(
                self,
                excerpt,
                project_service,
                get_project_dependency,
            )
            new_citation = CitationAggregate(
                excerpt=excerpt,
                context_note=context_note,
                title=title,
                type=CITATION_TYPE_LINK,
            )
            self.citation_service.save(new_citation)
            record_activity(self.activity_service, ActivityAggregate(
                action=CITATION_ADDED_ACTION,
                subject_type=CITATION_SUBJECT_TYPE,
                subject_id=new_citation.id,
                changed_fields=['type'],
            ))
            return new_citation

        # Default capture still requires a local source, locator, and excerpt.
        self.verify(
            isinstance(source_id, str) and bool(source_id.strip()),
            COMMAND_PARAMETER_REQUIRED_ID,
            message='The required parameter source_id is missing.',
            parameter='source_id',
        )
        self.verify(
            isinstance(locator, str) and bool(locator.strip()),
            COMMAND_PARAMETER_REQUIRED_ID,
            message='The required parameter locator is missing.',
            parameter='locator',
        )

        # Verify the parent source exists.
        source = self.source_service.get(source_id)
        self.verify(
            source is not None,
            SOURCE_NOT_FOUND_ID,
            message=f'Source not found: {source_id}.',
            id=source_id,
        )

        # Verify the locator shape matches the source's locator convention.
        self.verify(
            is_valid_locator(source.locator_convention, locator),
            INVALID_LOCATOR_ID,
            message=f'Invalid locator {locator!r} for convention {source.locator_convention!r}.',
            locator=locator,
            locator_convention=source.locator_convention,
        )

        # Create and save the citation aggregate; the Citation title
        # validator normalizes blank input and rejects an overlong title.
        new_citation = CitationAggregate(
            source_id=source_id,
            locator=locator,
            excerpt=excerpt,
            context_note=context_note,
            title=title,
            type=CITATION_TYPE_DEFAULT,
        )
        self.citation_service.save(new_citation)

        # Best-effort: record the creation; excerpt/context_note/title values
        # are never carried onto the activity entry, only the field names.
        record_activity(self.activity_service, ActivityAggregate(
            action=CITATION_ADDED_ACTION,
            subject_type=CITATION_SUBJECT_TYPE,
            subject_id=new_citation.id,
        ))

        # Return the newly created citation.
        return new_citation

# ** event: get_citation
class GetCitation(CitationEvent):
    '''
    Retrieve a Citation by its ID.
    '''

    # * method: execute
    @DomainEvent.parameters_required(['id'])
    def execute(self, id: str, **kwargs) -> CitationAggregate:
        '''
        Retrieve a citation by ID.

        :param id: The citation identifier.
        :type id: str
        :param kwargs: Additional keyword arguments.
        :type kwargs: dict
        :return: The citation aggregate.
        :rtype: CitationAggregate
        '''

        # Retrieve the citation from the service.
        citation = self.citation_service.get(id)

        # Verify the citation exists.
        self.verify(
            citation is not None,
            CITATION_NOT_FOUND_ID,
            message=f'Citation not found: {id}.',
            id=id,
        )

        # Return the citation.
        return citation

# ** event: show_citation
class ShowCitation(CitationEvent):
    '''
    Display a Citation, resolving a link's origin excerpt, locator, and source.
    '''

    # * method: execute
    @DomainEvent.parameters_required(['id'])
    def execute(self,
            id: str,
            project_service: Optional[ProjectService] = None,
            get_project_dependency: Optional[Callable] = None,
            **kwargs,
        ) -> CitationAggregate:
        '''
        Show a citation, overlaying origin evidence for a link without saving.

        :param id: The citation identifier.
        :type id: str
        :param project_service: The catalog project service.
        :type project_service: Optional[ProjectService]
        :param get_project_dependency: Factory for a project-scoped get_dependency.
        :type get_project_dependency: Optional[Callable]
        :param kwargs: Additional keyword arguments.
        :type kwargs: dict
        :return: The stored citation, or an unsaved origin-resolved copy.
        :rtype: CitationAggregate
        '''

        # Retrieve the citation and verify it exists.
        citation = self.citation_service.get(id)
        self.verify(
            citation is not None,
            CITATION_NOT_FOUND_ID,
            message=f'Citation not found: {id}.',
            id=id,
        )

        # Overlay origin excerpt and locator for display; do not persist them.
        display = citation_for_read(
            self,
            citation,
            project_service,
            get_project_dependency,
        )
        if not citation.is_link:
            return display

        # Restore type=link so show reports the stored capture shape.
        return CitationAggregate.model_construct(
            id=display.id,
            source_id=display.source_id,
            locator=display.locator,
            excerpt=display.excerpt,
            context_note=display.context_note,
            title=display.title,
            type=CITATION_TYPE_LINK,
            created_at=display.created_at,
            updated_at=display.updated_at,
            is_active=display.is_active,
        )

# ** event: list_citations_for_source
class ListCitationsForSource(CitationEvent):
    '''
    List citations, optionally filtered by source and theme linkage count.
    '''

    # * attribute: linkage_service
    linkage_service: LinkageService

    # * init
    def __init__(self,
            citation_service: CitationService,
            linkage_service: LinkageService,
        ) -> None:
        '''
        Initialize the ListCitationsForSource event.

        :param citation_service: The citation service dependency.
        :type citation_service: CitationService
        :param linkage_service: The linkage service used for theme-count filters.
        :type linkage_service: LinkageService
        '''

        # Initialize the shared citation service dependency.
        super().__init__(citation_service)

        # Theme-count filters read active linkages without touching Theme.
        self.linkage_service = linkage_service

    # * method: execute
    def execute(self,
            source_id: Optional[str] = None,
            theme_count_eq: Optional[object] = None,
            theme_count_gt: Optional[object] = None,
            theme_count_gte: Optional[object] = None,
            theme_count_lt: Optional[object] = None,
            theme_count_lte: Optional[object] = None,
            include_inactive: object = False,
            **kwargs,
        ) -> List[CitationAggregate]:
        '''
        List citations, optionally filtered by source_id and theme counts.

        List stays metadata-light: stored rows including type and pointer
        excerpt, without resolving origin stores. Theme counts are the number
        of distinct themes with an active linkage to each citation. Default
        list returns active citations only; pass include_inactive=True to
        also return deactivated citations, each still marked with is_active.

        :param source_id: Optional source identifier to filter citations by.
        :type source_id: Optional[str]
        :param theme_count_eq: Keep citations with exactly this active theme count.
        :type theme_count_eq: Optional[object]
        :param theme_count_gt: Keep citations with active theme count greater than this.
        :type theme_count_gt: Optional[object]
        :param theme_count_gte: Keep citations with active theme count at least this.
        :type theme_count_gte: Optional[object]
        :param theme_count_lt: Keep citations with active theme count less than this.
        :type theme_count_lt: Optional[object]
        :param theme_count_lte: Keep citations with active theme count at most this.
        :type theme_count_lte: Optional[object]
        :param include_inactive: When True, also return deactivated citations.
        :type include_inactive: object
        :param kwargs: Additional keyword arguments.
        :type kwargs: dict
        :return: The matching citations, in insertion order.
        :rtype: List[CitationAggregate]
        '''

        # Parse optional theme-count predicates before touching the store.
        filters = _parse_theme_count_filters(
            self,
            theme_count_eq=theme_count_eq,
            theme_count_gt=theme_count_gt,
            theme_count_gte=theme_count_gte,
            theme_count_lt=theme_count_lt,
            theme_count_lte=theme_count_lte,
        )

        # Apply the optional source_id filter; omit it to list every local row.
        if source_id is not None:
            citations = self.citation_service.list(source_id=source_id)
        else:
            citations = self.citation_service.list()

        # Default list is active-only, matching retired linkages on theme show.
        if not _is_truthy_flag(include_inactive):
            citations = [citation for citation in citations if citation.is_active]

        # With no theme-count filters, return the active (or inclusive) set.
        if not filters:
            return citations

        # Count distinct active themes per citation from the linkage table.
        theme_counts = _active_theme_counts(self.linkage_service)
        return [
            citation for citation in citations
            if _matches_theme_count_filters(
                theme_counts.get(citation.id, 0),
                filters,
            )
        ]


# ** function: _is_truthy_flag
def _is_truthy_flag(value: object) -> bool:
    '''
    Whether a CLI or HTTP flag should be treated as true.

    :param value: The raw flag value.
    :type value: object
    :return: True for boolean True and common truthy strings.
    :rtype: bool
    '''

    # Native bools from CLI type: bool pass through.
    if isinstance(value, bool):
        return value

    # Query strings arrive as text.
    if isinstance(value, str):
        return value.strip().lower() in ('1', 'true', 'yes', 'on')

    # Absent or other values stay false.
    return False


# ** function: _parse_non_negative_int_filter
def _parse_non_negative_int_filter(event: DomainEvent,
        name: str,
        value: Optional[object],
    ) -> Optional[int]:
    '''
    Parse an optional non-negative integer filter value.

    :param event: The calling event used to raise structured errors.
    :type event: DomainEvent
    :param name: The filter parameter name for error messages.
    :type name: str
    :param value: The raw filter value from CLI or HTTP.
    :type value: Optional[object]
    :return: The parsed integer, or None when the filter is absent.
    :rtype: Optional[int]
    '''

    # Absent or blank query values leave the filter unset.
    if value is None or (isinstance(value, str) and not value.strip()):
        return None

    # Bool is an int subclass; reject it before numeric coercion.
    event.verify(
        not isinstance(value, bool),
        INVALID_THEME_COUNT_FILTER_ID,
        message=(
            f'{name} must be a non-negative integer; received {value!r}.'
        ),
        name=name,
        value=value,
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
            INVALID_THEME_COUNT_FILTER_ID,
            message=(
                f'{name} must be a non-negative integer; received {value!r}.'
            ),
            name=name,
            value=value,
        )
        return None

    # Negative counts are not meaningful for theme linkage cardinality.
    event.verify(
        parsed >= 0,
        INVALID_THEME_COUNT_FILTER_ID,
        message=(
            f'{name} must be a non-negative integer; received {value!r}.'
        ),
        name=name,
        value=value,
    )
    return parsed


# ** function: _parse_theme_count_filters
def _parse_theme_count_filters(event: DomainEvent,
        theme_count_eq: Optional[object] = None,
        theme_count_gt: Optional[object] = None,
        theme_count_gte: Optional[object] = None,
        theme_count_lt: Optional[object] = None,
        theme_count_lte: Optional[object] = None,
    ) -> Dict[str, int]:
    '''
    Parse the optional theme-count filter kwargs into a name→int map.

    :param event: The calling event used to raise structured errors.
    :type event: DomainEvent
    :param theme_count_eq: Exact active theme count filter.
    :type theme_count_eq: Optional[object]
    :param theme_count_gt: Greater-than active theme count filter.
    :type theme_count_gt: Optional[object]
    :param theme_count_gte: Greater-or-equal active theme count filter.
    :type theme_count_gte: Optional[object]
    :param theme_count_lt: Less-than active theme count filter.
    :type theme_count_lt: Optional[object]
    :param theme_count_lte: Less-or-equal active theme count filter.
    :type theme_count_lte: Optional[object]
    :return: Only the filters that were supplied, keyed by parameter name.
    :rtype: Dict[str, int]
    '''

    # Parse each filter independently; invalid values raise immediately.
    candidates = {
        'theme_count_eq': theme_count_eq,
        'theme_count_gt': theme_count_gt,
        'theme_count_gte': theme_count_gte,
        'theme_count_lt': theme_count_lt,
        'theme_count_lte': theme_count_lte,
    }
    filters: Dict[str, int] = {}
    for name, raw in candidates.items():
        parsed = _parse_non_negative_int_filter(event, name, raw)
        if parsed is not None:
            filters[name] = parsed
    return filters


# ** function: _active_theme_counts
def _active_theme_counts(linkage_service: LinkageService) -> Dict[str, int]:
    '''
    Count distinct active themes linked to each citation.

    :param linkage_service: The linkage service for the current project.
    :type linkage_service: LinkageService
    :return: Map of citation id to active theme count.
    :rtype: Dict[str, int]
    '''

    # Collect unique active theme ids per citation without loading Theme rows.
    themes_by_citation: Dict[str, Set[str]] = defaultdict(set)
    for linkage in linkage_service.list():
        if not linkage.is_active():
            continue
        themes_by_citation[linkage.citation_id].add(linkage.theme_id)
    return {
        citation_id: len(theme_ids)
        for citation_id, theme_ids in themes_by_citation.items()
    }


# ** function: _matches_theme_count_filters
def _matches_theme_count_filters(count: int, filters: Dict[str, int]) -> bool:
    '''
    Whether a theme count satisfies every supplied predicate.

    :param count: The citation's active theme count.
    :type count: int
    :param filters: Parsed theme-count predicates.
    :type filters: Dict[str, int]
    :return: True when every filter matches.
    :rtype: bool
    '''

    # Combine predicates as a conjunction so ranges work.
    if 'theme_count_eq' in filters and count != filters['theme_count_eq']:
        return False
    if 'theme_count_gt' in filters and not count > filters['theme_count_gt']:
        return False
    if 'theme_count_gte' in filters and not count >= filters['theme_count_gte']:
        return False
    if 'theme_count_lt' in filters and not count < filters['theme_count_lt']:
        return False
    if 'theme_count_lte' in filters and not count <= filters['theme_count_lte']:
        return False
    return True

# ** event: update_citation
class UpdateCitation(CitationEvent):
    '''
    Update mutable fields on an existing Citation.
    '''

    # * attribute: source_service
    source_service: SourceService

    # * attribute: activity_service
    activity_service: ActivityService

    # * init
    def __init__(self,
            citation_service: CitationService,
            source_service: SourceService,
            activity_service: ActivityService,
        ) -> None:
        '''
        Initialize the UpdateCitation event.

        :param citation_service: The citation service dependency.
        :type citation_service: CitationService
        :param source_service: The source service dependency, used to
            re-validate locator shape against the parent source.
        :type source_service: SourceService
        :param activity_service: The activity service dependency.
        :type activity_service: ActivityService
        '''

        # Initialize the shared citation service dependency.
        super().__init__(citation_service)

        # Set the source service dependency.
        self.source_service = source_service

        # Set the activity service dependency.
        self.activity_service = activity_service

    # * method: execute
    @DomainEvent.parameters_required(['id'])
    def execute(self,
            id: str,
            locator: Optional[str] = None,
            excerpt: Optional[str] = None,
            context_note: Optional[str] = None,
            title: Optional[str] = None,
            clear_title: bool = False,
            **kwargs,
        ) -> CitationAggregate:
        '''
        Update an existing citation.

        :param id: The citation identifier.
        :type id: str
        :param locator: The updated locator, if provided.
        :type locator: Optional[str]
        :param excerpt: The updated excerpt, if provided.
        :type excerpt: Optional[str]
        :param context_note: The updated context note, if provided.
        :type context_note: Optional[str]
        :param title: The updated title, if provided.
        :type title: Optional[str]
        :param clear_title: When True, clear the title regardless of `title`.
        :type clear_title: bool
        :param kwargs: Additional keyword arguments.
        :type kwargs: dict
        :return: The updated citation aggregate.
        :rtype: CitationAggregate
        '''

        # Retrieve the citation and verify it exists.
        citation = self.citation_service.get(id)
        self.verify(
            citation is not None,
            CITATION_NOT_FOUND_ID,
            message=f'Citation not found: {id}.',
            id=id,
        )

        # A link may change title/context_note, but not type or the pointer.
        if citation.is_link:
            self.verify(
                locator is None and excerpt is None,
                CITATION_LINK_IMMUTABLE_ID,
                message=(
                    'A link citation cannot retarget its pointer or change '
                    f'type in this slice: {id}.'
                ),
                id=id,
            )

        # Re-validate locator shape against the parent source when changing it.
        if locator is not None:
            source = self.source_service.get(citation.source_id)
            self.verify(
                source is not None,
                SOURCE_NOT_FOUND_ID,
                message=f'Source not found: {citation.source_id}.',
                id=citation.source_id,
            )
            self.verify(
                is_valid_locator(source.locator_convention, locator),
                INVALID_LOCATOR_ID,
                message=(
                    f'Invalid locator {locator!r} for convention '
                    f'{source.locator_convention!r}.'
                ),
                locator=locator,
                locator_convention=source.locator_convention,
            )
            citation.update_locator(locator)

        # Apply optional excerpt and context-note mutations.
        if excerpt is not None:
            citation.update_excerpt(excerpt)
        if context_note is not None:
            citation.update_context_note(context_note=context_note)

        # An explicit clear takes priority over a same-call title replacement;
        # omitting both leaves the existing title untouched.
        if clear_title:
            citation.update_title(clear=True)
        elif title is not None:
            citation.update_title(title=title)

        # Persist the updated citation via id-upsert save.
        self.citation_service.save(citation)

        # Record only the field names this call actually touched; an update
        # call that touched nothing is a no-op and records nothing.
        changed_fields = []
        if locator is not None:
            changed_fields.append('locator')
        if excerpt is not None:
            changed_fields.append('excerpt')
        if context_note is not None:
            changed_fields.append('context_note')
        if clear_title or title is not None:
            changed_fields.append('title')
        if changed_fields:
            changed_fields.append('updated_at')
            record_activity(self.activity_service, ActivityAggregate(
                action=CITATION_UPDATED_ACTION,
                subject_type=CITATION_SUBJECT_TYPE,
                subject_id=citation.id,
                changed_fields=changed_fields,
            ))

        # Return the updated citation.
        return citation

# ** event: deactivate_citation
class DeactivateCitation(CitationEvent):
    '''
    Deactivate a Citation without deleting it.

    Deactivation is state, not deletion: an inactive citation stays readable
    by id and can be activated again. Idempotent: deactivating an already
    inactive citation neither restamps updated_at nor raises.
    '''

    # * attribute: activity_service
    activity_service: ActivityService

    # * init
    def __init__(self,
            citation_service: CitationService,
            activity_service: ActivityService,
        ) -> None:
        '''
        Initialize the DeactivateCitation event.

        :param citation_service: The citation service dependency.
        :type citation_service: CitationService
        :param activity_service: The activity service dependency.
        :type activity_service: ActivityService
        '''

        # Initialize the shared citation service dependency.
        super().__init__(citation_service)

        # Set the activity service dependency.
        self.activity_service = activity_service

    # * method: execute
    @DomainEvent.parameters_required(['id'])
    def execute(self, id: str, **kwargs) -> CitationAggregate:
        '''
        Deactivate a citation by ID.

        :param id: The citation identifier.
        :type id: str
        :param kwargs: Additional keyword arguments.
        :type kwargs: dict
        :return: The citation after deactivation (unchanged if already inactive).
        :rtype: CitationAggregate
        '''

        # Retrieve the citation and verify it exists.
        citation = self.citation_service.get(id)
        self.verify(
            citation is not None,
            CITATION_NOT_FOUND_ID,
            message=f'Citation not found: {id}.',
            id=id,
        )

        # Idempotent: an already-inactive citation is returned unchanged.
        deactivated = citation.deactivate()
        if not deactivated:
            return citation

        # Persist the inactive citation.
        self.citation_service.save(citation)

        # Only a real state change reaches here.
        record_activity(self.activity_service, ActivityAggregate(
            action=CITATION_DEACTIVATED_ACTION,
            subject_type=CITATION_SUBJECT_TYPE,
            subject_id=citation.id,
            changed_fields=['is_active', 'updated_at'],
        ))

        # Return the deactivated citation.
        return citation

# ** event: activate_citation
class ActivateCitation(CitationEvent):
    '''
    Activate a previously deactivated Citation.

    Deactivation is reversible. Idempotent: activating an already-active
    citation neither restamps updated_at nor raises.
    '''

    # * attribute: activity_service
    activity_service: ActivityService

    # * init
    def __init__(self,
            citation_service: CitationService,
            activity_service: ActivityService,
        ) -> None:
        '''
        Initialize the ActivateCitation event.

        :param citation_service: The citation service dependency.
        :type citation_service: CitationService
        :param activity_service: The activity service dependency.
        :type activity_service: ActivityService
        '''

        # Initialize the shared citation service dependency.
        super().__init__(citation_service)

        # Set the activity service dependency.
        self.activity_service = activity_service

    # * method: execute
    @DomainEvent.parameters_required(['id'])
    def execute(self, id: str, **kwargs) -> CitationAggregate:
        '''
        Activate a citation by ID.

        :param id: The citation identifier.
        :type id: str
        :param kwargs: Additional keyword arguments.
        :type kwargs: dict
        :return: The citation after activation (unchanged if already active).
        :rtype: CitationAggregate
        '''

        # Retrieve the citation and verify it exists.
        citation = self.citation_service.get(id)
        self.verify(
            citation is not None,
            CITATION_NOT_FOUND_ID,
            message=f'Citation not found: {id}.',
            id=id,
        )

        # Idempotent: an already-active citation is returned unchanged.
        activated = citation.activate()
        if not activated:
            return citation

        # Persist the active citation.
        self.citation_service.save(citation)

        # Only a real state change reaches here.
        record_activity(self.activity_service, ActivityAggregate(
            action=CITATION_ACTIVATED_ACTION,
            subject_type=CITATION_SUBJECT_TYPE,
            subject_id=citation.id,
            changed_fields=['is_active', 'updated_at'],
        ))

        # Return the activated citation.
        return citation
