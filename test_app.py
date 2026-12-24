"""In-process contract checks. No account, network service or customer data required."""

import unittest

from fastapi.testclient import TestClient
from pydantic import ValidationError

from app import PickList, Role, Staff, app, current_staff


class WarehouseViews(unittest.TestCase):
    def setUp(self):
        self.client = self.enterContext(TestClient(app))
        self.addCleanup(app.dependency_overrides.clear)

    def sign_in(self, role, warehouse="north"):
        app.dependency_overrides[current_staff] = lambda: Staff(warehouse, role)

    def test_default_requires_identity(self):
        for view in ("pick-list", "label"):
            result = self.client.get(f"/orders/1042/{view}")
            self.assertEqual(result.status_code, 401)
            self.assertEqual(result.headers["cache-control"], "no-store")

    def test_packing_contract(self):
        self.sign_in(Role.PACKER)
        result = self.client.get("/orders/1042/pick-list")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json(), {"number": 1042, "sku": "BOX-8", "units": 3})
        self.assertEqual(result.headers["cache-control"], "no-store")

    def test_dispatch_contract(self):
        self.sign_in(Role.DISPATCHER)
        result = self.client.get("/orders/1042/label")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json(), {"number": 1042, "destination": "Demo depot C"})

    def test_roles_have_separate_duties(self):
        for role, view in [(Role.PACKER, "label"), (Role.DISPATCHER, "pick-list")]:
            with self.subTest(role=role):
                self.sign_in(role)
                self.assertEqual(self.client.get(f"/orders/1042/{view}").status_code, 403)

    def test_warehouse_boundary(self):
        self.sign_in(Role.PACKER, "south")
        self.assertEqual(self.client.get("/orders/1043/pick-list").status_code, 200)
        for number in (1042, 9999):
            result = self.client.get(f"/orders/{number}/pick-list")
            self.assertEqual(result.status_code, 404)
            self.assertEqual(result.json(), {"detail": "Order unavailable"})

    def test_pick_list_rejects_unexpected_fields(self):
        with self.assertRaises(ValidationError):
            PickList(number=1042, sku="BOX-8", units=3, internal_note="Internal QA only")


if __name__ == "__main__":
    unittest.main()
