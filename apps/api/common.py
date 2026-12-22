"""Request-independent settings, failure codes and connection policy."""

import os
from dataclasses import dataclass, field
from urllib.parse import urlsplit

import psycopg
from cryptography.fernet import Fernet
from psycopg.rows import dict_row
from pydantic import BaseModel


@dataclass(frozen=True)
class Settings:
    database: str = field(repr=False)
    origin: str
    supabase: str
    publishable_key: str = field(repr=False)
    session_key: str = field(repr=False)
    github_only: bool = False

    def __post_init__(self):
        for value in (self.origin, self.supabase):
            url = urlsplit(value)
            if (
                url.scheme != "https"
                or not url.hostname
                or url.port == 0
                or url.netloc.endswith(":")
                or not value.isascii()
                or not value.isprintable()
                or " " in value
                or "\\" in value
                or url.username is not None
                or value != "https://" + url.netloc
            ):
                raise ValueError("Expected HTTPS origin without path or credentials")
        if not self.database or not self.publishable_key.startswith("sb_publishable_"):
            raise ValueError("Database URL and Supabase publishable key required")
        Fernet(self.session_key)

    @classmethod
    def from_env(cls):
        return cls(
            *(
                os.environ["LIFESYNC_" + key]
                for key in (
                    "DATABASE_URL",
                    "ORIGIN",
                    "SUPABASE_URL",
                    "PUBLISHABLE_KEY",
                    "SESSION_KEY",
                )
            ),
            github_only=os.environ.get("LIFESYNC_GITHUB_ONLY") == "1",
        )


class Problem(BaseModel):
    code: str
    message: str
    fields: list[str]
    request_id: str


class Failure(Exception):
    def __init__(self, status, code, message):
        self.status = status
        self.code = code
        self.message = message


def required(row):
    if row is None:
        raise Failure(404, "not_found", "Record not found")
    return row


def connect(settings):
    with psycopg.connect(
        settings.database, autocommit=True, row_factory=dict_row, connect_timeout=5
    ) as db:
        unsafe = db.execute("""
            SELECT rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb
              OR pg_has_role('ls_owner','MEMBER') OR pg_has_role('ls_privacy','MEMBER')
              OR pg_has_role('ls_trainer','MEMBER') AS unsafe
            FROM pg_roles WHERE rolname=session_user""").fetchone()
        if not unsafe or unsafe["unsafe"]:
            raise Failure(503, "database_role", "Unsafe database configuration")
        db.execute("SET ROLE ls_api")
        db.execute("SET search_path TO pg_catalog,lifesync,pg_temp")
        db.execute("SET TIME ZONE 'UTC'")
        db.execute("SET statement_timeout='8s'")
        yield db
