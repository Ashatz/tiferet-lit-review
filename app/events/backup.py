"""Lit Review Backup Catalog Events"""

# *** imports

# ** core
import hashlib
from pathlib import Path
from time import time
from typing import List, Optional

# ** app
from tiferet import DomainEvent
from tiferet.assets import TiferetError

from ..interfaces.backup import BackupService
from ..interfaces.project import ProjectService
from ..mappers.backup import BackupAggregate, LocalBackupAggregate
from .project import PROJECT_NOT_FOUND_ID

# *** constants

# ** constant: backup_not_found_id
BACKUP_NOT_FOUND_ID = 'BACKUP_NOT_FOUND'

# ** constant: backup_file_not_found_id
BACKUP_FILE_NOT_FOUND_ID = 'BACKUP_FILE_NOT_FOUND'

# ** constant: monday_api_key_missing_id
MONDAY_API_KEY_MISSING_ID = 'MONDAY_API_KEY_MISSING'

# *** events

# ** event: backup_event
class BackupEvent(DomainEvent):
    '''
    Base event providing the shared BackupService dependency.
    '''

    # * attribute: backup_service
    backup_service: BackupService

    # * init
    def __init__(self, backup_service: BackupService) -> None:
        '''
        Initialize the BackupEvent.

        :param backup_service: The backup catalog service dependency.
        :type backup_service: BackupService
        '''

        # Set the backup catalog service dependency.
        self.backup_service = backup_service


# ** event: list_backups
class ListBackups(BackupEvent):
    '''
    List backup records from the configured monday board.
    '''

    # * attribute: project_service
    project_service: ProjectService

    # * init
    def __init__(self,
            backup_service: BackupService,
            project_service: ProjectService,
        ) -> None:
        '''
        Initialize the ListBackups event.

        :param backup_service: The backup catalog service dependency.
        :type backup_service: BackupService
        :param project_service: The project catalog service dependency.
        :type project_service: ProjectService
        '''

        # Initialize the shared backup service and catalog lookup.
        super().__init__(backup_service)
        self.project_service = project_service

    # * method: execute
    def execute(self, project_id: Optional[str] = None, **kwargs) -> List[BackupAggregate]:
        '''
        List backups, optionally filtered by catalog project id.

        :param project_id: Optional catalog project id to filter by.
        :type project_id: Optional[str]
        :param kwargs: Additional keyword arguments.
        :type kwargs: dict
        :return: Backup aggregates from the configured board.
        :rtype: List[BackupAggregate]
        '''

        # Load every board row, then filter in-process when asked.
        records = self.backup_service.list()
        if not project_id or not str(project_id).strip():
            return records

        # Match catalog id, Project store name, or the live store stem.
        wanted = str(project_id).strip()
        project = self.project_service.get(wanted)
        project_store = project.name if project is not None else wanted
        stem = Path(project.h5_file).stem if project is not None else wanted
        return [
            record for record in records
            if _record_matches_project(record, wanted, project_store, stem)
        ]


# ** event: get_backup
class GetBackup(BackupEvent):
    '''
    Retrieve one backup record by monday item id.
    '''

    # * method: execute
    @DomainEvent.parameters_required(['id'])
    def execute(self, id: str, **kwargs) -> BackupAggregate:
        '''
        Retrieve a backup by id.

        :param id: The monday item identifier.
        :type id: str
        :param kwargs: Additional keyword arguments.
        :type kwargs: dict
        :return: The backup aggregate.
        :rtype: BackupAggregate
        '''

        # Retrieve the backup from the configured board.
        backup = self.backup_service.get(id)

        # Verify the backup exists on this board.
        self.verify(
            backup is not None,
            BACKUP_NOT_FOUND_ID,
            message=f'Backup not found: {id}.',
            id=id,
        )

        # Return the backup.
        return backup


# ** event: save_backup
class SaveBackup(DomainEvent):
    '''
    Snapshot a project's HDF5 store into the local backup series.
    '''

    # * attribute: backup_service
    backup_service: BackupService

    # * attribute: project_service
    project_service: ProjectService

    # * init
    def __init__(self,
            backup_service: BackupService,
            project_service: ProjectService,
        ) -> None:
        '''
        Initialize the SaveBackup event.

        :param backup_service: The backup catalog service dependency.
        :type backup_service: BackupService
        :param project_service: The project catalog service dependency.
        :type project_service: ProjectService
        '''

        # Store catalog collaborators; save does not require monday.
        self.backup_service = backup_service
        self.project_service = project_service

    # * method: execute
    @DomainEvent.parameters_required(['project_id'])
    def execute(self, project_id: str, **kwargs) -> LocalBackupAggregate:
        '''
        Save a local backup of one project's HDF5 store.

        :param project_id: The catalog project identifier.
        :type project_id: str
        :param kwargs: Additional keyword arguments.
        :type kwargs: dict
        :return: The saved local backup snapshot.
        :rtype: LocalBackupAggregate
        '''

        # Resolve the catalog row before touching the store file.
        project = self.project_service.get(project_id)
        self.verify(
            project is not None,
            PROJECT_NOT_FOUND_ID,
            message=f'Project not found: {project_id}.',
            id=project_id,
        )

        # Copy the live store into .backup/{stem}.{n}.h5 and record pointers.
        snapshot = self.backup_service.save_snapshot(
            project_id=project.id,
            project_store=project.name,
            h5_file=project.h5_file,
            backup_version=project.backup_version,
        )
        project.set_attribute('backup_version', snapshot.sequence)
        project.set_attribute('last_backup_at', snapshot.saved_at)
        self.project_service.save(project)

        # Return the local snapshot.
        return snapshot


