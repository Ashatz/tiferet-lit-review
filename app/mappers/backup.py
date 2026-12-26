"""Lit Review Backup Mappers"""

# *** imports

# ** core
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

# ** app
from tiferet.mappers.core import Aggregate, TransferObject

from ..domain.backup import BackupRecord, LocalBackup

# *** mappers

# ** mapper: backup_aggregate
class BackupAggregate(BackupRecord, Aggregate):
    '''
    Mutable aggregate for a BackupRecord catalog row.
    '''


# ** mapper: local_backup_aggregate
class LocalBackupAggregate(LocalBackup, Aggregate):
    '''
    Mutable aggregate for a local HDF5 backup snapshot.
    '''


# ** mapper: backup_monday_object
class BackupMondayObject(BackupRecord, TransferObject):
    '''
    Monday.com item representation of a BackupRecord.

    Column values are resolved by a field-to-column-id map built from
    board column titles. Missing ids leave the corresponding field None.
    '''

    # * method: from_item
    @classmethod
    def from_item(cls,
            item: Dict[str, Any],
            column_ids: Dict[str, Optional[str]],
        ) -> 'BackupMondayObject':
        '''
        Build a transfer object from a monday item dict and column-id map.

        :param item: The monday item payload.
        :type item: Dict[str, Any]
        :param column_ids: Map of BackupRecord field name to column id.
        :type column_ids: Dict[str, Optional[str]]
        :return: The backup transfer object.
        :rtype: BackupMondayObject
        '''

        # Index column values by monday column id.
        values_by_id = {
            str(column_value.get('id')): column_value
            for column_value in (item.get('column_values') or [])
            if column_value.get('id') is not None
        }

        # Return the mapped transfer object; unknown columns are ignored.
        return cls(
            id=str(item.get('id') or ''),
            name=str(item.get('name') or ''),
            project_id=_column_text(values_by_id, column_ids.get('project_id')),
            project_store=_column_store(values_by_id, column_ids.get('project_store')),
            series=_column_text(values_by_id, column_ids.get('series')),
            path=_column_text(values_by_id, column_ids.get('path')),
            sequence=_column_int(values_by_id, column_ids.get('sequence')),
            state=_column_text(values_by_id, column_ids.get('state')),
            checksum=_column_text(values_by_id, column_ids.get('checksum')),
            size_bytes=_column_int(values_by_id, column_ids.get('size_bytes')),
            created_at=_column_unix_timestamp(
                values_by_id,
                column_ids.get('created_at'),
            ),
            database_asset_id=_column_asset_id(
                values_by_id,
                column_ids.get('database_asset_id'),
            ),
            catalog_asset_id=_column_asset_id(
                values_by_id,
                column_ids.get('catalog_asset_id'),
            ),
        )

    # * method: map
    def map(self, **overrides) -> BackupAggregate:
        '''
        Map the monday item data to a BackupAggregate.

        :param overrides: Additional field overrides.
        :type overrides: dict
        :return: The backup aggregate.
        :rtype: BackupAggregate
        '''

        # Map to the catalog aggregate.
        return super().map(BackupAggregate, **overrides)


# *** functions

# ** function: _optional_str
def _optional_str(value: Any) -> Optional[str]:
    '''
    Return a stripped string, or None when the value is empty.

    :param value: The raw value.
    :type value: Any
    :return: A non-empty string, or None.
    :rtype: Optional[str]
    '''

    # Treat missing and blank values as absent.
    if value is None:
        return None
    text = str(value).strip()
    return text or None


# ** function: _unix_timestamp
def _unix_timestamp(value: Any) -> Optional[int]:
    '''
    Convert a monday date value to UTC unix seconds, or None when absent.

    :param value: An ISO-8601 string, unix seconds, or empty.
    :type value: Any
    :return: UTC seconds since epoch, or None.
    :rtype: Optional[int]
    '''

    # Missing values stay None rather than raising.
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    text = str(value).strip()
    if not text:
        return None
    try:
        return int(float(text))
    except (TypeError, ValueError):
        pass
    iso = text.replace('Z', '+00:00')
    try:
        parsed = datetime.fromisoformat(iso)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return int(parsed.timestamp())


