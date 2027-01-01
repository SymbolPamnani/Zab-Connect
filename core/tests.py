from django.core.management import call_command
from rest_framework.test import APITestCase
from .models import *

class PrivacyTests(APITestCase):
    def setUp(self):
        call_command("seed_demo", verbosity=0)
        self.a, self.b = User.objects.filter(role="student").order_by("email")[:2]

    def test_outside_domain_rejected(self):
        r = self.client.post("/api/register/", {"email": "x@gmail.com", "password": "Long-pass-123"})
        self.assertEqual(r.status_code, 400)

    def test_other_students_consultation_is_hidden(self):
        t = User.objects.filter(role="teacher").first()
        Consultation.objects.create(student=self.a, teacher=t, start="2027-01-04T14:00:00+05:00", reason="private")
        self.client.force_authenticate(self.b)
        self.assertEqual(self.client.get("/api/consultations/").data, [])

    def test_classmate_names_are_hidden(self):
        course = self.b.courses.first()
        self.client.force_authenticate(self.b)
        data = self.client.get(f"/api/courses/{course.pk}/discussion/").data
        self.assertEqual(data[0]["author"], "Student")

class AssignmentTests(APITestCase):
    def test_submission_is_private(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.test import override_settings
        import tempfile
        call_command("seed_demo", verbosity=0)
        course = Course.objects.first()
        a, b = course.students.all()[:2]
        task = Assignment.objects.create(course=course, title="t", instructions="i", due="2027-01-01T10:00:00+05:00")
        with tempfile.TemporaryDirectory() as d, override_settings(MEDIA_ROOT=d):
            self.client.force_authenticate(a)
            r = self.client.post(f"/api/assignments/{task.pk}/submit/", {"file": SimpleUploadedFile("w.txt", b"x")}, format="multipart")
            self.assertEqual(r.status_code, 201)
            self.client.force_authenticate(b)
            self.assertEqual(self.client.get(f"/api/submissions/{r.data['id']}/file/").status_code, 404)
            self.assertEqual(self.client.get("/api/assignments/").data[0]["submissions"], [])

class CalendarTests(APITestCase):
    def test_only_own_items(self):
        call_command("seed_demo", verbosity=0)
        a, b = User.objects.filter(role="student").order_by("email")[:2]
        t = User.objects.filter(role="teacher").first()
        Consultation.objects.create(student=a, teacher=t, start="2027-01-04T14:00:00+05:00", reason="r", status="approved")
        self.client.force_authenticate(b)
        self.assertFalse([i for i in self.client.get("/api/calendar/").data if "Consultation" in i["title"]])
        self.assertEqual(self.client.get("/api/notifications/").data["unread"], 0)
        self.client.force_authenticate(t)
        self.assertEqual(self.client.get("/api/notifications/").data["unread"], 1)

class MeetingTests(APITestCase):
    def setUp(self):
        call_command("seed_demo", verbosity=0)
        self.course = Course.objects.first()
        self.m = Meeting.objects.create(course=self.course, title="Class", room="r1")

    def test_join_needs_consent_and_membership(self):
        member = self.course.students.first()
        outsider = User.objects.filter(role="student").exclude(pk__in=self.course.students.all()).first()
        self.client.force_authenticate(member)
        self.assertEqual(self.client.post(f"/api/meetings/{self.m.pk}/join/", {}).status_code, 400)
        r = self.client.post(f"/api/meetings/{self.m.pk}/join/", {"consent": True})
        self.assertEqual(r.status_code, 200)
        self.assertTrue(MeetingJoin.objects.get(user=member).consented)
        if outsider:
            self.client.force_authenticate(outsider)
            self.assertEqual(self.client.post(f"/api/meetings/{self.m.pk}/join/", {"consent": True}).status_code, 404)

    def test_recording_is_private(self):
        rec = Recording.objects.create(meeting=self.m, egress_id="e", filename="x.mp4")
        outsider = User.objects.filter(role="student").exclude(pk__in=self.course.students.all()).first()
        if outsider:
            self.client.force_authenticate(outsider)
            self.assertEqual(self.client.get(f"/api/recordings/{rec.pk}/file/").status_code, 404)

class LectureTests(APITestCase):
    def test_visibility_and_streaming(self):
        import tempfile
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.test import override_settings
        call_command("seed_demo", verbosity=0)
        course = Course.objects.first()
        member = course.students.first()
        outsider = User.objects.filter(role="student").exclude(pk__in=course.students.all()).first()
        with tempfile.TemporaryDirectory() as d, override_settings(MEDIA_ROOT=d):
            l = Lecture.objects.create(course=course, number=1, title="L", video=SimpleUploadedFile("a.mp4", b"0123456789"))
            self.client.force_authenticate(member)
            self.assertEqual(self.client.get("/api/lectures/").data, [])
            l.published = True; l.save()
            self.assertEqual(len(self.client.get("/api/lectures/").data), 1)
            url = self.client.get(f"/api/lectures/{l.pk}/link/").data["url"]
            self.client.force_authenticate(None)
            r = self.client.get(url, HTTP_RANGE="bytes=2-5")
            self.assertEqual((r.status_code, b"".join(r.streaming_content)), (206, b"2345"))
            if outsider:
                self.client.force_authenticate(outsider)
                self.assertEqual(self.client.get(f"/api/lectures/{l.pk}/link/").status_code, 404)
                self.assertEqual(self.client.post(f"/api/lectures/{l.pk}/comments/", {"body": "x"}).status_code, 404)

class AccessTests(APITestCase):
    def test_request_and_approve(self):
        call_command("seed_demo", verbosity=0)
        course = Course.objects.first()
        outsider = User.objects.filter(role="student").exclude(pk__in=course.students.all()).first()
        other = User.objects.filter(role="teacher").exclude(pk=course.teacher_id).first()
        lec = Lecture.objects.create(course=course, number=1, title="L", published=True, video="x.mp4")
        self.client.force_authenticate(outsider)
        self.assertEqual(self.client.get("/api/lectures/").data, [])
        listed = [t for t in self.client.get("/api/teachers/").data if t["id"] == course.teacher_id][0]
        self.assertEqual(listed["courses"][0]["state"], "none")
        self.assertEqual(self.client.post(f"/api/courses/{course.pk}/request-access/").status_code, 201)
        req = AccessRequest.objects.get()
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get("/api/access-requests/").data, [])
        self.assertEqual(self.client.post(f"/api/access-requests/{req.pk}/decide/", {"status": "approved"}).status_code, 404)
        self.client.force_authenticate(course.teacher)
        self.assertEqual(len(self.client.get("/api/access-requests/").data), 1)
        self.client.post(f"/api/access-requests/{req.pk}/decide/", {"status": "approved"})
        self.client.force_authenticate(outsider)
        self.assertEqual(len(self.client.get("/api/lectures/").data), 1)

