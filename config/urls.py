from django.contrib import admin
from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from core import views as v
from core import access, edits, teaching, more
from core import lectures as lec
from core import live
from core import calendar as cal
from core import assignments as a
from core.me import me
admin.site.site_header = "ZabConnect administration"
urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/me/", me),
    path("api/register/", v.register),
    path("api/verify/<str:token>/", v.verify),
    path("api/login/", TokenObtainPairView.as_view()),
    path("api/refresh/", TokenRefreshView.as_view()),
    path("api/teachers/", access.teachers),
    path("api/courses/<int:pk>/request-access/", access.request_access),
    path("api/access-requests/", access.access_requests),
    path("api/access-requests/<int:pk>/decide/", access.decide_access),
    path("api/teachers/<int:pk>/slots/", v.slots),
    path("api/consultations/", v.consultations),
    path("api/consultations/<int:pk>/decide/", v.decide),
    path("api/courses/", teaching.courses),
    path("api/my-courses/", teaching.my_courses_with_students),
    path("api/my-courses/<int:pk>/rename/", teaching.rename_course),
    path("api/my-courses/<int:pk>/delete/", teaching.delete_course),
    path("api/availability/", more.availability),
    path("api/availability/<int:pk>/delete/", more.delete_hours),
    path("api/consultations/<int:pk>/cancel/", more.cancel),
    path("api/profile/", more.profile),
    path("api/profile/password/", more.change_password),
    path("api/admin/users/", more.admin_users),
    path("api/admin/users/<int:pk>/update/", more.admin_update),
    path("api/admin/activity/", more.admin_activity),
    path("api/my-courses/<int:pk>/remove/", teaching.remove_student),
    path("api/posts/<int:pk>/edit/", edits.edit_post),
    path("api/posts/<int:pk>/delete/", edits.delete_post),
    path("api/lecture-comments/<int:pk>/edit/", edits.edit_lecture_comment),
    path("api/lecture-comments/<int:pk>/delete/", edits.delete_lecture_comment),
    path("api/submissions/<int:pk>/unsubmit/", a.unsubmit),
    path("api/lectures/", lec.lectures),
    path("api/lectures/<int:pk>/publish/", lec.publish),
    path("api/lectures/<int:pk>/link/", lec.link),
    path("api/lectures/<int:pk>/comments/", lec.comments),
    path("api/comments/<int:pk>/moderate/", lec.moderate),
    path("api/stream/<str:token>/", lec.stream),
    path("api/meetings/", live.meetings),
    path("api/meetings/<int:pk>/join/", live.join),
    path("api/meetings/<int:pk>/record/", live.record),
    path("api/meetings/<int:pk>/end/", live.end),
    path("api/recordings/<int:pk>/file/", live.recording_file),
    path("api/calendar/", cal.calendar),
    path("api/notifications/", cal.notifications),
    path("api/assignments/", a.assignments),
    path("api/assignments/<int:pk>/submit/", a.submit),
    path("api/submissions/<int:pk>/file/", a.download),
    path("api/submissions/<int:pk>/grade/", a.grade),
    path("api/courses/<int:pk>/discussion/", v.discussion),
]
