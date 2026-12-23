"""Lit Review Backup Domain Tests"""

# *** imports

# ** app
from app.domain.backup import BackupRecord, LocalBackup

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
    assert backup.sequence is None
    assert backup.state is None
    assert backup.checksum is None
    assert backup.size_bytes is None
    assert backup.created_at is None
    assert backup.database_asset_id is None
    assert backup.catalog_asset_id is None
    assert backup.project_store is None
    assert backup.series is None
    assert backup.path is None


# ** test: test_local_backup_requires_snapshot_fields
def test_local_backup_requires_snapshot_fields():
    '''
    A local backup snapshot records the copied store identity and checksum.
    '''

    # Construct a saved snapshot.
    snapshot = LocalBackup(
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

    # The snapshot is a local catalog noun, not a monday item.
    assert snapshot.path == '.backup/lit_review.21.h5'
    assert snapshot.sequence == 21
    assert snapshot.project_store == 'Default'
