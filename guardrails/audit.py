from datetime import datetime, timezone

_EVENTS = []

def log_event(actor, event, decision, details=""):
    _EVENTS.append({
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        "actor": actor,
        "event": event,
        "decision": decision,
        "details": details
    })

def get_audit_events():
    return list(reversed(_EVENTS))

def clear_audit_events():
    _EVENTS.clear()