# ** event: upload_backup
class UploadBackup(DomainEvent):
    '''
    Upload a local backup snapshot to the monday Store Backups board.
    '''

    # * attribute: backup_service
    backup_service: BackupService

    # * attribute: project_service
    project_service: ProjectService

    # * init
    def __init__(self,
            backup_service: BackupService,
            project_service: ProjectService,
        ) -> None:
        '''
        Initialize the UploadBackup event.

        :param backup_service: The backup catalog service dependency.
        :type backup_service: BackupService
        :param project_service: The project catalog service dependency.
        :type project_service: ProjectService
        '''

        # Store catalog collaborators; upload requires monday.
        self.backup_service = backup_service
        self.project_service = project_service

    # * method: execute
    @DomainEvent.parameters_required(['project_id'])
    def execute(self,
            project_id: str,
            path: Optional[str] = None,
            **kwargs,
        ) -> BackupAggregate:
        '''
        Upload a project's backup to monday, saving locally first when needed.

        :param project_id: The catalog project identifier.
        :type project_id: str
        :param path: Optional path to an existing local snapshot.
        :type path: Optional[str]
        :param kwargs: Additional keyword arguments.
        :type kwargs: dict
        :return: The created monday backup record.
        :rtype: BackupAggregate
        '''

        # Upload cannot proceed without a monday key; fail before any save.
        self.verify(
            self.backup_service.has_api_key(),
            MONDAY_API_KEY_MISSING_ID,
            message='MONDAY_API_KEY is not set.',
        )

        # Resolve the catalog row before any local or monday write.
        project = self.project_service.get(project_id)
        self.verify(
            project is not None,
            PROJECT_NOT_FOUND_ID,
            message=f'Project not found: {project_id}.',
            id=project_id,
        )

        # Use a supplied snapshot, or save a fresh local copy first.
        if path and str(path).strip():
            snapshot = _snapshot_from_path(project, str(path).strip())
        else:
            snapshot = self.backup_service.save_snapshot(
                project_id=project.id,
                project_store=project.name,
                h5_file=project.h5_file,
                backup_version=project.backup_version,
            )

        # Create the monday item, upload the HDF5 file, and update the catalog.
        backup = self.backup_service.upload_snapshot(snapshot)
        project.set_attribute(
            'backup_version',
            backup.sequence if backup.sequence is not None else snapshot.sequence,
        )
        project.set_attribute(
            'last_backup_at',
            backup.created_at if backup.created_at is not None else int(time()),
        )
        self.project_service.save(project)

        # Return the monday catalog row.
        return backup


# *** functions

# ** function: _record_matches_project
def _record_matches_project(record: BackupAggregate,
        project_id: str,
        project_store: str,
        stem: str,
    ) -> bool:
    '''
    Return True when a backup row belongs to the given catalog project.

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

    # Match catalog id, Project store label, or {stem}.{n}.h5 item name.
    if record.project_id and record.project_id == project_id:
        return True
    store = (record.project_store or '').strip()
    if store and store.lower() in {project_id.strip().lower(), project_store.strip().lower()}:
        return True
    name = (record.name or '').strip()
    return name.startswith(f'{stem}.') and name.endswith('.h5')


# ** function: _snapshot_from_path
def _snapshot_from_path(project, path: str) -> LocalBackupAggregate:
    '''
    Build a local snapshot record from an existing backup file.

    :param project: The catalog project aggregate.
    :type project: ProjectAggregate
    :param path: Filesystem path of the snapshot to upload.
    :type path: str
    :return: A local backup snapshot describing that file.
    :rtype: LocalBackupAggregate
    '''

    # The supplied path must already exist.
    snapshot_path = Path(path)
    if not snapshot_path.is_file():
        TiferetError.raise_error(
            BACKUP_FILE_NOT_FOUND_ID,
            f'Backup file not found: {path}.',
            path=path,
        )

    # Derive sequence from {stem}.{n}.h5 when the name follows that pattern.
    stem = Path(project.h5_file).stem
    sequence = project.backup_version or 0
    name = snapshot_path.name
    prefix = f'{stem}.'
    if name.startswith(prefix) and name.endswith('.h5'):
        middle = name[len(prefix):-3]
        if middle.isdigit():
            sequence = int(middle)

    # Hash the existing file so upload can write Checksum when that column exists.
    digest = hashlib.sha256()
    with snapshot_path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    series = f'{snapshot_path.parent.as_posix().rstrip("/")}/'
    return LocalBackupAggregate(
        project_id=project.id,
        project_store=project.name,
        name=name,
        series=series if series != './' else '.backup/',
        path=snapshot_path.as_posix(),
        sequence=sequence if sequence else 1,
        checksum=digest.hexdigest(),
        size_bytes=snapshot_path.stat().st_size,
        saved_at=int(snapshot_path.stat().st_mtime),
    )
