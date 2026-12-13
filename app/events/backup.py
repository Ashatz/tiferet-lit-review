"""Lit Review Backup Catalog Events"""

# *** imports

# ** core
from typing import List, Optional

# ** app
from tiferet import DomainEvent

from ..interfaces.backup import BackupService
from ..mappers.backup import BackupAggregate

# *** constants

# ** constant: backup_not_found_id
BACKUP_NOT_FOUND_ID = 'BACKUP_NOT_FOUND'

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

        # Delegate to the read-only monday repository.
        return self.backup_service.list(project_id=project_id)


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
