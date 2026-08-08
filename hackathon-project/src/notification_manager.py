"""
notification_manager.py
-----------------------
NotificationManager: a dedicated class for sending/recording notifications.

The spec explicitly suggests a NotificationManager class. In a production
system this would send SMS/email/push to the citizen and the service team.
For this hackathon build it records notifications in an in-memory activity
log that the admin dashboard displays as a live "Recent Activity" feed — so
the behaviour is visible in the demo without needing an external SMS/email API.

Single Responsibility: it only knows how to create and expose notifications;
the ComplaintManager decides *when* to call it.
"""

from datetime import datetime


class NotificationManager:
    def __init__(self, max_items: int = 50):
        self._log = []          # newest first
        self._max = max_items

    # ------------------------------------------------------------------
    # internal
    # ------------------------------------------------------------------
    def _add(self, message: str, complaint_id: str = None, channel: str = "system"):
        self._log.insert(0, {
            "message": message,
            "complaint_id": complaint_id,
            "channel": channel,
            "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        })
        del self._log[self._max:]      # keep the log capped

    # ------------------------------------------------------------------
    # events (called by ComplaintManager)
    # ------------------------------------------------------------------
    def notify_submission(self, complaint):
        """Fired when a new complaint is registered."""
        self._add(
            f"New {complaint.priority} complaint {complaint.id} "
            f"({complaint.category}) routed to {complaint.assigned_department}.",
            complaint.id, channel="new-complaint",
        )
        # A real system would also text the citizen their tracking ID here.

    def notify_status_change(self, complaint, old_status: str, new_status: str):
        """Fired when an admin updates a complaint's status."""
        self._add(
            f"Complaint {complaint.id} status changed: "
            f"{old_status} -> {new_status}.",
            complaint.id, channel="status-update",
        )

    # ------------------------------------------------------------------
    # read
    # ------------------------------------------------------------------
    def recent(self, limit: int = 10) -> list:
        return self._log[:limit]
