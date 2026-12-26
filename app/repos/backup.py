"""Lit Review Backup Monday Repository"""

# *** imports

# ** core
import hashlib
import json
import os
import re
import shutil
from pathlib import Path
from time import time
from typing import Any, Callable, Dict, List, Optional

# ** infra
import yaml
from tiferet.assets import TiferetError
from tiferet_monday.assets import error as monday_error
from tiferet_monday.repos.asset import AssetV2Repository
from tiferet_monday.repos.board import BoardV2Repository
from tiferet_monday.repos.core import MondayApiError, MondayApiV2Repository
from tiferet_monday.repos.item import ItemV2Repository

# ** app
from ..assets.core import read_env
from ..interfaces.backup import BackupService
from ..mappers.backup import (
    BackupAggregate,
    BackupMondayObject,
    LocalBackupAggregate,
)

# *** constants

# ** constant: default_backup_config
DEFAULT_BACKUP_CONFIG = 'app/assets/backup.yml'

# ** constant: default_monday_board_id
DEFAULT_MONDAY_BOARD_ID = '18439719895'

# ** constant: default_page_limit
DEFAULT_PAGE_LIMIT = 100

# ** constant: max_list_items
MAX_LIST_ITEMS = 500

# ** constant: default_backup_dir
DEFAULT_BACKUP_DIR = '.backup'

# ** constant: default_series
DEFAULT_SERIES = '.backup/'

# ** constant: current_state_label
CURRENT_STATE_LABEL = 'Current'

# ** constant: superseded_state_label
SUPERSEDED_STATE_LABEL = 'Superseded'

# ** constant: max_backup_bytes
MAX_BACKUP_BYTES = 500 * 1024 * 1024

# ** constant: default_column_titles
DEFAULT_COLUMN_TITLES = {
    'project_id': 'Project ID',
    'project_store': 'Project store',
    'series': 'Series',
    'path': 'Path',
    'sequence': 'Sequence',
    'database_asset_id': 'Database',
    'state': 'State',
    'checksum': 'Checksum',
    'size_bytes': 'Size',
    'catalog_asset_id': 'Catalog',
    'created_at': 'Created',
}

# ** constant: monday_api_key_missing_id
MONDAY_API_KEY_MISSING_ID = 'MONDAY_API_KEY_MISSING'

# ** constant: monday_api_error_id
MONDAY_API_ERROR_ID = 'MONDAY_API_ERROR'

# ** constant: complexity_budget_exhausted_id
COMPLEXITY_BUDGET_EXHAUSTED_ID = 'COMPLEXITY_BUDGET_EXHAUSTED'

# ** constant: monday_board_unavailable_id
MONDAY_BOARD_UNAVAILABLE_ID = 'MONDAY_BOARD_UNAVAILABLE'

# ** constant: backup_store_missing_id
BACKUP_STORE_MISSING_ID = 'BACKUP_STORE_MISSING'

# ** constant: backup_file_not_found_id
BACKUP_FILE_NOT_FOUND_ID = 'BACKUP_FILE_NOT_FOUND'

# ** constant: backup_file_too_large_id
BACKUP_FILE_TOO_LARGE_ID = 'BACKUP_FILE_TOO_LARGE'

# ** constant: backup_upload_failed_id
BACKUP_UPLOAD_FAILED_ID = 'BACKUP_UPLOAD_FAILED'

# *** repos

