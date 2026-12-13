"""OpenAPI request models for the literature review Flask API."""

# *** imports

# ** core
from typing import List, Optional, Union

# ** infra
from pydantic import ConfigDict, Field
from tiferet_openapi import ApiRequestModel

# *** models

# ** model: source_author_input
class SourceAuthorInput(ApiRequestModel):
    '''
    Author entry matching the API response shape.

    Extra fields are allowed so the schema stays extensible without breaking
    clients that already round-trip GET bodies into PATCH.
    '''

    # Allow future author fields beyond display_name in documented requests.
    model_config = ConfigDict(
        extra='allow',
        populate_by_name=True,
        validate_assignment=True,
        arbitrary_types_allowed=True,
        coerce_numbers_to_str=True,
    )

    # * attribute: display_name
    display_name: str = Field(
        ...,
        description='The author name as printed on the source (e.g. "Wiener, N.").',
    )


# ** model: add_source_request
class AddSourceRequest(ApiRequestModel):
    '''
    Request body for ``POST /projects/<project_id>/sources/``.
    '''

    # * attribute: medium
    medium: str = Field(
        ...,
        description='The source medium (e.g. "pdf", "book", "web", "presentation").',
    )

    # * attribute: authors
    authors: List[Union[str, SourceAuthorInput]] = Field(
        ...,
        description=(
            'Authors as display-name strings (shorthand) and/or objects with '
            'display_name (API response shape). Output always uses objects.'
        ),
        min_length=1,
    )

    # * attribute: year
    year: int = Field(
        ...,
        description='The source publication year.',
    )

    # * attribute: title
    title: str = Field(
        ...,
        description='The source title.',
    )

    # * attribute: container_title
    container_title: Optional[str] = Field(
        default=None,
        description='The journal or collection title, where applicable.',
    )

    # * attribute: publisher
    publisher: Optional[str] = Field(
        default=None,
        description='The source publisher, where applicable.',
    )

    # * attribute: source_url
    source_url: Optional[str] = Field(
        default=None,
        description='Optional absolute HTTP(S) source URL.',
    )

    # * attribute: overview_note
    overview_note: Optional[str] = Field(
        default=None,
        description='Optional medium-agnostic note about the work as a whole.',
    )


# ** model: update_source_request
class UpdateSourceRequest(ApiRequestModel):
    '''
    Request body for ``PUT/PATCH /projects/<project_id>/sources/<id>``.
    '''

    # * attribute: authors
    authors: Optional[List[Union[str, SourceAuthorInput]]] = Field(
        default=None,
        description=(
            'Replacement authors as display-name strings and/or objects with '
            'display_name. Omit to leave authors unchanged.'
        ),
        min_length=1,
    )

    # * attribute: year
    year: Optional[int] = Field(
        default=None,
        description='Updated publication year.',
    )

    # * attribute: title
    title: Optional[str] = Field(
        default=None,
        description='Updated source title.',
    )

    # * attribute: container_title
    container_title: Optional[str] = Field(
        default=None,
        description='Updated journal or collection title.',
    )

    # * attribute: publisher
    publisher: Optional[str] = Field(
        default=None,
        description='Updated publisher.',
    )

    # * attribute: source_url
    source_url: Optional[str] = Field(
        default=None,
        description='Replacement absolute HTTP(S) source URL.',
    )

    # * attribute: overview_note
    overview_note: Optional[str] = Field(
        default=None,
        description='Replacement overview note.',
    )

    # * attribute: clear_source_url
    clear_source_url: Optional[bool] = Field(
        default=None,
        description='When true, remove the source URL.',
    )

    # * attribute: clear_overview_note
    clear_overview_note: Optional[bool] = Field(
        default=None,
        description='When true, remove the overview note.',
    )
