"""Normalize legacy email addresses to the Accounts API canonical form."""

from django.db import migrations


def normalize_existing_emails(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    users = User.objects.using(schema_editor.connection.alias)
    seen = {}
    changes = []
    # Detect every collision before writing anything; never merge separate users.
    for user in users.only("id", "email").order_by("id").iterator():
        normalized = user.email.strip().lower()
        if not normalized:
            raise RuntimeError(f"User ID {user.pk} has an empty canonical email; resolve before migrating.")
        if normalized in seen:
            raise RuntimeError(
                f"Email normalization conflict for user IDs {seen[normalized]} and {user.pk}; "
                "resolve the account conflict before migrating."
            )
        seen[normalized] = user.pk
        if normalized != user.email:
            user.email = normalized
            changes.append(user)
    if changes:
        users.bulk_update(changes, ["email"], batch_size=500)


class Migration(migrations.Migration):
    atomic = True

    dependencies = [("accounts", "0001_initial")]

    operations = [
        migrations.RunPython(normalize_existing_emails, migrations.RunPython.noop),
    ]
