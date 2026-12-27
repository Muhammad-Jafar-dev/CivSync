"""
Business logic layer: Accounts module (UC-01 to UC-03).

All workflow rules of this module go here: registration, login, password reset, current user and notifications.
Steps that must succeed together run inside one database transaction.
"""
from django.contrib.auth.password_validation import (
    UserAttributeSimilarityValidator, get_default_password_validators, validate_password,
)
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from rest_framework.exceptions import ValidationError

from .models import User

EMAIL_TAKEN_MESSAGE = "An account with this email already exists."


def email_is_taken(email, exclude_id=None):
    """True if another account uses this email. Capital letters are ignored."""
    return User.objects.filter(email__iexact=email).exclude(pk=exclude_id).exists()


def password_problems(password, name, email):
    """Run the password validators from settings.py. Returns a list of messages."""
    # Reject whitespace-only passwords without stripping spaces from a valid password.
    if not password.strip():
        return ["Password cannot be blank."]
    # The standard similarity check covers the email but not our "name" field.
    validators = get_default_password_validators() + [
        UserAttributeSimilarityValidator(user_attributes=("name",)),
    ]
    try:
        validate_password(password, User(name=name, email=email), validators)
    except DjangoValidationError as error:
        return error.messages
    return []


def register_citizen(name, email, password):
    """UC-01: create an account. The role is always Citizen (DEC-007, DEC-026)."""
    email = User.objects.normalize_email(email)
    errors = {}
    if email_is_taken(email):
        errors["email"] = [EMAIL_TAKEN_MESSAGE]
    problems = password_problems(password, name, email)
    if problems:
        errors["password"] = problems
    if errors:
        raise ValidationError(errors)

    try:
        with transaction.atomic():
            return User.objects.create_user(email, name, password, role=User.Role.CITIZEN)
    except IntegrityError:
        # Another request saved the same email after the check above.
        if email_is_taken(email):
            raise ValidationError({"email": [EMAIL_TAKEN_MESSAGE]})
        raise
