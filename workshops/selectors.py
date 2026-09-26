from django.db.models import Q

from .models import Workshop


def workshop_catalog(*, query="", category="", workshop_format=""):
    workshops = Workshop.objects.published().with_catalog_data()
    if query:
        workshops = workshops.filter(
            Q(title__icontains=query)
            | Q(short_description__icontains=query)
            | Q(description__icontains=query)
        )
    if category:
        workshops = workshops.filter(category__slug=category)
    if workshop_format:
        workshops = workshops.filter(format=workshop_format)
    return workshops.order_by("starts_at")


def workshop_for_detail(*, slug):
    return (
        Workshop.objects.with_catalog_data()
        .prefetch_related("enrollments__participant")
        .get(slug=slug)
    )
