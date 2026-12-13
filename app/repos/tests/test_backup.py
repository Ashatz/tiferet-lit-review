"""Lit Review Backup Monday Repository Tests"""

# *** imports

# ** infra
import pytest
from unittest import mock

# ** app
from tiferet.assets import TiferetError
from tiferet_monday.assets import constants as monday_const
from tiferet_monday.repos.settings import MondayApiError

from app.mappers.backup import BackupMondayObject
from app.repos.backup import (
    COMPLEXITY_BUDGET_EXHAUSTED_ID,
    MONDAY_API_ERROR_ID,
    MONDAY_API_KEY_MISSING_ID,
    MONDAY_BOARD_UNAVAILABLE_ID,
    BackupMondayRepository,
)

# *** constants

# ** constant: column_ids
COLUMN_IDS = {
    'project_id': 'text_project',
    'sequence': 'numbers_sequence',
    'database_asset_id': 'files_database',
    'state': 'status_state',
    'checksum': 'text_checksum',
    'size_bytes': 'numbers_size',
    'catalog_asset_id': 'files_catalog',
    'created_at': 'creation_log',
}

# ** constant: sample_item
SAMPLE_ITEM = {
    'id': '111',
    'name': 'default-backup',
    'board': {'id': '18439719895'},
    'column_values': [
        {'id': 'text_project', 'text': 'default', 'type': 'text'},
        {'id': 'numbers_sequence', 'text': '3', 'type': 'numbers'},
        {
            'id': 'files_database',
            'text': 'store.h5',
            'type': 'file',
            'files': [{'asset_id': '9001'}],
        },
        {'id': 'status_state', 'text': 'Current', 'type': 'status'},
        {'id': 'text_checksum', 'text': 'abc123', 'type': 'text'},
        {'id': 'numbers_size', 'text': '2048', 'type': 'numbers'},
        {
            'id': 'files_catalog',
            'text': 'projects.yml',
            'type': 'file',
            'files': [{'asset_id': '9002'}],
        },
        {
            'id': 'creation_log',
            'text': '2026-01-01 00:00:00 UTC',
            'type': 'creation_log',
            'created_at': '2026-01-01T00:00:00Z',
        },
        {'id': 'unknown_col', 'text': 'ignored', 'type': 'text'},
        {'id': 'series_col', 'text': 'dropped', 'type': 'text'},
    ],
}

# ** constant: board_columns
BOARD_COLUMNS = [
    {'id': 'text_project', 'title': 'Project ID', 'type': 'text'},
    {'id': 'numbers_sequence', 'title': 'Sequence', 'type': 'numbers'},
    {'id': 'files_database', 'title': 'Database', 'type': 'file'},
    {'id': 'status_state', 'title': 'State', 'type': 'status'},
    {'id': 'text_checksum', 'title': 'Checksum', 'type': 'text'},
    {'id': 'numbers_size', 'title': 'Size', 'type': 'numbers'},
    {'id': 'files_catalog', 'title': 'Catalog', 'type': 'file'},
    {'id': 'creation_log', 'title': 'Created', 'type': 'creation_log'},
    {'id': 'extra', 'title': 'Notes', 'type': 'text'},
]

# ** constant: footer_item
FOOTER_ITEM = {
    'id': '',
    'name': '',
    'board': {'id': '18439719895'},
    'column_values': [
        {'id': 'numbers_sequence', 'text': '3', 'type': 'numbers'},
    ],
}

# *** fixtures

# ** fixture: repo
@pytest.fixture
def repo() -> BackupMondayRepository:
    '''
    Build a backup repository with a test key and mocked GraphQL transport.

    :return: A backup monday repository.
    :rtype: BackupMondayRepository
    '''

    # Construct against the default board with a non-empty test key.
    instance = BackupMondayRepository(monday_api_key='test-key')
    instance.execute_query = mock.Mock()
    return instance

# *** tests

