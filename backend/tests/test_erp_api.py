from __future__ import annotations

from datetime import date, timedelta

from tests.conftest import login_headers


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_auth_and_multi_company_switch(client):
    headers = login_headers(client, "admin@nexuserp.io")
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    body = me.json()
    assert len(body["accessible_companies"]) == 3
    assert body["active_company"]["code"] == "HQ"

    eu = next(c for c in body["accessible_companies"] if c["code"] == "EU")
    switched = client.post(f"/api/v1/auth/switch-company/{eu['id']}", headers=headers)
    assert switched.status_code == 200
    assert switched.json()["active_company"]["code"] == "EU"

    # Switch back to HQ for subsequent tests
    hq = next(c for c in body["accessible_companies"] if c["code"] == "HQ")
    client.post(f"/api/v1/auth/switch-company/{hq['id']}", headers=headers)


def test_rbac_blocks_unauthorized_modules(client):
    sales_headers = login_headers(client, "sales@nexuserp.io")
    # Sales manager can view CRM & create leads
    assert client.get("/api/v1/crm/customers", headers=sales_headers).status_code == 200
    # Sales manager CANNOT access HR or Admin routes
    assert client.get("/api/v1/hr/employees", headers=sales_headers).status_code == 403
    assert client.get("/api/v1/admin/users", headers=sales_headers).status_code == 403
    # Sales manager CANNOT approve expenses
    expenses = client.get("/api/v1/accounting/expenses", headers=sales_headers).json()
    pending = next(e for e in expenses if e["status"] == "pending")
    assert (
        client.post(f"/api/v1/accounting/expenses/{pending['id']}/approve", headers=sales_headers).status_code
        == 403
    )


def test_multi_company_data_isolation(client):
    admin_hq = login_headers(client, "admin@nexuserp.io")
    me = client.get("/api/v1/auth/me", headers=admin_hq).json()
    eu_id = next(c["id"] for c in me["accessible_companies"] if c["code"] == "EU")
    admin_eu = login_headers(client, "admin@nexuserp.io", company_id=eu_id)

    hq_customers = {c["name"] for c in client.get("/api/v1/crm/customers", headers=admin_hq).json()}
    eu_customers = {c["name"] for c in client.get("/api/v1/crm/customers", headers=admin_eu).json()}

    assert "Meridian Logistics Corp" in hq_customers
    assert "Rheinwerk Automation AG" not in hq_customers
    assert "Rheinwerk Automation AG" in eu_customers
    assert "Meridian Logistics Corp" not in eu_customers


def test_sales_to_invoice_to_payment_flow(client):
    admin_headers = login_headers(client, "admin@nexuserp.io")
    customers = client.get("/api/v1/crm/customers", headers=admin_headers).json()
    products = client.get("/api/v1/inventory/products", headers=admin_headers).json()
    prod = next(p for p in products if p["sku"] == "NX-SRV-01")
    initial_stock = float(prod["total_on_hand"])

    # Create sales order
    so_resp = client.post(
        "/api/v1/crm/orders",
        headers=admin_headers,
        json={
            "customer_id": customers[0]["id"],
            "notes": "Automated test order",
            "lines": [
                {
                    "product_id": prod["id"],
                    "description": prod["name"],
                    "quantity": 2,
                    "unit_price": 3850,
                    "tax_rate": 10,
                }
            ],
        },
    )
    assert so_resp.status_code == 201, so_resp.text
    so = so_resp.json()
    assert so["status"] == "draft"

    # Confirm order -> deducts stock
    conf = client.post(f"/api/v1/crm/orders/{so['id']}/confirm", headers=admin_headers)
    assert conf.status_code == 200
    assert conf.json()["status"] == "confirmed"

    updated_prod = next(
        p for p in client.get("/api/v1/inventory/products", headers=admin_headers).json() if p["id"] == prod["id"]
    )
    assert float(updated_prod["total_on_hand"]) == initial_stock - 2.0

    # Generate invoice from sales order
    inv_gen = client.post(f"/api/v1/crm/orders/{so['id']}/invoice", headers=admin_headers)
    assert inv_gen.status_code == 200
    inv_id = inv_gen.json()["invoice_id"]

    # Record partial then full payment
    p1 = client.post(
        f"/api/v1/accounting/invoices/{inv_id}/payments",
        headers=admin_headers,
        json={"amount": 4000, "method": "bank_transfer", "reference": "TEST-1"},
    )
    assert p1.status_code == 200
    assert p1.json()["status"] == "partial"

    remaining = float(p1.json()["balance_due"])
    p2 = client.post(
        f"/api/v1/accounting/invoices/{inv_id}/payments",
        headers=admin_headers,
        json={"amount": remaining, "method": "bank_transfer", "reference": "TEST-2"},
    )
    assert p2.status_code == 200
    assert p2.json()["status"] == "paid"


