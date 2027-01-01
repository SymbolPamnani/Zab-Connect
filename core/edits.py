from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import LectureComment, Post
from .views import bad, log

def edit(model, request, pk):
    item = get_object_or_404(model, pk=pk, author=request.user)
    body = str(request.data.get("body", "")).strip()
    if not body:
        return bad("Write something first.")
    item.body = body
    item.save(update_fields=["body"])
    log(request.user, f"Edited {model.__name__} {pk}")
    return Response({"ok": True})

def remove(model, request, pk, course_of):
    item = get_object_or_404(model, pk=pk)
    u = request.user
    if u.pk not in (item.author_id, course_of(item).teacher_id) and not u.is_superuser:
        raise Http404
    item.delete()
    log(u, f"Deleted {model.__name__} {pk}")
    return Response({"ok": True})

@api_view(["POST"])
def edit_post(request, pk):
    return edit(Post, request, pk)

@api_view(["POST"])
def delete_post(request, pk):
    return remove(Post, request, pk, lambda p: p.course)

@api_view(["POST"])
def edit_lecture_comment(request, pk):
    return edit(LectureComment, request, pk)

@api_view(["POST"])
def delete_lecture_comment(request, pk):
    return remove(LectureComment, request, pk, lambda c: c.lecture.course)
