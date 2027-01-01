import asyncio, uuid
from django.conf import settings
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from livekit import api
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import *
from .views import bad, log, my_courses

def token_for(user, room, host, observer):
    grants = api.VideoGrants(room_join=True, room=room, can_publish=not observer, can_publish_data=not observer, can_subscribe=True, room_admin=host, hidden=observer)
    return api.AccessToken(settings.LIVEKIT_API_KEY, settings.LIVEKIT_API_SECRET).with_identity(str(user.pk)).with_name(user.get_full_name() or user.username).with_grants(grants).to_jwt()

async def egress(action, value):
    lk = api.LiveKitAPI(settings.LIVEKIT_HTTP_URL, settings.LIVEKIT_API_KEY, settings.LIVEKIT_API_SECRET)
    try:
        if action == "start":
            out = api.EncodedFileOutput(file_type=api.EncodedFileType.MP4, filepath=f"/out/{value[1]}")
            info = await lk.egress.start_room_composite_egress(api.RoomCompositeEgressRequest(room_name=value[0], layout="grid", file_outputs=[out]))
            return info.egress_id
        await lk.egress.stop_egress(api.StopEgressRequest(egress_id=value))
    finally:
        await lk.aclose()

def run_egress(action, value):
    try:
        return asyncio.run(egress(action, value))
    except Exception:
        return None

def visible(u):
    return Meeting.objects.all() if u.is_superuser else Meeting.objects.filter(course__in=my_courses(u))

def host_meeting(u, pk):
    return get_object_or_404(Meeting, pk=pk, course__teacher=u, ended=None)

@api_view(["GET", "POST"])
def meetings(request):
    u = request.user
    if request.method == "POST":
        cid = str(request.data.get("course", ""))
        course = get_object_or_404(u.teaching, pk=cid if cid.isdigit() else 0)
        title = str(request.data.get("title", "")).strip()
        if not title:
            return bad("Give the class a title.")
        m = Meeting.objects.create(course=course, title=title, room=uuid.uuid4().hex)
        notify(course.students.all(), f"Live class started: {title}")
        log(u, f"Created meeting {m.pk}")
        return Response({"id": m.pk}, status=201)
    return Response([{"id": m.pk, "title": m.title, "course": m.course.title, "ended": m.ended, "host": m.course.teacher_id == u.pk,
                      "recordings": [{"id": r.pk, "stopped": r.stopped} for r in m.recording_set.all()]}
                     for m in visible(u).select_related("course").order_by("-created")[:20]])

@api_view(["POST"])
def join(request, pk):
    u = request.user
    m = get_object_or_404(visible(u), pk=pk, ended=None)
    host = m.course.teacher_id == u.pk
    observer = u.is_superuser and not host
    if not (host or observer) and not request.data.get("consent"):
        return bad("You must agree to the recording and monitoring notice to join.")
    MeetingJoin.objects.create(meeting=m, user=u, consented=bool(request.data.get("consent")), observer=observer)
    log(u, f"Joined meeting {m.pk}" + (" as observer" if observer else ""))
    return Response({"token": token_for(u, m.room, host, observer), "url": settings.LIVEKIT_URL, "host": host, "observer": observer})

@api_view(["POST"])
def record(request, pk):
    m = host_meeting(request.user, pk)
    open_rec = m.recording_set.filter(stopped=None).first()
    if request.data.get("action") == "stop":
        if not open_rec:
            return bad("Nothing is being recorded.")
        run_egress("stop", open_rec.egress_id)
        open_rec.stopped = timezone.now()
        open_rec.save()
    else:
        if open_rec:
            return bad("Already recording.")
        name = f"meeting-{m.pk}-{m.recording_set.count() + 1}.mp4"
        egress_id = run_egress("start", (m.room, name))
        if not egress_id:
            return bad("Could not start recording. Is the video server running?", 503)
        Recording.objects.create(meeting=m, egress_id=egress_id, filename=name)
    log(request.user, f"Recording {request.data.get('action', 'start')} for meeting {m.pk}")
    return Response({"ok": True})

@api_view(["POST"])
def end(request, pk):
    m = host_meeting(request.user, pk)
    for r in m.recording_set.filter(stopped=None):
        run_egress("stop", r.egress_id)
        r.stopped = timezone.now()
        r.save()
    m.ended = timezone.now()
    m.save()
    log(request.user, f"Ended meeting {m.pk}")
    return Response({"ok": True})

@api_view(["GET"])
def recording_file(request, pk):
    r = get_object_or_404(Recording, pk=pk, meeting__in=visible(request.user))
    path = settings.RECORDINGS_DIR / r.filename
    if not path.is_file():
        raise Http404
    return FileResponse(open(path, "rb"), content_type="video/mp4")
