import csv
import time

from django.http import StreamingHttpResponse, JsonResponse, HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from .camera import camera
from .models import AttendanceRecord


def index(request):
    return render(request, "attendance/index.html", {
        "known_count": camera.known_count,
    })


def video_feed(request):
    """Stream MJPEG frames to the browser via multipart/x-mixed-replace."""

    def generate():
        try:
            while True:
                if camera.is_running:
                    frame = camera.get_frame()
                    if frame is None:
                        frame = camera.get_placeholder("Starting camera...")
                else:
                    frame = camera.get_placeholder()

                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
                )
                time.sleep(0.03)
        except (ConnectionError, BrokenPipeError):
            pass

    return StreamingHttpResponse(
        generate(),
        content_type="multipart/x-mixed-replace; boundary=frame",
    )


@csrf_exempt
def start_session(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    success, info = camera.start_session()
    return JsonResponse({
        "success": success,
        "session_id": camera.session_id,
        "message": info,
    })


@csrf_exempt
def stop_session(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    session_id = camera.stop_session()
    return JsonResponse({
        "success": True,
        "session_id": session_id,
        "message": "Session stopped",
    })


def attendance_list(request):
    session_id = camera.session_id
    if not session_id:
        return JsonResponse({"records": [], "count": 0, "running": False})

    records = (
        AttendanceRecord.objects
        .filter(session_id=session_id)
        .values("name", "timestamp")
    )

    records_list = [
        {
            "name": r["name"],
            "time": timezone.localtime(r["timestamp"]).strftime(
                "%Y-%m-%d %H:%M:%S"),
        }
        for r in records
    ]
    return JsonResponse({
        "records": records_list,
        "count": len(records_list),
        "running": camera.is_running,
    })


def download_csv(request):
    session_id = request.GET.get("session_id") or camera.session_id
    if not session_id:
        return HttpResponse("No session found", status=404)

    records = AttendanceRecord.objects.filter(session_id=session_id)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = (
        f'attachment; filename="attendance_{session_id}.csv"'
    )

    writer = csv.writer(response)
    writer.writerow(["Name", "Time"])
    for r in records:
        writer.writerow([
            r.name,
            timezone.localtime(r.timestamp).strftime("%Y-%m-%d %H:%M:%S"),
        ])
    return response


def status(request):
    return JsonResponse({
        "running": camera.is_running,
        "session_id": camera.session_id,
        "marked_count": camera.marked_count,
        "known_count": camera.known_count,
    })
