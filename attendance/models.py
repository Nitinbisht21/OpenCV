from django.db import models


class AttendanceRecord(models.Model):
    name = models.CharField(max_length=200)
    timestamp = models.DateTimeField(auto_now_add=True)
    session_id = models.CharField(max_length=50, db_index=True)

    class Meta:
        ordering = ["timestamp"]
        unique_together = ["name", "session_id"]

    def __str__(self):
        return f"{self.name} - {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