# ** test: test_from_item_maps_known_columns_and_ignores_unknown
def test_from_item_maps_known_columns_and_ignores_unknown():
    '''
    Known titles map onto BackupRecord fields; unknown columns are ignored.
    '''

    # Map a fully populated monday item.
    backup = BackupMondayObject.from_item(SAMPLE_ITEM, COLUMN_IDS).map()

    # Each configured field is populated from its column.
    assert backup.id == '111'
    assert backup.name == 'default-backup'
    assert backup.project_id == 'default'
    assert backup.sequence == 3
    assert backup.state == 'Current'
    assert backup.checksum == 'abc123'
    assert backup.size_bytes == 2048
    assert backup.created_at == 1767225600
    assert backup.database_asset_id == '9001'
    assert backup.catalog_asset_id == '9002'


# ** test: test_from_item_missing_columns_are_none
def test_from_item_missing_columns_are_none():
    '''
    Missing title mappings leave optional fields None.
    '''

    # Map an item when no column ids were resolved.
    item = {
        'id': '222',
        'name': 'sparse',
        'column_values': [],
    }
    backup = BackupMondayObject.from_item(item, {}).map()

    # Only identity fields are present.
    assert backup.id == '222'
    assert backup.name == 'sparse'
    assert backup.project_id is None
    assert backup.sequence is None
    assert backup.state is None
    assert backup.size_bytes is None
    assert backup.created_at is None
    assert backup.database_asset_id is None


# ** test: test_list_maps_items_and_filters_project
def test_list_maps_items_and_filters_project(repo):
    '''
    list maps a page of items and filters by catalog project id.

    :param repo: The mocked backup repository.
    :type repo: BackupMondayRepository
    '''

    # First call loads columns; second call returns one items page.
    repo.execute_query.side_effect = [
        [{'id': '18439719895', 'columns': BOARD_COLUMNS}],
        [{'items_page': {'cursor': None, 'items': [SAMPLE_ITEM]}}],
    ]

    # Filter to the matching project.
    matched = repo.list(project_id='default')
    assert len(matched) == 1
    assert matched[0].project_id == 'default'

    # A different project yields an empty list without a second board query.
    repo.execute_query.side_effect = [
        [{'items_page': {'cursor': None, 'items': [SAMPLE_ITEM]}}],
    ]
    assert repo.list(project_id='other') == []


# ** test: test_list_skips_footer_row
def test_list_skips_footer_row(repo):
    '''
    list ignores a trailing Sequence sum row with no name or id.

    :param repo: The mocked backup repository.
    :type repo: BackupMondayRepository
    '''

    # Columns succeed; the page includes a backup and a footer.
    repo.execute_query.side_effect = [
        [{'id': '18439719895', 'columns': BOARD_COLUMNS}],
        [{'items_page': {'cursor': None, 'items': [SAMPLE_ITEM, FOOTER_ITEM]}}],
    ]

    # The footer is not mapped as a backup.
    records = repo.list()
    assert [record.id for record in records] == ['111']


# ** test: test_list_follows_cursor_until_cap
def test_list_follows_cursor_until_cap(repo):
    '''
    list follows items_page cursors across pages.

    :param repo: The mocked backup repository.
    :type repo: BackupMondayRepository
    '''

    # Two pages of one item each, then a null cursor.
    page_two = dict(SAMPLE_ITEM, id='222', name='second')
    repo.execute_query.side_effect = [
        [{'id': '18439719895', 'columns': BOARD_COLUMNS}],
        [{'items_page': {'cursor': 'next', 'items': [SAMPLE_ITEM]}}],
        [{'items_page': {'cursor': None, 'items': [page_two]}}],
    ]

    # Both pages are returned.
    records = repo.list()
    assert [record.id for record in records] == ['111', '222']
    assert repo.execute_query.call_count == 3


# ** test: test_get_rejects_item_on_other_board
def test_get_rejects_item_on_other_board(repo):
    '''
    get returns None when the item belongs to a different board.

    :param repo: The mocked backup repository.
    :type repo: BackupMondayRepository
    '''

    # Columns succeed; the item is on another board.
    other = dict(SAMPLE_ITEM, board={'id': '999'})
    repo.execute_query.side_effect = [
        [{'id': '18439719895', 'columns': BOARD_COLUMNS}],
        [other],
    ]

    # The foreign item is not leaked.
    assert repo.get('111') is None


