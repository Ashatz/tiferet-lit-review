"""Lit Review Backup Interface"""

# *** imports

# ** core
from abc import abstractmethod
from typing import List, Optional

# ** app
from tiferet.interfaces.core import Service

from ..mappers.backup import BackupAggregate, LocalBackupAggregate

# *** interfaces

# ** interface: backup_service
class BackupService(Service):
    '''
    Vertical interface for BackupRecord rows on the configured monday board.
    '''

    # * method: list
    @abstractmethod
    def list(self, project_id: Optional[str] = None) -> List[BackupAggregate]:
        '''
        List backup records on the configured board.

        :param project_id: Optional catalog project id to filter by.
        :type project_id: Optional[str]
        :return: Backup aggregates, newest-page order from monday.
        :rtype: List[BackupAggregate]
        '''
        raise NotImplementedError()

    # * method: get
    @abstractmethod
    def get(self, id: str) -> Optional[BackupAggregate]:
        '''
        Retrieve a backup by monday item id on the configured board.

        :param id: The monday item identifier.
        :type id: str
        :return: The backup aggregate, or None if missing or on another board.
        :rtype: Optional[BackupAggregate]
        '''
        raise NotImplementedError()

    # * method: has_api_key
    @abstractmethod
    def has_api_key(self) -> bool:
        '''
        Return True when a monday API key is configured.

        :return: True when monday calls can be attempted.
        :rtype: bool
        '''
        raise NotImplementedError()

    # * method: save_snapshot
    @abstractmethod
    def save_snapshot(self,
            project_id: str,
            project_store: str,
            h5_file: str,
            backup_version: Optional[int] = None,
        ) -> LocalBackupAggregate:
        '''
        Copy a project's HDF5 store into the local backup series.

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
        raise NotImplementedError()

    # * method: upload_snapshot
    @abstractmethod
    def upload_snapshot(self, snapshot: LocalBackupAggregate) -> BackupAggregate:
        '''
        Create a monday backup item and upload the local HDF5 snapshot.

        :param snapshot: The local backup snapshot to upload.
        :type snapshot: LocalBackupAggregate
        :return: The created monday backup record.
        :rtype: BackupAggregate
        '''
        raise NotImplementedError()
