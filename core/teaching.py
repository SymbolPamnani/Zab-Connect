from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Course, User, notify
from .views import bad, log, my_courses

@api_view(["GET", "POST"])
def courses(request):
    u = request.user
    if request.method == "GET":
        return Response([{"id": c.pk, "title": c.title} for c in my_courses(u)])
    title = " ".join(str(request.data.get("title", "")).split())[:100]
    if u.role != "teacher":
        return bad("Only teachers can create courses.", 403)
    if not title:
        return bad("Give the course a title.")
    if u.teaching.filter(title__iexact=title).exists():
        return bad("You already have a course with this title.")
    c = Course.objects.create(title=title, teacher=u)
    log(u, f"Created course {c.pk}")
    return Response({"id": c.pk, "title": c.title}, status=201)

@api_view(["GET"])
def my_courses_with_students(request):
    out = []
    for c in request.user.teaching.prefetch_related("students").order_by("title"):
        students = sorted(c.students.all(), key=lambda s: s.get_full_name())
        out.append({"id": c.pk, "title": c.title, "students": [{"id": s.pk, "name": s.get_full_name(), "email": s.email} for s in students]})
    return Response(out)

@api_view(["POST"])
def remove_student(request, pk):
    course = get_object_or_404(request.user.teaching, pk=pk)
    sid = str(request.data.get("student", ""))
    student = get_object_or_404(course.students, pk=sid if sid.isdigit() else 0)
    course.students.remove(student)
    notify([student], f"You were removed from {course.title}.")
    log(request.user, f"Removed student {student.pk} from course {course.pk}")
    return Response({"ok": True})

@api_view(["POST"])
def rename_course(request, pk):
    course = get_object_or_404(request.user.teaching, pk=pk)
    title = " ".join(str(request.data.get("title", "")).split())[:100]
    if not title:
        return bad("Give the course a title.")
    if request.user.teaching.filter(title__iexact=title).exclude(pk=pk).exists():
        return bad("You already have a course with this title.")
    course.title = title
    course.save()
    log(request.user, f"Renamed course {pk}")
    return Response({"ok": True})

@api_view(["POST"])
def delete_course(request, pk):
    course = get_object_or_404(request.user.teaching, pk=pk)
    if course.students.exists():
        return bad("Remove all enrolled students before deleting this course.")
    course.delete()
    log(request.user, f"Deleted course {pk}")
    return Response({"ok": True})
