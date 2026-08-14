"""Execute a query through the API and save the exported result locally."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Execute a SQL query and export the result with one command."
    )
    parser.add_argument("--database", required=True, help="Configured database name")
    sql_group = parser.add_mutually_exclusive_group(required=True)
    sql_group.add_argument("--sql", help="Read-only SQL statement")
    sql_group.add_argument("--sql-file", type=Path, help="UTF-8 file containing SQL")
    parser.add_argument("--format", choices=("csv", "json"), default="csv")
    parser.add_argument("--output", type=Path, help="Output path (uses server filename by default)")
    parser.add_argument("--api-url", default="http://localhost:8000")
    return parser.parse_args()


def response_filename(content_disposition: str | None) -> str | None:
    if not content_disposition:
        return None
    match = re.search(r'filename="?([^";]+)', content_disposition)
    return match.group(1) if match else None


def main() -> int:
    args = parse_args()
    sql = args.sql_file.read_text(encoding="utf-8") if args.sql_file else args.sql
    endpoint = f"{args.api_url.rstrip('/')}/api/v1/dbs/{args.database}/query/export"
    payload = json.dumps({"sql": sql, "format": args.format}).encode("utf-8")
    request = Request(
        endpoint,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=120) as response:
            content = response.read()
            server_filename = response_filename(response.headers.get("Content-Disposition"))
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        print(f"Export failed ({error.code}): {detail}", file=sys.stderr)
        return 1
    except URLError as error:
        print(f"Cannot connect to the API: {error.reason}", file=sys.stderr)
        return 1

    output = args.output or Path(server_filename or f"query_export.{args.format}")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(content)
    print(f"Export complete: {output.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
