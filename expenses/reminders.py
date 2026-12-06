from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils import timezone

from .models import RecurringExpense


def find_expenses_to_remind(user=None, force=False):
    """Return a dictionary: {user: [expenses that need a reminder]}"""
    today = timezone.localdate()

    expenses = RecurringExpense.objects.filter(status="active", email_reminder=True)
    expenses = expenses.select_related("user", "category").order_by("next_due_date")
    if user is not None:
        expenses = expenses.filter(user=user)

    expenses_by_user = {}
    for expense in expenses:
        days_left = (expense.next_due_date - today).days

        if days_left > expense.remind_days_before:
            continue

        if force is False and expense.last_reminded_for == expense.next_due_date:
            continue

        if expense.user not in expenses_by_user:
            expenses_by_user[expense.user] = []
        expenses_by_user[expense.user].append(expense)

    return expenses_by_user


def send_reminders(user=None, force=False):
    """Send one email per person. Returns (emails_sent, payments_included)."""
    today = timezone.localdate()
    emails_sent = 0
    payments_included = 0

    expenses_by_user = find_expenses_to_remind(user=user, force=force)

    for person, expenses in expenses_by_user.items():
        if not person.email:
            continue

        rows = []
        total = 0
        plain_lines = []
        for expense in expenses:
            days_left = (expense.next_due_date - today).days
            rows.append({"expense": expense, "days": days_left})
            total = total + expense.amount
            plain_lines.append("- " + expense.name + ": Rs." + str(expense.amount) + " (" + expense.due_text.lower() + ")")

        if len(expenses) == 1:
            subject = "Reminder: " + expenses[0].name + " - " + expenses[0].due_text.lower()
        else:
            subject = "DueDesk: " + str(len(expenses)) + " payments coming up"

        context = {
            "user": person,
            "rows": rows,
            "total": total,
            "count": len(expenses),
            "site_url": settings.SITE_URL,
        }
        html_body = render_to_string("emails/reminder.html", context)

        plain_body = "Hi " + person.username + ",\n\nThese payments are coming up:\n\n"
        plain_body = plain_body + "\n".join(plain_lines)
        plain_body = plain_body + "\n\nOpen DueDesk: " + settings.SITE_URL + "\n"

        send_mail(subject, plain_body, settings.DEFAULT_FROM_EMAIL, [person.email], html_message=html_body)

        for expense in expenses:
            expense.last_reminded_for = expense.next_due_date
            expense.save()

        emails_sent = emails_sent + 1
        payments_included = payments_included + len(expenses)

    return emails_sent, payments_included
