"""Lit Review Backup Monday Repository Tests"""

# *** imports

# ** core
from pathlib import Path

# ** infra
import pytest
import yaml
from unittest import mock

# ** app
from tiferet.assets import TiferetError
from tiferet_monday.assets import error as monday_error
from tiferet_monday.domain.item import Item, ItemPage
from tiferet_monday.repos.core import MondayApiError

from app.mappers.backup import BackupMondayObject
from app.repos.backup import (
    COMPLEXITY_BUDGET_EXHAUSTED_ID,
    MONDAY_API_ERROR_ID,
    MONDAY_API_KEY_MISSING_ID,
    MONDAY_BOARD_UNAVAILABLE_ID,
    BACKUP_STORE_MISSING_ID,
    BACKUP_UPLOAD_FAILED_ID,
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

# *** fixtures

# ** fixture: repo
@pytest.fixture
def repo() -> BackupMondayRepository:
    '''
    Build a backup repository with a test key and mocked monday methods.

    :return: A backup monday repository.
    :rtype: BackupMondayRepository
    '''

    # Construct against the default board with a non-empty test key.
    instance = BackupMondayRepository(monday_api_key='test-key')
    instance.execute_query = mock.Mock()
    instance.get_boards = mock.Mock(return_value=[{'id': '18439719895'}])
    instance.query_columns = mock.Mock(return_value=BOARD_COLUMNS)
    instance.query_items_page = mock.Mock()
    instance.query_item_detail = mock.Mock()
    instance.create_item = mock.Mock()
    instance.add_file_to_column = mock.Mock()
    instance.change_simple_column_value = mock.Mock()
    return instance


# ** helper: listed_item
def _listed_item(item_id: str, name: str, board_id: str = '18439719895') -> Item:
    '''
    Build a tiferet-monday listed item with identity fields only.

    :param item_id: The monday item identifier.
    :type item_id: str
    :param name: The monday item name.
    :type name: str
    :param board_id: The board identifier.
    :type board_id: str
    :return: A listed item.
    :rtype: Item
    '''

    # Listing returns identity fields; column values come from item detail.
    return Item(id=item_id, name=name, board_id=board_id)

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
    assert backup.project_store is None
    assert backup.series is None
    assert backup.path is None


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

    # Listing returns identity rows; detail hydrates column values.
    repo.query_items_page.return_value = ItemPage(
        items=[_listed_item('111', 'default-backup')],
        cursor=None,
    )
    repo.query_item_detail.return_value = SAMPLE_ITEM

    # Filter to the matching project.
    matched = repo.list(project_id='default')
    assert len(matched) == 1
    assert matched[0].project_id == 'default'

    # A different project yields an empty list without a second board query.
    assert repo.list(project_id='other') == []
    repo.get_boards.assert_called_once()


# ** test: test_list_skips_footer_row
def test_list_skips_footer_row(repo):
    '''
    list ignores a trailing Sequence sum row with no name or id.

    :param repo: The mocked backup repository.
    :type repo: BackupMondayRepository
    '''

    # The page includes a backup and a footer with no name or id.
    repo.query_items_page.return_value = ItemPage(
        items=[
            _listed_item('111', 'default-backup'),
            _listed_item('', ''),
        ],
        cursor=None,
    )
    repo.query_item_detail.return_value = SAMPLE_ITEM

    # The footer is not mapped as a backup.
    records = repo.list()
    assert [record.id for record in records] == ['111']
    repo.query_item_detail.assert_called_once_with('111')


# ** test: test_list_follows_cursor_until_cap
def test_list_follows_cursor_until_cap(repo):
    '''
    list follows items_page cursors across pages.

    :param repo: The mocked backup repository.
    :type repo: BackupMondayRepository
    '''

    # Two pages of one item each, then a null cursor.
    page_two = dict(SAMPLE_ITEM, id='222', name='second')
    repo.query_items_page.side_effect = [
        ItemPage(items=[_listed_item('111', 'default-backup')], cursor='next'),
        ItemPage(items=[_listed_item('222', 'second')], cursor=None),
    ]
    repo.query_item_detail.side_effect = [SAMPLE_ITEM, page_two]

    # Both pages are returned.
    records = repo.list()
    assert [record.id for record in records] == ['111', '222']
    assert repo.query_items_page.call_count == 2


# ** test: test_get_rejects_item_on_other_board
def test_get_rejects_item_on_other_board(repo):
    '''
    get returns None when the item belongs to a different board.

    :param repo: The mocked backup repository.
    :type repo: BackupMondayRepository
    '''

    # The item is on another board.
    other = dict(SAMPLE_ITEM, board={'id': '999'})
    repo.query_item_detail.return_value = other

    # The foreign item is not leaked.
    assert repo.get('111') is None


# ** test: test_get_missing_item_returns_none
def test_get_missing_item_returns_none(repo):
    '''
    get returns None when monday returns no item.

    :param repo: The mocked backup repository.
    :type repo: BackupMondayRepository
    '''

    # Item detail returns no row.
    repo.query_item_detail.return_value = None

    # A missing id is not an API error.
    assert repo.get('0') is None


# ** test: test_api_key_reads_synthetic_env_file
def test_api_key_reads_synthetic_env_file(tmp_path, monkeypatch):
    '''
    An unset constructor key can come from a synthetic ``.env`` file.

    :param tmp_path: Pytest temporary directory.
    :type tmp_path: Path
    :param monkeypatch: Pytest monkeypatch fixture.
    :type monkeypatch: pytest.MonkeyPatch
    '''

    # Keep the process environment empty and supply a synthetic file key.
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv('MONDAY_API_KEY', raising=False)
    (tmp_path / '.env').write_text('MONDAY_API_KEY=file-test-key\n', encoding='utf-8')

    repo = BackupMondayRepository()

    assert repo.has_api_key() is True
    assert repo._monday_api_key == 'file-test-key'


# ** test: test_api_key_process_environment_wins_over_env_file
def test_api_key_process_environment_wins_over_env_file(tmp_path, monkeypatch):
    '''
    A process ``MONDAY_API_KEY`` wins over the same name in ``.env``.

    :param tmp_path: Pytest temporary directory.
    :type tmp_path: Path
    :param monkeypatch: Pytest monkeypatch fixture.
    :type monkeypatch: pytest.MonkeyPatch
    '''

    # Put different synthetic values in the process and the file.
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('MONDAY_API_KEY', 'process-test-key')
    (tmp_path / '.env').write_text('MONDAY_API_KEY=file-test-key\n', encoding='utf-8')

    repo = BackupMondayRepository()

    assert repo._monday_api_key == 'process-test-key'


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
    repo.get_boards = mock.Mock()
    repo.query_items_page = mock.Mock()
    repo.query_item_detail = mock.Mock()

    # list and get fail with the same catalogued error and no HTTP call.
    with pytest.raises(TiferetError) as exc_info:
        repo.list()
    assert exc_info.value.error_code == MONDAY_API_KEY_MISSING_ID
    assert 'test-key' not in str(exc_info.value)
    with pytest.raises(TiferetError) as exc_info:
        repo.get('111')
    assert exc_info.value.error_code == MONDAY_API_KEY_MISSING_ID
    repo.execute_query.assert_not_called()
    repo.get_boards.assert_not_called()
    repo.query_items_page.assert_not_called()
    repo.query_item_detail.assert_not_called()


# ** test: test_complexity_budget_maps_to_tiferet_error
def test_complexity_budget_maps_to_tiferet_error(repo):
    '''
    COMPLEXITY_BUDGET_EXHAUSTED from the proxy becomes a TiferetError.

    :param repo: The mocked backup repository.
    :type repo: BackupMondayRepository
    '''

    # The transport raises the monday complexity error.
    repo.get_boards.side_effect = MondayApiError(
        monday_error.COMPLEXITY_BUDGET_EXHAUSTED_ID,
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

    # The transport raises a generic monday error with GraphQL detail.
    repo.get_boards.side_effect = MondayApiError(
        monday_error.MONDAY_API_ERROR_ID,
        'boom',
        errors=[{'message': 'invalid board relation column'}],
    )

    # The catalogued Tiferet error keeps the underlying Monday message.
    with pytest.raises(TiferetError) as exc_info:
        repo.list()
    assert exc_info.value.error_code == MONDAY_API_ERROR_ID
    assert exc_info.value.kwargs['monday_message'] == 'invalid board relation column'
    assert exc_info.value.kwargs['monday_errors'] == [
        {'message': 'invalid board relation column'},
    ]

    # The catalogued API text includes that Monday message.
    errors = yaml.safe_load(
        Path('app/assets/error.yml').read_text(encoding='utf-8')
    )
    text = errors['errors']['MONDAY_API_ERROR']['message'][0]['text']
    assert text.format(**exc_info.value.kwargs) == (
        'A Monday.com API error occurred: invalid board relation column.'
    )


# ** test: test_missing_board_raises_unavailable
def test_missing_board_raises_unavailable(repo):
    '''
    An empty boards payload raises MONDAY_BOARD_UNAVAILABLE.

    :param repo: The mocked backup repository.
    :type repo: BackupMondayRepository
    '''

    # monday returned no board for the configured id.
    repo.get_boards.return_value = []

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


# ** test: test_from_item_maps_live_store_backups_columns
def test_from_item_maps_live_store_backups_columns():
    '''
    Live Store Backups titles map Project store, Series, and Path.
    '''

    # Map a live-board item whose Project store is the catalog name.
    item = {
        'id': '333',
        'name': 'lit_review.20.h5',
        'column_values': [
            {'id': 'text_store', 'text': 'Default', 'type': 'text'},
            {'id': 'text_series', 'text': '.backup/', 'type': 'text'},
            {'id': 'text_path', 'text': '.backup/lit_review.20.h5', 'type': 'text'},
            {'id': 'numbers_sequence', 'text': '20', 'type': 'numbers'},
            {'id': 'status_state', 'text': 'Current', 'type': 'status'},
        ],
    }
    column_ids = {
        'project_store': 'text_store',
        'series': 'text_series',
        'path': 'text_path',
        'sequence': 'numbers_sequence',
        'state': 'status_state',
    }
    backup = BackupMondayObject.from_item(item, column_ids).map()

    # Live columns populate the catalog row even without Project ID.
    assert backup.name == 'lit_review.20.h5'
    assert backup.project_store == 'Default'
    assert backup.series == '.backup/'
    assert backup.path == '.backup/lit_review.20.h5'
    assert backup.sequence == 20
    assert backup.state == 'Current'


# ** test: test_from_item_maps_project_store_board_relation
def test_from_item_maps_project_store_board_relation():
    '''
    A board-relation Project store maps from display_value, not text.
    '''

    # Monday returns null text for connect-boards columns.
    item = {
        'id': '333',
        'name': 'lit_review.20.h5',
        'column_values': [
            {
                'id': 'connect_store',
                'text': None,
                'type': 'board_relation',
                'display_value': 'Default',
                'linked_item_ids': ['777'],
            },
        ],
    }
    backup = BackupMondayObject.from_item(
        item,
        {'project_store': 'connect_store'},
    ).map()

    # The linked project name is the catalog project store.
    assert backup.project_store == 'Default'


# ** test: test_save_snapshot_copies_store_without_api_key
def test_save_snapshot_copies_store_without_api_key(tmp_path, monkeypatch):
    '''
    save_snapshot copies the HDF5 store locally and does not need monday.

    :param tmp_path: Pytest temporary directory.
    :type tmp_path: Path
    :param monkeypatch: Pytest monkeypatch fixture.
    :type monkeypatch: pytest.MonkeyPatch
    '''

    # Work in an isolated directory with a fake store file.
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv('MONDAY_API_KEY', raising=False)
    store = tmp_path / 'lit_review.h5'
    store.write_bytes(b'hdf5-bytes')
    repo = BackupMondayRepository(monday_api_key='')
    repo.execute_query = mock.Mock()
    repo.get_boards = mock.Mock()
    repo.query_items_page = mock.Mock()

    # Save twice; the second snapshot gets the next sequence and does not overwrite.
    first = repo.save_snapshot('default', 'Default', str(store))
    second = repo.save_snapshot('default', 'Default', str(store), backup_version=first.sequence)

    # Local files follow {stem}.{n}.h5 and monday was never called.
    assert first.path == '.backup/lit_review.1.h5'
    assert second.path == '.backup/lit_review.2.h5'
    assert (tmp_path / first.path).read_bytes() == b'hdf5-bytes'
    assert (tmp_path / second.path).is_file()
    assert first.checksum
    repo.execute_query.assert_not_called()
    repo.get_boards.assert_not_called()
    repo.query_items_page.assert_not_called()


# ** test: test_save_snapshot_missing_store_raises
def test_save_snapshot_missing_store_raises(tmp_path, monkeypatch):
    '''
    save_snapshot raises BACKUP_STORE_MISSING when the HDF5 file is absent.

    :param tmp_path: Pytest temporary directory.
    :type tmp_path: Path
    :param monkeypatch: Pytest monkeypatch fixture.
    :type monkeypatch: pytest.MonkeyPatch
    '''

    # No store file exists at the catalog path.
    monkeypatch.chdir(tmp_path)
    repo = BackupMondayRepository(monday_api_key='')

    # Saving a missing store fails before any copy.
    with pytest.raises(TiferetError) as exc_info:
        repo.save_snapshot('default', 'Default', str(tmp_path / 'missing.h5'))
    assert exc_info.value.error_code == BACKUP_STORE_MISSING_ID


# ** test: test_upload_snapshot_missing_key_raises_before_http
def test_upload_snapshot_missing_key_raises_before_http(tmp_path, monkeypatch):
    '''
    upload_snapshot raises MONDAY_API_KEY_MISSING before any HTTP call.

    :param tmp_path: Pytest temporary directory.
    :type tmp_path: Path
    :param monkeypatch: Pytest monkeypatch fixture.
    :type monkeypatch: pytest.MonkeyPatch
    '''

    # A local snapshot exists, but no API key is configured.
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv('MONDAY_API_KEY', raising=False)
    snapshot_path = tmp_path / '.backup' / 'lit_review.1.h5'
    snapshot_path.parent.mkdir()
    snapshot_path.write_bytes(b'hdf5-bytes')
    repo = BackupMondayRepository(monday_api_key='')
    repo.execute_query = mock.Mock()
    repo.create_item = mock.Mock()
    repo.add_file_to_column = mock.Mock()
    from app.mappers.backup import LocalBackupAggregate
    snapshot = LocalBackupAggregate(
        project_id='default',
        project_store='Default',
        name='lit_review.1.h5',
        series='.backup/',
        path=str(snapshot_path),
        sequence=1,
        checksum='abc',
        size_bytes=10,
        saved_at=1767225600,
    )

    # Upload fails with the catalogued missing-key error.
    with pytest.raises(TiferetError) as exc_info:
        repo.upload_snapshot(snapshot)
    assert exc_info.value.error_code == MONDAY_API_KEY_MISSING_ID
    repo.execute_query.assert_not_called()
    repo.create_item.assert_not_called()
    repo.add_file_to_column.assert_not_called()


# ** test: test_upload_snapshot_creates_item_and_uploads_file
def test_upload_snapshot_creates_item_and_uploads_file(repo, tmp_path):
    '''
    upload_snapshot creates a monday item and posts the HDF5 file.

    :param repo: The mocked backup repository.
    :type repo: BackupMondayRepository
    :param tmp_path: Pytest temporary directory.
    :type tmp_path: Path
    '''

    # Point the snapshot at a real local file.
    snapshot_path = tmp_path / 'lit_review.21.h5'
    snapshot_path.write_bytes(b'hdf5-bytes')
    from app.mappers.backup import LocalBackupAggregate
    snapshot = LocalBackupAggregate(
        project_id='default',
        project_store='Default',
        name='lit_review.21.h5',
        series='.backup/',
        path=str(snapshot_path),
        sequence=21,
        checksum='abc',
        size_bytes=10,
        saved_at=1767225600,
    )
    created_item = dict(SAMPLE_ITEM, id='444', name='lit_review.21.h5')
    repo.create_item.return_value = {'id': '444', 'name': 'lit_review.21.h5'}
    repo.query_items_page.return_value = ItemPage(
        items=[_listed_item('444', 'lit_review.21.h5')],
        cursor=None,
    )
    repo.query_item_detail.return_value = created_item
    repo.add_file_to_column.return_value = {'id': '9001'}

    # Upload the snapshot through mocked monday repository methods.
    created = repo.upload_snapshot(snapshot)

    # The new monday row is returned after the library file upload.
    assert created.id == '444'
    assert created.name == 'lit_review.21.h5'
    repo.create_item.assert_called_once()
    repo.add_file_to_column.assert_called_once()
    upload_kwargs = repo.add_file_to_column.call_args.kwargs
    assert upload_kwargs['item_id'] == '444'
    assert upload_kwargs['column_id'] == 'files_database'
    assert upload_kwargs['filename'] == 'lit_review.21.h5'


# ** test: test_upload_snapshot_links_project_store_board_relation
def test_upload_snapshot_links_project_store_board_relation(repo, tmp_path):
    '''
    A board-relation Project store is written as linked Monday item ids.

    :param repo: The mocked backup repository.
    :type repo: BackupMondayRepository
    :param tmp_path: Pytest temporary directory.
    :type tmp_path: Path
    '''

    # The live Project store column connects to a project board.
    repo.query_columns.return_value = BOARD_COLUMNS + [
        {
            'id': 'connect_store',
            'title': 'Project store',
            'type': 'board_relation',
            'settings': {'boardIds': [555]},
        },
    ]
    snapshot_path = tmp_path / 'lit_review.21.h5'
    snapshot_path.write_bytes(b'hdf5-bytes')
    from app.mappers.backup import LocalBackupAggregate
    snapshot = LocalBackupAggregate(
        project_id='default',
        project_store='Default',
        name='lit_review.21.h5',
        series='.backup/',
        path=str(snapshot_path),
        sequence=21,
        checksum='abc',
        size_bytes=10,
        saved_at=1767225600,
    )
    created_item = dict(SAMPLE_ITEM, id='444', name='lit_review.21.h5')
    repo.create_item.return_value = {'id': '444', 'name': 'lit_review.21.h5'}
    repo.query_item_detail.return_value = created_item
    repo.add_file_to_column.return_value = {'id': '9001'}

    # Lookup uses the connected board; later listing uses Store Backups.
    def list_page(board_id, limit=100, cursor=None):
        if str(board_id) == '555':
            return ItemPage(
                items=[_listed_item('777', 'Default', board_id='555')],
                cursor=None,
            )
        return ItemPage(
            items=[_listed_item('444', 'lit_review.21.h5')],
            cursor=None,
        )

    repo.query_items_page.side_effect = list_page

    # Upload looks up Default and writes integer item ids.
    created = repo.upload_snapshot(snapshot)
    assert created.id == '444'
    create_kwargs = repo.create_item.call_args.kwargs
    assert create_kwargs['column_values']['connect_store'] == {'item_ids': [777]}


# ** test: test_upload_snapshot_missing_project_store_item_raises
def test_upload_snapshot_missing_project_store_item_raises(repo, tmp_path):
    '''
    Upload fails before create_item when the related project row is missing.

    :param repo: The mocked backup repository.
    :type repo: BackupMondayRepository
    :param tmp_path: Pytest temporary directory.
    :type tmp_path: Path
    '''

    # The connected project board has no Default item.
    repo.query_columns.return_value = BOARD_COLUMNS + [
        {
            'id': 'connect_store',
            'title': 'Project store',
            'type': 'board_relation',
            'settings': {'boardIds': [555]},
        },
    ]
    snapshot_path = tmp_path / 'lit_review.21.h5'
    snapshot_path.write_bytes(b'hdf5-bytes')
    from app.mappers.backup import LocalBackupAggregate
    snapshot = LocalBackupAggregate(
        project_id='default',
        project_store='Default',
        name='lit_review.21.h5',
        series='.backup/',
        path=str(snapshot_path),
        sequence=21,
        checksum='abc',
        size_bytes=10,
        saved_at=1767225600,
    )
    repo.query_items_page.return_value = ItemPage(items=[], cursor=None)

    # create_item must not run with a bare project name.
    with pytest.raises(TiferetError) as exc_info:
        repo.upload_snapshot(snapshot)
    assert exc_info.value.error_code == BACKUP_UPLOAD_FAILED_ID
    assert 'Default' in exc_info.value.kwargs['monday_message']
    repo.create_item.assert_not_called()
