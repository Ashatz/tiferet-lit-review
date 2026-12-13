"""Lit Review Backup Monday Repository"""

# *** imports

# ** core
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

# ** infra
import yaml
from tiferet.assets import TiferetError
from tiferet_monday.assets import constants as monday_const
from tiferet_monday.repos.settings import MondayApiError, MondayApiProxy

# ** app
from ..interfaces.backup import BackupService
from ..mappers.backup import BackupAggregate, BackupMondayObject

# *** constants

# ** constant: default_backup_config
DEFAULT_BACKUP_CONFIG = 'app/assets/backup.yml'

# ** constant: default_monday_board_id
DEFAULT_MONDAY_BOARD_ID = '18439719895'

# ** constant: default_page_limit
DEFAULT_PAGE_LIMIT = 100

# ** constant: max_list_items
MAX_LIST_ITEMS = 500

# ** constant: default_column_titles
DEFAULT_COLUMN_TITLES = {
    'project_id': 'Project ID',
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
    Read-only monday.com repository for BackupRecord catalog rows.

    Board id comes from MONDAY_BOARD_ID, constructor, or backup.yml.
    The API key comes from MONDAY_API_KEY (or constructor) and is never
    logged. Column fields are resolved by title from backup.yml.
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

        :param monday_api_key: Optional API key; env MONDAY_API_KEY otherwise.
        :type monday_api_key: Optional[str]
        :param board_id: Optional board id; env then config then default.
        :type board_id: Optional[str]
        :param backup_config: Path to the backup YAML mapping file.
        :type backup_config: str
        :param column_titles: Optional field-to-title overrides.
        :type column_titles: Optional[Dict[str, str]]
        '''

        # Resolve the API key from the constructor or the environment.
        if monday_api_key is None:
            monday_api_key = os.environ.get('MONDAY_API_KEY')
        self._monday_api_key = (
            monday_api_key.strip() if isinstance(monday_api_key, str) else ''
        )

        # Load optional YAML mapping so column titles are easy to change.
        config = _load_backup_config(backup_config)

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
