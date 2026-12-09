from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient


class GoalTests(TestCase):
    url = "/api/v1/goals/"

    def sign_in(self, name):
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(get_user_model().objects.create_user(username=name))
        token = client.get("/api/v1/auth/csrf/").json()["csrfToken"]
        return client, {"HTTP_X_CSRFTOKEN": token}

    def test_goals_are_persisted_and_scoped_to_owner(self):
        self.assertEqual(APIClient().get(self.url).status_code, 403)
        owner, csrf = self.sign_in("goal-owner")
        other, other_csrf = self.sign_in("other-account")
        values = {"name": "Reserva", "target": "100.00", "current": "25.00"}
        self.assertEqual(owner.post(self.url, values, format="json").status_code, 403)
        response = owner.post(self.url, values, format="json", **csrf)
        self.assertEqual(response.status_code, 201)
        goal = {"id": response.json()["id"], **values, "progress": "25.00", "remaining": "75.00"}
        self.assertEqual(owner.get(self.url).json(), [goal])
        self.assertEqual(other.get(self.url).json(), [])

        detail = self.url + goal["id"] + "/"
        self.assertEqual(
            other.patch(detail, {"current": "100.00"}, format="json", **other_csrf).status_code, 404
        )
        self.assertEqual(owner.patch(detail, {"current": "100.00"}, format="json").status_code, 403)
        almost = owner.patch(detail, {"current": "99.999"}, format="json", **csrf)
        self.assertEqual(almost.status_code, 400)
        over = owner.patch(detail, {"current": "125.00"}, format="json", **csrf)
        self.assertEqual(over.json(), {**goal, "current": "125.00", "progress": "100.00", "remaining": "0.00"})

    def test_goal_validates_values_and_defaults_current_to_zero(self):
        owner, csrf = self.sign_in("goal-owner")
        for changes in ({"target": "0"}, {"current": "-1"}, {"name": "  "}):
            with self.subTest(changes=changes):
                values = {"name": "Reserva", "target": "1.00", **changes}
                self.assertEqual(owner.post(self.url, values, format="json", **csrf).status_code, 400)
        response = owner.post(self.url, {"name": "Reserva", "target": "1.00"}, format="json", **csrf)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["current"], "0.00")
