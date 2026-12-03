from __future__ import annotations

import argparse
import os
import time
from typing import Sequence

from .store import DemoStore


SCHEDULER_INIT_RETRY_SECONDS = max(
    int(os.getenv("BANK_COMPLIANCE_SCHEDULER_INIT_RETRY_SECONDS", "5") or "5"),
    1,
)


def _build_store(*, once: bool) -> DemoStore:
    while True:
        try:
            return DemoStore(initialize_demo_runtime=False)
        except Exception as exc:
            if once:
                raise
            print(
                f"Scheduler worker failed to initialize store: {exc}. "
                f"Retrying in {SCHEDULER_INIT_RETRY_SECONDS}s.",
                flush=True,
            )
            time.sleep(SCHEDULER_INIT_RETRY_SECONDS)


def _run_worker(store: DemoStore, *, once: bool, poll_interval_seconds: int, job_types: list[str] | None) -> list:
    while True:
        try:
            return store._scheduler.run_worker_loop(
                poll_interval_seconds=poll_interval_seconds,
                once=once,
                job_types=job_types,
            )
        except Exception as exc:
            if once:
                raise
            print(
                f"Scheduler worker loop failed: {exc}. "
                f"Rebuilding store and retrying in {SCHEDULER_INIT_RETRY_SECONDS}s.",
                flush=True,
            )
            time.sleep(SCHEDULER_INIT_RETRY_SECONDS)
            store = _build_store(once=False)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the BankCompliance scheduler worker loop.")
    parser.add_argument("--once", action="store_true", help="Dispatch due jobs once and exit.")
    parser.add_argument("--poll-interval-seconds", type=int, default=60, help="Sleep interval between due-job scans.")
    parser.add_argument("--job-types", type=str, default="", help="Comma-separated subset of job types to dispatch.")
    args = parser.parse_args(argv)

    job_types = [item.strip() for item in args.job_types.split(",") if item.strip()] or None
    store = _build_store(once=args.once)
    results = _run_worker(
        store,
        once=args.once,
        poll_interval_seconds=args.poll_interval_seconds,
        job_types=job_types,
    )
    if args.once:
        for item in results:
            print(f"{item.job_type}: dispatched={item.dispatched_count} completed={item.completed_count} failed={item.failed_count} skipped={item.skipped_count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())