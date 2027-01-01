from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import *

@admin.register(User)
class Users(UserAdmin):
    list_display = ("email", "first_name", "last_name", "role", "email_verified", "is_active")
    list_filter = ("role", "is_active", "is_demo")
    fieldsets = UserAdmin.fieldsets + (("ZabConnect", {"fields": ("role", "section", "email_verified", "is_demo")}),)

@admin.register(AuditLog)
class Logs(admin.ModelAdmin):
    list_display = ("at", "user", "action")
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False

admin.site.register([Course, Availability, Consultation, Post, Assignment, Submission, Event, Meeting, MeetingJoin, Recording, Lecture, LectureComment, AccessRequest])
