from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Category, Enrollment, Workshop
from .services import EnrollmentError, toggle_enrollment


class WorkshopFixturesMixin:
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.organizer = User.objects.create_user("mentor", password="pass12345")
        cls.participant = User.objects.create_user("learner", password="pass12345")
        cls.other = User.objects.create_user("other", password="pass12345")
        cls.category = Category.objects.create(name="Технології", slug="tech")
        cls.workshop = Workshop.objects.create(
            organizer=cls.organizer,
            category=cls.category,
            title="Django ORM на практиці",
            slug="django-orm",
            short_description="Оптимізуємо реальні запити",
            description="Детальний опис",
            starts_at=timezone.now() + timedelta(days=2),
            capacity=2,
            format=Workshop.Format.ONLINE,
            location="Meet",
            status=Workshop.Status.PUBLISHED,
        )


class WorkshopModelTests(WorkshopFixturesMixin, TestCase):
    def test_absolute_url(self):
        self.assertEqual(self.workshop.get_absolute_url(), "/workshops/django-orm/")

    def test_published_excludes_draft(self):
        self.workshop.status = Workshop.Status.DRAFT
        self.workshop.save()
        self.assertFalse(Workshop.objects.published().exists())

    def test_seats_left_uses_annotation(self):
        Enrollment.objects.create(workshop=self.workshop, participant=self.participant)
        annotated = Workshop.objects.with_catalog_data().get(pk=self.workshop.pk)
        self.assertEqual(annotated.seats_left, 1)


class EnrollmentServiceTests(WorkshopFixturesMixin, TestCase):
    def test_toggle_creates_confirmed_enrollment(self):
        result = toggle_enrollment(workshop_id=self.workshop.pk, participant=self.participant)
        self.assertTrue(result.enrolled)
        self.assertEqual(result.enrollment.status, Enrollment.Status.CONFIRMED)

    def test_second_toggle_cancels(self):
        toggle_enrollment(workshop_id=self.workshop.pk, participant=self.participant)
        result = toggle_enrollment(workshop_id=self.workshop.pk, participant=self.participant)
        self.assertFalse(result.enrolled)

    def test_capacity_cannot_be_exceeded(self):
        self.workshop.capacity = 1
        self.workshop.save()
        toggle_enrollment(workshop_id=self.workshop.pk, participant=self.participant)
        with self.assertRaises(EnrollmentError):
            toggle_enrollment(workshop_id=self.workshop.pk, participant=self.other)

    def test_organizer_cannot_enroll(self):
        with self.assertRaises(EnrollmentError):
            toggle_enrollment(workshop_id=self.workshop.pk, participant=self.organizer)


class WorkshopViewTests(WorkshopFixturesMixin, TestCase):
    def test_catalog_is_public(self):
        response = self.client.get(reverse("workshops:list"))
        self.assertContains(response, self.workshop.title)

    def test_htmx_returns_partial(self):
        response = self.client.get(reverse("workshops:list"), HTTP_HX_REQUEST="true")
        self.assertTemplateUsed(response, "workshops/partials/workshop_grid.html")
        self.assertNotContains(response, "<html")

    def test_search_filters_catalog(self):
        response = self.client.get(reverse("workshops:list"), {"q": "nothing-here"})
        self.assertNotContains(response, self.workshop.title)

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("workshops:dashboard"))
        self.assertRedirects(response, "/accounts/login/?next=/dashboard/")

    def test_owner_can_update(self):
        self.client.force_login(self.organizer)
        response = self.client.get(reverse("workshops:update", kwargs={"slug": self.workshop.slug}))
        self.assertEqual(response.status_code, 200)

    def test_non_owner_cannot_update(self):
        self.client.force_login(self.participant)
        response = self.client.get(reverse("workshops:update", kwargs={"slug": self.workshop.slug}))
        self.assertEqual(response.status_code, 403)

    def test_enrollment_requires_post(self):
        self.client.force_login(self.participant)
        response = self.client.get(reverse("workshops:enrollment-toggle", kwargs={"pk": self.workshop.pk}))
        self.assertEqual(response.status_code, 405)
