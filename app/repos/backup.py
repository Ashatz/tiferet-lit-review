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
from typing import Any, Dict, List, Optional

# ** infra
import requests
import yaml
from tiferet.assets import TiferetError
from tiferet_monday.assets import constants as monday_const
from tiferet_monday.repos.settings import MondayApiError, MondayApiProxy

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

# ** constant: monday_file_api_url
MONDAY_FILE_API_URL = 'https://api.monday.com/v2/file'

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

# ** constant: column_values_selection
COLUMN_VALUES_SELECTION = '''
                        column_values {
                            id
                            text
                            type
                            ... on FileValue {
                                files {
                                    ... on FileAssetValue { asset_id }
                                }
                            }
                            ... on CreationLogValue {
                                created_at
                            }
                        }
'''

# *** repos

# ** repo: backup_monday_repository
class BackupMondayRepository(BackupService, MondayApiProxy):
    '''
    monday.com repository for BackupRecord catalog rows and local snapshots.

    Board id comes from MONDAY_BOARD_ID, constructor, or backup.yml.
    The API key comes from MONDAY_API_KEY in the process environment or
    the .env file (or constructor) and is never logged. Column fields are
    resolved by title from backup.yml.
    tiferet-monday has no file-upload helper, so this repository owns
    create_item, column writes, and multipart add_file_to_column.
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

        # Initialize the monday GraphQL proxy with a blank key when unset.
        MondayApiProxy.__init__(self, monday_api_key=self._monday_api_key)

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
        records: List[BackupAggregate] = []
        cursor: Optional[str] = None
        while len(records) < MAX_LIST_ITEMS:
            page_items, cursor = self._query_items_page(cursor)
            if not page_items:
                break
            for item in page_items:
                if _is_footer_row(item):
                    continue
                records.append(BackupMondayObject.from_item(item, column_ids).map())
                if len(records) >= MAX_LIST_ITEMS:
                    break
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
        item = self._query_item_by_id(id)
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
            )

        # Create the board item with the live Store Backups column values.
        item = self._create_item(snapshot, column_ids)
        item_id = str(item.get('id') or '').strip()
        if not item_id:
            TiferetError.raise_error(
                BACKUP_UPLOAD_FAILED_ID,
                'Monday.com did not return a backup item id.',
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

        # Load board columns and fail when the configured board is missing.
        boards = self._execute_query(
            query="""
                query ($boardId: [ID!]) {
                    boards (ids: $boardId) {
                        id
                        columns {
                            id
                            title
                            type
                        }
                    }
                }
            """,
            variables={'boardId': [_require_int_id(self.board_id, 'board')]},
            start_node=lambda data: data.get('boards') or [],
        )
        if not boards:
            TiferetError.raise_error(
                MONDAY_BOARD_UNAVAILABLE_ID,
                'Configured monday board is unavailable.',
                board_id=self.board_id,
            )

        # Match configured titles case-insensitively; missing titles stay None.
        columns = boards[0].get('columns') or []
        titles_to_ids = {
            str(column.get('title') or '').strip().lower(): str(column.get('id'))
            for column in columns
            if column.get('id') is not None and str(column.get('title') or '').strip()
        }
        self._column_ids = {
            field: titles_to_ids.get(title.strip().lower())
            for field, title in self.column_titles.items()
        }
        return self._column_ids

    # * method: _query_items_page
    def _query_items_page(self,
            cursor: Optional[str],
        ) -> tuple:
        '''
        Query one page of board items including column values.

        :param cursor: Opaque items_page cursor, or None for the first page.
        :type cursor: Optional[str]
        :return: The item dicts and the next cursor (or None).
        :rtype: tuple
        '''

        # Omit cursor on the first page so GraphQL does not require it.
        cursor_var = ', $cursor: String' if cursor else ''
        cursor_arg = ', cursor: $cursor' if cursor else ''
        variables: Dict[str, Any] = {
            'boardId': [_require_int_id(self.board_id, 'board')],
            'limit': DEFAULT_PAGE_LIMIT,
        }
        if cursor:
            variables['cursor'] = cursor

        # Execute the app-owned items_page query (stock tiferet-monday omits columns).
        boards = self._execute_query(
            query=f"""
                query ($boardId: [ID!], $limit: Int!{cursor_var}) {{
                    boards (ids: $boardId) {{
                        items_page (limit: $limit{cursor_arg}) {{
                            cursor
                            items {{
                                id
                                name
                                board {{ id }}
                                {COLUMN_VALUES_SELECTION}
                            }}
                        }}
                    }}
                }}
            """,
            variables=variables,
            start_node=lambda data: data.get('boards') or [],
        )
        if not boards:
            TiferetError.raise_error(
                MONDAY_BOARD_UNAVAILABLE_ID,
                'Configured monday board is unavailable.',
                board_id=self.board_id,
            )
        page = boards[0].get('items_page') or {}
        return page.get('items') or [], page.get('cursor') or None

    # * method: _query_item_by_id
    def _query_item_by_id(self, item_id: str) -> Optional[Dict[str, Any]]:
        '''
        Query one monday item by id, including column values.

        :param item_id: The monday item identifier.
        :type item_id: str
        :return: The item dict, or None if monday returned no row.
        :rtype: Optional[Dict[str, Any]]
        '''

        # Non-numeric ids cannot be monday items; treat them as missing.
        item_int = _optional_int_id(item_id)
        if item_int is None:
            return None

        # Query items by id; monday returns an empty list when missing.
        items = self._execute_query(
            query=f"""
                query ($itemId: [ID!]) {{
                    items (ids: $itemId) {{
                        id
                        name
                        board {{ id }}
                        {COLUMN_VALUES_SELECTION}
                    }}
                }}
            """,
            variables={'itemId': [item_int]},
            start_node=lambda data: data.get('items') or [],
        )
        if not items:
            return None
        return items[0]

    # * method: _execute_query
    def _execute_query(self, **kwargs) -> Any:
        '''
        Execute a monday GraphQL query and map transport errors to TiferetError.

        :param kwargs: Arguments forwarded to MondayApiProxy.execute_query.
        :type kwargs: dict
        :return: The navigated response data.
        :rtype: Any
        '''

        # Convert monday transport errors into catalogued Tiferet errors.
        try:
            return self.execute_query(**kwargs)
        except MondayApiError as exc:
            retry_in_seconds = exc.args[1] if len(exc.args) > 1 else 60
            if getattr(exc, 'error_code', None) == monday_const.COMPLEXITY_BUDGET_EXHAUSTED_ID:
                TiferetError.raise_error(
                    COMPLEXITY_BUDGET_EXHAUSTED_ID,
                    'Monday.com complexity budget exhausted.',
                    retry_in_seconds=retry_in_seconds,
                )
            TiferetError.raise_error(
                MONDAY_API_ERROR_ID,
                'A Monday.com API error occurred.',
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
        _assign_column(column_values, column_ids.get('project_store'), snapshot.project_store)
        _assign_column(column_values, column_ids.get('series'), snapshot.series)
        _assign_column(column_values, column_ids.get('path'), snapshot.path)
        _assign_column(column_values, column_ids.get('sequence'), str(snapshot.sequence))
        _assign_column(column_values, column_ids.get('checksum'), snapshot.checksum)
        _assign_column(column_values, column_ids.get('size_bytes'), str(snapshot.size_bytes))
        state_column_id = column_ids.get('state')
        if state_column_id:
            column_values[state_column_id] = {'label': CURRENT_STATE_LABEL}

        # tiferet-monday BoardApiProxy.create_item is unused here; issue the mutation.
        created = self._execute_query(
            query="""
                mutation ($boardId: ID!, $itemName: String!, $columnValues: JSON) {
                    create_item (
                        board_id: $boardId,
                        item_name: $itemName,
                        column_values: $columnValues,
                        create_labels_if_missing: true
                    ) {
                        id
                        name
                        board { id }
                    }
                }
            """,
            variables={
                'boardId': _require_int_id(self.board_id, 'board'),
                'itemName': snapshot.name,
                'columnValues': json.dumps(column_values) if column_values else None,
            },
            start_node=lambda data: data.get('create_item') or {},
        )
        return created if isinstance(created, dict) else {}

    # * method: _upload_file_to_column
    def _upload_file_to_column(self,
            item_id: str,
            column_id: str,
            path: Path,
        ) -> None:
        '''
        Upload a local file onto a monday files column.

        monday file upload uses multipart POST /v2/file, not the JSON /v2
        endpoint wrapped by MondayApiProxy.execute_query.

        :param item_id: The monday item identifier.
        :type item_id: str
        :param column_id: The files column identifier.
        :type column_id: str
        :param path: The local file to upload.
        :type path: Path
        '''

        # Build the add_file_to_column multipart payload.
        query = """
            mutation ($file: File!, $itemId: ID!, $columnId: String!) {
                add_file_to_column (file: $file, item_id: $itemId, column_id: $columnId) {
                    id
                }
            }
        """
        try:
            with path.open('rb') as handle:
                response = requests.post(
                    MONDAY_FILE_API_URL,
                    headers={'Authorization': self._monday_api_key},
                    data={
                        'query': query,
                        'variables': json.dumps({
                            'itemId': _require_int_id(item_id, 'item'),
                            'columnId': column_id,
                            'file': None,
                        }),
                    },
                    files={'variables[file]': (path.name, handle, 'application/octet-stream')},
                    timeout=120,
                )
        except OSError:
            TiferetError.raise_error(
                BACKUP_FILE_NOT_FOUND_ID,
                f'Backup file not found: {path}.',
                path=str(path),
            )

        # Map transport and GraphQL failures onto catalogued errors.
        try:
            payload = response.json()
        except ValueError:
            TiferetError.raise_error(
                BACKUP_UPLOAD_FAILED_ID,
                'Monday.com file upload returned a non-JSON response.',
            )
        try:
            self._handle_response(payload, start_node=lambda data: data)
        except MondayApiError as exc:
            retry_in_seconds = exc.args[1] if len(exc.args) > 1 else 60
            if getattr(exc, 'error_code', None) == monday_const.COMPLEXITY_BUDGET_EXHAUSTED_ID:
                TiferetError.raise_error(
                    COMPLEXITY_BUDGET_EXHAUSTED_ID,
                    'Monday.com complexity budget exhausted.',
                    retry_in_seconds=retry_in_seconds,
                )
            TiferetError.raise_error(
                BACKUP_UPLOAD_FAILED_ID,
                'Monday.com file upload failed.',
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
            self._execute_query(
                query="""
                    mutation ($itemId: ID!, $boardId: ID!, $columnId: String!, $value: String!) {
                        change_simple_column_value (
                            item_id: $itemId,
                            board_id: $boardId,
                            column_id: $columnId,
                            value: $value
                        ) { id }
                    }
                """,
                variables={
                    'itemId': _require_int_id(record.id, 'item'),
                    'boardId': _require_int_id(self.board_id, 'board'),
                    'columnId': state_column_id,
                    'value': SUPERSEDED_STATE_LABEL,
                },
                start_node=lambda data: data.get('change_simple_column_value') or {},
            )


# *** functions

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


# ** function: _require_int_id
def _require_int_id(value: str, kind: str) -> int:
    '''
    Parse a monday id as an integer, or raise a catalogued API error.

    :param value: The id string.
    :type value: str
    :param kind: A short label for the error message (board or item).
    :type kind: str
    :return: The integer id.
    :rtype: int
    '''

    # monday GraphQL IDs are integers; reject non-numeric input visibly.
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        TiferetError.raise_error(
            MONDAY_API_ERROR_ID,
            f'Invalid monday {kind} id.',
        )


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
