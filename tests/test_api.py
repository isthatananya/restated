import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from api import main


class TestPublicApi(unittest.TestCase):
    def setUp(self):
        main.requests_by_ip.clear()
        self.http = TestClient(main.app)

    def test_limit(self):
        for _ in range(10):
            self.assertEqual(self.http.get("/openapi.json").status_code, 200)
        r = self.http.get("/openapi.json")
        self.assertEqual(r.status_code,429)
        self.assertEqual(r.headers["retry-after"],"60")

    def test_saved_only(self):
        r = self.http.post("/compare",json=dict(ticker="JNJ",question="make a new request"))
        self.assertEqual(r.status_code,404)
        data = self.http.post("/ask",json=dict(ticker="JNJ",question="FY2022 sales",known_at="2023-12-31"))
        self.assertEqual(data.json()["history"][0]["value"],94_943_000_000)
        self.assertEqual(len(data.json()["history"]),1)

    def test_unreachable_remote_falls_back_only_when_allowed(self):
        with patch.dict(os.environ, HYDRADB_URI="test"), patch.object(main.product_store,"HydraDBStore",side_effect=ConnectionError()):
            r=self.http.post("/ask",json=dict(ticker="JNJ",question="FY2022 sales",known_at="2024-02-16"))
        self.assertEqual(r.status_code,503)  # no silent fallback: the reported store is always the one that answered
        with patch.dict(os.environ, HYDRADB_URI="test", RESTATED_ALLOW_SQLITE_FALLBACK="1"), \
                patch.object(main.product_store,"HydraDBStore",side_effect=ConnectionError()) as remote:
            data=self.http.post("/ask",json=dict(ticker="JNJ",question="FY2022 sales",known_at="2024-02-16")).json()
        remote.assert_called_once()
        self.assertEqual(data["store"],"sqlite")
        self.assertEqual(data["observation"]["value"],79_990_000_000)
