"""Lit Review Backup Domain Tests"""

# *** imports

# ** app
from app.domain.backup import BackupRecord

# *** tests

# ** test: test_backup_record_accepts_optional_fields_omitted
def test_backup_record_accepts_optional_fields_omitted():
    '''
    A backup record requires only id and name; other fields default to None.
    '''

    # Construct the minimum catalog row.
    backup = BackupRecord(id='111', name='default-2026-01-01')

    # Optional monday columns are absent until mapped.
    assert backup.id == '111'
    assert backup.name == 'default-2026-01-01'
    assert backup.project_id is None
    assert backup.status is None
    assert backup.checksum is None
    assert backup.catalog_checksum is None
    assert backup.size_bytes is None
    assert backup.created_at is None
    assert backup.h5_asset_id is None
    assert backup.catalog_asset_id is None