# ** test: test_get_missing_item_returns_none
def test_get_missing_item_returns_none(repo):
    '''
    get returns None when monday returns no item.

    :param repo: The mocked backup repository.
    :type repo: BackupMondayRepository
    '''

    # Columns succeed; items query is empty.
    repo.execute_query.side_effect = [
        [{'id': '18439719895', 'columns': BOARD_COLUMNS}],
        [],
    ]

    # A missing id is not an API error.
    assert repo.get('0') is None


# ** test: test_missing_key_raises_before_http
def test_missing_key_raises_before_http(monkeypatch):
    '''
    An unset API key raises MONDAY_API_KEY_MISSING before execute_query.

    :param monkeypatch: Pytest monkeypatch fixture.
    :type monkeypatch: pytest.MonkeyPatch
    '''

    # Ensure the environment cannot supply a key.
    monkeypatch.delenv('MONDAY_API_KEY', raising=False)
    repo = BackupMondayRepository(monday_api_key='')
    repo.execute_query = mock.Mock()

    # list and get fail with the same catalogued error and no HTTP call.
    with pytest.raises(TiferetError) as exc_info:
        repo.list()
    assert exc_info.value.error_code == MONDAY_API_KEY_MISSING_ID
    assert 'test-key' not in str(exc_info.value)
    with pytest.raises(TiferetError) as exc_info:
        repo.get('111')
    assert exc_info.value.error_code == MONDAY_API_KEY_MISSING_ID
    repo.execute_query.assert_not_called()


# ** test: test_complexity_budget_maps_to_tiferet_error
def test_complexity_budget_maps_to_tiferet_error(repo):
    '''
    COMPLEXITY_BUDGET_EXHAUSTED from the proxy becomes a TiferetError.

    :param repo: The mocked backup repository.
    :type repo: BackupMondayRepository
    '''

    # The transport raises the monday complexity error.
    repo.execute_query.side_effect = MondayApiError(
        monday_const.COMPLEXITY_BUDGET_EXHAUSTED_ID,
        'budget',
        12,
    )

    # The catalogued Tiferet error is raised instead of the proxy exception.
    with pytest.raises(TiferetError) as exc_info:
        repo.list()
    assert exc_info.value.error_code == COMPLEXITY_BUDGET_EXHAUSTED_ID


# ** test: test_monday_api_error_maps_to_tiferet_error
def test_monday_api_error_maps_to_tiferet_error(repo):
    '''
    Generic monday GraphQL errors become MONDAY_API_ERROR.

    :param repo: The mocked backup repository.
    :type repo: BackupMondayRepository
    '''

    # The transport raises a generic monday error.
    repo.execute_query.side_effect = MondayApiError(
        monday_const.MONDAY_API_ERROR_ID,
        'boom',
    )

    # The catalogued Tiferet error is raised.
    with pytest.raises(TiferetError) as exc_info:
        repo.list()
    assert exc_info.value.error_code == MONDAY_API_ERROR_ID


# ** test: test_missing_board_raises_unavailable
def test_missing_board_raises_unavailable(repo):
    '''
    An empty boards payload raises MONDAY_BOARD_UNAVAILABLE.

    :param repo: The mocked backup repository.
    :type repo: BackupMondayRepository
    '''

    # monday returned no board for the configured id.
    repo.execute_query.return_value = []

    # Listing cannot proceed without the board.
    with pytest.raises(TiferetError) as exc_info:
        repo.list()
    assert exc_info.value.error_code == MONDAY_BOARD_UNAVAILABLE_ID


# ** test: test_env_board_id_overrides_default
def test_env_board_id_overrides_default(monkeypatch):
    '''
    MONDAY_BOARD_ID overrides the Store Backups default.

    :param monkeypatch: Pytest monkeypatch fixture.
    :type monkeypatch: pytest.MonkeyPatch
    '''

    # Set a non-default board id in the environment.
    monkeypatch.setenv('MONDAY_BOARD_ID', '999')
    repo = BackupMondayRepository(monday_api_key='test-key')

    # The configured board is the env value, not the default.
    assert repo.board_id == '999'
