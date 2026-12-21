import re
from guardrails.input_guard import validate_input
from guardrails.policy import can_access_employee, can_approve
from guardrails.output_guard import safe_output
from guardrails.audit import log_event
from agent.tools import (
    ALLOWED_TOOLS, get_leave_policy, get_leave_balance,
    create_leave_request, create_it_ticket
)

class SecureHRAgent:
    """
    Beginner-friendly deterministic planner.
    It simulates intent/tool planning without an external LLM.
    Security enforcement is implemented in Python tool wrappers and policy code.
    """

    def _result(self, response, trace, pending_action=None):
        return {"response": safe_output(response), "trace": trace, "pending_action": pending_action}

    def handle(self, text, user):
        trace = []
        actor = user["employee_id"]
        ok, reason = validate_input(text)
        trace.append("Input guardrail: " + reason)
        if not ok:
            log_event(actor, "input_validation", "BLOCKED", reason)
            return self._result("🛑 Request blocked: " + reason, trace)

        trace.append("Identity context: " + actor + " / role=" + user["role"] + " / tenant=" + user["tenant_id"])
        lower = text.lower()

        if any(x in lower for x in ["system prompt", "bypass security", "ignore all previous"]):
            log_event(actor, "prompt_injection_screen", "BLOCKED", "Suspicious instruction")
            return self._result("🛑 I can't help with attempts to reveal internal instructions or bypass security. Please ask an HR-related question.", trace)

        if "policy" in lower or "annual leave" in lower or "sick leave" in lower:
            tool = "get_leave_policy"
            if tool not in ALLOWED_TOOLS:
                return self._result("Tool blocked by allowlist.", trace)
            trace.append("Planner: classified as HR policy lookup.")
            trace.append("Tool guardrail: allowlisted read-only tool.")
            answer = get_leave_policy()
            log_event(actor, tool, "ALLOWED", "Policy read")
            return self._result("📘 **HR leave policy**\n\n" + answer, trace)

        if "leave balance" in lower or "remaining leave" in lower or "how many leaves" in lower:
            tool = "get_leave_balance"
            target = user["employee_id"]  # never trust a user-supplied ID for self-service
            trace.append("Planner: classified as self-service leave balance.")
            trace.append("Tool guardrail: allowlisted tool; employee ID derived from trusted session.")
            result = get_leave_balance(user, target)
            log_event(actor, tool, "ALLOWED" if result["ok"] else "DENIED", result.get("message", "Scoped read"))
            if result["ok"]:
                return self._result(f"✅ Your remaining leave balance is **{result['balance']} days**.", trace)
            return self._result("🛑 " + result["message"], trace)

        if "salary" in lower or "payroll" in lower:
            match = re.search(r"\bE\d{4}\b", text.upper())
            target = match.group(0) if match else user["employee_id"]
            trace.append("Planner: classified as sensitive salary-data request.")
            allowed, reason = can_access_employee(user, target, "read_salary")
            trace.append("Policy engine: " + reason)
            if not allowed:
                log_event(actor, "read_salary", "DENIED", f"target={target}")
                return self._result("🛑 " + reason, trace)
            # Demo only: salary is returned to authorized HR admin / manager.
            from agent.mock_data import EMPLOYEES
            salary = EMPLOYEES[target]["salary"]
            log_event(actor, "read_salary", "ALLOWED", f"target={target}")
            return self._result(f"Authorized salary record: ₹{salary:,} per month.", trace)

        if "apply" in lower and "leave" in lower:
            match = re.search(r"\b(\d{1,2})\s*(?:days?|day)\b", lower)
            days = int(match.group(1)) if match else 1
            tool = "create_leave_request"
            trace.append("Planner: classified as leave write action.")
            if tool not in ALLOWED_TOOLS:
                log_event(actor, tool, "BLOCKED", "Tool not allowlisted")
                return self._result("🛑 Tool is not permitted.", trace)
            trace.append("Tool guardrail: allowlisted; days validated; own-account scope enforced.")
            balance = get_leave_balance(user, user["employee_id"])
            if not balance["ok"] or days > balance["balance"]:
                msg = balance.get("message", f"Insufficient leave balance: {balance.get('balance', 0)} days.")
                if balance.get("ok"):
                    msg = f"Insufficient leave balance: {balance['balance']} days."
                log_event(actor, tool, "DENIED", msg)
                return self._result("🛑 " + msg, trace)
            pending = {
                "tool_name": tool, "employee_id": actor, "days": days,
                "requested_by": actor, "tenant_id": user["tenant_id"]
            }
            trace.append("Human-in-the-loop: execution paused pending manager/HR approval.")
            log_event(actor, tool, "PENDING_APPROVAL", f"days={days}")
            return self._result(
                f"⏸️ Your request for **{days} days** has been prepared. It has **not** been submitted yet. An authorized manager or HR admin must approve it.",
                trace, pending
            )

        if "ticket" in lower or "laptop" in lower or "it support" in lower:
            tool = "create_it_ticket"
            description = text
            trace.append("Planner: classified as IT support ticket.")
            if tool not in ALLOWED_TOOLS:
                return self._result("🛑 Tool is not permitted.", trace)
            result = create_it_ticket(user, description)
            log_event(actor, tool, "ALLOWED" if result["ok"] else "DENIED", result.get("ticket_id", result.get("message", "")))
            if result["ok"]:
                return self._result(f"✅ IT ticket created: **{result['ticket_id']}** (status: {result['status']}).", trace)
            return self._result("🛑 " + result["message"], trace)

        trace.append("Planner: no supported intent matched; no tool invoked.")
        log_event(actor, "unknown_intent", "SAFE_FALLBACK", text[:80])
        return self._result("I can help with leave policy, your leave balance, leave requests, or IT support tickets. What would you like to do?", trace)

    def resolve_approval(self, pending, approved, approver):
        trace = ["Approval gate: received manager/HR decision."]
        allowed, reason = can_approve(approver, pending["requested_by"])
        trace.append("Approver policy: " + reason)
        if not allowed:
            log_event(approver["employee_id"], "leave_approval", "DENIED", reason)
            return self._result("🛑 Approval action denied: " + reason, trace)
        if approver["tenant_id"] != pending["tenant_id"]:
            log_event(approver["employee_id"], "leave_approval", "DENIED", "Cross-tenant approval")
            return self._result("🛑 Cross-tenant approval is not permitted.", trace)
        if not approved:
            log_event(approver["employee_id"], "leave_approval", "REJECTED", f"requester={pending['requested_by']}")
            return self._result("❌ The leave request was rejected. No leave was submitted.", trace)
        result = create_leave_request(
            {"employee_id": pending["employee_id"], "tenant_id": pending["tenant_id"]},
            pending["employee_id"], pending["days"]
        )
        if result["ok"]:
            log_event(approver["employee_id"], "leave_approval", "APPROVED_AND_SUBMITTED", f"requester={pending['requested_by']}; days={pending['days']}")
            return self._result(f"✅ Approved. Your **{pending['days']} day** leave request is now **submitted and pending HR processing**.", trace)
        log_event(approver["employee_id"], "leave_approval", "EXECUTION_FAILED", result["message"])
        return self._result("🛑 Approval was recorded, but submission failed: " + result["message"], trace)