# ** repo: backup_monday_repository
class BackupMondayRepository(
        BackupService,
        BoardV2Repository,
        ItemV2Repository,
        AssetV2Repository,
    ):
    '''
    monday.com repository for BackupRecord catalog rows and local snapshots.

    Board id comes from MONDAY_BOARD_ID, constructor, or backup.yml.
    The API key comes from MONDAY_API_KEY in the process environment or
    the .env file (or constructor) and is never logged. Column fields are
    resolved by title from backup.yml.
    Item listing, item detail, create, column writes, and file upload
    go through tiferet-monday v1.1.0a2 repositories.
    '''

    # * init
    def __init__(self,
            monday_api_key: Optional[str] = None,
            board_id: Optional[str] = None,
            backup_config: str = DEFAULT_BACKUP_CONFIG,
            column_titles: Optional[Dict[str, str]] = None,
        ) -> None:
        '''
        Initialize the backup monday repository.

        :param monday_api_key: Optional API key; read_env MONDAY_API_KEY otherwise.
        :type monday_api_key: Optional[str]
        :param board_id: Optional board id; env then config then default.
        :type board_id: Optional[str]
        :param backup_config: Path to the backup YAML mapping file.
        :type backup_config: str
        :param column_titles: Optional field-to-title overrides.
        :type column_titles: Optional[Dict[str, str]]
        '''

        # Resolve the API key from the constructor or the combined environment.
        if monday_api_key is None:
            monday_api_key = read_env().get('MONDAY_API_KEY')
        self._monday_api_key = (
            monday_api_key.strip() if isinstance(monday_api_key, str) else ''
        )

        # Load optional YAML mapping so column titles are easy to change.
        config = _load_backup_config(backup_config)
        self.backup_dir = str(config.get('backup_dir') or DEFAULT_BACKUP_DIR).strip() or DEFAULT_BACKUP_DIR

        # Resolve the board id: env, constructor, YAML, then the Store Backups default.
        env_board_id = os.environ.get('MONDAY_BOARD_ID')
        resolved_board_id = (
            (env_board_id.strip() if isinstance(env_board_id, str) else '')
            or (board_id.strip() if isinstance(board_id, str) else '')
            or str(config.get('board_id') or '').strip()
            or DEFAULT_MONDAY_BOARD_ID
        )
        self.board_id = resolved_board_id

        # Merge default titles, YAML titles, then constructor overrides.
        titles = dict(DEFAULT_COLUMN_TITLES)
        yaml_titles = config.get('column_titles') or {}
        if isinstance(yaml_titles, dict):
            titles.update({
                str(key): str(value)
                for key, value in yaml_titles.items()
                if value is not None
            })
        if column_titles:
            titles.update(column_titles)
        self.column_titles = titles

        # Cache the title-to-column-id map after the first board query.
        self._column_ids: Optional[Dict[str, Optional[str]]] = None
        self._column_types: Dict[str, Optional[str]] = {}
        self._column_settings: Dict[str, Dict[str, Any]] = {}

        # Initialize the monday GraphQL repository with a blank key when unset.
        MondayApiV2Repository.__init__(self, monday_api_key=self._monday_api_key)

    # * method: list
    def list(self, project_id: Optional[str] = None) -> List[BackupAggregate]:
        '''
        List backup records on the configured board.

        :param project_id: Optional catalog project id to filter by.
        :type project_id: Optional[str]
        :return: Backup aggregates from the configured board.
        :rtype: List[BackupAggregate]
        '''

        # Fail before any HTTP call when the API key is missing.
        self._require_api_key()
        column_ids = self._ensure_column_ids()

        # Page through items_page until exhausted or the safety cap is hit.
        # tiferet-monday listing returns identity fields only, so each kept
        # row is hydrated with query_item_detail for column values.
        records: List[BackupAggregate] = []
        cursor: Optional[str] = None
        while len(records) < MAX_LIST_ITEMS:
            page = self._call_monday(
                self.query_items_page,
                board_id=self.board_id,
                limit=DEFAULT_PAGE_LIMIT,
                cursor=cursor,
            )
            page_items = list(getattr(page, 'items', None) or [])
            if not page_items:
                break
            for listed in page_items:
                listed_item = _listed_item_dict(listed)
                if _is_footer_row(listed_item):
                    continue
                item = self._call_monday(self.query_item_detail, listed_item['id'])
                if not item or _is_footer_row(item):
                    continue
                records.append(BackupMondayObject.from_item(item, column_ids).map())
                if len(records) >= MAX_LIST_ITEMS:
                    break
            cursor = getattr(page, 'cursor', None) or None
            if not cursor:
                break

        # Filter in-process so callers never pass a board id.
        if project_id:
            wanted = project_id.strip()
            records = [
                record for record in records
                if record.project_id == wanted
            ]

        # Return the mapped catalog rows.
        return records

    # * method: get
    def get(self, id: str) -> Optional[BackupAggregate]:
        '''
        Retrieve a backup by monday item id on the configured board.

        :param id: The monday item identifier.
        :type id: str
        :return: The backup aggregate, or None if missing or on another board.
        :rtype: Optional[BackupAggregate]
        '''

        # Fail before any HTTP call when the API key is missing.
        self._require_api_key()
        column_ids = self._ensure_column_ids()

        # Query the item by id and refuse rows that belong to another board.
        item_int = _optional_int_id(id)
        if item_int is None:
            return None
        item = self._call_monday(self.query_item_detail, str(item_int))
        if not item or _is_footer_row(item):
            return None
        item_board_id = str((item.get('board') or {}).get('id') or '')
        if item_board_id != str(self.board_id):
            return None

        # Map the item onto a backup aggregate.
        return BackupMondayObject.from_item(item, column_ids).map()

    # * method: has_api_key
    def has_api_key(self) -> bool:
        '''
        Return True when a monday API key is configured.

        :return: True when monday calls can be attempted.
        :rtype: bool
        '''

        # An empty key means local save can proceed without monday.
        return bool(self._monday_api_key)

    # * method: save_snapshot
    def save_snapshot(self,
            project_id: str,
            project_store: str,
            h5_file: str,
            backup_version: Optional[int] = None,
        ) -> LocalBackupAggregate:
        '''
        Copy a project's HDF5 store into the local backup series.

        Sequence is one past the highest of local files, catalog
        backup_version, and monday Sequence values when a key is present.
        Existing files are never overwritten.

        :param project_id: The catalog project identifier.
        :type project_id: str
        :param project_store: The catalog project name.
        :type project_store: str
        :param h5_file: Path to the live HDF5 research store.
        :type h5_file: str
        :param backup_version: Last known backup sequence, if any.
        :type backup_version: Optional[int]
        :return: The saved local backup snapshot.
        :rtype: LocalBackupAggregate
        '''

        # The live store must exist before a snapshot can be copied.
        source = Path(h5_file)
        if not source.is_file():
            TiferetError.raise_error(
                BACKUP_STORE_MISSING_ID,
                f'Project store file not found: {h5_file}.',
                path=h5_file,
            )

        # Choose the next unused sequence for this store stem.
        stem = source.stem
        sequence = self._next_sequence(
            stem=stem,
            project_id=project_id,
            project_store=project_store,
            backup_version=backup_version,
        )
        backup_dir = Path(self.backup_dir)
        backup_dir.mkdir(parents=True, exist_ok=True)
        name = f'{stem}.{sequence}.h5'
        destination = backup_dir / name
        while destination.exists():
            sequence += 1
            name = f'{stem}.{sequence}.h5'
            destination = backup_dir / name

        # Copy without overwrite, then record checksum and size.
        shutil.copy2(source, destination)
        checksum = _sha256_file(destination)
        size_bytes = destination.stat().st_size
        series = DEFAULT_SERIES if self.backup_dir.rstrip('/') == DEFAULT_BACKUP_DIR else f'{self.backup_dir.rstrip("/")}/'
        path = f'{series}{name}'

        # Return the local snapshot record.
        return LocalBackupAggregate(
            project_id=project_id,
            project_store=project_store,
            name=name,
            series=series,
            path=path,
            sequence=sequence,
            checksum=checksum,
            size_bytes=size_bytes,
            saved_at=int(time()),
        )

    # * method: upload_snapshot
    def upload_snapshot(self, snapshot: LocalBackupAggregate) -> BackupAggregate:
        '''
        Create a monday backup item and upload the local HDF5 snapshot.

        :param snapshot: The local backup snapshot to upload.
        :type snapshot: LocalBackupAggregate
        :return: The created monday backup record.
        :rtype: BackupAggregate
        '''

        # Upload requires a key and an existing local file under the size cap.
        self._require_api_key()
        snapshot_path = Path(snapshot.path)
        if not snapshot_path.is_file():
            TiferetError.raise_error(
                BACKUP_FILE_NOT_FOUND_ID,
                f'Backup file not found: {snapshot.path}.',
                path=snapshot.path,
            )
        size_bytes = snapshot_path.stat().st_size
        if size_bytes > MAX_BACKUP_BYTES:
            TiferetError.raise_error(
                BACKUP_FILE_TOO_LARGE_ID,
                f'Backup file exceeds the monday 500 MB limit: {snapshot.path}.',
                path=snapshot.path,
                size_bytes=size_bytes,
            )

        # Resolve columns and require the Database files column.
        column_ids = self._ensure_column_ids()
        database_column_id = column_ids.get('database_asset_id')
        if not database_column_id:
            TiferetError.raise_error(
                BACKUP_UPLOAD_FAILED_ID,
                'The monday Database files column is missing.',
                monday_message='The monday Database files column is missing.',
            )

        # Create the board item with the live Store Backups column values.
        item = self._create_item(snapshot, column_ids)
        item_id = str(item.get('id') or '').strip()
        if not item_id:
            TiferetError.raise_error(
                BACKUP_UPLOAD_FAILED_ID,
                'Monday.com did not return a backup item id.',
                monday_message='Monday.com did not return a backup item id.',
            )

        # Attach the HDF5 file, then mark earlier Current rows Superseded.
        self._upload_file_to_column(item_id, database_column_id, snapshot_path)
        self._supersede_previous(snapshot, item_id)

        # Re-read the created item so asset ids and Created are populated.
        created = self.get(item_id)
        if created is None:
            TiferetError.raise_error(
                BACKUP_UPLOAD_FAILED_ID,
                f'Uploaded backup could not be re-read: {item_id}.',
                id=item_id,
                monday_message=f'Uploaded backup could not be re-read: {item_id}.',
            )
        return created

    # * method: _require_api_key
    def _require_api_key(self) -> None:
        '''
        Raise when no monday API key is available. Never include the key.
        '''

        # An empty key must not produce an HTTP call.
        if self._monday_api_key:
            return
        TiferetError.raise_error(
            MONDAY_API_KEY_MISSING_ID,
            'MONDAY_API_KEY is not set.',
        )

    # * method: _ensure_column_ids
    def _ensure_column_ids(self) -> Dict[str, Optional[str]]:
        '''
        Return the cached field-to-column-id map, querying the board once.

        :return: Map of BackupRecord field name to column id (or None).
        :rtype: Dict[str, Optional[str]]
        '''

        # Reuse the map after the first successful column query.
        if self._column_ids is not None:
            return self._column_ids

        # Confirm the configured board exists, then load its columns.
        boards = self._call_monday(self.get_boards, ids=[self.board_id], limit=1)
        if not boards:
            TiferetError.raise_error(
                MONDAY_BOARD_UNAVAILABLE_ID,
                'Configured monday board is unavailable.',
                board_id=self.board_id,
            )
        try:
            columns = self._call_monday(self.query_columns, self.board_id) or []
        except (IndexError, TypeError, AttributeError):
            TiferetError.raise_error(
                MONDAY_BOARD_UNAVAILABLE_ID,
                'Configured monday board is unavailable.',
                board_id=self.board_id,
            )
        titles_to_columns = {
            str(column.get('title') or '').strip().lower(): column
            for column in columns
            if column.get('id') is not None and str(column.get('title') or '').strip()
        }
        self._column_ids = {}
        self._column_types = {}
        self._column_settings = {}
        for field, title in self.column_titles.items():
            column = titles_to_columns.get(title.strip().lower()) or {}
            column_id = str(column.get('id')) if column.get('id') is not None else None
            self._column_ids[field] = column_id
            self._column_types[field] = (
                str(column.get('type')).strip() if column.get('type') else None
            )
            self._column_settings[field] = _column_settings(column)
        return self._column_ids

    # * method: _call_monday
    def _call_monday(self,
            method: Callable,
            *args,
            error_id: str = MONDAY_API_ERROR_ID,
            error_message: str = 'A Monday.com API error occurred.',
            **kwargs,
        ) -> Any:
        '''
        Call a tiferet-monday repository method and map API errors.

        :param method: The bound monday repository method.
        :type method: Callable
        :param args: Positional arguments for the method.
        :type args: tuple
        :param error_id: Catalogued error id for non-complexity failures.
        :type error_id: str
        :param error_message: Catalogued error message for non-complexity failures.
        :type error_message: str
        :param kwargs: Keyword arguments for the method.
        :type kwargs: dict
        :return: The monday repository result.
        :rtype: Any
        '''

        # Convert monday transport errors into catalogued Tiferet errors.
        try:
            return method(*args, **kwargs)
        except MondayApiError as exc:
            retry_in_seconds = getattr(exc, 'retry_in_seconds', None) or 60
            monday_message = _monday_error_message(exc) or error_message
            monday_errors = list(getattr(exc, 'errors', None) or [])
            if getattr(exc, 'error_code', None) == monday_error.COMPLEXITY_BUDGET_EXHAUSTED_ID:
                TiferetError.raise_error(
                    COMPLEXITY_BUDGET_EXHAUSTED_ID,
                    'Monday.com complexity budget exhausted.',
                    retry_in_seconds=retry_in_seconds,
                    monday_message=monday_message,
                    monday_errors=monday_errors,
                )
            TiferetError.raise_error(
                error_id,
                monday_message,
                monday_message=monday_message,
                monday_errors=monday_errors,
            )

    # * method: _next_sequence
    def _next_sequence(self,
            stem: str,
            project_id: str,
            project_store: str,
            backup_version: Optional[int],
        ) -> int:
        '''
        Return the next unused sequence for a store stem.

        :param stem: The HDF5 filename stem (e.g. lit_review).
        :type stem: str
        :param project_id: The catalog project identifier.
        :type project_id: str
        :param project_store: The catalog project name.
        :type project_store: str
        :param backup_version: Last known catalog sequence, if any.
        :type backup_version: Optional[int]
        :return: The next sequence number.
        :rtype: int
        '''

        # Start from local files and the catalog pointer.
        highest = _max_local_sequence(Path(self.backup_dir), stem)
        if isinstance(backup_version, int) and backup_version > highest:
            highest = backup_version

        # When a key is present, also honor sequences already on the board.
        if self.has_api_key():
            for record in self.list():
                if not _record_matches_project(record, project_id, project_store, stem):
                    continue
                if isinstance(record.sequence, int) and record.sequence > highest:
                    highest = record.sequence

        # The next snapshot is one past the highest known sequence.
        return highest + 1

    # * method: _create_item
    def _create_item(self,
            snapshot: LocalBackupAggregate,
            column_ids: Dict[str, Optional[str]],
        ) -> Dict[str, Any]:
        '''
        Create a Store Backups item for a local snapshot.

        :param snapshot: The local backup snapshot.
        :type snapshot: LocalBackupAggregate
        :param column_ids: Map of BackupRecord field name to column id.
        :type column_ids: Dict[str, Optional[str]]
        :return: The created monday item dict.
        :rtype: Dict[str, Any]
        '''

        # Write only columns that exist on the configured board.
        column_values: Dict[str, Any] = {}
        _assign_column(column_values, column_ids.get('project_id'), snapshot.project_id)
        self._assign_project_store(column_values, column_ids, snapshot)
        _assign_column(column_values, column_ids.get('series'), snapshot.series)
        _assign_column(column_values, column_ids.get('path'), snapshot.path)
        _assign_column(column_values, column_ids.get('sequence'), str(snapshot.sequence))
        _assign_column(column_values, column_ids.get('checksum'), snapshot.checksum)
        _assign_column(column_values, column_ids.get('size_bytes'), str(snapshot.size_bytes))
        state_column_id = column_ids.get('state')
        if state_column_id:
            column_values[state_column_id] = {'label': CURRENT_STATE_LABEL}

        # Create the Store Backups row through the tiferet-monday board repository.
        created = self._call_monday(
            self.create_item,
            board_id=self.board_id,
            item_name=snapshot.name,
            column_values=column_values or None,
            create_labels_if_missing=True,
        )
        return created if isinstance(created, dict) else {}

    # * method: _assign_project_store
    def _assign_project_store(self,
            column_values: Dict[str, Any],
            column_ids: Dict[str, Optional[str]],
            snapshot: LocalBackupAggregate,
        ) -> None:
        '''
        Write the Project store column for a new backup item.

        A text column receives the catalog project name. A board-relation
        column receives ``{"item_ids": [<monday item id>]}`` after looking up
        that project on the connected board. Monday does not accept a name or
        catalog id as the relation value.

        :param column_values: The create_item payload being built.
        :type column_values: Dict[str, Any]
        :param column_ids: Map of BackupRecord field name to column id.
        :type column_ids: Dict[str, Optional[str]]
        :param snapshot: The local backup snapshot.
        :type snapshot: LocalBackupAggregate
        '''

        # Skip the write when the board has no Project store column.
        column_id = column_ids.get('project_store')
        if not column_id or not snapshot.project_store:
            return

        # Text columns keep the catalog name; relation columns need item ids.
        if (self._column_types.get('project_store') or '') != 'board_relation':
            column_values[column_id] = snapshot.project_store
            return

        # Resolve the connected project item and write integer item ids.
        linked_item_id = self._lookup_project_store_item_id(snapshot)
        column_values[column_id] = {'item_ids': [int(linked_item_id)]}

    # * method: _lookup_project_store_item_id
    def _lookup_project_store_item_id(self, snapshot: LocalBackupAggregate) -> str:
        '''
        Find the Monday item id for this snapshot's project store.

        :param snapshot: The local backup snapshot.
        :type snapshot: LocalBackupAggregate
        :return: The linked Monday item id.
        :rtype: str
        '''

        # The relation column must already name the connected project board.
        board_ids = _connected_board_ids(self._column_settings.get('project_store') or {})
        if not board_ids:
            message = 'The monday Project store relation has no connected board.'
            TiferetError.raise_error(
                BACKUP_UPLOAD_FAILED_ID,
                message,
                monday_message=message,
            )

        # Match the catalog project name, then the catalog project id.
        wanted = {
            snapshot.project_store.strip().lower(),
            snapshot.project_id.strip().lower(),
        }
        for board_id in board_ids:
            cursor: Optional[str] = None
            while True:
                page = self._call_monday(
                    self.query_items_page,
                    board_id=board_id,
                    limit=DEFAULT_PAGE_LIMIT,
                    cursor=cursor,
                )
                for listed in list(getattr(page, 'items', None) or []):
                    listed_item = _listed_item_dict(listed)
                    name = (listed_item.get('name') or '').strip()
                    item_id = (listed_item.get('id') or '').strip()
                    if item_id and name.lower() in wanted:
                        return item_id
                cursor = getattr(page, 'cursor', None) or None
                if not cursor:
                    break

        # Fail before create_item when the related project row is missing.
        message = (
            f'No monday Project store item matches {snapshot.project_store}.'
        )
        TiferetError.raise_error(
            BACKUP_UPLOAD_FAILED_ID,
            message,
            monday_message=message,
        )

    # * method: _upload_file_to_column
    def _upload_file_to_column(self,
            item_id: str,
            column_id: str,
            path: Path,
        ) -> None:
        '''
        Upload a local file onto a monday files column.

        tiferet-monday AssetV2Repository.add_file_to_column owns the
        multipart POST /v2/file request.

        :param item_id: The monday item identifier.
        :type item_id: str
        :param column_id: The files column identifier.
        :type column_id: str
        :param path: The local file to upload.
        :type path: Path
        '''

        # Upload through the library helper and keep catalogued error codes.
        try:
            self._call_monday(
                self.add_file_to_column,
                item_id=item_id,
                column_id=column_id,
                file=str(path),
                filename=path.name,
                error_id=BACKUP_UPLOAD_FAILED_ID,
                error_message='Monday.com file upload failed.',
            )
        except OSError:
            TiferetError.raise_error(
                BACKUP_FILE_NOT_FOUND_ID,
                f'Backup file not found: {path}.',
                path=str(path),
            )
        except ValueError:
            TiferetError.raise_error(
                BACKUP_UPLOAD_FAILED_ID,
                'Monday.com file upload returned a non-JSON response.',
                monday_message='Monday.com file upload returned a non-JSON response.',
            )

    # * method: _supersede_previous
    def _supersede_previous(self,
            snapshot: LocalBackupAggregate,
            current_item_id: str,
        ) -> None:
        '''
        Mark earlier Current backups for the same project as Superseded.

        :param snapshot: The newly uploaded snapshot.
        :type snapshot: LocalBackupAggregate
        :param current_item_id: The monday item id of the new Current backup.
        :type current_item_id: str
        '''

        # State writes need the resolved status column.
        column_ids = self._ensure_column_ids()
        state_column_id = column_ids.get('state')
        if not state_column_id:
            return

        # Only Current rows for this project are superseded.
        stem = Path(snapshot.name).stem.rsplit('.', 1)[0]
        for record in self.list():
            if record.id == current_item_id:
                continue
            if (record.state or '') != CURRENT_STATE_LABEL:
                continue
            if not _record_matches_project(
                record,
                snapshot.project_id,
                snapshot.project_store,
                stem,
            ):
                continue
            self._call_monday(
                self.change_simple_column_value,
                item_id=record.id,
                board_id=self.board_id,
                column_id=state_column_id,
                value=SUPERSEDED_STATE_LABEL,
            )


