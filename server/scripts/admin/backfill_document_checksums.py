"""Backfill missing SHA-256 values for document versions in object storage."""

import argparse
import asyncio
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import select

from app.db.models import Document, DocumentVersion
from app.db.session import AsyncSessionLocal
from app.storage.object_store import ObjectStore


async def backfill(*, apply_changes: bool) -> tuple[int, int]:
    store = ObjectStore()
    object_hashes: dict[str, str] = {}
    updated = 0
    skipped = 0

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(DocumentVersion)
            .join(Document, Document.id == DocumentVersion.document_id)
            .where(
                Document.status.notin_(["DELETED", "ARCHIVED"]),
                DocumentVersion.checksum_sha256.is_(None),
            )
            .order_by(DocumentVersion.created_at)
        )

        for version in result.scalars():
            key = version.original_file_key
            try:
                checksum = object_hashes.get(key)
                if checksum is None:
                    payload = await asyncio.to_thread(store.download, key)
                    checksum = hashlib.sha256(payload).hexdigest()
                    object_hashes[key] = checksum
                if apply_changes:
                    version.checksum_sha256 = checksum
                updated += 1
                print(f"{version.id} {checksum} {key}")
            except Exception as exc:
                skipped += 1
                print(f"SKIP {version.id} {key}: {exc}", file=sys.stderr)

        if apply_changes:
            await session.commit()
        else:
            await session.rollback()

    return updated, skipped


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Persist checksums. Without this flag the script is a dry run.",
    )
    args = parser.parse_args()
    updated, skipped = asyncio.run(backfill(apply_changes=args.apply))
    mode = "updated" if args.apply else "would update"
    print(f"{mode}: {updated}; skipped: {skipped}")


if __name__ == "__main__":
    main()
