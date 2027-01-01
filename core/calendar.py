from django.db.models import Q
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Assignment, Consultation, Event, Notification
from .views import my_courses

@api_view(["GET"])
def calendar(request):
    u = request.user
    mine = my_courses(u)
    items = [{"title": f"Due: {a.title}", "start": a.due} for a in Assignment.objects.filter(course__in=mine)]
    items += [{"title": e.title, "start": e.start} for e in Event.objects.filter(Q(course=None) | Q(course__in=mine))]
    for c in Consultation.objects.filter(Q(student=u) | Q(teacher=u), status="approved").select_related("student", "teacher"):
        other = c.student if c.teacher_id == u.pk else c.teacher
        items.append({"title": f"Consultation with {other.get_full_name()}", "start": c.start})
    return Response(sorted(items, key=lambda i: i["start"]))

@api_view(["GET", "POST"])
def notifications(request):
    qs = Notification.objects.filter(user=request.user)
    if request.method == "POST":
        qs.update(read=True)
    return Response({"unread": qs.filter(read=False).count(), "items": list(qs.order_by("-at").values("id", "text", "read")[:10])})
