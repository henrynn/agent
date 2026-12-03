from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

from backend.app import scheduler_worker


class SchedulerWorkerTests(unittest.TestCase):
    def test_daemon_mode_retries_store_initialization(self) -> None:
        store = MagicMock()
        store._scheduler.run_worker_loop.return_value = []

        with patch.object(
            scheduler_worker,
            "DemoStore",
            side_effect=[RuntimeError("connection timeout expired"), store],
        ) as demo_store, patch.object(scheduler_worker.time, "sleep") as sleep:
            exit_code = scheduler_worker.main(["--poll-interval-seconds", "1"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(demo_store.call_count, 2)
        sleep.assert_called_once_with(scheduler_worker.SCHEDULER_INIT_RETRY_SECONDS)
        store._scheduler.run_worker_loop.assert_called_once_with(
            poll_interval_seconds=1,
            once=False,
            job_types=None,
        )

    def test_once_mode_preserves_initialization_failure(self) -> None:
        with patch.object(
            scheduler_worker,
            "DemoStore",
            side_effect=RuntimeError("connection timeout expired"),
        ), patch.object(scheduler_worker.time, "sleep") as sleep:
            with self.assertRaisesRegex(RuntimeError, "connection timeout expired"):
                scheduler_worker.main(["--once"])

        sleep.assert_not_called()

    def test_daemon_mode_rebuilds_store_after_worker_loop_failure(self) -> None:
        first_store = MagicMock()
        second_store = MagicMock()
        first_store._scheduler.run_worker_loop.side_effect = RuntimeError("connection timeout expired")
        second_store._scheduler.run_worker_loop.return_value = []

        with patch.object(
            scheduler_worker,
            "DemoStore",
            side_effect=[first_store, second_store],
        ) as demo_store, patch.object(scheduler_worker.time, "sleep") as sleep:
            exit_code = scheduler_worker.main(["--poll-interval-seconds", "1"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(demo_store.call_count, 2)
        sleep.assert_called_once_with(scheduler_worker.SCHEDULER_INIT_RETRY_SECONDS)
        first_store._scheduler.run_worker_loop.assert_called_once_with(
            poll_interval_seconds=1,
            once=False,
            job_types=None,
        )
        second_store._scheduler.run_worker_loop.assert_called_once_with(
            poll_interval_seconds=1,
            once=False,
            job_types=None,
        )


if __name__ == "__main__":
    unittest.main()