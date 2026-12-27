"""Data access layer. Accounts module: users with one role each, and in-app notifications."""
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    @classmethod
    def normalize_email(cls, email):
        """The one rule for cleaning emails: no outer spaces, all lowercase (DEC-026)."""
        return (email or "").strip().lower()

    def create_user(self, email, name, password=None, **extra):
        email = self.normalize_email(email)
        if not email:
            raise ValueError("An email address is required.")
        user = self.model(email=email, name=name, **extra)
        user.set_password(password)  # stored as a hash, never as plain text
        user.save(using=self._db)
        return user

    def create_superuser(self, email, name, password=None, **extra):
        extra.setdefault("role", User.Role.SYSTEM_ADMINISTRATOR)
        return self.create_user(email, name, password, **extra)


class User(AbstractBaseUser):
    """One table for all three roles (Flat RBAC). Matches the users table in Figure 4.18."""

    class Role(models.TextChoices):
        CITIZEN = "Citizen"
        DEPARTMENT_OFFICER = "DepartmentOfficer"
        SYSTEM_ADMINISTRATOR = "SystemAdministrator"

    name = models.CharField(max_length=100)
    email = models.EmailField(max_length=254, unique=True)
    password = models.CharField(max_length=128, db_column="password_hash")
    last_login = None  # not part of the CivSync design
    role = models.CharField(max_length=30, choices=Role.choices, default=Role.CITIZEN)
    department = models.ForeignKey(
        "configuration.Department", null=True, blank=True,
        on_delete=models.PROTECT, related_name="officers",
        help_text="Only for Department Officers.",
    )
    is_active = models.BooleanField(default=True)

    objects = UserManager()
    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    class Meta:
        db_table = "users"

    def __str__(self):
        return f"{self.name} ({self.role})"

    # The Django admin site is used by System Administrators only.
    @property
    def is_staff(self):
        return self.is_active and self.role == self.Role.SYSTEM_ADMINISTRATOR

    @property
    def is_superuser(self):
        return self.is_staff

    def has_perm(self, perm, obj=None):
        return self.is_staff

    def has_module_perms(self, app_label):
        return self.is_staff


class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "is_read"])]

    def __str__(self):
        return self.message
