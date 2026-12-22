"""The production entry point keeps migrations separate from HTTP startup."""

import argparse
import os
from ipaddress import ip_address

import psycopg
import uvicorn
from psycopg.conninfo import conninfo_to_dict

from db.database import migrate


def verified_dsn(value):
    try:
        fields = conninfo_to_dict(value)
    except psycopg.Error:
        raise SystemExit("Invalid database connection settings") from None
    if (
        fields.get("sslmode") != "verify-full"
        or not fields.get("host")
        or fields["host"].startswith(("/", "@"))
        or not fields.get("sslrootcert")
    ):
        raise SystemExit("Require a TCP host, sslmode=verify-full and sslrootcert")
    return value


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("serve", "migrate"))
    args = parser.parse_args()
    dsn = verified_dsn(os.environ["LIFESYNC_DATABASE_URL"])
    if args.action == "migrate":
        with psycopg.connect(dsn, autocommit=True, connect_timeout=10) as db:
            migrate(db)
        print("Migration checksums and schema are current.")
        return
    proxy = str(ip_address(os.environ["LIFESYNC_PROXY_IP"]))
    uvicorn.run(
        "apps.api.main:create_app",
        factory=True,
        host="0.0.0.0",
        port=8000,
        proxy_headers=True,
        forwarded_allow_ips=proxy,
        access_log=False,
    )


if __name__ == "__main__":
    main()
