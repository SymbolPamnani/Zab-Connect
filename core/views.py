from datetime import datetime, timedelta
from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core import signing
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from .models import *

def log(user, action):
    AuditLog.objects.create(user=user, action=action)

def bad(msg, code=400):
    return Response({"detail": msg}, status=code)

@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    email = str(request.data.get("email", "")).strip().lower()
    password = str(request.data.get("password", ""))
    if email.rpartition("@")[2] != settings.UNIVERSITY_DOMAIN:
        return bad("Use your SZABIST email address.")
    if User.objects.filter(email=email).exists():
        return bad("This email is already registered.")
    try:
        validate_password(password)
    except ValidationError as e:
        return bad(" ".join(e.messages))
    user = User.objects.create_user(username=email, email=email, password=password, is_active=False)
    link = request.build_absolute_uri(f"/api/verify/{signing.dumps(user.pk, salt='verify')}/")
    send_mail("Verify your ZabConnect email", link, None, [email])
    return Response({"detail": "Check your email. An admin will then approve your account."}, status=201)

@api_view(["GET"])
@permission_classes([AllowAny])
def verify(request, token):
    try:
        pk = signing.loads(token, salt="verify", max_age=86400)
    except signing.BadSignature:
        return bad("This link is invalid or expired.")
    User.objects.filter(pk=pk).update(email_verified=True)
    return Response({"detail": "Email verified. Waiting for admin approval."})

@api_view(["GET"])
def teachers(request):
    return Response([{"id": t.pk, "name": t.get_full_name(), "subjects": [c.title for c in t.teaching.all()]}
                     for t in User.objects.filter(role="teacher", is_active=True).prefetch_related("teaching")])

def open_slots(teacher, day):
    for a in Availability.objects.filter(teacher=teacher, weekday=day.weekday()):
        t = timezone.make_aware(datetime.combine(day, a.start))
        end = timezone.make_aware(datetime.combine(day, a.end))
        while t + timedelta(minutes=30) <= end:
            yield t
            t += timedelta(minutes=30)

@api_view(["GET"])
def slots(request, pk):
    teacher = get_object_or_404(User, pk=pk, role="teacher", is_active=True)
    try:
        day = parse_date(request.query_params.get("date", ""))
    except ValueError:
        day = None
    if not day:
        return bad("Give a date as YYYY-MM-DD.")
    taken = set(Consultation.objects.filter(teacher=teacher, status__in=["pending", "approved"]).values_list("start", flat=True))
    # Only busy or free: never who booked or why.
    return Response([{"start": timezone.localtime(s).isoformat(), "state": "busy" if s in taken else "free"} for s in open_slots(teacher, day)])

@api_view(["GET", "POST"])
def consultations(request):
    u = request.user
    if request.method == "GET":
        rows = Consultation.objects.filter(Q(student=u) | Q(teacher=u)).select_related("student", "teacher")
        return Response([{"id": c.pk, "student": c.student.get_full_name(), "teacher": c.teacher.get_full_name(), "start": c.start, "reason": c.reason, "status": c.status} for c in rows])
    if u.role != "student":
        return bad("Only students can book.", 403)
    teacher = get_object_or_404(User, pk=str(request.data.get("teacher", "0")) if str(request.data.get("teacher", "")).isdigit() else 0, role="teacher", is_active=True)
    try:
        start = parse_datetime(str(request.data.get("start", "")))
    except ValueError:
        start = None
    reason = str(request.data.get("reason", "")).strip()
    if not start or timezone.is_naive(start) or start <= timezone.now() or start not in open_slots(teacher, timezone.localtime(start).date()) or not reason:
        return bad("Choose a future free slot and give a reason.")
    try:
        with transaction.atomic():
            c = Consultation.objects.create(student=u, teacher=teacher, start=start, reason=reason)
    except IntegrityError:
        return bad("Busy", 409)
    log(u, f"Requested consultation {c.pk}")
    return Response({"id": c.pk, "status": c.status}, status=201)

@api_view(["POST"])
def decide(request, pk):
    c = get_object_or_404(Consultation, pk=pk, teacher=request.user, status="pending")
    status = request.data.get("status")
    if status not in ("approved", "rejected"):
        return bad("Status must be approved or rejected.")
    c.status = status
    c.save()
    log(request.user, f"Consultation {c.pk} {status}")
    return Response({"status": status})

def my_courses(u):
    return Course.objects.filter(Q(teacher=u) | Q(students=u)).distinct()

def show(post, viewer):
    a = post.author
    named = viewer.role != "student" or a == viewer or a.role != "student"
    return {"id": post.pk, "author": a.get_full_name() if named else "Student", "body": post.body, "mine": a.pk == viewer.pk}

@api_view(["GET"])
def courses(request):
    return Response([{"id": c.pk, "title": c.title} for c in my_courses(request.user)])

@api_view(["GET", "POST"])
def discussion(request, pk):
    course = get_object_or_404(my_courses(request.user), pk=pk)
    if request.method == "GET":
        qs = course.post_set.filter(parent=None).select_related("author").prefetch_related("replies__author")
        return Response([{**show(p, request.user), "replies": [show(r, request.user) for r in p.replies.all()]} for p in qs])
    body = str(request.data.get("body", "")).strip()
    parent_id = str(request.data.get("reply_to") or "")
    parent = get_object_or_404(Post, pk=parent_id if parent_id.isdigit() else 0, course=course, parent=None) if parent_id else None
    if not body:
        return bad("Write something first.")
    p = Post.objects.create(course=course, author=request.user, parent=parent, body=body)
    log(request.user, f"{'Replied' if parent else 'Asked'}: post {p.pk}")
    return Response(show(p, request.user), status=201)
