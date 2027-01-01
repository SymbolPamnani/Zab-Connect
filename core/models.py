from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Q

class User(AbstractUser):
    ROLES = [("student", "Student"), ("teacher", "Teacher"), ("admin", "Admin")]
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=7, choices=ROLES, default="student")
    section = models.CharField(max_length=20, blank=True)
    email_verified = models.BooleanField(default=False)
    is_demo = models.BooleanField(default=False)

class Course(models.Model):
    title = models.CharField(max_length=100)
    teacher = models.ForeignKey(User, models.CASCADE, related_name="teaching")
    students = models.ManyToManyField(User, related_name="courses", blank=True)

class Availability(models.Model):
    teacher = models.ForeignKey(User, models.CASCADE)
    weekday = models.IntegerField(help_text="0 = Monday")
    start = models.TimeField()
    end = models.TimeField()

class Consultation(models.Model):
    student = models.ForeignKey(User, models.CASCADE, related_name="bookings")
    teacher = models.ForeignKey(User, models.CASCADE, related_name="requests")
    start = models.DateTimeField()
    reason = models.TextField()
    status = models.CharField(max_length=10, default="pending", choices=[(s, s) for s in ("pending", "approved", "rejected", "cancelled")])
    class Meta:
        constraints = [models.UniqueConstraint(fields=["teacher", "start"], condition=Q(status__in=["pending", "approved"]), name="one_booking_per_slot")]

class Post(models.Model):
    course = models.ForeignKey(Course, models.CASCADE)
    author = models.ForeignKey(User, models.CASCADE)
    parent = models.ForeignKey("self", models.CASCADE, null=True, blank=True, related_name="replies")
    body = models.TextField()
    created = models.DateTimeField(auto_now_add=True)

class AuditLog(models.Model):
    user = models.ForeignKey(User, models.SET_NULL, null=True)
    action = models.CharField(max_length=200)
    at = models.DateTimeField(auto_now_add=True)

class Assignment(models.Model):
    course = models.ForeignKey(Course, models.CASCADE)
    title = models.CharField(max_length=150)
    instructions = models.TextField()
    due = models.DateTimeField()

class Submission(models.Model):
    assignment = models.ForeignKey(Assignment, models.CASCADE)
    student = models.ForeignKey(User, models.CASCADE)
    file = models.FileField(upload_to="submissions/")
    at = models.DateTimeField(auto_now=True)
    grade = models.CharField(max_length=10, blank=True)
    feedback = models.TextField(blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["assignment", "student"], name="one_submission")]

class Event(models.Model):
    title = models.CharField(max_length=150)
    start = models.DateTimeField()
    course = models.ForeignKey(Course, models.CASCADE, null=True, blank=True, help_text="Leave empty for a university-wide event")

class Notification(models.Model):
    user = models.ForeignKey(User, models.CASCADE)
    text = models.CharField(max_length=250)
    read = models.BooleanField(default=False)
    at = models.DateTimeField(auto_now_add=True)

def notify(users, text):
    Notification.objects.bulk_create([Notification(user=u, text=text[:250]) for u in users])

@receiver(post_save, sender=Assignment)
def new_assignment(sender, instance, created, **kw):
    if created:
        notify(instance.course.students.all(), f"New assignment in {instance.course.title}: {instance.title}")

@receiver(post_save, sender=Consultation)
def consultation_changed(sender, instance, created, **kw):
    if created:
        notify([instance.teacher], "You have a new consultation request.")
    else:
        notify([instance.student], f"Your consultation request is now {instance.status}.")

@receiver(post_save, sender=Submission)
def graded(sender, instance, update_fields, **kw):
    if update_fields and "grade" in update_fields:
        notify([instance.student], f"Your work was graded: {instance.assignment.title}")

@receiver(post_save, sender=Post)
def replied(sender, instance, created, **kw):
    if created and instance.parent and instance.parent.author_id != instance.author_id:
        notify([instance.parent.author], f"New reply to your question in {instance.course.title}.")

@receiver(post_save, sender=Event)
def new_event(sender, instance, created, **kw):
    if created:
        users = instance.course.students.all() if instance.course else User.objects.filter(is_active=True)
        notify(users, f"New event: {instance.title}")

class Meeting(models.Model):
    course = models.ForeignKey(Course, models.CASCADE)
    title = models.CharField(max_length=150)
    room = models.CharField(max_length=40, unique=True)
    created = models.DateTimeField(auto_now_add=True)
    ended = models.DateTimeField(null=True, blank=True)

class MeetingJoin(models.Model):
    meeting = models.ForeignKey(Meeting, models.CASCADE)
    user = models.ForeignKey(User, models.CASCADE)
    at = models.DateTimeField(auto_now_add=True)
    consented = models.BooleanField(default=False)
    observer = models.BooleanField(default=False)

class Recording(models.Model):
    meeting = models.ForeignKey(Meeting, models.CASCADE)
    egress_id = models.CharField(max_length=100)
    filename = models.CharField(max_length=100)
    started = models.DateTimeField(auto_now_add=True)
    stopped = models.DateTimeField(null=True, blank=True)

class Lecture(models.Model):
    course = models.ForeignKey(Course, models.CASCADE)
    number = models.PositiveIntegerField()
    title = models.CharField(max_length=150)
    topic = models.CharField(max_length=150, blank=True)
    description = models.TextField(blank=True)
    video = models.FileField(upload_to="lectures/")
    published = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

class LectureComment(models.Model):
    lecture = models.ForeignKey(Lecture, models.CASCADE)
    author = models.ForeignKey(User, models.CASCADE)
    parent = models.ForeignKey("self", models.CASCADE, null=True, blank=True, related_name="replies")
    body = models.TextField()
    pinned = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

class AccessRequest(models.Model):
    student = models.ForeignKey(User, models.CASCADE)
    course = models.ForeignKey(Course, models.CASCADE)
    status = models.CharField(max_length=10, default="pending")
    created = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["student", "course"], name="one_request_per_course")]