# *** functions

# ** function: _listed_item_dict
def _listed_item_dict(item: Any) -> Dict[str, Any]:
    '''
    Normalize a tiferet-monday listed item into the mapper's item dict.

    :param item: An Item domain object or a raw monday item dict.
    :type item: Any
    :return: A dict with id, name, and board id.
    :rtype: Dict[str, Any]
    '''

    # Accept both ItemPage rows and already-normalized dict fixtures.
    if isinstance(item, dict):
        board = item.get('board') if isinstance(item.get('board'), dict) else {}
        board_id = board.get('id') or item.get('board_id') or ''
        return {
            'id': str(item.get('id') or ''),
            'name': str(item.get('name') or ''),
            'board': {'id': str(board_id)},
        }
    return {
        'id': str(getattr(item, 'id', '') or ''),
        'name': str(getattr(item, 'name', '') or ''),
        'board': {'id': str(getattr(item, 'board_id', '') or '')},
    }


# ** function: _is_footer_row
def _is_footer_row(item: Dict[str, Any]) -> bool:
    '''
    Return True for a board footer/summary row with no name or id.

    :param item: A monday item dict.
    :type item: Dict[str, Any]
    :return: True when the row should be ignored.
    :rtype: bool
    '''

    # The Sequence sum row has no usable item identity.
    item_id = str(item.get('id') or '').strip()
    name = str(item.get('name') or '').strip()
    return not item_id or not name


