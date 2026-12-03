"""No-network admission/accounting checks before paid or quota-bearing probes."""
import asyncio
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

import httpx
import multimodel_20261203 as runner


class AdmissionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        runner.ROOT = Path(self.temp.name) / "multimodel_20261203_vfixture"
        runner.ROOT.mkdir()
        runner.MODEL = "gemini-2.5-flash"
        runner.CIRCUITS.clear()
        runner.SERVICE_STREAK = 0
        runner.MODEL_503.clear()
        runner.NEXT_SEND = 0
        runner.CURRENT_SEND = {"logical_id": "fixture", "attempt": 1, "spacing": 5}

    def tearDown(self):
        self.temp.cleanup()

    def request(self, model="gemini-2.5-flash", host="daily-cloudcode-pa.googleapis.com"):
        return httpx.Request("POST", "https://" + host + "/v1internal:generateContent", json={"model": model, "request": {}})

    async def response(self, client, request, **kwargs):
        return httpx.Response(self.status, request=request, json={"error": {"status": "UNAVAILABLE", "details": [{"reason": "MODEL_CAPACITY_EXHAUSTED"}]}})

    async def test_reject_wrong_model_before_send(self):
        with self.assertRaisesRegex(RuntimeError, "MODEL_OR_ENDPOINT"):
            await runner.guard(None, self.request(model="other"))
        self.assertEqual(runner.sends(), 0)

    async def test_reject_wrong_endpoint_before_send(self):
        with self.assertRaisesRegex(RuntimeError, "MODEL_OR_ENDPOINT"):
            await runner.guard(None, self.request(host="cloudcode-pa.googleapis.com"))
        self.assertEqual(runner.sends(), 0)

    async def test_reject_hidden_retry(self):
        self.status = 200
        runner.ORIGINAL_SEND = self.response
        await runner.guard(None, self.request())
        with self.assertRaisesRegex(RuntimeError, "IMPLICIT_GENERATION_RETRY"):
            await runner.guard(None, self.request())
        self.assertEqual(runner.sends(), 1)

    async def test_503_backoff_and_circuit(self):
        self.status = 503
        runner.ORIGINAL_SEND = self.response
        for index, minimum in enumerate([12, 30, 60, 180, 180], 1):
            runner.CURRENT_SEND = {"logical_id": "fixture", "attempt": index, "spacing": 5}
            await runner.guard(None, self.request())
            self.assertGreater(runner.NEXT_SEND - time.monotonic(), minimum - 1)
        self.assertEqual(runner.sends(), 5)
        self.assertEqual(runner.CIRCUITS[runner.MODEL], "PERSISTENT_HTTP_503_NOT_QUOTA")

    async def test_quota_opens_circuit(self):
        self.status = 429
        runner.ORIGINAL_SEND = self.response
        await runner.guard(None, self.request())
        self.assertEqual(runner.CIRCUITS[runner.MODEL], "HTTP_429")

    async def test_cap_blocks_unsent(self):
        with patch.object(runner, "CAP", 0):
            with self.assertRaisesRegex(RuntimeError, "CAMPAIGN_SEND_CAP"):
                await runner.guard(None, self.request())
        self.assertEqual(runner.sends(), 0)

    def test_retry_after_is_preserved(self):
        response = httpx.Response(503, headers={"retry-after": "75"}, json={"error": {"details": [{"retryDelay": "30s"}]}})
        self.assertEqual(runner.error_info(response)["retry_after_seconds"], 75)


if __name__ == "__main__":
    unittest.main()
