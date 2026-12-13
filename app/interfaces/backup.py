"""Lit Review Backup Interface"""

# *** imports

# ** core
from abc import abstractmethod
from typing import List, Optional

# ** app
from tiferet.interfaces.core import Service

from ..mappers.backup import BackupAggregate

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