# ** function: _column_value
def _column_value(values_by_id: Dict[str, Dict[str, Any]],
        column_id: Optional[str],
    ) -> Optional[Dict[str, Any]]:
    '''
    Return the column-value dict for a mapped column id.

    :param values_by_id: Column values keyed by column id.
    :type values_by_id: Dict[str, Dict[str, Any]]
    :param column_id: The resolved monday column id, or None.
    :type column_id: Optional[str]
    :return: The column value dict, or None.
    :rtype: Optional[Dict[str, Any]]
    '''

    # A missing title mapping yields no value.
    if not column_id:
        return None
    return values_by_id.get(str(column_id))


# ** function: _column_text
def _column_text(values_by_id: Dict[str, Dict[str, Any]],
        column_id: Optional[str],
    ) -> Optional[str]:
    '''
    Return the text of a mapped column, or None when absent.

    :param values_by_id: Column values keyed by column id.
    :type values_by_id: Dict[str, Dict[str, Any]]
    :param column_id: The resolved monday column id, or None.
    :type column_id: Optional[str]
    :return: The column text, or None.
    :rtype: Optional[str]
    '''

    # Read the monday-provided display text.
    column_value = _column_value(values_by_id, column_id)
    if not column_value:
        return None
    return _optional_str(column_value.get('text'))


# ** function: _column_store
def _column_store(values_by_id: Dict[str, Dict[str, Any]],
        column_id: Optional[str],
    ) -> Optional[str]:
    '''
    Return the Project store display text, including board-relation names.

    Monday board-relation columns always return null ``text``. Use
    ``display_value`` for the linked item names.

    :param values_by_id: Column values keyed by column id.
    :type values_by_id: Dict[str, Dict[str, Any]]
    :param column_id: The resolved monday column id, or None.
    :type column_id: Optional[str]
    :return: The project store name, or None.
    :rtype: Optional[str]
    '''

    # Prefer ordinary text, then the relation display value.
    column_value = _column_value(values_by_id, column_id)
    if not column_value:
        return None
    return _optional_str(
        column_value.get('text') or column_value.get('display_value')
    )


# ** function: _column_int
def _column_int(values_by_id: Dict[str, Dict[str, Any]],
        column_id: Optional[str],
    ) -> Optional[int]:
    '''
    Return an integer parsed from a mapped column, or None when absent.

    :param values_by_id: Column values keyed by column id.
    :type values_by_id: Dict[str, Dict[str, Any]]
    :param column_id: The resolved monday column id, or None.
    :type column_id: Optional[str]
    :return: The integer value, or None.
    :rtype: Optional[int]
    '''

    # Parse display text; unparseable values are treated as absent.
    text = _column_text(values_by_id, column_id)
    if text is None:
        return None
    try:
        return int(float(text))
    except (TypeError, ValueError):
        return None


# ** function: _column_unix_timestamp
def _column_unix_timestamp(values_by_id: Dict[str, Dict[str, Any]],
        column_id: Optional[str],
    ) -> Optional[int]:
    '''
    Return UTC unix seconds from a creation-log column, or None when absent.

    :param values_by_id: Column values keyed by column id.
    :type values_by_id: Dict[str, Dict[str, Any]]
    :param column_id: The resolved monday column id, or None.
    :type column_id: Optional[str]
    :return: UTC seconds since epoch, or None.
    :rtype: Optional[int]
    '''

    # Prefer CreationLogValue.created_at, then the display text.
    column_value = _column_value(values_by_id, column_id)
    if not column_value:
        return None
    return _unix_timestamp(
        column_value.get('created_at') or column_value.get('text'),
    )


# ** function: _column_asset_id
def _column_asset_id(values_by_id: Dict[str, Dict[str, Any]],
        column_id: Optional[str],
    ) -> Optional[str]:
    '''
    Return the first file asset id from a mapped files column.

    :param values_by_id: Column values keyed by column id.
    :type values_by_id: Dict[str, Dict[str, Any]]
    :param column_id: The resolved monday column id, or None.
    :type column_id: Optional[str]
    :return: The first asset id, or None.
    :rtype: Optional[str]
    '''

    # A files column may list several assets; list-only keeps the first id.
    column_value = _column_value(values_by_id, column_id)
    if not column_value:
        return None
    files: List[Any] = column_value.get('files') or []
    for file_value in files:
        if not isinstance(file_value, dict):
            continue
        asset_id = file_value.get('asset_id') or file_value.get('file_id')
        if asset_id is not None and str(asset_id).strip():
            return str(asset_id).strip()
    return None