class EditAndSubmitTests(APITestCase):
    def setUp(self):
        call_command("seed_demo", verbosity=0)
        self.course = Course.objects.first()
        self.a, self.b = self.course.students.all()[:2]

    def test_edit_delete_rules(self):
        q = Post.objects.create(course=self.course, author=self.a, body="q")
        self.client.force_authenticate(self.b)
        self.assertEqual(self.client.post(f"/api/posts/{q.pk}/edit/", {"body": "x"}).status_code, 404)
        self.assertEqual(self.client.post(f"/api/posts/{q.pk}/delete/").status_code, 404)
        self.client.force_authenticate(self.a)
        self.assertEqual(self.client.post(f"/api/posts/{q.pk}/edit/", {"body": "new"}).status_code, 200)
        self.assertEqual(self.client.get(f"/api/courses/{self.course.pk}/discussion/").data[-1]["body"], "new")
        self.client.force_authenticate(self.course.teacher)
        self.assertEqual(self.client.post(f"/api/posts/{q.pk}/delete/").status_code, 200)

    def test_unsubmit_only_before_deadline(self):
        import tempfile
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.test import override_settings
        with tempfile.TemporaryDirectory() as d, override_settings(MEDIA_ROOT=d):
            task = Assignment.objects.create(course=self.course, title="t", instructions="i", due="2099-01-01T10:00:00+05:00")
            self.client.force_authenticate(self.a)
            r = self.client.post(f"/api/assignments/{task.pk}/submit/", {"file": SimpleUploadedFile("w.txt", b"x")}, format="multipart")
            self.assertTrue(self.client.get("/api/assignments/").data[0]["submissions"][0]["can_unsubmit"])
            self.assertEqual(self.client.post(f"/api/submissions/{r.data['id']}/unsubmit/").status_code, 200)
            r = self.client.post(f"/api/assignments/{task.pk}/submit/", {"file": SimpleUploadedFile("w.txt", b"x")}, format="multipart")
            Assignment.objects.update(due="2020-01-01T10:00:00+05:00")
            self.assertEqual(self.client.post(f"/api/submissions/{r.data['id']}/unsubmit/").status_code, 400)
            self.assertEqual(self.client.post(f"/api/assignments/{task.pk}/submit/", {"file": SimpleUploadedFile("v.txt", b"y")}, format="multipart").status_code, 400)

