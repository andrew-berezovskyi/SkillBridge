from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from workshops.models import Category, Workshop


class Command(BaseCommand):
    help = "Create idempotent demo categories, users and workshops"

    def handle(self, *args, **options):
        categories = {}
        for name, slug, icon, description in (
            ("Технології", "technology", "💻", "Практичні цифрові навички"),
            ("Творчість", "creativity", "🎨", "Мистецтво та ручна робота"),
            ("Добробут", "wellbeing", "🌿", "Баланс і турбота про себе"),
            ("Мови", "languages", "🗣️", "Розмовна практика"),
        ):
            categories[slug], _ = Category.objects.update_or_create(
                slug=slug, defaults={"name": name, "icon": icon, "description": description}
            )

        User = get_user_model()
        mentor, created = User.objects.get_or_create(
            username="demo_mentor",
            defaults={"first_name": "Марія", "last_name": "Коваль", "email": "mentor@example.com"},
        )
        if created:
            mentor.set_password("DemoPass123!")
            mentor.save(update_fields=("password",))

        now = timezone.now()
        demos = (
            ("Основи міської фотографії", "urban-photography", "creativity", 2, "Навчимося помічати світло, ритм і цікаві деталі у звичайних міських маршрутах.", "Київ, Золоті ворота", 12),
            ("Python для автоматизації рутини", "python-automation", "technology", 4, "Створимо невеликий скрипт, який упорядковує файли та економить час щодня.", "Онлайн, Google Meet", 18),
            ("Розмовна англійська без страху", "english-speaking", "languages", 6, "Практична зустріч у дружній атмосфері: говоримо, граємо та розбираємо живі фрази.", "Львів, центр", 10),
            ("Усвідомлене планування тижня", "mindful-planning", "wellbeing", 8, "Спробуємо просту систему планування, яка враховує енергію, а не лише список справ.", "Онлайн, Zoom", 15),
            ("Акварельні листівки", "watercolor-postcards", "creativity", 10, "Намалюємо три листівки базовими техніками акварелі. Матеріали надаються.", "Одеса, артпростір «Хвиля»", 8),
            ("Як працює веб: від URL до сторінки", "how-web-works", "technology", 12, "Розберемо шлях запиту через DNS, HTTP, сервер і браузер на зрозумілих прикладах.", "Онлайн, Google Meet", 20),
        )
        for title, slug, category, days, summary, location, capacity in demos:
            Workshop.objects.update_or_create(
                slug=slug,
                defaults={
                    "organizer": mentor,
                    "category": categories[category],
                    "title": title,
                    "short_description": summary,
                    "description": f"{summary}\n\nНа зустрічі буде коротка теорія, багато практики та час для запитань. Попередній досвід не потрібен — достатньо цікавості й готовності спробувати.",
                    "starts_at": now + timedelta(days=days),
                    "duration_minutes": 90,
                    "capacity": capacity,
                    "format": Workshop.Format.ONLINE if "Онлайн" in location else Workshop.Format.OFFLINE,
                    "location": location,
                    "status": Workshop.Status.PUBLISHED,
                },
            )
        self.stdout.write(self.style.SUCCESS("Demo data is ready. Login: demo_mentor / DemoPass123!"))

