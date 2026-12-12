"""Migrate users from monolith PostgreSQL (`depannego_db`) into `auth_db` and verify/sync `api_db`.

Rules enforced:
- Takes a pre-migration backup (`pg_dump` when available + JSON snapshot) before writing.
- Preserves existing UUID primary keys (`id`) and password hashes in `auth_db`.
- Never stores usable passwords in `api_db` (`!` unusable password prefix on replicas).
- Never drops or modifies source tables in `depannego_db`.
- Supports `--dry-run`, idempotent re-runs (`ON CONFLICT (id) DO NOTHING`), and row/FK verification.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import secrets
import shutil
import string
import subprocess
import sys

import psycopg
from psycopg import sql


DEFAULT_MONOLITH_DSN = os.getenv(
    "MONOLITH_DATABASE_URL",
    "postgresql://postgres:postgres@127.0.0.1:5432/depannego_db",
)
DEFAULT_AUTH_DSN = os.getenv(
    "AUTH_DATABASE_URL",
    "postgresql://postgres:postgres@127.0.0.1:5432/auth_db",
)
DEFAULT_API_DSN = os.getenv(
    "API_DATABASE_URL",
    "postgresql://postgres:postgres@127.0.0.1:5432/api_db",
)

AUTH_USER_COLUMNS = [
    "id",
    "password",
    "last_login",
    "is_superuser",
    "email",
    "full_name",
    "phone",
    "role",
    "avatar",
    "is_staff",
    "is_active",
    "date_joined",
    "updated_at",
]

# Business tables to copy cleanly from monolith `depannego_db` to `api_db` in FK order.
API_BUSINESS_TABLES_ORDERED = [
    "service_catalog_service_item",
    "drivers_driver_profile",
    "depanneurs_depanneur_profile",
    "mechanics_mechanic_profile",
    "service_requests_service_request",
    "tracking_tracking_location",
    "tracking_status_history",
    "messaging_conversation",
    "messaging_message",
    "reviews_review",
    "administration_admin_audit_log",
]


def _make_unusable_password() -> str:
    alphabet = string.ascii_letters + string.digits
    return "!" + "".join(secrets.choice(alphabet) for _ in range(40))


def _find_pg_dump() -> str | None:
    found = shutil.which("pg_dump")
    if found:
        return found
    win_candidate = Path(r"C:\Program Files\PostgreSQL\17\bin\pg_dump.exe")
    if win_candidate.exists():
        return str(win_candidate)
    return None


def _get_table_columns(conn, table_name: str) -> list[str]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = %s
            ORDER BY ordinal_position
            """,
            (table_name,),
        )
        return [row[0] for row in cur.fetchall()]


