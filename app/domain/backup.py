"""Lit Review Backup Domain Model"""

# *** imports

# ** core
from typing import Optional

# ** infra
from pydantic import Field

# ** app
from tiferet.domain.core import DomainObject

# *** models

# ** model: backup_record
class BackupRecord(DomainObject):
    '''
    A catalog record of one backup stored as a monday.com board item.

    Backup is a catalog noun, not a research-graph noun. It does not live
    in a project HDF5 file. File columns are represented by asset ids only.
    '''

    # * attribute: id
    id: str = Field(
        ...,
        description='The monday.com item identifier for this backup.',
    )

    # * attribute: name
    name: str = Field(
        ...,
        description='The monday.com item name.',
    )

    # * attribute: project_id
    project_id: Optional[str] = Field(
        default=None,
        description='The lit-review catalog project id this backup belongs to.',
    )

    # * attribute: status
    status: Optional[str] = Field(
        default=None,
        description='The backup status label from the monday status column.',
    )

    # * attribute: checksum
    checksum: Optional[str] = Field(
        default=None,
        description='The sha256 checksum of the backed-up HDF5 store.',
    )

    # * attribute: catalog_checksum
    catalog_checksum: Optional[str] = Field(
        default=None,
        description='The sha256 checksum of the backed-up projects catalog.',
    )

    # * attribute: size_bytes
    size_bytes: Optional[int] = Field(
        default=None,
        description='The size in bytes of the backed-up HDF5 store, if known.',
    )

    # * attribute: created_at
    created_at: Optional[str] = Field(
        default=None,
        description='The monday.com item creation timestamp (ISO-8601).',
    )

    # * attribute: h5_asset_id
    h5_asset_id: Optional[str] = Field(
        default=None,
        description='The monday asset id of the HDF5 file, if present.',
    )

    # * attribute: catalog_asset_id
    catalog_asset_id: Optional[str] = Field(
        default=None,
        description='The monday asset id of the catalog file, if present.',
    )
