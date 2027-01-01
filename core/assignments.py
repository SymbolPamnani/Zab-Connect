import os
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Assignment, Submission
from .views import bad, log, my_courses

ALLOWED = {".pdf", ".docx", ".pptx", ".zip", ".txt", ".py", ".asm"}

def sub_data(s):
    return {"id": s.pk, "student": s.student.get_full_name(), "grade": s.grade, "feedback": s.feedback, "late": s.at > s.assignment.due, "can_unsubmit": not s.grade and timezone.now() < s.assignment.due, "file": os.path.basename(s.file.name)}

@api_view(["GET", "POST"])
def assignments(request):
    u = request.user
    if request.method == "POST":
        d = request.data
        cid = str(d.get("course", ""))
        course = get_object_or_404(u.teaching, pk=cid if cid.isdigit() else 0)
        try:
            due = parse_datetime(str(d.get("due", "")))
        except ValueError:
            due = None
        if due and timezone.is_naive(due):
            due = timezone.make_aware(due)
        if not (due and d.get("title") and d.get("instructions")):
            return bad("Fill in the title, instructions and deadline.")
        a = Assignment.objects.create(course=course, title=d["title"], instructions=d["instructions"], due=due)
        log(u, f"Created assignment {a.pk}")
        return Response({"id": a.pk}, status=201)
    out = []
    for a in Assignment.objects.filter(course__in=my_courses(u)).select_related("course").order_by("due"):
        subs = a.submission_set.select_related("student", "assignment")
        if a.course.teacher_id != u.pk:
            subs = subs.filter(student=u)
        out.append({"id": a.pk, "course": a.course.title, "title": a.title, "instructions": a.instructions, "due": a.due, "submissions": [sub_data(s) for s in subs]})
    return Response(out)

@api_view(["POST"])
def submit(request, pk):
    u = request.user
    a = get_object_or_404(Assignment, pk=pk, course__students=u)
    f = request.FILES.get("file")
    if not f or os.path.splitext(f.name)[1].lower() not in ALLOWED or f.size > 10 * 1024 * 1024:
        return bad("Upload a PDF, DOCX, PPTX, ZIP, TXT, PY or ASM file up to 10 MB.")
    old = Submission.objects.filter(assignment=a, student=u).first()
    if old and old.grade:
        return bad("This work is already graded.")
    if old and timezone.now() >= a.due:
        return bad("The deadline has passed, so the submission can no longer be changed.")
    s = old or Submission(assignment=a, student=u)
    s.file = f
    s.save()
    log(u, f"Submitted assignment {a.pk}")
    return Response({"id": s.pk}, status=201)

def allowed_submission(u, pk):
    s = get_object_or_404(Submission, pk=pk)
    if u.pk not in (s.student_id, s.assignment.course.teacher_id) and not u.is_superuser:
        s = get_object_or_404(Submission, pk=0)
    return s

@api_view(["GET"])
def download(request, pk):
    s = allowed_submission(request.user, pk)
    return FileResponse(s.file.open("rb"), as_attachment=True)

@api_view(["POST"])
def grade(request, pk):
    s = get_object_or_404(Submission, pk=pk, assignment__course__teacher=request.user)
    s.grade = str(request.data.get("grade", ""))[:10]
    s.feedback = str(request.data.get("feedback", ""))
    s.save(update_fields=["grade", "feedback"])
    log(request.user, f"Graded submission {s.pk}")
    return Response({"ok": True})

@api_view(["POST"])
def unsubmit(request, pk):
    s = get_object_or_404(Submission, pk=pk, student=request.user)
    if s.grade or timezone.now() >= s.assignment.due:
        return bad("This submission can no longer be withdrawn.")
    s.file.delete(save=False)
    s.delete()
    log(request.user, f"Withdrew submission {pk}")
    return Response({"ok": True})
