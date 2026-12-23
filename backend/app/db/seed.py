from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import DEFAULT_ROLE_PERMISSIONS, PERMISSION_DEFINITIONS
from app.core.security import hash_password
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import (
    AuditLog,
    Company,
    Customer,
    Department,
    Employee,
    Expense,
    Invoice,
    InvoiceLine,
    Lead,
    LeaveRequest,
    Payment,
    Permission,
    Product,
    Project,
    PurchaseOrder,
    PurchaseOrderLine,
    Role,
    SalesOrder,
    SalesOrderLine,
    StockLevel,
    StockMove,
    Task,
    Timesheet,
    User,
    UserCompanyRole,
    Vendor,
    Warehouse,
)


def seed_database(db: Session) -> None:
    # 1. Permissions
    perm_map: dict[str, Permission] = {}
    for code, module, desc in PERMISSION_DEFINITIONS:
        perm = db.scalar(select(Permission).where(Permission.code == code))
        if not perm:
            perm = Permission(code=code, module=module, description=desc)
            db.add(perm)
            db.flush()
        perm_map[code] = perm

    # 2. Roles
    role_map: dict[str, Role] = {}
    for role_name, (desc, codes) in DEFAULT_ROLE_PERMISSIONS.items():
        role = db.scalar(select(Role).where(Role.name == role_name))
        if not role:
            role = Role(
                name=role_name,
                description=desc,
                is_system=True,
                permissions=[perm_map[c] for c in codes],
            )
            db.add(role)
            db.flush()
        role_map[role_name] = role

    # 3. Companies (Single-enterprise multi-company structure)
    existing_hq = db.scalar(select(Company).where(Company.code == "HQ"))
    if existing_hq:
        print("Database already seeded — skipping operational fixtures.")
        db.commit()
        return

    hq = Company(
        name="Nexus Global HQ",
        code="HQ",
        currency="USD",
        country="United States",
        tax_id="US-84-2910442",
        email="hq@nexuserp.io",
        phone="+1 (415) 555-0190",
        address="548 Market St, San Francisco, CA",
    )
    eu = Company(
        name="Nexus Europe GmbH",
        code="EU",
        currency="EUR",
        country="Germany",
        tax_id="DE-298441203",
        email="eu@nexuserp.io",
        phone="+49 30 5550144",
        address="Friedrichstrasse 114, Berlin",
    )
    mena = Company(
        name="Nexus MENA Operations",
        code="MENA",
        currency="USD",
        country="Algeria",
        tax_id="DZ-0019283746",
        email="mena@nexuserp.io",
        phone="+213 21 555 018",
        address="Hydra Business Park, Algiers",
    )
    db.add_all([hq, eu, mena])
    db.flush()

    # 4. Demo Users (Password for all demo accounts: Nexus@2026)
    demo_pw = hash_password("Nexus@2026")
    users_spec = [
        ("admin@nexuserp.io", "Karim Benali", "Chief Executive Officer", True, hq, ["Super Admin"]),
        ("sales@nexuserp.io", "Claire Laurent", "VP of Sales", False, hq, ["Sales Manager"]),
        ("inventory@nexuserp.io", "Marcus Weber", "Supply Chain Lead", False, hq, ["Inventory Manager"]),
        ("finance@nexuserp.io", "Amira Haddad", "Finance Controller", False, hq, ["Finance Manager"]),
        ("hr@nexuserp.io", "Sofia Martinez", "HR Director", False, hq, ["HR Manager"]),
        ("projects@nexuserp.io", "David Okafor", "Delivery Director", False, hq, ["Project Manager"]),
    ]

    user_map: dict[str, User] = {}
    for email, name, title, is_super, default_co, roles in users_spec:
        u = User(
            email=email,
            full_name=name,
            job_title=title,
            hashed_password=demo_pw,
            is_active=True,
            is_superuser=is_super,
            default_company_id=default_co.id,
        )
        db.add(u)
        db.flush()
        user_map[email] = u
        for rname in roles:
            db.add(UserCompanyRole(user_id=u.id, company_id=hq.id, role_id=role_map[rname].id))
            if rname in ("Sales Manager", "Finance Manager"):
                db.add(UserCompanyRole(user_id=u.id, company_id=eu.id, role_id=role_map[rname].id))
            if rname == "HR Manager":
                db.add(UserCompanyRole(user_id=u.id, company_id=mena.id, role_id=role_map[rname].id))

    today = date.today()

    # ─── HQ Operational Seed ────────────────────────────────────────────────
    wh_main = Warehouse(company_id=hq.id, code="WH-SFO", name="San Francisco Hub", location="Oakland, CA")
    wh_east = Warehouse(company_id=hq.id, code="WH-NYC", name="East Coast Fulfillment", location="Newark, NJ")
    db.add_all([wh_main, wh_east])
    db.flush()

    products = [
        Product(company_id=hq.id, sku="NX-SRV-01", name="Enterprise Rack Server X4", category="Hardware", unit_of_measure="unit", cost_price=Decimal("2400.00"), sale_price=Decimal("3850.00"), reorder_point=Decimal("8.000")),
        Product(company_id=hq.id, sku="NX-SW-24", name="Managed 24-Port Fiber Switch", category="Networking", unit_of_measure="unit", cost_price=Decimal("620.00"), sale_price=Decimal("1090.00"), reorder_point=Decimal("12.000")),
        Product(company_id=hq.id, sku="NX-TERM-09", name="Smart Warehouse Scanner Pro", category="IoT", unit_of_measure="unit", cost_price=Decimal("180.00"), sale_price=Decimal("340.00"), reorder_point=Decimal("20.000")),
        Product(company_id=hq.id, sku="NX-UPS-3K", name="3kVA Redundant Power Module", category="Power", unit_of_measure="unit", cost_price=Decimal("510.00"), sale_price=Decimal("890.00"), reorder_point=Decimal("10.000")),
        Product(company_id=hq.id, sku="NX-LIC-ENT", name="Annual Platform Support SLA", category="Services", unit_of_measure="license", product_type="service", cost_price=Decimal("1200.00"), sale_price=Decimal("4500.00"), reorder_point=Decimal("0.000")),
    ]
    db.add_all(products)
    db.flush()

    stock_data = [
        (products[0], wh_main, Decimal("18.000")),
        (products[0], wh_east, Decimal("6.000")),
        (products[1], wh_main, Decimal("9.000")),   # low stock alert!
        (products[2], wh_main, Decimal("42.000")),
        (products[3], wh_east, Decimal("5.000")),   # low stock alert!
    ]
    for prod, wh, qty in stock_data:
        db.add(StockLevel(company_id=hq.id, product_id=prod.id, warehouse_id=wh.id, quantity_on_hand=qty))
        db.add(StockMove(company_id=hq.id, reference=f"OPEN-{prod.sku}", product_id=prod.id, warehouse_id=wh.id, move_type="in", quantity=qty, notes="Opening inventory balance", created_by_id=user_map["inventory@nexuserp.io"].id))

    customers = [
        Customer(company_id=hq.id, name="Meridian Logistics Corp", contact_name="Hannah Brooks", email="h.brooks@meridian.io", phone="+1 415 201 9981", industry="Logistics", country="United States", credit_limit=Decimal("120000.00")),
        Customer(company_id=hq.id, name="Solaris Industrial Group", contact_name="Daniel Kim", email="dkim@solarisgrp.com", phone="+1 312 409 2210", industry="Manufacturing", country="United States", credit_limit=Decimal("95000.00")),
        Customer(company_id=hq.id, name="Northstar Retail Partners", contact_name="Emily Foster", email="efoster@northstar.co", phone="+1 212 778 4412", industry="Retail", country="Canada", credit_limit=Decimal("75000.00")),
        Customer(company_id=hq.id, name="Atlas Telecom Holdings", contact_name="Omar Mansouri", email="o.mansouri@atlastel.com", phone="+1 646 892 1039", industry="Telecom", country="United Kingdom", credit_limit=Decimal("200000.00")),
    ]
    db.add_all(customers)
    db.flush()

    leads = [
        Lead(company_id=hq.id, title="Data Center Refresh Phase 2", company_name="Kestrel BioTech", contact_name="Dr. Maya Patel", email="mpatel@kestrelbio.com", stage="negotiation", expected_value=Decimal("84000.00"), probability=75, source="Inbound"),
        Lead(company_id=hq.id, title="Multi-Site Warehouse Scanners", company_name="BluePeak Freight", contact_name="Lucas Grant", email="lgrant@bluepeak.co", stage="proposal", expected_value=Decimal("42500.00"), probability=55, source="Referral"),
        Lead(company_id=hq.id, title="Global ERP Consolidation", company_name="Crestline Foods", contact_name="Nadia Cherif", email="ncherif@crestline.com", stage="qualified", expected_value=Decimal("115000.00"), probability=40, source="Conference"),
        Lead(company_id=hq.id, title="Regional Branch Network Upgrade", company_name="Vanguard Energy", contact_name="Paul Mercer", email="pmercer@vanguard-en.com", stage="new", expected_value=Decimal("36000.00"), probability=20, source="Website"),
        Lead(company_id=hq.id, title="Annual Hardware Expansion", company_name="Meridian Logistics Corp", contact_name="Hannah Brooks", email="h.brooks@meridian.io", stage="won", expected_value=Decimal("58200.00"), probability=100, source="Existing Account", customer_id=customers[0].id),
    ]
    db.add_all(leads)

    so1 = SalesOrder(
        company_id=hq.id, order_number="SO-HQ-2026-0001", customer_id=customers[0].id, warehouse_id=wh_main.id,
        status="invoiced", order_date=today - timedelta(days=18),
        subtotal=Decimal("24150.00"), tax_amount=Decimal("2415.00"), total_amount=Decimal("26565.00"),
        created_by_id=user_map["sales@nexuserp.io"].id,
        lines=[
            SalesOrderLine(product_id=products[0].id, description="Enterprise Rack Server X4", quantity=Decimal("5.000"), unit_price=Decimal("3850.00"), tax_rate=Decimal("10.00"), line_total=Decimal("21175.00")),
            SalesOrderLine(product_id=products[1].id, description="Managed 24-Port Fiber Switch", quantity=Decimal("4.000"), unit_price=Decimal("1090.00"), tax_rate=Decimal("10.00"), line_total=Decimal("4796.00")),
        ],
    )
    so2 = SalesOrder(
        company_id=hq.id, order_number="SO-HQ-2026-0002", customer_id=customers[1].id, warehouse_id=wh_east.id,
        status="confirmed", order_date=today - timedelta(days=5),
        subtotal=Decimal("17900.00"), tax_amount=Decimal("1790.00"), total_amount=Decimal("19690.00"),
        created_by_id=user_map["sales@nexuserp.io"].id,
        lines=[
            SalesOrderLine(product_id=products[4].id, description="Annual Platform Support SLA", quantity=Decimal("2.000"), unit_price=Decimal("4500.00"), tax_rate=Decimal("10.00"), line_total=Decimal("9900.00")),
            SalesOrderLine(product_id=products[3].id, description="3kVA Redundant Power Module", quantity=Decimal("10.000"), unit_price=Decimal("890.00"), tax_rate=Decimal("10.00"), line_total=Decimal("9790.00")),
        ],
    )
    db.add_all([so1, so2])
    db.flush()

    inv1 = Invoice(
        company_id=hq.id, invoice_number="INV-HQ-2026-0001", customer_id=customers[0].id, sales_order_id=so1.id,
        status="paid", issue_date=today - timedelta(days=16), due_date=today + timedelta(days=14),
        subtotal=Decimal("24150.00"), tax_amount=Decimal("2415.00"), total_amount=Decimal("26565.00"), amount_paid=Decimal("26565.00"),
        lines=[InvoiceLine(description="Enterprise Hardware Bundle (SO-HQ-2026-0001)", quantity=Decimal("1.000"), unit_price=Decimal("24150.00"), tax_rate=Decimal("10.00"), line_total=Decimal("26565.00"))],
    )
    inv2 = Invoice(
        company_id=hq.id, invoice_number="INV-HQ-2026-0002", customer_id=customers[2].id,
        status="partial", issue_date=today - timedelta(days=10), due_date=today + timedelta(days=20),
        subtotal=Decimal("32000.00"), tax_amount=Decimal("3200.00"), total_amount=Decimal("35200.00"), amount_paid=Decimal("15000.00"),
        lines=[InvoiceLine(description="Retail Scanner Rollout Q4", quantity=Decimal("1.000"), unit_price=Decimal("32000.00"), tax_rate=Decimal("10.00"), line_total=Decimal("35200.00"))],
    )
    inv3 = Invoice(
        company_id=hq.id, invoice_number="INV-HQ-2026-0003", customer_id=customers[3].id,
        status="sent", issue_date=today - timedelta(days=3), due_date=today + timedelta(days=27),
        subtotal=Decimal("48500.00"), tax_amount=Decimal("4850.00"), total_amount=Decimal("53350.00"), amount_paid=Decimal("0.00"),
        lines=[InvoiceLine(description="Core Network Infrastructure Deployment", quantity=Decimal("1.000"), unit_price=Decimal("48500.00"), tax_rate=Decimal("10.00"), line_total=Decimal("53350.00"))],
    )
    db.add_all([inv1, inv2, inv3])
    db.flush()

    db.add_all([
        Payment(company_id=hq.id, invoice_id=inv1.id, amount=Decimal("26565.00"), payment_date=today - timedelta(days=11), method="bank_transfer", reference="WIRE-88291"),
        Payment(company_id=hq.id, invoice_id=inv2.id, amount=Decimal("15000.00"), payment_date=today - timedelta(days=4), method="bank_transfer", reference="ACH-55102"),
    ])

    db.add_all([
        Expense(company_id=hq.id, title="AWS Production Cloud Infrastructure", category="Infrastructure", amount=Decimal("6420.00"), expense_date=today - timedelta(days=8), status="approved", vendor_name="Amazon Web Services", submitted_by_id=user_map["finance@nexuserp.io"].id),
        Expense(company_id=hq.id, title="Annual Enterprise Security Audit", category="Compliance", amount=Decimal("8900.00"), expense_date=today - timedelta(days=4), status="approved", vendor_name="VeriSec Partners", submitted_by_id=user_map["admin@nexuserp.io"].id),
        Expense(company_id=hq.id, title="Executive Summit Travel", category="Travel", amount=Decimal("2340.00"), expense_date=today - timedelta(days=1), status="pending", vendor_name="Global Air", submitted_by_id=user_map["sales@nexuserp.io"].id),
    ])

    vendors = [
        Vendor(company_id=hq.id, name="SiliconCore Manufacturing", contact_name="Wei Zhang", email="orders@siliconcore.cn", phone="+86 755 8810 220", category="Hardware", country="China", payment_terms="Net 45"),
        Vendor(company_id=hq.id, name="Helios Power Systems", contact_name="Anna Kowalski", email="sales@heliospower.eu", phone="+48 22 440 198", category="Power", country="Poland", payment_terms="Net 30"),
    ]
    db.add_all(vendors)
    db.flush()

    db.add_all([
        PurchaseOrder(
            company_id=hq.id, po_number="PO-HQ-2026-0001", vendor_id=vendors[0].id, warehouse_id=wh_main.id,
            status="approved", order_date=today - timedelta(days=6), expected_date=today + timedelta(days=8),
            total_amount=Decimal("18600.00"), created_by_id=user_map["inventory@nexuserp.io"].id,
            lines=[PurchaseOrderLine(product_id=products[1].id, description="Managed 24-Port Fiber Switch", quantity=Decimal("30.000"), unit_cost=Decimal("620.00"), line_total=Decimal("18600.00"))],
        ),
        PurchaseOrder(
            company_id=hq.id, po_number="PO-HQ-2026-0002", vendor_id=vendors[1].id, warehouse_id=wh_east.id,
            status="draft", order_date=today - timedelta(days=1), expected_date=today + timedelta(days=15),
            total_amount=Decimal("10200.00"), created_by_id=user_map["inventory@nexuserp.io"].id,
            lines=[PurchaseOrderLine(product_id=products[3].id, description="3kVA Redundant Power Module", quantity=Decimal("20.000"), unit_cost=Decimal("510.00"), line_total=Decimal("10200.00"))],
        ),
    ])

    depts = [
        Department(company_id=hq.id, name="Engineering", code="ENG", budget=Decimal("680000.00")),
        Department(company_id=hq.id, name="Sales & Growth", code="SLS", budget=Decimal("420000.00")),
        Department(company_id=hq.id, name="Operations", code="OPS", budget=Decimal("310000.00")),
        Department(company_id=hq.id, name="Finance & HR", code="FIN", budget=Decimal("240000.00")),
    ]
    db.add_all(depts)
    db.flush()

    employees = [
        Employee(company_id=hq.id, employee_code="EMP-101", full_name="Karim Benali", email="admin@nexuserp.io", job_title="Chief Executive Officer", department_id=depts[3].id, hire_date=date(2022, 1, 15), salary=Decimal("215000.00")),
        Employee(company_id=hq.id, employee_code="EMP-102", full_name="Claire Laurent", email="sales@nexuserp.io", job_title="VP of Sales", department_id=depts[1].id, hire_date=date(2022, 6, 1), salary=Decimal("162000.00")),
        Employee(company_id=hq.id, employee_code="EMP-103", full_name="Marcus Weber", email="inventory@nexuserp.io", job_title="Supply Chain Lead", department_id=depts[2].id, hire_date=date(2023, 2, 10), salary=Decimal("128000.00")),
        Employee(company_id=hq.id, employee_code="EMP-104", full_name="Amira Haddad", email="finance@nexuserp.io", job_title="Finance Controller", department_id=depts[3].id, hire_date=date(2023, 5, 20), salary=Decimal("145000.00")),
        Employee(company_id=hq.id, employee_code="EMP-105", full_name="David Okafor", email="projects@nexuserp.io", job_title="Delivery Director", department_id=depts[0].id, hire_date=date(2023, 9, 4), salary=Decimal("154000.00")),
        Employee(company_id=hq.id, employee_code="EMP-106", full_name="Yasmine Khelifi", email="y.khelifi@nexuserp.io", job_title="Senior Systems Engineer", department_id=depts[0].id, hire_date=date(2024, 3, 12), salary=Decimal("136000.00")),
    ]
    db.add_all(employees)
    db.flush()

    db.add_all([
        LeaveRequest(company_id=hq.id, employee_id=employees[2].id, leave_type="annual", start_date=today + timedelta(days=12), end_date=today + timedelta(days=16), days_count=Decimal("5.0"), reason="Family holiday", status="pending"),
        LeaveRequest(company_id=hq.id, employee_id=employees[5].id, leave_type="sick", start_date=today - timedelta(days=5), end_date=today - timedelta(days=4), days_count=Decimal("2.0"), reason="Medical checkup", status="approved"),
    ])

    proj1 = Project(company_id=hq.id, code="PRJ-ERP", name="ERP Cloud Migration v2", description="Roll out unified multi-company ERP across all regional entities.", status="active", manager_id=user_map["projects@nexuserp.io"].id, budget=Decimal("140000.00"), due_date=today + timedelta(days=45))
    proj2 = Project(company_id=hq.id, code="PRJ-WH2", name="Automated Warehouse Rollout", description="Deploy barcode scanners and stock automation in East Coast hub.", status="active", manager_id=user_map["projects@nexuserp.io"].id, budget=Decimal("68000.00"), due_date=today + timedelta(days=30))
    db.add_all([proj1, proj2])
    db.flush()

    tasks = [
        Task(company_id=hq.id, project_id=proj1.id, title="Finalize PostgreSQL schema partitioning", status="done", priority="high", estimated_hours=Decimal("16.00"), due_date=today - timedelta(days=2)),
        Task(company_id=hq.id, project_id=proj1.id, title="Configure SSO & RBAC role matrix", status="review", priority="urgent", estimated_hours=Decimal("12.00"), due_date=today + timedelta(days=3)),
        Task(company_id=hq.id, project_id=proj1.id, title="Migrate historical invoice ledgers", status="in_progress", priority="high", estimated_hours=Decimal("24.00"), due_date=today + timedelta(days=9)),
        Task(company_id=hq.id, project_id=proj2.id, title="Calibrate RF scanners for Zone B", status="todo", priority="medium", estimated_hours=Decimal("10.00"), due_date=today + timedelta(days=14)),
        Task(company_id=hq.id, project_id=proj2.id, title="Train warehouse shift supervisors", status="todo", priority="medium", estimated_hours=Decimal("8.00"), due_date=today + timedelta(days=18)),
    ]
    db.add_all(tasks)
    db.flush()

    db.add_all([
        Timesheet(company_id=hq.id, task_id=tasks[0].id, user_id=user_map["projects@nexuserp.io"].id, work_date=today - timedelta(days=3), hours=Decimal("6.50"), description="Verified indexes and foreign key cascades"),
        Timesheet(company_id=hq.id, task_id=tasks[2].id, user_id=user_map["finance@nexuserp.io"].id, work_date=today - timedelta(days=1), hours=Decimal("4.00"), description="Reconciled Q3 opening receivable balances"),
    ])

    db.add_all([
        AuditLog(company_id=hq.id, user_id=user_map["admin@nexuserp.io"].id, user_email="admin@nexuserp.io", action="system.seed", entity_type="company", entity_id=str(hq.id), summary="Initialized Nexus Global HQ workspace and default RBAC matrix"),
        AuditLog(company_id=hq.id, user_id=user_map["sales@nexuserp.io"].id, user_email="sales@nexuserp.io", action="sales_order.confirm", entity_type="sales_order", entity_id=str(so2.id), summary="Confirmed sales order SO-HQ-2026-0002 for Solaris Industrial Group"),
        AuditLog(company_id=hq.id, user_id=user_map["finance@nexuserp.io"].id, user_email="finance@nexuserp.io", action="payment.record", entity_type="invoice", entity_id=str(inv1.id), summary="Recorded full payment of 26565.00 on INV-HQ-2026-0001"),
    ])

    # ─── EU Subsidiary Seed (demonstrates live multi-company switching!) ───
    wh_eu = Warehouse(company_id=eu.id, code="WH-BER", name="Berlin Central Depot", location="Berlin, Germany")
    db.add(wh_eu)
    eu_prod = Product(company_id=eu.id, sku="EU-MOD-01", name="Industrial Edge Gateway", category="Hardware", unit_of_measure="unit", cost_price=Decimal("480.00"), sale_price=Decimal("820.00"), reorder_point=Decimal("10.000"))
    db.add(eu_prod)
    db.flush()
    db.add(StockLevel(company_id=eu.id, product_id=eu_prod.id, warehouse_id=wh_eu.id, quantity_on_hand=Decimal("34.000")))

    eu_cust = Customer(company_id=eu.id, name="Rheinwerk Automation AG", contact_name="Lukas Hoffmann", email="hoffmann@rheinwerk.de", industry="Automation", country="Germany", credit_limit=Decimal("85000.00"))
    db.add(eu_cust)
    db.flush()
    db.add(Lead(company_id=eu.id, title="DACH Factory Telemetry Rollout", company_name="Bavaria Robotics GmbH", contact_name="Elena Vogel", email="e.vogel@bavariarob.de", stage="proposal", expected_value=Decimal("64000.00"), probability=60, source="Trade Show"))
    db.add(Invoice(
        company_id=eu.id, invoice_number="INV-EU-2026-0001", customer_id=eu_cust.id,
        status="paid", issue_date=today - timedelta(days=12), due_date=today + timedelta(days=18),
        subtotal=Decimal("16400.00"), tax_amount=Decimal("3116.00"), total_amount=Decimal("19516.00"), amount_paid=Decimal("19516.00"),
        lines=[InvoiceLine(description="Industrial Edge Gateway x20", quantity=Decimal("20.000"), unit_price=Decimal("820.00"), tax_rate=Decimal("19.00"), line_total=Decimal("19516.00"))],
    ))
    eu_dept = Department(company_id=eu.id, name="EMEA Delivery", code="EMEA", budget=Decimal("340000.00"))
    db.add(eu_dept)
    db.flush()
    db.add(Employee(company_id=eu.id, employee_code="EU-201", full_name="Hannah Richter", email="h.richter@nexuserp.io", job_title="Regional Operations Manager", department_id=eu_dept.id, hire_date=date(2024, 1, 10), salary=Decimal("98000.00")))
    db.add(Project(company_id=eu.id, code="PRJ-EU1", name="GDPR & e-Invoicing Compliance", description="Align EU billing workflows with EN 16931 standards.", status="active", manager_id=user_map["admin@nexuserp.io"].id, budget=Decimal("45000.00"), due_date=today + timedelta(days=60)))
    db.add(AuditLog(company_id=eu.id, user_id=user_map["admin@nexuserp.io"].id, user_email="admin@nexuserp.io", action="system.seed", entity_type="company", entity_id=str(eu.id), summary="Initialized Nexus Europe GmbH subsidiary workspace"))

    # ─── MENA Subsidiary Seed ──────────────────────────────────────────────
    db.add(Warehouse(company_id=mena.id, code="WH-ALG", name="Algiers Regional Depot", location="Algiers, Algeria"))
    db.add(Customer(company_id=mena.id, name="Maghreb Energy Services", contact_name="Riyad Bouzid", email="r.bouzid@maghreb-en.dz", industry="Energy", country="Algeria", credit_limit=Decimal("90000.00")))
    db.add(AuditLog(company_id=mena.id, user_id=user_map["admin@nexuserp.io"].id, user_email="admin@nexuserp.io", action="system.seed", entity_type="company", entity_id=str(mena.id), summary="Initialized Nexus MENA Operations subsidiary workspace"))

    db.commit()
    print("Seed completed: 3 companies, 21 permissions, 8 roles, 6 demo users, and full ERP fixtures.")


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_database(db)


if __name__ == "__main__":
    main()
