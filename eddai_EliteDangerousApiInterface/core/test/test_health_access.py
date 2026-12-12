from unittest.mock import AsyncMock, patch

from django.http import HttpResponse
from django.test import Client, SimpleTestCase
from django.urls import resolve
from health_check.views import HealthCheckView


class HealthCheckAccessTests(SimpleTestCase):
    def test_health_check_is_exempt_from_atomic_requests(self):
        view = resolve("/health-check/").func
        self.assertIn("default", view._non_atomic_requests)

    @patch.object(HealthCheckView, "get", new_callable=AsyncMock)
    def test_loopback_can_access_health_check(self, get):
        get.return_value = HttpResponse("OK")

        for address in ("127.0.0.1", "::1"):
            with self.subTest(address=address):
                response = Client().get("/health-check/", REMOTE_ADDR=address)
                self.assertEqual(response.status_code, 200)

        self.assertEqual(get.await_count, 2)

    @patch.object(HealthCheckView, "get", new_callable=AsyncMock)
    def test_remote_and_forwarded_loopback_are_rejected(self, get):
        response = Client().get(
            "/health-check/",
            REMOTE_ADDR="192.0.2.1",
            HTTP_X_FORWARDED_FOR="127.0.0.1",
        )

        self.assertEqual(response.status_code, 403)
        get.assert_not_awaited()