class TeacherCourseTests(APITestCase):
    def setUp(self):
        call_command("seed_demo", verbosity=0)
        self.t1, self.t2 = User.objects.filter(role="teacher").order_by("email")[:2]

    def test_create_and_students_are_per_course(self):
        self.client.force_authenticate(self.t1)
        self.assertEqual(self.client.post("/api/courses/", {"title": "Machine Learning"}).status_code, 201)
        self.assertEqual(self.client.post("/api/courses/", {"title": "machine learning"}).status_code, 400)
        rows = {c["title"]: c for c in self.client.get("/api/my-courses/").data}
        self.assertEqual(rows["Machine Learning"]["students"], [])
        own = self.t1.teaching.exclude(title="Machine Learning").first()
        self.assertEqual({s["id"] for s in rows[own.title]["students"]}, set(own.students.values_list("pk", flat=True)))
        self.assertNotIn(self.t2.teaching.first().title, rows)

    def test_students_cannot_create_and_others_cannot_remove(self):
        student = User.objects.filter(role="student").first()
        self.client.force_authenticate(student)
        self.assertEqual(self.client.post("/api/courses/", {"title": "X"}).status_code, 403)
        course = self.t1.teaching.first()
        member = course.students.first()
        self.client.force_authenticate(self.t2)
        self.assertEqual(self.client.post(f"/api/my-courses/{course.pk}/remove/", {"student": member.pk}).status_code, 404)
        self.client.force_authenticate(self.t1)
        self.assertEqual(self.client.post(f"/api/my-courses/{course.pk}/remove/", {"student": member.pk}).status_code, 200)
        self.assertFalse(course.students.filter(pk=member.pk).exists())

class MoreTests(APITestCase):
    def setUp(self):
        call_command("seed_demo", verbosity=0)
        self.t = User.objects.filter(role="teacher").first()
        self.s = User.objects.filter(role="student").first()

    def test_hours_booking_and_cancel(self):
        from datetime import timedelta
        from django.utils import timezone
        Availability.objects.filter(teacher=self.t).delete()
        self.client.force_authenticate(self.t)
        self.assertEqual(self.client.post("/api/availability/", {"weekday": 2, "start": "10:00", "end": "12:00"}, format="json").status_code, 201)
        self.assertEqual(self.client.post("/api/availability/", {"weekday": 2, "start": "11:00", "end": "13:00"}, format="json").status_code, 400)
        today = timezone.localdate()
        day = today + timedelta(days=(2 - today.weekday()) % 7 or 7)
        self.client.force_authenticate(self.s)
        slots = self.client.get(f"/api/teachers/{self.t.pk}/slots/?date={day}").data
        self.assertEqual(len(slots), 4)
        r = self.client.post("/api/consultations/", {"teacher": self.t.pk, "start": slots[0]["start"], "reason": "help"}, format="json")
        self.assertEqual(r.status_code, 201)
        other = User.objects.filter(role="student").exclude(pk=self.s.pk).first()
        self.client.force_authenticate(other)
        self.assertEqual(self.client.post(f"/api/consultations/{r.data['id']}/cancel/").status_code, 404)
        self.client.force_authenticate(self.s)
        self.assertEqual(self.client.post(f"/api/consultations/{r.data['id']}/cancel/").status_code, 200)
        self.assertTrue(all(x["state"] == "free" for x in self.client.get(f"/api/teachers/{self.t.pk}/slots/?date={day}").data))

    def test_profile_and_password(self):
        self.client.force_authenticate(self.s)
        self.assertEqual(self.client.post("/api/profile/", {"first_name": "Rimsha", "last_name": "Khan", "section": "BSCS7 B"}, format="json").data["first_name"], "Rimsha")
        self.assertEqual(self.client.post("/api/profile/password/", {"current": "wrong", "new": "Another-pass-1"}, format="json").status_code, 400)
        self.assertEqual(self.client.post("/api/profile/password/", {"current": "Demo@12345", "new": "Another-pass-1"}, format="json").status_code, 200)

    def test_course_rename_delete(self):
        self.client.force_authenticate(self.t)
        full = self.t.teaching.first()
        self.assertEqual(self.client.post(f"/api/my-courses/{full.pk}/delete/").status_code, 400)
        self.assertEqual(self.client.post(f"/api/my-courses/{full.pk}/rename/", {"title": "Renamed"}, format="json").status_code, 200)
        empty = Course.objects.create(title="Empty", teacher=self.t)
        self.assertEqual(self.client.post(f"/api/my-courses/{empty.pk}/delete/").status_code, 200)

    def test_admin_tools(self):
        admin = User.objects.create_superuser("root@lrk.szabist.edu.pk", "root@lrk.szabist.edu.pk", "pw-Strong-1")
        self.client.force_authenticate(self.s)
        self.assertEqual(self.client.get("/api/admin/users/").status_code, 403)
        self.assertEqual(self.client.get("/api/admin/activity/").status_code, 403)
        self.client.force_authenticate(admin)
        self.assertEqual(self.client.post(f"/api/admin/users/{self.s.pk}/update/", {"active": False}, format="json").status_code, 200)
        self.s.refresh_from_db()
        self.assertFalse(self.s.is_active)
        self.assertEqual(self.client.post(f"/api/admin/users/{admin.pk}/update/", {"active": False}, format="json").status_code, 404)
