from django import forms
from django.contrib import admin

from .models import Notification, User
from .services import EMAIL_TAKEN_MESSAGE, email_is_taken


class UserAdminForm(forms.ModelForm):
    new_password = forms.CharField(
        required=False, widget=forms.PasswordInput,
        help_text="Required for a new user. Leave empty to keep the current password.",
    )

    class Meta:
        model = User
        fields = ("name", "email", "role", "department", "is_active")

    def clean_email(self):
        email = User.objects.normalize_email(self.cleaned_data["email"])
        if email_is_taken(email, exclude_id=self.instance.pk):
            raise forms.ValidationError(EMAIL_TAKEN_MESSAGE)
        return email

    def clean(self):
        cleaned = super().clean()
        if not self.instance.pk and not cleaned.get("new_password"):
            raise forms.ValidationError("Set a password for the new user.")
        role = cleaned.get("role")
        department = cleaned.get("department")
        if role == User.Role.DEPARTMENT_OFFICER and department is None:
            raise forms.ValidationError("A Department Officer must belong to a department.")
        if role != User.Role.DEPARTMENT_OFFICER and department is not None:
            raise forms.ValidationError("Only Department Officers belong to a department.")
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        if self.cleaned_data.get("new_password"):
            user.set_password(self.cleaned_data["new_password"])
        if commit:
            user.save()
        return user


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    form = UserAdminForm
    list_display = ("name", "email", "role", "department", "is_active")
    list_filter = ("role", "department", "is_active")
    search_fields = ("name", "email")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "message", "is_read", "created_at")
    list_filter = ("is_read",)
