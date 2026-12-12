"""Copy existing notifications from the monolith DB (`depannego_db`) to `notification_db`.

Preserves exact UUIDs, is idempotent (`ON CONFLICT (id) DO NOTHING`), verifies row counts,
and NEVER drops or deletes the source table (waiting for explicit validation).
"""
import argparse
import os
import sys

import psycopg


def migrate_notifications(source_dsn: str, target_dsn: str, *, dry_run: bool = False) -> tuple[int, int]:
    with psycopg.connect(source_dsn) as src_conn:
        with src_conn.cursor() as src_cur:
            src_cur.execute(
                """
                SELECT
                    id,
                    recipient_id,
                    notification_type,
                    title,
                    message,
                    service_request_id,
                    related_message_id,
                    is_read,
                    read_at,
                    created_at
                FROM notifications_notification
                ORDER BY created_at ASC
                """
            )
            rows = src_cur.fetchall()

    print(f"Source rows found in notifications_notification: {len(rows)}")
    if dry_run:
        return len(rows), 0

    inserted = 0
    with psycopg.connect(target_dsn) as dst_conn:
        with dst_conn.cursor() as dst_cur:
            for row in rows:
                dst_cur.execute(
                    """
                    INSERT INTO notifications_notification (
                        id,
                        recipient_id,
                        notification_type,
                        title,
                        message,
                        service_request_id,
                        related_message_id,
                        is_read,
                        read_at,
                        created_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                    """,
                    row,
                )
                inserted += dst_cur.rowcount
        dst_conn.commit()

        with dst_conn.cursor() as dst_cur:
            dst_cur.execute("SELECT COUNT(*) FROM notifications_notification")
            total_target = dst_cur.fetchone()[0]

    print(f"Inserted rows: {inserted} | Total rows in target notification_db: {total_target}")
    if total_target < len(rows):
        raise RuntimeError(
            f"Verification failed: source={len(rows)} > target={total_target}"
        )
    return len(rows), inserted


def main():
    parser = argparse.ArgumentParser(
        description="Copy notifications from monolith PostgreSQL DB to notification_db."
    )
    parser.add_argument(
        "--source-dsn",
        default=os.getenv(
            "SOURCE_DB_DSN",
            "postgresql://postgres:postgres@127.0.0.1:5432/depannego_db",
        ),
    )
    parser.add_argument(
        "--target-dsn",
        default=os.getenv(
            "TARGET_DB_DSN",
            "postgresql://postgres:postgres@127.0.0.1:5432/notification_db",
        ),
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    try:
        migrate_notifications(args.source_dsn, args.target_dsn, dry_run=args.dry_run)
    except Exception as exc:
        print(f"Migration failed: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
