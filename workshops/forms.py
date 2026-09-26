from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.utils.text import slugify

from .models import Workshop


class StyledFormMixin:
    def apply_styles(self):
        for field in self.fields.values():
            css_class = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            if isinstance(field.widget, forms.CheckboxInput):
                css_class = "form-check-input"
            field.widget.attrs["class"] = css_class


class SignUpForm(StyledFormMixin, UserCreationForm):
    email = forms.EmailField(label="Email", required=True)
    first_name = forms.CharField(label="Ім’я", max_length=80, required=True)

    class Meta:
        model = User
        fields = ("username", "first_name", "email", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_styles()

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Користувач із цим email уже існує.")
        return email


class WorkshopForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Workshop
        fields = (
            "title", "category", "short_description", "description", "starts_at",
            "duration_minutes", "capacity", "format", "location", "status",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 6}),
            "starts_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["starts_at"].input_formats = ("%Y-%m-%dT%H:%M",)
        self.apply_styles()

    def clean_title(self):
        return " ".join(self.cleaned_data["title"].split())

    def save(self, commit=True):
        instance = super().save(commit=False)
        if not instance.slug:
            base = slugify(instance.title, allow_unicode=True)[:145] or "workshop"
            candidate, suffix = base, 2
            while Workshop.objects.filter(slug=candidate).exclude(pk=instance.pk).exists():
                candidate = f"{base}-{suffix}"
                suffix += 1
            instance.slug = candidate
        if commit:
            instance.save()
        return instance

