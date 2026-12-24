"""Read-only audit and a migration rehearsal on an isolated SQLite backup."""
from pathlib import Path
import click
import sqlalchemy as sa

from .. import db
from .schema import install, verify, remove
from .lessons import preferences, edits, milestones
from .research import attempts
from . import discovery


def report(conn):
    verify(conn)
    discovery.verify(conn)
    if conn.exec_driver_sql("PRAGMA integrity_check").scalar() != "ok":
        raise click.ClickException("SQLite integrity check failed.")
    active, opening, xp = conn.exec_driver_sql("""
        SELECT count(*), count(*)-count(awarded_at), coalesce(sum(xp),0)
        FROM practice_credit WHERE active=1""").one()
    click.echo(f"{active} active · {opening} opening · {xp} XP · integrity OK")


def register(app):
    @app.cli.command("practice-check")
    @click.option("--dry-run", is_flag=True, help="Apply schema twice and rehearse rollback in memory.")
    @click.option("--backup", type=click.Path(path_type=Path), help="Also save an exclusive pre-change backup.")
    def check(dry_run, backup):
        with db.engine.connect() as source:
            sqlite = source.connection.driver_connection
            if backup:
                import sqlite3
                backup.touch(mode=0o600, exist_ok=False)
                dest = sqlite3.connect(backup)
                try:
                    sqlite.backup(dest)
                finally:
                    dest.close()
                click.echo(f"Backup saved to {backup}")
            if not dry_run:
                report(source)
                return
            with sa.create_engine("sqlite://").begin() as test:
                sqlite.backup(test.connection.driver_connection)
                checks = (attempts, preferences, edits, milestones)
                for _ in range(2):
                    install(test)
                    for table in checks:
                        table.create(test, checkfirst=True)
                    discovery.install(test)
                    report(test)
                discovery.remove(test)
                for table in reversed(checks):
                    table.drop(test)
                remove(test)
                click.echo("Rollback on copy OK. Source unchanged.")
