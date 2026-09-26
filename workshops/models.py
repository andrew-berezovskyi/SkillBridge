from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Category(models.Model):
    name = models.CharField("назва", max_length=80, unique=True)
    slug = models.SlugField("slug", max_length=90, unique=True)
    icon = models.CharField("emoji", max_length=8, default="💡")
    description = models.CharField("опис", max_length=180, blank=True)

    class Meta:
        verbose_name = "категорія"
        verbose_name_plural = "категорії"
        ordering = ("name",)

    def __str__(self):
        return self.name


class WorkshopQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status=Workshop.Status.PUBLISHED, starts_at__gte=timezone.now())

    def with_catalog_data(self):
        return self.select_related("category", "organizer").annotate(
            enrolled_count=models.Count(
                "enrollments",
                filter=models.Q(enrollments__status=Enrollment.Status.CONFIRMED),
            )
        )


class Workshop(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Чернетка"
        PUBLISHED = "published", "Опубліковано"
        CANCELLED = "cancelled", "Скасовано"

    class Format(models.TextChoices):
        ONLINE = "online", "Онлайн"
        OFFLINE = "offline", "Офлайн"

    organizer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="organized_workshops", verbose_name="організатор")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="workshops", verbose_name="категорія")
    title = models.CharField("назва", max_length=140)
    slug = models.SlugField("slug", max_length=160, unique=True)
    short_description = models.CharField("короткий опис", max_length=220)
    description = models.TextField("повний опис")
    starts_at = models.DateTimeField("початок")
    duration_minutes = models.PositiveSmallIntegerField("тривалість, хв", default=90)
    capacity = models.PositiveSmallIntegerField("кількість місць", default=10)
    format = models.CharField("формат", max_length=10, choices=Format.choices, default=Format.OFFLINE)
    location = models.CharField("місце або посилання", max_length=180)
    status = models.CharField("статус", max_length=12, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = WorkshopQuerySet.as_manager()

    class Meta:
        verbose_name = "зустріч"
        verbose_name_plural = "зустрічі"
        ordering = ("starts_at",)
        indexes = [
            models.Index(fields=("status", "starts_at"), name="workshop_status_date_idx"),
            models.Index(fields=("category", "starts_at"), name="workshop_category_idx"),
        ]

    def __str__(self):
        return self.title

    def clean(self):
        if self.capacity < 1:
            raise ValidationError({"capacity": "Має бути щонайменше одне місце."})

    def get_absolute_url(self):
        return reverse("workshops:detail", kwargs={"slug": self.slug})

    @property
    def seats_left(self):
        count = getattr(self, "enrolled_count", None)
        if count is None:
            count = self.enrollments.filter(status=Enrollment.Status.CONFIRMED).count()
        return max(self.capacity - count, 0)

    @property
    def is_past(self):
        return self.starts_at < timezone.now()


class Enrollment(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = "confirmed", "Підтверджено"
        CANCELLED = "cancelled", "Скасовано"

    workshop = models.ForeignKey(Workshop, on_delete=models.CASCADE, related_name="enrollments", verbose_name="зустріч")
    participant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="enrollments", verbose_name="учасник")
    status = models.CharField("статус", max_length=12, choices=Status.choices, default=Status.CONFIRMED)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "реєстрація"
        verbose_name_plural = "реєстрації"
        constraints = [models.UniqueConstraint(fields=("workshop", "participant"), name="unique_workshop_participant")]
        indexes = [models.Index(fields=("workshop", "status"), name="enrollment_status_idx")]

    def __str__(self):
        return f"{self.participant} → {self.workshop}"