def _table_exists(conn, table_name: str) -> bool:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT 1
            FROM information_schema.tables
            WHERE table_schema = 'public' AND table_name = %s
            """,
            (table_name,),
        )
        return cur.fetchone() is not None


def _backup_source(
    source_dsn: str,
    source_conn,
    backup_dir: Path,
    timestamp: str,
) -> dict:
    backup_dir.mkdir(parents=True, exist_ok=True)
    result = {"pg_dump": None, "json_snapshot": None}

    pg_dump_bin = _find_pg_dump()
    dump_file = backup_dir / f"depannego_db_{timestamp}.sql"
    if pg_dump_bin:
        proc = subprocess.run(
            [pg_dump_bin, "--dbname", source_dsn, "--file", str(dump_file)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and dump_file.exists():
            result["pg_dump"] = str(dump_file)

    snapshot_file = backup_dir / f"accounts_user_snapshot_{timestamp}.json"
    with source_conn.cursor() as cur:
        cur.execute("SELECT id, email, full_name, phone, role, is_active, is_staff, is_superuser, date_joined, updated_at FROM accounts_user")
        cols = [desc[0] for desc in cur.description]
        rows = [dict(zip(cols, row)) for row in cur.fetchall()]
    snapshot_file.write_text(json.dumps(rows, indent=2, default=str), encoding="utf-8")
    result["json_snapshot"] = str(snapshot_file)
    return result


def _copy_table_rows(
    source_conn,
    dest_conn,
    table_name: str,
    *,
    dry_run: bool,
    force_unusable_password: bool = False,
) -> tuple[int, int]:
    if not _table_exists(source_conn, table_name) or not _table_exists(dest_conn, table_name):
        return (0, 0)

    src_cols = _get_table_columns(source_conn, table_name)
    dst_cols = set(_get_table_columns(dest_conn, table_name))
    shared_cols = [c for c in src_cols if c in dst_cols]
    if not shared_cols:
        return (0, 0)

    select_stmt = sql.SQL("SELECT {} FROM {}").format(
        sql.SQL(", ").join(sql.Identifier(c) for c in shared_cols),
        sql.Identifier(table_name),
    )
    with source_conn.cursor() as cur:
        cur.execute(select_stmt)
        rows = cur.fetchall()

    source_count = len(rows)
    if dry_run or source_count == 0:
        return (source_count, 0)

    pk_col = "id" if "id" in shared_cols else shared_cols[0]
    pw_idx = shared_cols.index("password") if (force_unusable_password and "password" in shared_cols) else None

    insert_stmt = sql.SQL(
        "INSERT INTO {} ({}) VALUES ({}) ON CONFLICT ({}) DO NOTHING"
    ).format(
        sql.Identifier(table_name),
        sql.SQL(", ").join(sql.Identifier(c) for c in shared_cols),
        sql.SQL(", ").join(sql.Placeholder() for _ in shared_cols),
        sql.Identifier(pk_col),
    )

    inserted = 0
    with dest_conn.cursor() as cur:
        for row in rows:
            values = list(row)
            if pw_idx is not None:
                values[pw_idx] = _make_unusable_password()
            cur.execute(insert_stmt, values)
            inserted += cur.rowcount
    return (source_count, inserted)


def _count_rows(conn, table_name: str) -> int:
    if not _table_exists(conn, table_name):
        return 0
    with conn.cursor() as cur:
        cur.execute(sql.SQL("SELECT COUNT(*) FROM {}").format(sql.Identifier(table_name)))
        return int(cur.fetchone()[0])


def run_migration(
    *,
    source_dsn: str,
    auth_dsn: str,
    api_dsn: str,
    backup_dir: Path,
    dry_run: bool,
    skip_backup: bool,
) -> dict:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    summary: dict = {"dry_run": dry_run, "backup": None, "auth_db": {}, "api_db": {}, "checks": {}}

    with (
        psycopg.connect(source_dsn) as source_conn,
        psycopg.connect(auth_dsn) as auth_conn,
        psycopg.connect(api_dsn) as api_conn,
    ):
        if not dry_run and not skip_backup:
            summary["backup"] = _backup_source(source_dsn, source_conn, backup_dir, timestamp)

        auth_src, auth_ins = _copy_table_rows(
            source_conn,
            auth_conn,
            "accounts_user",
            dry_run=dry_run,
            force_unusable_password=False,
        )
        summary["auth_db"]["accounts_user"] = {"source": auth_src, "inserted": auth_ins}

        api_user_src, api_user_ins = _copy_table_rows(
            source_conn,
            api_conn,
            "accounts_user",
            dry_run=dry_run,
            force_unusable_password=True,
        )
        summary["api_db"]["accounts_user"] = {"source": api_user_src, "inserted": api_user_ins}

        for table in API_BUSINESS_TABLES_ORDERED:
            src_cnt, ins_cnt = _copy_table_rows(
                source_conn,
                api_conn,
                table,
                dry_run=dry_run,
                force_unusable_password=False,
            )
            summary["api_db"][table] = {"source": src_cnt, "inserted": ins_cnt}

        if not dry_run:
            auth_conn.commit()
            api_conn.commit()

        # Verification checks across all 3 DBs
        summary["checks"]["source_users"] = _count_rows(source_conn, "accounts_user")
        summary["checks"]["auth_db_users"] = _count_rows(auth_conn, "accounts_user")
        summary["checks"]["api_db_users"] = _count_rows(api_conn, "accounts_user")

        with api_conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM accounts_user WHERE password NOT LIKE '!%'")
            summary["checks"]["api_db_usable_passwords"] = int(cur.fetchone()[0])

        with auth_conn.cursor() as cur:
            cur.execute("SELECT id FROM accounts_user")
            auth_ids = {row[0] for row in cur.fetchall()}
        with api_conn.cursor() as cur:
            cur.execute("SELECT id FROM accounts_user")
            api_ids = {row[0] for row in cur.fetchall()}
        summary["checks"]["api_users_missing_in_auth"] = len(api_ids - auth_ids)

    return summary


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Migrate DepanneGo users from monolith DB to auth_db and api_db."
    )
    parser.add_argument("--source-dsn", default=DEFAULT_MONOLITH_DSN)
    parser.add_argument("--auth-dsn", default=DEFAULT_AUTH_DSN)
    parser.add_argument("--api-dsn", default=DEFAULT_API_DSN)
    parser.add_argument(
        "--backup-dir",
        default=str(Path(__file__).resolve().parent.parent / ".backups"),
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--skip-backup", action="store_true")
    args = parser.parse_args()

    result = run_migration(
        source_dsn=args.source_dsn,
        auth_dsn=args.auth_dsn,
        api_dsn=args.api_dsn,
        backup_dir=Path(args.backup_dir),
        dry_run=args.dry_run,
        skip_backup=args.skip_backup,
    )
    print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
