"""Lit Review Backup Catalog Event Tests"""

# *** imports

# ** infra
import pytest
from unittest import mock

# ** app
from tiferet import DomainEvent
from tiferet.assets import TiferetError

from app.events.backup import BACKUP_NOT_FOUND_ID, GetBackup, ListBackups
from app.interfaces.backup import BackupService
from app.mappers.backup import BackupAggregate

# *** fixtures

# ** fixture: backup
@pytest.fixture
def backup() -> BackupAggregate:
    '''
    Build a sample backup catalog record.

    :return: A backup aggregate.
    :rtype: BackupAggregate
    '''

    # Return a catalog record used by get/list tests.
    return BackupAggregate(
        id='111',
        name='default-backup',
        project_id='default',
    )


# ** fixture: backup_service
@pytest.fixture
def backup_service(backup) -> mock.Mock:
    '''
    Build a mocked backup catalog service.

    :param backup: The sample backup fixture.
    :type backup: BackupAggregate
    :return: A mocked BackupService.
    :rtype: mock.Mock
    '''

    # Mock the catalog interface.
    service = mock.Mock(spec=BackupService)
    service.list.return_value = [backup]
    service.get.return_value = backup
    return service

# *** tests

# ** test: test_list_backups_delegates_to_service
def test_list_backups_delegates_to_service(backup_service, backup):
    '''
    ListBackups returns repository rows and forwards an optional project filter.

    :param backup_service: The mocked backup catalog service.
    :type backup_service: mock.Mock
    :param backup: The sample backup fixture.
    :type backup: BackupAggregate
    '''

    # List with an optional project filter.
    result = DomainEvent.handle(
        ListBackups,
        dependencies={'backup_service': backup_service},
        project_id='default',
    )

    # The repository is the only collaborator consulted.
    backup_service.list.assert_called_once_with(project_id='default')
    assert result == [backup]


# ** test: test_get_backup_missing_raises
def test_get_backup_missing_raises(backup_service):
    '''
    GetBackup raises BACKUP_NOT_FOUND when the board has no matching item.

    :param backup_service: The mocked backup catalog service.
    :type backup_service: mock.Mock
    '''

    # The board has no matching row.
    backup_service.get.return_value = None

    # Execute and expect BACKUP_NOT_FOUND.
    with pytest.raises(TiferetError) as exc_info:
        DomainEvent.handle(
            GetBackup,
            dependencies={'backup_service': backup_service},
            id='missing',
        )

    # Assert the structured error.
    assert exc_info.value.error_code == BACKUP_NOT_FOUND_ID
