from __future__ import annotations

# Canonical permission registry: (code, module, description)
PERMISSION_DEFINITIONS: list[tuple[str, str, str]] = [
    ("dashboard:view", "dashboard", "View executive dashboard and KPIs"),
    ("crm:view", "crm", "View customers, leads, and sales orders"),
    ("crm:write", "crm", "Create and update customers, leads, and sales orders"),
    ("crm:delete", "crm", "Delete customers and leads"),
    ("inventory:view", "inventory", "View products, warehouses, and stock levels"),
    ("inventory:write", "inventory", "Create and modify products, warehouses, and stock moves"),
    ("inventory:delete", "inventory", "Delete products"),
    ("purchasing:view", "purchasing", "View vendors and purchase orders"),
    ("purchasing:write", "purchasing", "Create and edit vendors and purchase orders"),
    ("purchasing:approve", "purchasing", "Approve and receive purchase orders"),
    ("accounting:view", "accounting", "View invoices, payments, and expenses"),
    ("accounting:write", "accounting", "Create invoices, record payments, and submit expenses"),
    ("accounting:approve", "accounting", "Approve/reject expenses and manage finance actions"),
    ("hr:view", "hr", "View departments, employees, and leave requests"),
    ("hr:write", "hr", "Create and update departments, employees, and leave requests"),
    ("hr:approve", "hr", "Approve or reject employee leave requests"),
    ("projects:view", "projects", "View projects, tasks, and timesheets"),
    ("projects:write", "projects", "Create and update projects, tasks, and timesheets"),
    ("projects:delete", "projects", "Delete projects and tasks"),
    ("admin:view", "admin", "View companies, users, roles, and audit logs"),
    ("admin:write", "admin", "Manage companies, users, roles, and permissions"),
]

ALL_PERMISSION_CODES = [code for code, _, _ in PERMISSION_DEFINITIONS]

# Built-in role templates mapped to permission codes
DEFAULT_ROLE_PERMISSIONS: dict[str, tuple[str, list[str]]] = {
    "Super Admin": (
        "Full unrestricted access across all companies and modules",
        ALL_PERMISSION_CODES,
    ),
    "Company Director": (
        "Executive oversight across all operational modules with read-only admin access",
        [p for p in ALL_PERMISSION_CODES if p != "admin:write"],
    ),
    "Sales Manager": (
        "Manages CRM pipeline, customers, sales orders, and sales invoicing",
        [
            "dashboard:view",
            "crm:view",
            "crm:write",
            "crm:delete",
            "inventory:view",
            "accounting:view",
            "accounting:write",
            "projects:view",
        ],
    ),
    "Inventory Manager": (
        "Manages warehouses, SKUs, stock moves, vendors, and purchase orders",
        [
            "dashboard:view",
            "inventory:view",
            "inventory:write",
            "inventory:delete",
            "purchasing:view",
            "purchasing:write",
            "purchasing:approve",
            "crm:view",
        ],
    ),
    "Finance Manager": (
        "Manages invoices, payments, expense approvals, and financial oversight",
        [
            "dashboard:view",
            "accounting:view",
            "accounting:write",
            "accounting:approve",
            "crm:view",
            "purchasing:view",
            "purchasing:approve",
            "hr:view",
        ],
    ),
    "HR Manager": (
        "Manages employee directory, departments, and leave request approvals",
        [
            "dashboard:view",
            "hr:view",
            "hr:write",
            "hr:approve",
            "projects:view",
            "accounting:view",
        ],
    ),
    "Project Manager": (
        "Manages enterprise projects, Kanban task boards, and timesheet tracking",
        [
            "dashboard:view",
            "projects:view",
            "projects:write",
            "projects:delete",
            "hr:view",
            "crm:view",
        ],
    ),
    "Employee": (
        "Standard staff member with access to projects, tasks, and personal leave requests",
        [
            "dashboard:view",
            "projects:view",
            "projects:write",
            "hr:view",
            "hr:write",
            "accounting:write",
        ],
    ),
}
