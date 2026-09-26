from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, UpdateView

from .forms import SignUpForm, WorkshopForm
from .models import Category, Enrollment, Workshop
from .selectors import workshop_catalog, workshop_for_detail
from .services import EnrollmentError, toggle_enrollment


def workshop_list(request):
    filters = {
        "query": request.GET.get("q", "").strip(),
        "category": request.GET.get("category", "").strip(),
        "workshop_format": request.GET.get("format", "").strip(),
    }
    paginator = Paginator(workshop_catalog(**filters), 9)
    page_obj = paginator.get_page(request.GET.get("page"))
    context = {
        "page_obj": page_obj,
        "categories": Category.objects.annotate(
            published_count=Count("workshops", filter=Q(workshops__status=Workshop.Status.PUBLISHED))
        ),
        "filters": filters,
        "formats": Workshop.Format.choices,
    }
    template = "workshops/partials/workshop_grid.html" if request.headers.get("HX-Request") else "workshops/workshop_list.html"
    return render(request, template, context)


def workshop_detail(request, slug):
    workshop = workshop_for_detail(slug=slug)
    is_enrolled = request.user.is_authenticated and workshop.enrollments.filter(
        participant=request.user, status=Enrollment.Status.CONFIRMED
    ).exists()
    return render(request, "workshops/workshop_detail.html", {"workshop": workshop, "is_enrolled": is_enrolled})


def signup(request):
    if request.user.is_authenticated:
        return redirect("workshops:list")
    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Акаунт створено. Ласкаво просимо до SkillBridge!")
        return redirect("workshops:list")
    return render(request, "registration/signup.html", {"form": form})


class OwnerRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return self.get_object().organizer_id == self.request.user.id


class WorkshopCreateView(LoginRequiredMixin, CreateView):
    model = Workshop
    form_class = WorkshopForm
    template_name = "workshops/workshop_form.html"

    def form_valid(self, form):
        form.instance.organizer = self.request.user
        messages.success(self.request, "Зустріч створено.")
        return super().form_valid(form)


class WorkshopUpdateView(LoginRequiredMixin, OwnerRequiredMixin, UpdateView):
    model = Workshop
    form_class = WorkshopForm
    template_name = "workshops/workshop_form.html"

    def form_valid(self, form):
        messages.success(self.request, "Зміни збережено.")
        return super().form_valid(form)


class WorkshopDeleteView(LoginRequiredMixin, OwnerRequiredMixin, DeleteView):
    model = Workshop
    template_name = "workshops/workshop_confirm_delete.html"
    success_url = reverse_lazy("workshops:dashboard")

    def form_valid(self, form):
        messages.success(self.request, "Зустріч видалено.")
        return super().form_valid(form)


@login_required
def dashboard(request):
    organized = request.user.organized_workshops.select_related("category").annotate(
        enrolled_count=Count("enrollments", filter=Q(enrollments__status=Enrollment.Status.CONFIRMED))
    )
    enrollments = request.user.enrollments.filter(status=Enrollment.Status.CONFIRMED).select_related(
        "workshop", "workshop__category", "workshop__organizer"
    )
    stats = organized.aggregate(total=Count("id"), participants=Count("enrollments", filter=Q(enrollments__status=Enrollment.Status.CONFIRMED)))
    return render(request, "workshops/dashboard.html", {"organized": organized, "enrollments": enrollments, "stats": stats})


@require_POST
@login_required
def enrollment_toggle(request, pk):
    workshop = get_object_or_404(Workshop, pk=pk)
    try:
        result = toggle_enrollment(workshop_id=workshop.pk, participant=request.user)
        message = "Ви зареєструвалися на зустріч." if result.enrolled else "Реєстрацію скасовано."
        messages.success(request, message)
    except EnrollmentError as exc:
        messages.error(request, str(exc))
    if request.headers.get("HX-Request"):
        refreshed = Workshop.objects.with_catalog_data().get(pk=pk)
        is_enrolled = refreshed.enrollments.filter(participant=request.user, status=Enrollment.Status.CONFIRMED).exists()
        response = render(request, "workshops/partials/enrollment_button.html", {"workshop": refreshed, "is_enrolled": is_enrolled})
        response["HX-Trigger"] = "messagesChanged"
        return response
    return redirect(workshop)


def health_check(request):
    return HttpResponse("ok", content_type="text/plain")

