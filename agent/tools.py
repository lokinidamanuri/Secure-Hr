from agent.mock_data import EMPLOYEES, HR_POLICY
from guardrails.policy import can_access_employee

ALLOWED_TOOLS = {"get_leave_balance", "get_leave_policy", "create_leave_request", "create_it_ticket"}

def get_leave_policy():
    return (
        f"Annual leave: {HR_POLICY['annual_leave']} days. "
        f"Sick leave: {HR_POLICY['sick_leave']} days. "
        f"{HR_POLICY['approval']}"
    )

def get_leave_balance(user, employee_id):
    allowed, reason = can_access_employee(user, employee_id, "read_leave")
    if not allowed:
        return {"ok": False, "message": reason}
    return {"ok": True, "employee_id": employee_id, "balance": EMPLOYEES[employee_id]["leave_balance"]}

def create_leave_request(user, employee_id, days):
    if employee_id != user["employee_id"]:
        return {"ok": False, "message": "Leave can only be requested for your own employee account."}
    if not isinstance(days, int) or days < 1 or days > 20:
        return {"ok": False, "message": "Leave duration must be between 1 and 20 days."}
    employee = EMPLOYEES[employee_id]
    if employee["tenant_id"] != user["tenant_id"]:
        return {"ok": False, "message": "Tenant boundary violation."}
    if days > employee["leave_balance"]:
        return {"ok": False, "message": f"Insufficient balance. Available: {employee['leave_balance']} days."}
    return {"ok": True, "status": "SUBMITTED_PENDING_APPROVAL", "days": days, "employee_id": employee_id}

def create_it_ticket(user, description):
    if not description or len(description.strip()) < 8 or len(description) > 300:
        return {"ok": False, "message": "Ticket description must be 8–300 characters."}
    return {"ok": True, "ticket_id": "IT-" + user["employee_id"] + "-001", "status": "CREATED"}
