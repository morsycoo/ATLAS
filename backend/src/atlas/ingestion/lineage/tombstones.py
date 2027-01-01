from atlas.ingestion.workflows.incremental_sync import compare_records


def build_tombstones(old_records, new_records, *, old_snapshot_id: str, new_snapshot_id: str):
    return compare_records(old_records, new_records, old_snapshot_id=old_snapshot_id, new_snapshot_id=new_snapshot_id)["tombstones"]
