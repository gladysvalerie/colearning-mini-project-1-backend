import json
import unittest
from base64 import b64encode
from datetime import datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

from itsdangerous import TimestampSigner
from fastapi.testclient import TestClient

import main
from config import SESSION_SECRET
import routes.schedule as schedule_route
import routes.tasks as tasks_route
from db import InMemoryCollection
from services.scheduler import build_workday_slots, schedule_tasks


class AppTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)
        self.tasks_collection = InMemoryCollection()
        tasks_route.tasks_collection = self.tasks_collection
        schedule_route.tasks_collection = self.tasks_collection

    def test_root_returns_health_payload(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"message": "Backend is running"})

    def test_create_then_list_task(self):
        payload = {
            "title": "Write report",
            "durationMinutes": 45,
            "priority": "high",
            "status": "pending",
        }

        created = self.client.post("/tasks", json=payload)
        listed = self.client.get("/tasks")

        self.assertEqual(created.status_code, 201)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.json()), 1)
        self.assertEqual(listed.json()[0]["title"], "Write report")

    def test_schedule_requires_google_auth(self):
        response = self.client.post("/schedule/generate", json={"days": 2})

        self.assertEqual(response.status_code, 401)

    def test_schedule_returns_blocks_when_google_busy_lookup_succeeds(self):
        create_response = self.client.post(
            "/tasks",
            json={
                "title": "Deep work",
                "durationMinutes": 60,
                "priority": "high",
                "status": "pending",
            },
        )
        self.assertEqual(create_response.status_code, 201)

        session_payload = {
            "google_token": {
                "token": "fake-token",
                "refresh_token": "fake-refresh-token",
                "token_uri": "https://oauth2.googleapis.com/token",
                "client_id": "fake-client-id",
                "client_secret": "fake-client-secret",
                "scopes": ["https://www.googleapis.com/auth/calendar.freebusy"],
            }
        }
        signer = TimestampSigner(str(SESSION_SECRET))
        signed = signer.sign(
            b64encode(json.dumps(session_payload).encode("utf-8"))
        ).decode("utf-8")
        self.client.cookies.set("session", signed)

        tz = ZoneInfo("Asia/Taipei")
        slot_start = datetime(2026, 3, 16, 9, 0, tzinfo=tz)
        slot_end = slot_start + timedelta(hours=2)

        with patch.object(schedule_route, "get_busy_times", return_value=[]), patch.object(
            schedule_route,
            "build_workday_slots",
            return_value=[(slot_start, slot_end)],
        ), patch.object(
            schedule_route,
            "create_calendar_events",
            return_value=[{"id": "event-1"}],
        ) as create_events_mock:
            response = self.client.post("/schedule/generate", json={"days": 1})

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["unscheduledTaskIds"], [])
        self.assertEqual(len(payload["blocks"]), 1)
        self.assertEqual(payload["blocks"][0]["title"], "Deep work")
        create_events_mock.assert_called_once()


class SchedulerTests(unittest.TestCase):
    def test_build_workday_slots_returns_timezone_aware_datetimes(self):
        tz = ZoneInfo("Asia/Taipei")
        now = datetime(2026, 3, 15, 8, 10, tzinfo=tz)

        slots = build_workday_slots(days=1, tz=tz, now=now)

        self.assertEqual(len(slots), 1)
        self.assertEqual(slots[0][0].tzinfo, tz)
        self.assertEqual(slots[0][0].hour, 9)
        self.assertEqual(slots[0][1].hour, 17)

    def test_schedule_tasks_marks_unscheduled_work(self):
        tasks = [
            {
                "_id": "task-1",
                "title": "Long task",
                "durationMinutes": 180,
                "priority": "high",
                "dueDate": None,
            }
        ]
        free_slots = []

        blocks, unscheduled = schedule_tasks(tasks, free_slots)

        self.assertEqual(blocks, [])
        self.assertEqual(unscheduled, ["task-1"])


if __name__ == "__main__":
    unittest.main()
