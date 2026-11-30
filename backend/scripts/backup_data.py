"""Create a portable backup of SQLite metadata and uploaded source files.

Chroma vectors are omitted because they can be rebuilt from the source files.
Run during a quiet period so uploads do not change while they are archived.
"""

import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import tempfile
import zipfile

from sqlalchemy.engine import make_url

from app.core.config import settings


def create_backup(output_dir: Path, database_url: str, upload_dir: Path) -> Path:
    database_path = make_url(database_url).database
    if not database_path:
        raise ValueError("A SQLite database path is required")
    database = Path(database_path).resolve()
    if not database.is_file():
        raise FileNotFoundError(f"Database not found: {database}")
    if not upload_dir.is_dir():
        raise FileNotFoundError(f"Upload directory not found: {upload_dir}")

    output_dir.mkdir(parents=True, exist_ok=True)
    archive = output_dir / f"enterprise-rag-{datetime.now(timezone.utc):%Y%m%d-%H%M%S}.zip"
    with tempfile.TemporaryDirectory() as temporary:
        snapshot = Path(temporary) / "enterprise_rag.db"
        with closing(sqlite3.connect(database)) as source, closing(sqlite3.connect(snapshot)) as target:
            source.backup(target)

        files = [path for path in upload_dir.rglob("*") if path.is_file() and not path.is_symlink()]
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
            bundle.write(snapshot, "enterprise_rag.db")
            for path in files:
                bundle.write(path, f"uploads/{path.relative_to(upload_dir).as_posix()}")
            bundle.writestr("manifest.json", json.dumps({
                "created_at": datetime.now(timezone.utc).isoformat(),
                "upload_count": len(files),
                "vectors_rebuild_on_restore": True,
            }, indent=2))
    return archive


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="Directory for the backup archive")
    args = parser.parse_args()
    print(create_backup(args.output, settings.DATABASE_URL, Path(settings.UPLOAD_DIR)))