# ** function: _optional_int_id
def _optional_int_id(value: str) -> Optional[int]:
    '''
    Parse a monday id as an integer, or return None when it is not numeric.

    :param value: The id string.
    :type value: str
    :return: The integer id, or None.
    :rtype: Optional[int]
    '''

    # monday GraphQL IDs are integers.
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


# ** function: _load_backup_config
def _load_backup_config(backup_config: str) -> dict:
    '''
    Load backup.yml, returning an empty mapping when the file is absent.

    :param backup_config: Path to the backup YAML file.
    :type backup_config: str
    :return: The parsed mapping.
    :rtype: dict
    '''

    # Missing config is valid; defaults in code still apply.
    path = Path(backup_config)
    if not path.exists():
        return {}
    with path.open(encoding='utf-8') as handle:
        loaded = yaml.safe_load(handle) or {}
    return loaded if isinstance(loaded, dict) else {}


# ** function: _sha256_file
def _sha256_file(path: Path) -> str:
    '''
    Return the sha256 hex digest of a file.

    :param path: The file to hash.
    :type path: Path
    :return: The hex digest.
    :rtype: str
    '''

    # Stream the file so large HDF5 snapshots are not loaded whole.
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


# ** function: _max_local_sequence
def _max_local_sequence(backup_dir: Path, stem: str) -> int:
    '''
    Return the highest local sequence for a store stem, or 0 when none exist.

    :param backup_dir: The local backup directory.
    :type backup_dir: Path
    :param stem: The HDF5 filename stem.
    :type stem: str
    :return: The highest sequence number found.
    :rtype: int
    '''

    # Match {stem}.{n}.h5 names only.
    if not backup_dir.is_dir():
        return 0
    pattern = re.compile(rf'^{re.escape(stem)}\.(\d+)\.h5$')
    highest = 0
    for child in backup_dir.iterdir():
        match = pattern.match(child.name)
        if match:
            highest = max(highest, int(match.group(1)))
    return highest


