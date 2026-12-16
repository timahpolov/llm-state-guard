import unittest
from fastapi.testclient import TestClient

from api import app


class TestCanonGuardAPI(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_health_check(self) -> None:
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_demo_world_endpoint(self) -> None:
        response = self.client.get("/demo-world")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("characters", data)
        self.assertIn("locations", data)
        self.assertIn("items", data)

    def test_validate_scene_success(self) -> None:
        demo_state = self.client.get("/demo-world").json()
        payload = {
            "state": demo_state,
            "events": [
                {"type": "pick_up_item", "actor": "aldric", "item": "royal_seal"}
            ],
        }
        response = self.client.post("/validate-scene", json=payload)
        self.assertEqual(response.status_code, 200, msg=response.text)
        body = response.json()
        self.assertTrue(body["valid"])
        self.assertEqual(body["applied_events_count"], 1)
        self.assertEqual(
            body["updated_state"]["items"]["royal_seal"]["owner"], "aldric"
        )

    def test_validate_scene_canon_error_rollback(self) -> None:
        demo_state = self.client.get("/demo-world").json()
        payload = {
            "state": demo_state,
            "events": [
                {"type": "pick_up_item", "actor": "aldric", "item": "ancient_tome"}
            ],
        }
        response = self.client.post("/validate-scene", json=payload)
        self.assertEqual(response.status_code, 422)
        detail = response.json()["detail"]
        self.assertFalse(detail["valid"])
        self.assertEqual(detail["error_type"], "CanonError")


if __name__ == "__main__":
    unittest.main()
