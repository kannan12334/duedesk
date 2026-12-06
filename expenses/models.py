import calendar
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


FREQUENCY_CHOICES = [
    ("weekly", "Weekly"),
    ("monthly", "Monthly"),
    ("quarterly", "Quarterly"),
    ("half_yearly", "Half-yearly"),
    ("yearly", "Yearly"),
]

STATUS_CHOICES = [
    ("active", "Active"),
    ("paused", "Paused"),
    ("cancelled", "Cancelled"),
]

PAYMENTS_PER_YEAR = {
    "weekly": 52,
    "monthly": 12,
    "quarterly": 4,
    "half_yearly": 2,
    "yearly": 1,
}

MONTHS_PER_PAYMENT = {
    "monthly": 1,
    "quarterly": 3,
    "half_yearly": 6,
    "yearly": 12,
}


def add_months(start_date, months):
    """Return start_date moved forward (or backward) by some months.

    Example: add_months(date(2026, 1, 31), 1) -> 28 Feb 2026
    (the day is reduced if the new month is shorter)
    """
    month_number = start_date.month - 1 + months
    new_year = start_date.year + month_number // 12
    new_month = month_number % 12 + 1

    days_in_new_month = calendar.monthrange(new_year, new_month)[1]
    new_day = start_date.day
    if new_day > days_in_new_month:
        new_day = days_in_new_month

    return date(new_year, new_month, new_day)


class Category(models.Model):
    name = models.CharField(max_length=60, unique=True)
    icon = models.CharField(max_length=8, default="✨")
    color = models.CharField(max_length=7, default="#7c5cff")

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.icon + "  " + self.name


class RecurringExpense(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="expenses")
    name = models.CharField(max_length=120)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="expenses")
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES, default="monthly")
    start_date = models.DateField(default=timezone.localdate)
    next_due_date = models.DateField()
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="active")
    email_reminder = models.BooleanField(default=True)
    remind_days_before = models.PositiveSmallIntegerField(default=3)
    notes = models.CharField(max_length=300, blank=True)
    last_reminded_for = models.DateField(null=True, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["next_due_date", "name"]

    def __str__(self):
        return self.name


    @property
    def yearly_cost(self):
        times_per_year = PAYMENTS_PER_YEAR[self.frequency]
        return (self.amount * times_per_year).quantize(Decimal("0.01"))

    @property
    def monthly_cost(self):
        return (self.yearly_cost / 12).quantize(Decimal("0.01"))


    def date_after(self, from_date):
        """Work out the next due date after from_date."""
        if self.frequency == "weekly":
            return from_date + timedelta(days=7)
        months = MONTHS_PER_PAYMENT[self.frequency]
        return add_months(from_date, months)

    @property
    def is_active(self):
        return self.status == "active"

    @property
    def days_until_due(self):
        today = timezone.localdate()
        difference = self.next_due_date - today
        return difference.days

    @property
    def due_state(self):
        """A short word used by the CSS to colour the date tile and chip."""
        if self.is_active is False:
            return "idle"
        days = self.days_until_due
        if days < 0:
            return "overdue"
        elif days == 0:
            return "today"
        elif days <= 7:
            return "soon"
        else:
            return "ok"

    @property
    def due_text(self):
        """Text such as 'Due in 5 days' shown next to each expense."""
        if self.is_active is False:
            return self.get_status_display()
        days = self.days_until_due
        if days < 0:
            days_late = -days
            if days_late == 1:
                return "Overdue by 1 day"
            return "Overdue by " + str(days_late) + " days"
        elif days == 0:
            return "Due today"
        elif days == 1:
            return "Due tomorrow"
        else:
            return "Due in " + str(days) + " days"


    def mark_paid(self, amount, paid_on, note=""):
        """Save a Payment and move the due date to the next cycle."""
        Payment.objects.create(
            expense=self,
            amount=amount,
            paid_on=paid_on,
            due_date=self.next_due_date,
            note=note,
        )
        self.next_due_date = self.date_after(self.next_due_date)
        self.last_reminded_for = None
        self.save()

    def resume(self):
        """Make a paused expense active again.

        If the due date passed while it was paused, keep moving it forward
        until it is today or in the future.
        """
        today = timezone.localdate()
        while self.next_due_date < today:
            self.next_due_date = self.date_after(self.next_due_date)
        self.status = "active"
        self.last_reminded_for = None
        self.save()


class Payment(models.Model):
    expense = models.ForeignKey(RecurringExpense, on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    paid_on = models.DateField(default=timezone.localdate)
    due_date = models.DateField()
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-paid_on", "-id"]

    def __str__(self):
        return self.expense.name + " - " + str(self.amount) + " on " + str(self.paid_on)