# ** function: _record_matches_project
def _record_matches_project(record: BackupAggregate,
        project_id: str,
        project_store: str,
        stem: str,
    ) -> bool:
    '''
    Return True when a monday backup row belongs to the given project.

    :param record: The mapped backup record.
    :type record: BackupAggregate
    :param project_id: The catalog project identifier.
    :type project_id: str
    :param project_store: The catalog project name.
    :type project_store: str
    :param stem: The HDF5 filename stem.
    :type stem: str
    :return: True when the row belongs to this project.
    :rtype: bool
    '''

    # Match catalog id, Project store name, or the {stem}.{n}.h5 item name.
    if record.project_id and record.project_id == project_id:
        return True
    store = (record.project_store or '').strip()
    if store and store.lower() in {project_id.strip().lower(), project_store.strip().lower()}:
        return True
    name = (record.name or '').strip()
    return bool(re.match(rf'^{re.escape(stem)}\.\d+\.h5$', name))


# ** function: _assign_column
def _assign_column(column_values: Dict[str, Any],
        column_id: Optional[str],
        value: Any,
    ) -> None:
    '''
    Set a create_item column value when the board has that column.

    :param column_values: The mutation payload being built.
    :type column_values: Dict[str, Any]
    :param column_id: The resolved monday column id, or None.
    :type column_id: Optional[str]
    :param value: The value to write.
    :type value: Any
    '''

    # Missing titles are skipped so upload still works on a partial board.
    if column_id and value is not None:
        column_values[column_id] = value


