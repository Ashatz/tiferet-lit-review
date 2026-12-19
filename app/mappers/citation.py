"""Lit Review Citation Mappers"""

# *** imports

# ** core
from time import time
from typing import Any, ClassVar, Dict, Optional, Type

# ** infra
import tables
from pydantic import Field
from tiferet_h5 import NodeObject, TableObject

# ** app
from tiferet.mappers.core import Aggregate, TransferObject

from ..domain.citation import (
    CITATION_TYPE_COL_BYTES,
    MAX_CONTEXT_NOTE_BYTES,
    MAX_EXCERPT_BYTES,
    MAX_TITLE_BYTES,
    Citation,
)

# *** mappers

# ** mapper: citation_aggregate
class CitationAggregate(Citation, Aggregate):
    '''
    Mutable aggregate for the Citation domain object.

    Deactivation is state, not deletion: deactivate/activate flip is_active
    and stamp updated_at. Both are idempotent -- each returns False and
    makes no change when the citation is already in the requested state.
    '''

    # * method: _touch
    def _touch(self) -> None:
        '''
        Stamp the last-updated unix timestamp after a real mutation.
        '''

        # Dates in this project are unix seconds, matching created_at.
        self.set_attribute('updated_at', int(time()))

    # * method: deactivate
    def deactivate(self) -> bool:
        '''
        Deactivate this citation, excluding it from default list views.

        :return: True if the citation was deactivated, False if already inactive.
        :rtype: bool
        '''

        # Idempotent no-op: do not restamp an already-inactive citation.
        if not self.is_active:
            return False

        # Flip the flag and record the mutation time.
        self.set_attribute('is_active', False)
        self._touch()
        return True

    # * method: activate
    def activate(self) -> bool:
        '''
        Activate this citation, returning it to the default list.

        :return: True if the citation was activated, False if already active.
        :rtype: bool
        '''

        # Idempotent no-op: an already-active citation is unchanged.
        if self.is_active:
            return False

        # Flip the flag and record the mutation time.
        self.set_attribute('is_active', True)
        self._touch()
        return True

    # * method: update_locator
    def update_locator(self, locator: str) -> None:
        '''
        Update the citation locator.

        :param locator: The new locator value.
        :type locator: str
        '''

        # Assign the new locator; validate_assignment re-validates.
        self.locator = locator
        self._touch()

    # * method: update_excerpt
    def update_excerpt(self, excerpt: str) -> None:
        '''
        Update the citation excerpt.

        :param excerpt: The new excerpt text.
        :type excerpt: str
        '''

        # Assign the new excerpt; validate_assignment re-validates.
        self.excerpt = excerpt
        self._touch()

    # * method: update_context_note
    def update_context_note(self,
            context_note: Optional[str] = None,
            *,
            clear: bool = False,
        ) -> None:
        '''
        Update or clear the citation context note.

        :param context_note: The new context note, if provided.
        :type context_note: Optional[str]
        :param clear: When True, set context_note to None.
        :type clear: bool
        '''

        # Apply an explicit clear or a provided note value.
        if clear:
            self.context_note = None
            self._touch()
        elif context_note is not None:
            self.context_note = context_note
            self._touch()

    # * method: update_title
    def update_title(self,
            title: Optional[str] = None,
            *,
            clear: bool = False,
        ) -> None:
        '''
        Update or clear the citation title.

        A blank or whitespace-only title is treated as absent. Normalized
        here (rather than left to assignment-time validation) because a
        single-field assignment does not re-run the whole-model "before"
        validator's value substitution -- only its raise path.

        :param title: The new title, if provided.
        :type title: Optional[str]
        :param clear: When True, set title to None.
        :type clear: bool
        '''

        # Apply an explicit clear or a provided, normalized title value.
        if clear:
            self.title = None
            self._touch()
        elif title is not None:
            self.title = title if title.strip() else None
            self._touch()


# ** mapper: citation_table_object
class CitationTableObject(Citation, TableObject):
    '''
    HDF5 table mapper for a pre-migration Citation row.

    Used only to read or update ``/lit_review/citations`` while that node is
    still a table. New citations are groups; this mapper does not size text.
    '''

    # * attribute: _H5_TYPES
    _H5_TYPES: ClassVar[Dict[str, Any]] = {
        'id': tables.StringCol(64),
        'source_id': tables.StringCol(64),
        'locator': tables.StringCol(64),
        'excerpt': tables.StringCol(MAX_EXCERPT_BYTES),
        'context_note': tables.StringCol(MAX_CONTEXT_NOTE_BYTES),
        'title': tables.StringCol(MAX_TITLE_BYTES),
        'type': tables.StringCol(CITATION_TYPE_COL_BYTES),
        'created_at': tables.Int64Col(),
        'updated_at': tables.Int64Col(),
        'is_active': tables.BoolCol(),
    }

    # * method: map
    def map(self, target: Type[Aggregate], **overrides) -> Aggregate:
        '''
        Map this row to a CitationAggregate, restoring an absent updated_at.

        HDF5's Int64Col has no null representation, so encode_value stores
        an absent updated_at as 0. A stored 0 is normalized back to None.

        :param target: The aggregate class to construct.
        :type target: Type[Aggregate]
        :param overrides: Additional field overrides.
        :type overrides: dict
        :return: The mapped aggregate.
        :rtype: Aggregate
        '''

        # Restore the absent-update sentinel unless the caller already supplied one.
        if self.updated_at == 0:
            overrides.setdefault('updated_at', None)

        # Delegate to the base row-to-aggregate mapping.
        return super().map(target, **overrides)


# ** mapper: citation_node_object
class CitationNodeObject(Citation, NodeObject):
    '''
    HDF5 attribute mapper for one citation group.

    Excerpt and context note are sized arrays under the group, not
    attributes. An absent title is omitted rather than stored as an empty
    string.
    '''

    # * attribute: _ROLES
    _ROLES: ClassVar[Dict[str, Dict[str, Any]]] = {
        'to_h5.attrs': {
            'by_alias': True,
            'exclude': {'excerpt', 'context_note'},
        },
    }


# ** mapper: citation_response
class CitationResponse(Citation, TransferObject):
    '''
    Transfer object for citation render responses.

    Extends Citation so the excerpt and locator serialize natively; adds the
    on-demand in-text and reference-list renderings.
    '''

    # * attribute: _ROLES
    _ROLES: ClassVar[Dict[str, Dict[str, Any]]] = {
        'to_data': {
            'exclude': {'created_at', 'updated_at'},
        },
    }

    # * attribute: formatted_reference
    formatted_reference: str = Field(
        default='',
        description='The reference-list rendering for the requested style.',
    )

    # * attribute: in_text_citation
    in_text_citation: str = Field(
        default='',
        description='The in-text rendering for the requested style.',
    )

    # * method: from_aggregate (static)
    @staticmethod
    def from_aggregate(
            citation: Citation,
            formatted_reference: str,
            in_text_citation: str,
        ) -> 'CitationResponse':
        '''
        Map a Citation into a CitationResponse.

        :param citation: The citation to map.
        :type citation: Citation
        :param formatted_reference: The reference-list rendering.
        :type formatted_reference: str
        :param in_text_citation: The in-text rendering.
        :type in_text_citation: str
        :return: The citation response transfer object.
        :rtype: CitationResponse
        '''

        # Delegate to TransferObject.from_model, attaching the renderings.
        return CitationResponse.from_model(
            citation,
            formatted_reference=formatted_reference,
            in_text_citation=in_text_citation,
        )
