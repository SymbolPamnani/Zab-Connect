from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import *
from .views import bad, log

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

@api_view(["GET"])
def teachers(request):
    u = request.user
    enrolled = set(Course.objects.filter(students=u).values_list("pk", flat=True))
    asked = dict(AccessRequest.objects.filter(student=u).values_list("course_id", "status"))
    def state(c):
        return "enrolled" if c.pk in enrolled else asked.get(c.pk, "none")
    out = []
    for t in User.objects.filter(role="teacher", is_active=True).prefetch_related("teaching"):
        courses = [{"id": c.pk, "title": c.title, "state": state(c)} for c in t.teaching.all()]
        out.append({"id": t.pk, "name": t.get_full_name(), "subjects": [c["title"] for c in courses], "courses": courses,
                    "days": [f"{DAYS[a.weekday]} {a.start:%H:%M}-{a.end:%H:%M}" for a in Availability.objects.filter(teacher=t).order_by("weekday")]})
    return Response(out)

@api_view(["POST"])
def request_access(request, pk):
    u = request.user
    course = get_object_or_404(Course, pk=pk, teacher__is_active=True)
    if u.role != "student" or course.students.filter(pk=u.pk).exists():
        return bad("You already have access, or cannot request it.")
    r, _ = AccessRequest.objects.get_or_create(student=u, course=course)
    r.status = "pending"
    r.save()
    notify([course.teacher], f"{u.get_full_name()} asked for access to {course.title}.")
    log(u, f"Requested access to course {course.pk}")
    return Response({"status": "pending"}, status=201)

@api_view(["GET"])
def access_requests(request):
    rows = AccessRequest.objects.filter(course__teacher=request.user, status="pending").select_related("student", "course")
    return Response([{"id": r.pk, "student": r.student.get_full_name(), "course": r.course.title} for r in rows])

@api_view(["POST"])
def decide_access(request, pk):
    r = get_object_or_404(AccessRequest, pk=pk, course__teacher=request.user, status="pending")
    status = request.data.get("status")
    if status not in ("approved", "rejected"):
        return bad("Status must be approved or rejected.")
    r.status = status
    r.save()
    if status == "approved":
        r.course.students.add(r.student)
    notify([r.student], f"Your access request for {r.course.title} was {status}.")
    log(request.user, f"Access request {r.pk} {status}")
    return Response({"status": status})
