from decimal import Decimal

from django import forms

from .models import RecurringExpense


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = RecurringExpense
        fields = ["name", "category", "amount", "frequency", "start_date",
                  "next_due_date", "email_reminder", "remind_days_before", "notes"]

        labels = {
            "next_due_date": "Next due / renewal date",
            "email_reminder": "Send me email reminders",
            "remind_days_before": "Remind me (days before)",
        }

        widgets = {
            "name": forms.TextInput(attrs={"class": "input", "placeholder": "e.g. Netflix, Gym membership, Electricity bill"}),
            "category": forms.Select(attrs={"class": "input"}),
            "amount": forms.NumberInput(attrs={"class": "input", "step": "0.01", "min": "0.01", "placeholder": "0.00"}),
            "frequency": forms.Select(attrs={"class": "input"}),
            "start_date": forms.DateInput(attrs={"class": "input", "type": "date"}, format="%Y-%m-%d"),
            "next_due_date": forms.DateInput(attrs={"class": "input", "type": "date"}, format="%Y-%m-%d"),
            "remind_days_before": forms.NumberInput(attrs={"class": "input", "min": "0", "max": "60"}),
            "notes": forms.TextInput(attrs={"class": "input", "placeholder": "Optional - account no., plan, reminder…"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].empty_label = "Choose a category"

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get("start_date")
        next_due_date = cleaned_data.get("next_due_date")

        if start_date and next_due_date:
            if next_due_date < start_date:
                self.add_error("next_due_date", "The next due date can't be before the start date.")
        return cleaned_data


class PaymentForm(forms.Form):
    amount = forms.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))
    paid_on = forms.DateField()
    note = forms.CharField(max_length=200, required=False)
