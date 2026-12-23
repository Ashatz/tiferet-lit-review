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

    # * attribute: project_store
    project_store: Optional[str] = Field(
        default=None,
        description='The Project store label on the monday board (catalog project name).',
    )

    # * attribute: series
    series: Optional[str] = Field(
        default=None,
        description='The local backup series directory, typically .backup/.',
    )

    # * attribute: path
    path: Optional[str] = Field(
        default=None,
        description='The local backup path, typically .backup/{stem}.{sequence}.h5.',
    )

    # * attribute: sequence
    sequence: Optional[int] = Field(
        default=None,
        description='The backup sequence number on the monday board.',
    )

    # * attribute: state
    state: Optional[str] = Field(
        default=None,
        description='The backup state label (Current or Superseded).',
    )

    # * attribute: checksum
    checksum: Optional[str] = Field(
        default=None,
        description='The sha256 checksum of the backed-up HDF5 store.',
    )

    # * attribute: size_bytes
    size_bytes: Optional[int] = Field(
        default=None,
        description='The size in bytes of the backed-up HDF5 store, if known.',
    )

    # * attribute: created_at
    created_at: Optional[int] = Field(
        default=None,
        description='Unix creation timestamp (UTC seconds) from the Created column.',
    )

    # * attribute: database_asset_id
    database_asset_id: Optional[str] = Field(
        default=None,
        description='The monday asset id of the Database (HDF5) file, if present.',
    )

    # * attribute: catalog_asset_id
    catalog_asset_id: Optional[str] = Field(
        default=None,
        description='The monday asset id of the Catalog (projects.yml) file, if present.',
    )


# ** model: local_backup
class LocalBackup(DomainObject):
    '''
    A local snapshot of one project's HDF5 research store.

    Save writes this file under the backup series directory. Upload later
    sends the same file to the monday Store Backups board.
    '''

    # * attribute: project_id
    project_id: str = Field(
        ...,
        description='The catalog project id this snapshot belongs to.',
    )

    # * attribute: project_store
    project_store: str = Field(
        ...,
        description='The catalog project name written to the monday Project store column.',
    )

    # * attribute: name
    name: str = Field(
        ...,
        description='The backup filename, {stem}.{sequence}.h5.',
    )

    # * attribute: series
    series: str = Field(
        ...,
        description='The backup series directory, typically .backup/.',
    )

    # * attribute: path
    path: str = Field(
        ...,
        description='Filesystem path of the saved HDF5 snapshot.',
    )

    # * attribute: sequence
    sequence: int = Field(
        ...,
        description='The unused sequence number assigned to this snapshot.',
    )

    # * attribute: checksum
    checksum: str = Field(
        ...,
        description='The sha256 checksum of the saved HDF5 snapshot.',
    )

    # * attribute: size_bytes
    size_bytes: int = Field(
        ...,
        description='The size in bytes of the saved HDF5 snapshot.',
    )

    # * attribute: saved_at
    saved_at: int = Field(
        ...,
        description='Unix timestamp (UTC seconds) when the snapshot was written.',
    )