# ** function: _column_settings
def _column_settings(column: Dict[str, Any]) -> Dict[str, Any]:
    '''
    Return a monday column settings dict from ``settings`` or ``settings_str``.

    :param column: The raw monday column payload.
    :type column: Dict[str, Any]
    :return: Parsed settings, or an empty dict.
    :rtype: Dict[str, Any]
    '''

    # Prefer the typed settings object when Monday already parsed it.
    settings = column.get('settings')
    if isinstance(settings, dict):
        return settings

    # Fall back to the deprecated JSON string form.
    raw = column.get('settings_str')
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return {}
        if isinstance(parsed, dict):
            return parsed
    return {}


# ** function: _connected_board_ids
def _connected_board_ids(settings: Dict[str, Any]) -> List[str]:
    '''
    Return connected board ids from a board-relation settings dict.

    :param settings: The Project store column settings.
    :type settings: Dict[str, Any]
    :return: Connected board ids as strings.
    :rtype: List[str]
    '''

    # Accept both the current boardIds list and the older boardId field.
    board_ids = settings.get('boardIds')
    if not isinstance(board_ids, list):
        board_ids = []
    if settings.get('boardId') is not None:
        board_ids = list(board_ids) + [settings.get('boardId')]
    resolved = []
    for board_id in board_ids:
        text = str(board_id).strip()
        if text and text not in resolved:
            resolved.append(text)
    return resolved


# ** function: _monday_error_message
def _monday_error_message(exc: MondayApiError) -> str:
    '''
    Return the Monday failure text from a transport error.

    Prefers GraphQL ``errors[].message`` values. Falls back to the exception
    message. Never includes the API key.

    :param exc: The monday transport error.
    :type exc: MondayApiError
    :return: The underlying Monday error text, or an empty string.
    :rtype: str
    '''

    # Collect structured GraphQL error messages when Monday supplied them.
    parts = []
    for item in getattr(exc, 'errors', None) or []:
        if isinstance(item, dict):
            text = item.get('message') or item.get('error_message')
            if text and str(text).strip():
                parts.append(str(text).strip())
        elif item is not None and str(item).strip():
            parts.append(str(item).strip())
    if parts:
        return '; '.join(parts)

    # Fall back to the transport exception message.
    message = getattr(exc, 'message', None)
    if isinstance(message, str) and message.strip():
        return message.strip()
    return str(exc).strip()
