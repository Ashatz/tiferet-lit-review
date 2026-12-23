"""Lit Review Backup Catalog Event Tests"""

# *** imports

# ** infra
import pytest
from unittest import mock

# ** app
from tiferet import DomainEvent
from tiferet.assets import TiferetError

from app.events.backup import (
    BACKUP_NOT_FOUND_ID,
    MONDAY_API_KEY_MISSING_ID,
    GetBackup,
    ListBackups,
    SaveBackup,
    UploadBackup,
)
from app.events.project import PROJECT_NOT_FOUND_ID
from app.interfaces.backup import BackupService
from app.interfaces.project import ProjectService
from app.mappers.backup import BackupAggregate, LocalBackupAggregate
from app.mappers.project import ProjectAggregate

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
    service.has_api_key.return_value = False
    return service


# ** fixture: project
@pytest.fixture
def project() -> ProjectAggregate:
    '''
    Build a sample catalog project.

    :return: A project aggregate.
    :rtype: ProjectAggregate
    '''

    # Return the default catalog row used by save/upload tests.
    return ProjectAggregate(
        id='default',
        name='Default',
        h5_file='.lit_review/lit_review.h5',
    )


# ** fixture: project_service
@pytest.fixture
def project_service(project) -> mock.Mock:
    '''
    Build a mocked project catalog service.

    :param project: The sample project fixture.
    :type project: ProjectAggregate
    :return: A mocked ProjectService.
    :rtype: mock.Mock
    '''

    # Mock catalog lookup and save.
    service = mock.Mock(spec=ProjectService)
    service.get.return_value = project
    return service


# ** fixture: snapshot
@pytest.fixture
def snapshot() -> LocalBackupAggregate:
    '''
    Build a sample local backup snapshot.

    :return: A local backup aggregate.
    :rtype: LocalBackupAggregate
    '''

    # Return a saved snapshot used by upload tests.
    return LocalBackupAggregate(
        project_id='default',
        project_store='Default',
        name='lit_review.21.h5',
        series='.backup/',
        path='.backup/lit_review.21.h5',
        sequence=21,
        checksum='abc',
        size_bytes=12,
        saved_at=1767225600,
    )

# *** tests

# ** test: test_list_backups_delegates_to_service
def test_list_backups_delegates_to_service(backup_service, project_service, backup):
    '''
    ListBackups returns repository rows and forwards an optional project filter.

    :param backup_service: The mocked backup catalog service.
    :type backup_service: mock.Mock
    :param project_service: The mocked project catalog service.
    :type project_service: mock.Mock
    :param backup: The sample backup fixture.
    :type backup: BackupAggregate
    '''

    # List with an optional project filter.
    backup.project_id = 'default'
    result = DomainEvent.handle(
        ListBackups,
        dependencies={
            'backup_service': backup_service,
            'project_service': project_service,
        },
        project_id='default',
    )

    # The event loads board rows and keeps those that match the project.
    backup_service.list.assert_called_once_with()
    project_service.get.assert_called_once_with('default')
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


# ** test: test_save_backup_updates_catalog_pointers
def test_save_backup_updates_catalog_pointers(
        backup_service,
        project_service,
        project,
        snapshot,
    ):
    '''
    SaveBackup snapshots the store and writes catalog backup pointers.

    :param backup_service: The mocked backup catalog service.
    :type backup_service: mock.Mock
    :param project_service: The mocked project catalog service.
    :type project_service: mock.Mock
    :param project: The sample project fixture.
    :type project: ProjectAggregate
    :param snapshot: The sample local snapshot fixture.
    :type snapshot: LocalBackupAggregate
    '''

    # The repository returns a local snapshot.
    backup_service.save_snapshot.return_value = snapshot

    # Save the default project.
    result = DomainEvent.handle(
        SaveBackup,
        dependencies={
            'backup_service': backup_service,
            'project_service': project_service,
        },
        project_id='default',
    )

    # Catalog pointers follow the snapshot sequence and timestamp.
    backup_service.save_snapshot.assert_called_once()
    project_service.save.assert_called_once()
    assert project.backup_version == 21
    assert project.last_backup_at == 1767225600
    assert result == snapshot


# ** test: test_save_backup_missing_project_raises
def test_save_backup_missing_project_raises(backup_service, project_service):
    '''
    SaveBackup raises PROJECT_NOT_FOUND when the catalog has no row.

    :param backup_service: The mocked backup catalog service.
    :type backup_service: mock.Mock
    :param project_service: The mocked project catalog service.
    :type project_service: mock.Mock
    '''

    # The catalog has no matching project.
    project_service.get.return_value = None

    # Execute and expect PROJECT_NOT_FOUND.
    with pytest.raises(TiferetError) as exc_info:
        DomainEvent.handle(
            SaveBackup,
            dependencies={
                'backup_service': backup_service,
                'project_service': project_service,
            },
            project_id='missing',
        )

    # No snapshot is written for an unknown project.
    assert exc_info.value.error_code == PROJECT_NOT_FOUND_ID
    backup_service.save_snapshot.assert_not_called()


# ** test: test_upload_backup_saves_then_uploads
def test_upload_backup_saves_then_uploads(
        backup_service,
        project_service,
        snapshot,
        backup,
    ):
    '''
    UploadBackup saves a local snapshot when no path is supplied.

    :param backup_service: The mocked backup catalog service.
    :type backup_service: mock.Mock
    :param project_service: The mocked project catalog service.
    :type project_service: mock.Mock
    :param snapshot: The sample local snapshot fixture.
    :type snapshot: LocalBackupAggregate
    :param backup: The sample backup fixture.
    :type backup: BackupAggregate
    '''

    # Save then upload through the repository.
    backup_service.has_api_key.return_value = True
    backup_service.save_snapshot.return_value = snapshot
    backup.sequence = 21
    backup.created_at = 1767225600
    backup_service.upload_snapshot.return_value = backup

    # Upload the default project with no explicit path.
    result = DomainEvent.handle(
        UploadBackup,
        dependencies={
            'backup_service': backup_service,
            'project_service': project_service,
        },
        project_id='default',
    )

    # A fresh snapshot is uploaded and the monday row is returned.
    backup_service.save_snapshot.assert_called_once()
    backup_service.upload_snapshot.assert_called_once_with(snapshot)
    assert result == backup


# ** test: test_upload_backup_missing_key_does_not_save
def test_upload_backup_missing_key_does_not_save(backup_service, project_service):
    '''
    UploadBackup raises MONDAY_API_KEY_MISSING before writing a snapshot.

    :param backup_service: The mocked backup catalog service.
    :type backup_service: mock.Mock
    :param project_service: The mocked project catalog service.
    :type project_service: mock.Mock
    '''

    # No monday key is configured.
    backup_service.has_api_key.return_value = False

    # Execute and expect the catalogued missing-key error.
    with pytest.raises(TiferetError) as exc_info:
        DomainEvent.handle(
            UploadBackup,
            dependencies={
                'backup_service': backup_service,
                'project_service': project_service,
            },
            project_id='default',
        )

    # No local snapshot is written when upload cannot reach monday.
    assert exc_info.value.error_code == MONDAY_API_KEY_MISSING_ID
    backup_service.save_snapshot.assert_not_called()
    backup_service.upload_snapshot.assert_not_called()
