from django.contrib import admin

from .models import Category, Enrollment, Workshop


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "icon")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


class EnrollmentInline(admin.TabularInline):
    model = Enrollment
    extra = 0
    autocomplete_fields = ("participant",)


@admin.register(Workshop)
class WorkshopAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "organizer", "starts_at", "format", "status")
    list_filter = ("status", "format", "category")
    search_fields = ("title", "description", "organizer__username")
    autocomplete_fields = ("organizer",)
    prepopulated_fields = {"slug": ("title",)}
    date_hierarchy = "starts_at"
    inlines = (EnrollmentInline,)
    list_select_related = ("category", "organizer")


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("participant", "workshop", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("participant__username", "workshop__title")
    autocomplete_fields = ("participant", "workshop")

