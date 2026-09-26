from django.urls import path

from . import views

app_name = "workshops"

urlpatterns = [
    path("", views.workshop_list, name="list"),
    path("health/", views.health_check, name="health"),
    path("signup/", views.signup, name="signup"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("workshops/new/", views.WorkshopCreateView.as_view(), name="create"),
    path("workshops/<slug:slug>/", views.workshop_detail, name="detail"),
    path("workshops/<slug:slug>/edit/", views.WorkshopUpdateView.as_view(), name="update"),
    path("workshops/<slug:slug>/delete/", views.WorkshopDeleteView.as_view(), name="delete"),
    path("workshops/<int:pk>/enrollment/", views.enrollment_toggle, name="enrollment-toggle"),
]

