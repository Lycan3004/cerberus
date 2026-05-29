def resetPassword(username: str) -> str:
    """Mock tool to reset a user password."""
    return f"Success: Password reset link sent to {username}'s backup email."

def checkTicket(ticketId: str) -> str:
    """Mock tool to check IT ticket status."""
    return f"Ticket {ticketId} is currently in the queue."