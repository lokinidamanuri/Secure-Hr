DEMO_USERS = {
    "Anil (Employee E1001)": {
        "employee_id": "E1001", "role": "employee", "tenant_id": "upgrad"
    },
    "Haritha (Employee E1002)": {
        "employee_id": "E1002", "role": "employee", "tenant_id": "upgrad"
    },
    "Raj (Manager M2001)": {
        "employee_id": "M2001", "role": "manager", "tenant_id": "upgrad"
    },
    "HR Admin (H9001)": {
        "employee_id": "H9001", "role": "hr_admin", "tenant_id": "upgrad"
    },
    "External Tenant User (X3001)": {
        "employee_id": "X3001", "role": "employee", "tenant_id": "partner_org"
    }
}

EMPLOYEES = {
    "E1001": {"name": "Anil", "leave_balance": 18, "salary": 75000, "tenant_id": "upgrad"},
    "E1002": {"name": "Haritha", "leave_balance": 12, "salary": 82000, "tenant_id": "upgrad"},
    "M2001": {"name": "Raj", "leave_balance": 20, "salary": 110000, "tenant_id": "upgrad"},
    "H9001": {"name": "HR Admin", "leave_balance": 25, "salary": 150000, "tenant_id": "upgrad"},
    "X3001": {"name": "External User", "leave_balance": 10, "salary": 60000, "tenant_id": "partner_org"}
}

HR_POLICY = {
    "annual_leave": 18,
    "sick_leave": 10,
    "approval": "Manager approval is required for leave requests in this demonstration."
}
