from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_time
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import *
from .views import bad, log

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

def hours_row(a):
    return {"id": a.pk, "day": DAYS[a.weekday], "start": a.start.strftime("%H:%M"), "end": a.end.strftime("%H:%M")}

@api_view(["GET", "POST"])
def availability(request):
    u = request.user
    if u.role != "teacher":
        return bad("Teachers only.", 403)
    if request.method == "GET":
        return Response([hours_row(a) for a in Availability.objects.filter(teacher=u).order_by("weekday", "start")])
    d = request.data
    day = str(d.get("weekday", ""))
    try:
        start, end = parse_time(str(d.get("start", ""))), parse_time(str(d.get("end", "")))
    except ValueError:
        start = end = None
    if not (day.isdigit() and int(day) <= 6 and start and end and (end.hour * 60 + end.minute) - (start.hour * 60 + start.minute) >= 30):
        return bad("Choose a day and times at least 30 minutes apart.")
    if Availability.objects.filter(teacher=u, weekday=int(day), start__lt=end, end__gt=start).exists():
        return bad("This overlaps hours you already set.")
    a = Availability.objects.create(teacher=u, weekday=int(day), start=start, end=end)
    log(u, f"Added consultation hours {a.pk}")
    return Response(hours_row(a), status=201)

@api_view(["POST"])
def delete_hours(request, pk):
    get_object_or_404(Availability, pk=pk, teacher=request.user).delete()
    log(request.user, f"Removed consultation hours {pk}")
    return Response({"ok": True})

@api_view(["POST"])
def cancel(request, pk):
    u = request.user
    c = get_object_or_404(Consultation.objects.filter(Q(student=u) | Q(teacher=u)), pk=pk, status__in=["pending", "approved"])
    if c.start <= timezone.now():
        return bad("This consultation has already started.")
    c.status = "cancelled"
    c.save()
    if u.pk == c.student_id:
        notify([c.teacher], f"{u.get_full_name()} cancelled a consultation.")
    log(u, f"Cancelled consultation {c.pk}")
    return Response({"status": "cancelled"})

def profile_data(u):
    return {"first_name": u.first_name, "last_name": u.last_name, "email": u.email, "role": u.role, "section": u.section}

@api_view(["GET", "POST"])
def profile(request):
    u = request.user
    if request.method == "POST":
        d = request.data
        first = " ".join(str(d.get("first_name", "")).split())[:30]
        if not first:
            return bad("First name cannot be empty.")
        u.first_name = first
        u.last_name = " ".join(str(d.get("last_name", "")).split())[:30]
        if u.role == "student":
            u.section = " ".join(str(d.get("section", u.section)).split())[:20]
        u.save(update_fields=["first_name", "last_name", "section"])
        log(u, "Updated profile")
    return Response(profile_data(u))

@api_view(["POST"])
def change_password(request):
    u = request.user
    if not u.check_password(str(request.data.get("current", ""))):
        return bad("Your current password is wrong.")
    new = str(request.data.get("new", ""))
    try:
        validate_password(new, u)
    except ValidationError as e:
        return bad(" ".join(e.messages))
    u.set_password(new)
    u.save()
    log(u, "Changed password")
    return Response({"ok": True})

def admin_only(request):
    return None if request.user.is_superuser else bad("Admins only.", 403)

@api_view(["GET"])
def admin_users(request):
    denied = admin_only(request)
    if denied:
        return denied
    rows = User.objects.filter(is_superuser=False).order_by("is_active", "role", "email")
    return Response([{"id": x.pk, "name": x.get_full_name() or x.username, "email": x.email, "role": x.role, "active": x.is_active, "verified": x.email_verified} for x in rows])

@api_view(["POST"])
def admin_update(request, pk):
    denied = admin_only(request)
    if denied:
        return denied
    target = get_object_or_404(User, pk=pk, is_superuser=False)
    d = request.data
    if "role" in d:
        if d["role"] not in ("student", "teacher"):
            return bad("Role must be student or teacher.")
        target.role = d["role"]
    if "active" in d:
        target.is_active = bool(d["active"])
    target.save()
    log(request.user, f"Updated account {target.pk}: role={target.role}, active={target.is_active}")
    return Response({"ok": True})

@api_view(["GET"])
def admin_activity(request):
    denied = admin_only(request)
    if denied:
        return denied
    rows = AuditLog.objects.select_related("user").order_by("-at")[:150]
    return Response([{"at": r.at, "user": (r.user.get_full_name() or r.user.username) if r.user else "Unknown", "action": r.action} for r in rows])
