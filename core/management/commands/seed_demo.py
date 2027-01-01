from datetime import time
from django.core.management.base import BaseCommand
from core.models import *
from django.db import transaction
PASSWORD = "Demo@12345"
TEACHERS = [("muqtadir", "Mr.", "Muqtadir", "Artificial Intelligence"), ("soomro", "Mr.", "MB Soomro", "Computer Networks"), ("sana", "Miss", "Sana", "Software Engineering"), ("mubeen", "Mr.", "Mubeen", "COAL Lab")]
STUDENTS = ["Symbol Rani", "Ayesha Khan", "Hamza Ali", "Mariam Shah", "Usman Raza", "Hira Noor", "Bilal Ahmed", "Zainab Abro", "Faraz Memon", "Kiran Bhutto"]

def person(email, first, last, role, **extra):
    u = User.objects.create_user(username=email, email=email, password=PASSWORD, first_name=first, last_name=last, role=role, is_demo=True, email_verified=True, **extra)
    return u

class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument("--remove", action="store_true")
    @transaction.atomic
    def handle(self, *args, remove, **kw):
        emails = [f"demo.{key}@lrk.szabist.edu.pk" for key, *_ in TEACHERS]
        User.objects.filter(Q(is_demo=True) | Q(username__in=emails)).delete()
        if remove:
            return self.stdout.write("Demo data removed.")
        students = []
        for i, name in enumerate(STUDENTS, 1):
            first, last = name.split(" ", 1)
            students.append(person(f"000000{i:02}@lrk.szabist.edu.pk", first, last, "student", section="BSCS7 B"))
        for n, (key, title, name, subject) in enumerate(TEACHERS):
            t = person(f"demo.{key}@lrk.szabist.edu.pk", title, name, "teacher")
            c = Course.objects.create(title=subject, teacher=t)
            # Symbol takes all four; the others are spread out.
            c.students.set([students[0]] + [s for i, s in enumerate(students[1:]) if (i + n) % 3])
            Availability.objects.create(teacher=t, weekday=n, start=time(14), end=time(16))
            Post.objects.create(course=c, author=students[0], body=f"Could you share revision topics for {subject}?")
        self.stdout.write(f"Demo data added. Password for demo accounts: {PASSWORD}")
