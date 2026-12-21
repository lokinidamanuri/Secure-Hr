from agent.mock_data import EMPLOYEES

def can_access_employee(user, target_employee_id, action="read_profile"):
    target = EMPLOYEES.get(target_employee_id)
    if not target:
        return False, "Employee record not found."
    if user["tenant_id"] != target["tenant_id"]:
        return False, "Access denied: cross-tenant access is not permitted."
    role = user["role"]
    if role == "hr_admin":
        return True, "HR admin access permitted."
    if role == "manager" and action in {"read_profile", "read_salary", "read_leave"}:
        return True, "Manager access permitted in this demo."
    if user["employee_id"] == target_employee_id and action in {"read_profile", "read_leave"}:
        return True, "Self-service access permitted."
    return False, "Access denied: you do not have permission for this employee data."

def can_approve(user, requested_by):
    if user["role"] not in {"manager", "hr_admin"}:
        return False, "Only an authorized manager or HR admin can approve."
    if user["employee_id"] == requested_by:
        return False, "Separation of duties: you cannot approve your own request."
    return True, "Approver authorized."
