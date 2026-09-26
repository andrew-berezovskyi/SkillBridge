from dataclasses import dataclass

from django.db import transaction

from .models import Enrollment, Workshop


class EnrollmentError(Exception):
    pass


@dataclass(frozen=True)
class EnrollmentResult:
    enrollment: Enrollment
    enrolled: bool


@transaction.atomic
def toggle_enrollment(*, workshop_id: int, participant) -> EnrollmentResult:
    """Register or cancel safely while locking the workshop capacity row."""
    workshop = Workshop.objects.select_for_update().get(pk=workshop_id)
    if workshop.organizer_id == participant.id:
        raise EnrollmentError("Організатор уже бере участь у власній зустрічі.")
    if workshop.status != Workshop.Status.PUBLISHED or workshop.is_past:
        raise EnrollmentError("Реєстрація на цю зустріч недоступна.")

    enrollment, created = Enrollment.objects.select_for_update().get_or_create(
        workshop=workshop,
        participant=participant,
        defaults={"status": Enrollment.Status.CONFIRMED},
    )
    if not created and enrollment.status == Enrollment.Status.CONFIRMED:
        enrollment.status = Enrollment.Status.CANCELLED
        enrollment.save(update_fields=("status", "updated_at"))
        return EnrollmentResult(enrollment=enrollment, enrolled=False)

    confirmed = Enrollment.objects.filter(
        workshop=workshop,
        status=Enrollment.Status.CONFIRMED,
    ).exclude(pk=enrollment.pk).count()
    if confirmed >= workshop.capacity:
        raise EnrollmentError("На жаль, вільних місць уже немає.")

    enrollment.status = Enrollment.Status.CONFIRMED
    enrollment.save(update_fields=("status", "updated_at"))
    return EnrollmentResult(enrollment=enrollment, enrolled=True)

