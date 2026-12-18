from datetime import date
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient


class TransactionTests(TestCase):
    url = "/api/v1/transactions/"
    dashboard_url = "/api/v1/dashboard/"

    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="owner")
        self.client = APIClient(enforce_csrf_checks=True)
        self.client.force_login(self.owner)
        self.csrf = self.client.get("/api/v1/auth/csrf/").json()["csrfToken"]

    def post_transaction(self, **fields):
        payload = {
            "description": "Lançamento",
            "amount": "0.10",
            "type": "INCOME",
            "date": "2026-01-01",
            **fields,
        }
        return self.client.post(
            self.url, payload, format="json", HTTP_X_CSRFTOKEN=self.csrf
        )

    def test_expenses_compare_completed_months_across_year_boundary(self):
        url = "/api/v1/insights/expenses/"
        self.assertEqual(APIClient().get(url).status_code, 403)
        with patch("config.transactions.localdate", return_value=date(2026, 2, 15)):
            for day, amount in [("2025-12-31", "0.10"), ("2026-01-01", "0.30"), ("2026-02-01", "4.00")]:
                self.post_transaction(date=day, amount=amount, type="EXPENSE", category="Mercado")
            self.post_transaction(type="EXPENSE")
            self.post_transaction(category="Mercado")
            payload = self.client.get(url).json()
            self.assertEqual((payload["previousMonth"], payload["latestMonth"]), ("2025-12", "2026-01"))
            self.assertEqual(payload["categories"], [
                {"category": "Mercado", "previous": "0.10", "latest": "0.30", "difference": "0.20"},
                {"category": "", "previous": "0.00", "latest": "0.10", "difference": "0.10"},
            ])
            self.client.force_login(get_user_model().objects.create_user(username="second"))
            self.assertEqual(self.client.get(url).json()["categories"], [])

    @patch("config.transactions.localdate", return_value=date(2026, 11, 18))
    def test_planner_groups_future_months_for_the_session_owner(self, _localdate):
        url = "/api/v1/planner/"
        self.assertEqual(APIClient().get(url).status_code, 403)
        for fields in (
            {"date": "2026-11-30", "amount": "200.00"},
            {"date": "2026-12-01", "amount": "0.10", "fixed": True},
            {"date": "2026-12-31", "amount": "0.20"},
            {"date": "2026-12-31", "amount": "0.40", "type": "EXPENSE"},
            {"date": "2027-03-31", "amount": "10.00", "type": "EXPENSE"},
            {"date": "2027-04-01", "amount": "300.00"},
        ):
            self.assertEqual(self.post_transaction(**fields).status_code, 201)

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"months": [
            {"month": "2026-12", "income": "0.30", "expenses": "0.40", "balance": "-0.10"},
            {"month": "2027-03", "income": "0.00", "expenses": "10.00", "balance": "-10.00"},
        ]})

        self.client.force_login(get_user_model().objects.create_user(username="second"))
        self.assertEqual(self.client.get(url).json(), {"months": []})

    @patch("config.transactions.localdate", return_value=date(2025, 12, 12))
    def test_monthly_recurrence_creates_editable_occurrences_once(self, _localdate):
        url = f"{self.url}recurrences/"
        headers = {"HTTP_X_CSRFTOKEN": self.csrf}
        payload = {
            "description": "Aluguel",
            "amount": "20.10",
            "date": "2026-01-31",
            "type": "EXPENSE",
            "repeat_until": "2026-04-29",
            "request_id": str(uuid4()),
        }
        self.assertEqual(self.client.post(url, payload, format="json").status_code, 403)
        created = self.client.post(url, payload, format="json", **headers)
        self.assertEqual(created.status_code, 201, created.json())
        self.assertEqual(created.json(), {"count": 3})
        self.assertEqual(self.client.post(url, payload, format="json", **headers).status_code, 200)
        self.assertEqual(
            self.client.post(url, {**payload, "amount": "5.00"}, format="json", **headers).status_code, 409,
        )
        occurrences = self.client.get(self.url).json()["results"]
        self.assertEqual([row["date"] for row in occurrences], ["2026-03-31", "2026-02-28", "2026-01-31"])
        response = self.client.patch(
            f"{self.url}{occurrences[1]['id']}/", {"amount": "31.20"}, format="json", **headers,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.post(url, payload, format="json", **headers).status_code, 200)
        months = self.client.get("/api/v1/planner/").json()["months"]
        self.assertEqual(
            [(month["month"], month["expenses"]) for month in months],
            [("2026-01", "20.10"), ("2026-02", "31.20"), ("2026-03", "20.10")],
        )

        other = APIClient()
        other.force_login(get_user_model().objects.create_user(username="second"))
        self.assertEqual(other.get("/api/v1/planner/").json(), {"months": []})
        self.assertEqual(other.post(url, payload, format="json").status_code, 201)
        self.assertEqual(other.get(self.url).json()["count"], 3)

    def test_monthly_recurrence_rejects_invalid_dates_without_creating_rows(self):
        url = f"{self.url}recurrences/"
        for end in ("2026-01-30", "2036-01-31"):
            with self.subTest(end=end):
                response = self.client.post(url, {
                    "description": "Aluguel",
                    "amount": "20.10",
                    "date": "2026-01-31",
                    "type": "EXPENSE",
                    "repeat_until": end,
                    "request_id": str(uuid4()),
                }, format="json", HTTP_X_CSRFTOKEN=self.csrf)
                self.assertEqual(response.status_code, 400)
                self.assertIn("repeat_until", response.json())
        self.assertEqual(self.client.get(self.url).json()["count"], 0)

    @patch("config.transactions.localdate", return_value=date(2026, 2, 1))
    def test_future_series_changes_preserve_history_and_cancellation_survives_retry(self, _localdate):
        from .models import MonthlyRecurrence, Transaction

        payload = {
            "description": "Aluguel", "amount": "100.00", "date": "2026-01-31",
            "type": "EXPENSE", "repeat_until": "2026-04-30", "request_id": str(uuid4()),
        }
        headers = {"HTTP_X_CSRFTOKEN": self.csrf}
        create_url = f"{self.url}recurrences/"
        self.assertEqual(self.client.post(create_url, payload, format="json", **headers).status_code, 201)
        recurrence = MonthlyRecurrence.objects.get(owner=self.owner)
        url = f"{create_url}{recurrence.pk}/"
        preview = self.client.get(url, {"from_date": "2026-02-01"})
        self.assertEqual(len(preview.json()["occurrences"]), 3)
        ids = [item["id"] for item in preview.json()["occurrences"]]
        fields = {"action": "update", "from_date": "2026-02-01", "confirmed_ids": ids, "amount": "120.00"}
        self.assertEqual(self.client.post(url, fields, format="json").status_code, 403)
        self.assertEqual(self.client.post(url, fields, format="json", **headers).status_code, 200)
        self.assertEqual(
            list(Transaction.objects.order_by("date").values_list("amount", flat=True)),
            [100, 120, 120, 120],
        )
        self.assertEqual(self.client.get(url, {"from_date": "2026-01-31"}).status_code, 400)
        invalid = {**fields, "from_date": "2026-01-31"}
        self.assertEqual(self.client.post(url, invalid, format="json", **headers).status_code, 400)
        cancel = {"action": "cancel", "from_date": "2026-03-01", "confirmed_ids": ids}
        self.assertEqual(self.client.post(url, cancel, format="json", **headers).status_code, 409)
        cancel["confirmed_ids"] = [str(uuid4()), str(uuid4())]
        self.assertEqual(self.client.post(url, cancel, format="json", **headers).status_code, 409)
        cancel["confirmed_ids"] = ids[1:]
        self.assertEqual(self.client.post(url, cancel, format="json", **headers).json(), {"count": 2})
        self.assertEqual(self.client.post(url, cancel, format="json", **headers).status_code, 409)
        self.assertEqual(self.client.post(create_url, payload, format="json", **headers).status_code, 200)
        self.assertEqual(Transaction.objects.count(), 2)

        other = APIClient()
        other.force_login(get_user_model().objects.create_user(username="other"))
        self.assertEqual(other.get(url, {"from_date": "2026-02-01"}).status_code, 404)
        self.assertEqual(other.post(url, fields, format="json").status_code, 404)
        # The public transaction endpoint must never accept a supplied series identifier.
        unlinked = self.post_transaction(monthly_recurrence=recurrence.pk).json()
        self.assertIsNone(unlinked["monthly_recurrence"])

    def test_update_is_owner_scoped_and_validates_changes(self):
        transaction = self.post_transaction(type="EXPENSE").json()
        url = f"{self.url}{transaction['id']}/"
        headers = {"HTTP_X_CSRFTOKEN": self.csrf}
        self.assertEqual(self.client.patch(url, {"amount": "1.00"}, format="json").status_code, 403)
        self.assertEqual(
            self.client.patch(url, {"amount": "1.001"}, format="json", **headers).status_code, 400
        )

        response = self.client.patch(
            url, {"amount": "12.50", "category": "Mercado", "date": "2026-02-20", "type": "INCOME"},
            format="json", **headers,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            **transaction, "amount": "12.50", "category": "Mercado", "date": "2026-02-20",
        })
        self.assertEqual(self.client.get(self.dashboard_url, {"month": "2026-01"}).json()["summary"]["balance"], "0.00")
        self.assertEqual(self.client.get(self.dashboard_url, {"month": "2026-02"}).json()["summary"]["balance"], "-12.50")

        other = APIClient(enforce_csrf_checks=True)
        other.force_login(get_user_model().objects.create_user(username="other"))
        token = other.get("/api/v1/auth/csrf/").json()["csrfToken"]
        self.assertEqual(
            other.patch(url, {"amount": "1.00"}, format="json", HTTP_X_CSRFTOKEN=token).status_code, 404
        )

    def test_delete_requires_owner_and_csrf_and_updates_dashboard(self):
        transaction = self.post_transaction(amount="12.50").json()
        url = f"{self.url}{transaction['id']}/"
        other = APIClient(enforce_csrf_checks=True)
        other.force_login(get_user_model().objects.create_user(username="other"))
        other_csrf = other.get("/api/v1/auth/csrf/").json()["csrfToken"]

        self.assertEqual(self.client.delete(url).status_code, 403)
        self.assertEqual(other.delete(url, HTTP_X_CSRFTOKEN=other_csrf).status_code, 404)
        self.assertEqual(self.client.delete(url, HTTP_X_CSRFTOKEN=self.csrf).status_code, 204)
        self.assertEqual(self.client.get(self.url).json()["count"], 0)
        self.assertEqual(self.client.get(self.dashboard_url, {"month": "2026-01"}).json()["summary"]["balance"], "0.00")
        self.assertEqual(self.client.delete(url, HTTP_X_CSRFTOKEN=self.csrf).status_code, 404)

    def test_session_and_csrf_are_required(self):
        anonymous = APIClient()
        self.assertEqual(anonymous.get(self.url).status_code, 403)
        self.assertEqual(anonymous.get(self.dashboard_url).status_code, 403)
        self.assertEqual(self.client.post(self.url, {}, format="json").status_code, 403)

    def test_creation_requires_positive_cent_precision_and_supported_type(self):
        for invalid in ({"amount": "0"}, {"amount": "-1"}, {"amount": "0.001"},
                        {"type": "TRANSFER"}, {"date": "2026-02-30"}):
            with self.subTest(invalid=invalid):
                self.assertEqual(self.post_transaction(**invalid).status_code, 400)
        self.assertEqual(self.client.get(self.url).json()["count"], 0)

    def test_list_is_scoped_to_session_owner_and_paginates_with_filter(self):
        other = get_user_model().objects.create_user(username="other")
        first = self.post_transaction(owner=other.pk)
        self.assertEqual(first.status_code, 201)
        self.assertEqual(first.json()["amount"], "0.10")
        self.assertEqual(self.post_transaction(type="EXPENSE").status_code, 201)
        query = {"type": "INCOME", "page_size": 1}
        self.assertEqual(self.post_transaction(date="2026-01-02").status_code, 201)
        payload = self.client.get(self.url, query).json()
        self.assertEqual(payload["count"], 2)
        self.assertEqual(payload["results"][0]["date"], "2026-01-02")
        self.assertEqual(
            self.client.get(self.url, {**query, "page": 2}).json()["results"][0]["id"],
            first.json()["id"],
        )
        self.client.force_login(other)
        self.assertEqual(self.client.get(self.url).json()["count"], 0)
        self.assertEqual(self.client.get(self.dashboard_url).json()["summary"]["balance"], "0.00")

    def test_month_summary_uses_exact_amounts_and_calendar_boundaries(self):
        for data in (
            {"date": "2025-12-31", "amount": "99.00"},
            {"date": "2026-01-01", "amount": "0.10", "fixed": True},
            {"date": "2026-01-31", "amount": "0.20"},
            {"date": "2026-01-31", "amount": "0.07", "type": "EXPENSE"},
            {"date": "2026-02-01", "amount": "100.00"},
        ):
            self.assertEqual(self.post_transaction(**data).status_code, 201)

        response = self.client.get(self.dashboard_url, {"month": "2026-01"})

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["summary"], {
            "totalIncome": "0.30",
            "totalExpenses": "0.07",
            "balance": "0.23",
            "fixedIncome": "0.10",
            "variableIncome": "0.20",
            "fixedExpenses": "0.00",
            "variableExpenses": "0.07",
        })
        self.assertEqual(len(payload["recentTransactions"]), 3)
        self.assertEqual(payload["chartData"][-1], {
            "month": "2026-01", "income": "0.30", "expenses": "0.07",
        })
        self.assertEqual(self.client.get(self.dashboard_url, {"month": "2026-13"}).status_code, 400)
