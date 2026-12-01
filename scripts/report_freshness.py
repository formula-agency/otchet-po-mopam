"""Run expensive report synchronization only when the published data is stale."""

import os
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.request import Request, urlopen


REPORT_URL = "https://formula-agency.github.io/otchet-po-mopam/data/mop-report-data.json"
MAX_AGE_SECONDS = 90 * 60


def should_sync(last_modified: datetime | None, now: datetime) -> bool:
    if last_modified is None:
        return True
    return (now - last_modified).total_seconds() >= MAX_AGE_SECONDS


def published_last_modified() -> datetime | None:
    request = Request(
        REPORT_URL + "?freshness=" + str(int(datetime.now(timezone.utc).timestamp())),
        headers={"Cache-Control": "no-cache"},
        method="HEAD",
    )
    with urlopen(request, timeout=15) as response:
        header = response.headers.get("Last-Modified")
    return parsedate_to_datetime(header) if header else None


def main() -> None:
    event_name = os.environ.get("GITHUB_EVENT_NAME", "")
    if event_name == "schedule":
        try:
            run = should_sync(published_last_modified(), datetime.now(timezone.utc))
        except Exception as exc:
            print(f"Freshness check failed ({type(exc).__name__}); running synchronization.")
            run = True
    else:
        run = True

    print("Synchronization required." if run else "Published report is fresh; skipping synchronization.")
    output_path = os.environ.get("GITHUB_OUTPUT")
    if output_path:
        with open(output_path, "a", encoding="utf-8") as output:
            output.write(f"should_sync={'true' if run else 'false'}\n")


if __name__ == "__main__":
    main()
