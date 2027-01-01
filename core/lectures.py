import os, re
from django.core import signing
from django.http import Http404, StreamingHttpResponse
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import *
from .views import bad, log, my_courses, show

VIDEO_TYPES = {".mp4": "video/mp4", ".webm": "video/webm"}

def lectures_for(u):
    if u.is_superuser:
        return Lecture.objects.all()
    return Lecture.objects.filter(course__teacher=u) | Lecture.objects.filter(course__students=u, published=True)

def lecture_data(l, u):
    return {"id": l.pk, "course": l.course.title, "number": l.number, "title": l.title, "topic": l.topic, "description": l.description,
            "published": l.published, "mine": l.course.teacher_id == u.pk}

@api_view(["GET", "POST"])
def lectures(request):
    u = request.user
    if request.method == "GET":
        return Response([lecture_data(l, u) for l in lectures_for(u).distinct().select_related("course").order_by("course", "number")])
    d = request.data
    cid = str(d.get("course", ""))
    course = get_object_or_404(u.teaching, pk=cid if cid.isdigit() else 0)
    f = request.FILES.get("video")
    number = str(d.get("number", ""))
    if not f or os.path.splitext(f.name)[1].lower() not in VIDEO_TYPES or f.size > 500 * 1024 * 1024:
        return bad("Upload an MP4 or WebM video up to 500 MB.")
    if not (d.get("title") and number.isdigit()):
        return bad("Give a title and a lecture number.")
    l = Lecture.objects.create(course=course, number=int(number), title=d["title"], topic=d.get("topic", ""), description=d.get("description", ""), video=f)
    log(u, f"Uploaded lecture {l.pk}")
    return Response({"id": l.pk}, status=201)

@api_view(["POST"])
def publish(request, pk):
    l = get_object_or_404(Lecture, pk=pk, course__teacher=request.user)
    l.published = bool(request.data.get("published"))
    l.save()
    if l.published:
        notify(l.course.students.all(), f"New lecture in {l.course.title}: {l.title}")
    log(request.user, f"Lecture {l.pk} published={l.published}")
    return Response({"published": l.published})

@api_view(["GET"])
def link(request, pk):
    l = get_object_or_404(lectures_for(request.user), pk=pk)
    return Response({"url": f"/api/stream/{signing.dumps([request.user.pk, l.pk], salt='stream')}/"})

def stream(request, token):
    try:
        uid, lid = signing.loads(token, salt="stream", max_age=3600)
    except signing.BadSignature:
        raise Http404
    user = get_object_or_404(User, pk=uid, is_active=True)
    l = get_object_or_404(lectures_for(user), pk=lid)
    size = l.video.size
    start, end = 0, size - 1
    m = re.match(r"bytes=(\d*)-(\d*)$", request.headers.get("Range", ""))
    if m and (m[1] or m[2]):
        if m[1]:
            start = int(m[1])
            end = min(int(m[2]), size - 1) if m[2] else end
        else:
            start = max(size - int(m[2]), 0)
        if start > end:
            raise Http404
    def chunks():
        with l.video.open("rb") as f:
            f.seek(start)
            left = end - start + 1
            while left > 0:
                data = f.read(min(1024 * 1024, left))
                if not data:
                    break
                left -= len(data)
                yield data
    r = StreamingHttpResponse(chunks(), status=206 if m else 200, content_type=VIDEO_TYPES.get(os.path.splitext(l.video.name)[1].lower(), "video/mp4"))
    r["Accept-Ranges"] = "bytes"
    r["Content-Length"] = str(end - start + 1)
    if m:
        r["Content-Range"] = f"bytes {start}-{end}/{size}"
    return r

def comment_data(c, viewer):
    return {**show(c, viewer), "pinned": c.pinned}

@api_view(["GET", "POST"])
def comments(request, pk):
    l = get_object_or_404(lectures_for(request.user), pk=pk)
    if request.method == "GET":
        qs = l.lecturecomment_set.filter(parent=None).select_related("author").prefetch_related("replies__author").order_by("-pinned", "created")
        return Response([{**comment_data(c, request.user), "replies": [comment_data(r, request.user) for r in c.replies.all()]} for c in qs])
    body = str(request.data.get("body", "")).strip()
    rid = str(request.data.get("reply_to") or "")
    parent = get_object_or_404(LectureComment, pk=rid if rid.isdigit() else 0, lecture=l, parent=None) if rid else None
    if not body:
        return bad("Write something first.")
    c = LectureComment.objects.create(lecture=l, author=request.user, parent=parent, body=body)
    if parent and parent.author_id != request.user.pk:
        notify([parent.author], f"New reply to your question on {l.title}.")
    log(request.user, f"Lecture comment {c.pk}")
    return Response(comment_data(c, request.user), status=201)

@api_view(["POST"])
def moderate(request, pk):
    c = get_object_or_404(LectureComment, pk=pk, lecture__course__teacher=request.user)
    if request.data.get("action") == "delete":
        c.delete()
    else:
        c.pinned = not c.pinned
        c.save()
    log(request.user, f"Moderated lecture comment {pk}")
    return Response({"ok": True})