def test_purchasing_receive_increases_stock(client):
    inv_headers = login_headers(client, "inventory@nexuserp.io")
    vendors = client.get("/api/v1/purchasing/vendors", headers=inv_headers).json()
    products = client.get("/api/v1/inventory/products", headers=inv_headers).json()
    prod = next(p for p in products if p["sku"] == "NX-SW-24")
    before = float(prod["total_on_hand"])

    po = client.post(
        "/api/v1/purchasing/orders",
        headers=inv_headers,
        json={
            "vendor_id": vendors[0]["id"],
            "lines": [
                {"product_id": prod["id"], "description": prod["name"], "quantity": 10, "unit_cost": 620}
            ],
        },
    ).json()
    assert client.post(f"/api/v1/purchasing/orders/{po['id']}/approve", headers=inv_headers).status_code == 200
    assert client.post(f"/api/v1/purchasing/orders/{po['id']}/receive", headers=inv_headers).status_code == 200

    after = float(
        next(p for p in client.get("/api/v1/inventory/products", headers=inv_headers).json() if p["id"] == prod["id"])[
            "total_on_hand"
        ]
    )
    assert after == before + 10.0


def test_hr_leave_and_projects_dashboard(client):
    hr_headers = login_headers(client, "hr@nexuserp.io")
    emps = client.get("/api/v1/hr/employees", headers=hr_headers).json()
    lr = client.post(
        "/api/v1/hr/leave-requests",
        headers=hr_headers,
        json={
            "employee_id": emps[0]["id"],
            "leave_type": "annual",
            "start_date": date.today().isoformat(),
            "end_date": (date.today() + timedelta(days=2)).isoformat(),
            "reason": "Conference",
        },
    )
    assert lr.status_code == 201
    assert lr.json()["days_count"] == "3.0"
    approved = client.post(f"/api/v1/hr/leave-requests/{lr.json()['id']}/approve", headers=hr_headers)
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    pm_headers = login_headers(client, "projects@nexuserp.io")
    projects = client.get("/api/v1/projects", headers=pm_headers).json()
    assert len(projects) >= 2
    dash = client.get("/api/v1/dashboard/summary", headers=pm_headers)
    assert dash.status_code == 200
    assert dash.json()["kpis"]["active_projects"] >= 2


def test_security_headers_and_rate_limit(client):
    resp = client.get("/health")
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["x-frame-options"] == "DENY"
    assert "x-request-id" in resp.headers

    from app.core.rate_limit import InMemorySlidingWindowStore

    store = InMemorySlidingWindowStore()
    allowed1, rem1, _ = store.check("test:1.2.3.4", limit=2, window_seconds=60)
    allowed2, rem2, _ = store.check("test:1.2.3.4", limit=2, window_seconds=60)
    allowed3, rem3, _ = store.check("test:1.2.3.4", limit=2, window_seconds=60)
    assert (allowed1, rem1) == (True, 1)
    assert (allowed2, rem2) == (True, 0)
    assert (allowed3, rem3) == (False, 0)

    from app.core.config import Settings

    assert Settings.normalize_database_url("postgres://u:p@host/db?sslmode=require").startswith(
        "postgresql+psycopg://"
    )
    assert Settings.normalize_database_url("postgresql://u:p@host/db").startswith(
        "postgresql+psycopg://"
    )
    assert Settings.normalize_database_url("sqlite:///test.db") == "sqlite:///test.db"

