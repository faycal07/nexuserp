export interface Company {
  id: number;
  name: string;
  code: string;
  currency: string;
  country: string;
  tax_id?: string | null;
  email?: string | null;
  phone?: string | null;
  address?: string | null;
  is_active: boolean;
  created_at: string;
}

export interface Membership {
  id: number;
  company_id: number;
  company_name: string;
  company_code: string;
  role_id: number;
  role_name: string;
}

export interface User {
  id: number;
  email: string;
  full_name: string;
  job_title?: string | null;
  is_active: boolean;
  is_superuser: boolean;
  default_company_id?: number | null;
  last_login_at?: string | null;
  memberships: Membership[];
}

export interface Permission {
  id: number;
  code: string;
  module: string;
  description: string;
}

export interface Role {
  id: number;
  name: string;
  description: string;
  is_system: boolean;
  permissions: Permission[];
}

export interface AuditLog {
  id: number;
  company_id?: number | null;
  user_id?: number | null;
  user_email?: string | null;
  action: string;
  entity_type: string;
  entity_id?: string | null;
  summary: string;
  created_at: string;
}

export interface MeResponse {
  user: User;
  active_company: Company;
  accessible_companies: Company[];
  roles: string[];
  permissions: string[];
}

export interface DashboardSummary {
  company: { id: number; name: string; currency: string; code: string };
  kpis: {
    revenue_collected: number;
    invoiced_total: number;
    receivables: number;
    expenses_approved: number;
    pipeline_value: number;
    open_leads: number;
    customer_count: number;
    orders_count: number;
    purchase_commitments: number;
    product_count: number;
    low_stock_count: number;
    employee_count: number;
    pending_leaves: number;
    pending_expenses: number;
    active_projects: number;
    open_tasks: number;
  };
  pipeline_breakdown: { stage: string; count: number; value: number }[];
  task_breakdown: { status: string; count: number }[];
  low_stock_items: { id: number; sku: string; name: string; on_hand: number; reorder_point: number }[];
  recent_invoices: {
    id: number;
    invoice_number: string;
    customer_name: string;
    status: string;
    total_amount: number;
    amount_paid: number;
    due_date: string;
  }[];
  recent_activity: {
    id: number;
    action: string;
    entity_type: string;
    summary: string;
    user_email?: string | null;
    created_at: string;
  }[];
}

export interface Customer {
  id: number;
  company_id: number;
  name: string;
  contact_name?: string | null;
  email?: string | null;
  phone?: string | null;
  industry?: string | null;
  country?: string | null;
  status: string;
  credit_limit: string | number;
  created_at: string;
}

export interface Lead {
  id: number;
  company_id: number;
  title: string;
  company_name: string;
  contact_name?: string | null;
  email?: string | null;
  phone?: string | null;
  stage: string;
  expected_value: string | number;
  probability: number;
  source?: string | null;
  customer_id?: number | null;
  notes?: string | null;
  created_at: string;
}

export interface SalesOrder {
  id: number;
  order_number: string;
  customer_id: number;
  customer_name: string;
  warehouse_id?: number | null;
  status: string;
  order_date: string;
  subtotal: string | number;
  tax_amount: string | number;
  total_amount: string | number;
  notes?: string | null;
  created_at: string;
}

export interface Product {
  id: number;
  sku: string;
  name: string;
  category: string;
  unit_of_measure: string;
  cost_price: string | number;
  sale_price: string | number;
  reorder_point: string | number;
  product_type: string;
  is_active: boolean;
  total_on_hand: string | number;
  is_low_stock: boolean;
}

export interface Warehouse {
  id: number;
  code: string;
  name: string;
  location?: string | null;
  is_active: boolean;
}

export interface StockMove {
  id: number;
  reference: string;
  product_id: number;
  product_name: string;
  product_sku: string;
  warehouse_id: number;
  warehouse_name: string;
  move_type: string;
  quantity: string | number;
  notes?: string | null;
  created_at: string;
}

export interface Vendor {
  id: number;
  name: string;
  contact_name?: string | null;
  email?: string | null;
  phone?: string | null;
  category?: string | null;
  country?: string | null;
  payment_terms: string;
  status: string;
}

export interface PurchaseOrder {
  id: number;
  po_number: string;
  vendor_id: number;
  vendor_name: string;
  warehouse_id?: number | null;
  status: string;
  order_date: string;
  expected_date?: string | null;
  total_amount: string | number;
  notes?: string | null;
}

export interface Invoice {
  id: number;
  invoice_number: string;
  customer_id: number;
  customer_name: string;
  status: string;
  issue_date: string;
  due_date: string;
  subtotal: string | number;
  tax_amount: string | number;
  total_amount: string | number;
  amount_paid: string | number;
  balance_due: string | number;
  notes?: string | null;
}

export interface Expense {
  id: number;
  title: string;
  category: string;
  amount: string | number;
  expense_date: string;
  status: string;
  vendor_name?: string | null;
  notes?: string | null;
}

export interface Department {
  id: number;
  name: string;
  code?: string | null;
  budget: string | number;
  employee_count: number;
}

export interface Employee {
  id: number;
  employee_code: string;
  full_name: string;
  email: string;
  phone?: string | null;
  job_title: string;
  department_id?: number | null;
  department_name?: string | null;
  hire_date: string;
  salary: string | number;
  status: string;
}

export interface LeaveRequest {
  id: number;
  employee_id: number;
  employee_name: string;
  leave_type: string;
  start_date: string;
  end_date: string;
  days_count: string | number;
  reason?: string | null;
  status: string;
}

export interface Project {
  id: number;
  code: string;
  name: string;
  description?: string | null;
  status: string;
  budget: string | number;
  due_date?: string | null;
  task_count: number;
  done_count: number;
}

export interface Task {
  id: number;
  project_id: number;
  project_name: string;
  title: string;
  description?: string | null;
  status: string;
  priority: string;
  estimated_hours: string | number;
  due_date?: string | null;
}

export interface Timesheet {
  id: number;
  task_id: number;
  task_title: string;
  work_date: string;
  hours: string | number;
  description?: string | null;
}
