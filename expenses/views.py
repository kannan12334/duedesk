import csv
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from . import reminders
from .forms import ExpenseForm, PaymentForm
from .models import PAYMENTS_PER_YEAR, FREQUENCY_CHOICES, Category, Payment, RecurringExpense, add_months

ZERO = Decimal("0.00")



def redirect_back(request, default_page):
    """After an action, go back to the page the user came from."""
    next_address = request.POST.get("next", "")
    if next_address:
        if url_has_allowed_host_and_scheme(next_address, allowed_hosts={request.get_host()}):
            return redirect(next_address)
    return redirect(default_page)


def read_date(text):
    """Turn '2026-05-20' into a date. Returns None if the text is empty or wrong."""
    if text == "":
        return None
    try:
        return parse_date(text)
    except ValueError:
        return None


def get_monthly_cost(expense):
    return expense.monthly_cost


def get_row_monthly(row):
    return row["monthly"]


def get_category_breakdown(active_expenses):
    """Add up the cost of the expenses category by category."""
    totals_by_category = {}

    for expense in active_expenses:
        category_id = expense.category_id
        if category_id not in totals_by_category:
            totals_by_category[category_id] = {
                "name": expense.category.name,
                "icon": expense.category.icon,
                "color": expense.category.color,
                "monthly": ZERO,
                "yearly": ZERO,
                "count": 0,
            }
        row = totals_by_category[category_id]
        row["monthly"] = row["monthly"] + expense.monthly_cost
        row["yearly"] = row["yearly"] + expense.yearly_cost
        row["count"] = row["count"] + 1

    rows = list(totals_by_category.values())
    rows.sort(key=get_row_monthly, reverse=True)

    grand_total = ZERO
    for row in rows:
        grand_total = grand_total + row["monthly"]
    for row in rows:
        if grand_total > 0:
            row["pct"] = round(float(row["monthly"] / grand_total * 100), 1)
        else:
            row["pct"] = 0
    return rows


def make_category_chart_data(breakdown):
    """Lists that Chart.js can read for the doughnut chart."""
    labels = []
    values = []
    colors = []
    for row in breakdown:
        labels.append(row["name"])
        values.append(float(row["monthly"]))
        colors.append(row["color"])
    return {"labels": labels, "values": values, "colors": colors}


def get_monthly_payment_totals(user, how_many_months):
    """Total paid in each of the last N months (used for the bar chart)."""
    this_month_start = timezone.localdate().replace(day=1)
    labels = []
    values = []

    for months_back in range(how_many_months - 1, -1, -1):
        month_start = add_months(this_month_start, -months_back)
        month_total = Payment.objects.filter(
            expense__user=user,
            paid_on__year=month_start.year,
            paid_on__month=month_start.month,
        ).aggregate(total=Sum("amount"))["total"]
        if month_total is None:
            month_total = 0
        labels.append(month_start.strftime("%b"))
        values.append(float(month_total))
    return labels, values



@login_required
def dashboard(request):
    today = timezone.localdate()

    active_expenses = list(
        RecurringExpense.objects.filter(user=request.user, status="active").select_related("category")
    )

    monthly_total = ZERO
    yearly_total = ZERO
    for expense in active_expenses:
        monthly_total = monthly_total + expense.monthly_cost
        yearly_total = yearly_total + expense.yearly_cost

    overdue_list = []
    due_this_week = []
    upcoming_list = []
    for expense in active_expenses:
        days_left = expense.days_until_due
        if days_left < 0:
            overdue_list.append(expense)
        if days_left <= 7:
            due_this_week.append(expense)
        if days_left <= 30:
            upcoming_list.append(expense)
    upcoming_list = upcoming_list[:7]

    week_total = ZERO
    for expense in due_this_week:
        week_total = week_total + expense.amount

    paid_this_month = Payment.objects.filter(
        expense__user=request.user, paid_on__gte=today.replace(day=1)
    ).aggregate(total=Sum("amount"))["total"]
    if paid_this_month is None:
        paid_this_month = ZERO

    breakdown = get_category_breakdown(active_expenses)
    trend_labels, trend_values = get_monthly_payment_totals(request.user, 6)

    recent_payments = Payment.objects.filter(expense__user=request.user).select_related("expense__category")[:5]

    context = {
        "today": today,
        "monthly": monthly_total,
        "yearly": yearly_total,
        "active_count": len(active_expenses),
        "week_count": len(due_this_week),
        "week_total": week_total,
        "overdue": overdue_list,
        "upcoming_list": upcoming_list,
        "paid_month": paid_this_month,
        "breakdown": breakdown[:6],
        "recent": recent_payments,
        "total_expenses": RecurringExpense.objects.filter(user=request.user).count(),
        "chart_cat": make_category_chart_data(breakdown),
        "chart_trend": {"labels": trend_labels, "values": trend_values},
    }
    return render(request, "expenses/dashboard.html", context)



@login_required
def expense_list(request):
    my_expenses = RecurringExpense.objects.filter(user=request.user).select_related("category")
    expenses = my_expenses

    search_text = request.GET.get("q", "").strip()
    category_text = request.GET.get("category", "")
    status = request.GET.get("status", "active")
    frequency = request.GET.get("frequency", "")
    sort = request.GET.get("sort", "due")

    if search_text:
        expenses = expenses.filter(
            Q(name__icontains=search_text) | Q(notes__icontains=search_text) | Q(category__name__icontains=search_text)
        )

    selected_category = None
    if category_text.isdigit():
        selected_category = int(category_text)
        expenses = expenses.filter(category_id=selected_category)

    if status in ("active", "paused", "cancelled"):
        expenses = expenses.filter(status=status)

    if frequency in PAYMENTS_PER_YEAR:
        expenses = expenses.filter(frequency=frequency)

    if sort == "amount":
        expenses = expenses.order_by("-amount", "name")
    elif sort == "name":
        expenses = expenses.order_by("name")
    elif sort == "newest":
        expenses = expenses.order_by("-created_at", "name")
    else:
        expenses = expenses.order_by("next_due_date", "name")

    items = list(expenses)

    result_monthly = ZERO
    for expense in items:
        if expense.is_active:
            result_monthly = result_monthly + expense.monthly_cost

    counts = {
        "active": my_expenses.filter(status="active").count(),
        "paused": my_expenses.filter(status="paused").count(),
        "cancelled": my_expenses.filter(status="cancelled").count(),
    }

    filtered = False
    if search_text or category_text or frequency or status != "active":
        filtered = True

    context = {
        "items": items,
        "categories": Category.objects.all(),
        "q": search_text,
        "selected_category": selected_category,
        "status": status,
        "freq": frequency,
        "sort": sort,
        "frequencies": FREQUENCY_CHOICES,
        "result_monthly": result_monthly,
        "filtered": filtered,
        "counts": counts,
    }
    return render(request, "expenses/expense_list.html", context)


@login_required
def expense_detail(request, pk):
    expense = get_object_or_404(RecurringExpense, pk=pk, user=request.user)
    payments = expense.payments.all()
    paid_total = payments.aggregate(total=Sum("amount"))["total"]
    if paid_total is None:
        paid_total = ZERO
    context = {"expense": expense, "payments": payments, "paid_total": paid_total}
    return render(request, "expenses/expense_detail.html", context)


def get_category_info():
    """Category names and colours, used by the live preview in the form."""
    category_info = {}
    for category in Category.objects.all():
        category_info[str(category.pk)] = {"label": str(category), "color": category.color}
    return category_info


@login_required
def expense_create(request):
    form = ExpenseForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        expense = form.save(commit=False)
        expense.user = request.user
        expense.save()
        messages.success(request, "“" + expense.name + "” added. Next due " + expense.next_due_date.strftime("%d %b %Y") + ".")
        return redirect("expense_list")

    context = {"form": form, "mode": "new", "category_info": get_category_info()}
    return render(request, "expenses/expense_form.html", context)


@login_required
def expense_edit(request, pk):
    expense = get_object_or_404(RecurringExpense, pk=pk, user=request.user)
    form = ExpenseForm(request.POST or None, instance=expense)

    if request.method == "POST" and form.is_valid():
        expense = form.save(commit=False)
        expense.last_reminded_for = None
        expense.save()
        messages.success(request, "“" + expense.name + "” updated.")
        return redirect("expense_detail", pk=expense.pk)

    context = {"form": form, "mode": "edit", "expense": expense, "category_info": get_category_info()}
    return render(request, "expenses/expense_form.html", context)


@login_required
@require_POST
def expense_delete(request, pk):
    expense = get_object_or_404(RecurringExpense, pk=pk, user=request.user)
    name = expense.name
    expense.delete()
    messages.success(request, "“" + name + "” and its payment history were deleted.")
    return redirect("expense_list")


@login_required
@require_POST
def expense_pause(request, pk):
    expense = get_object_or_404(RecurringExpense, pk=pk, user=request.user, status="active")
    expense.status = "paused"
    expense.save()
    messages.info(request, "“" + expense.name + "” paused. It's excluded from totals and reminders.")
    return redirect_back(request, "expense_list")


@login_required
@require_POST
def expense_resume(request, pk):
    expense = get_object_or_404(RecurringExpense, pk=pk, user=request.user, status="paused")
    expense.resume()
    messages.success(request, "“" + expense.name + "” is active again. Next due " + expense.next_due_date.strftime("%d %b %Y") + ".")
    return redirect_back(request, "expense_list")


@login_required
@require_POST
def expense_cancel(request, pk):
    expense = get_object_or_404(RecurringExpense, pk=pk, user=request.user)
    expense.status = "cancelled"
    expense.save()
    messages.info(request, "“" + expense.name + "” cancelled. Its history is kept.")
    return redirect_back(request, "expense_list")


@login_required
@require_POST
def expense_pay(request, pk):
    expense = get_object_or_404(RecurringExpense, pk=pk, user=request.user, status="active")
    form = PaymentForm(request.POST)

    if form.is_valid():
        data = form.cleaned_data
        expense.mark_paid(data["amount"], data["paid_on"], data["note"])
        messages.success(
            request,
            "Paid ₹" + str(data["amount"]) + " for “" + expense.name + "”. Next due " + expense.next_due_date.strftime("%d %b %Y") + ".",
        )
    else:
        messages.error(request, "Couldn't record that payment — check the amount and date.")
    return redirect_back(request, "dashboard")



@login_required
def upcoming(request):
    active_expenses = list(
        RecurringExpense.objects.filter(user=request.user, status="active").select_related("category")
    )

    overdue = []
    due_today = []
    next_7_days = []
    next_30_days = []
    later = []
    total_next_30 = ZERO

    for expense in active_expenses:
        days_left = expense.days_until_due
        if days_left < 0:
            overdue.append(expense)
        elif days_left == 0:
            due_today.append(expense)
        elif days_left <= 7:
            next_7_days.append(expense)
        elif days_left <= 30:
            next_30_days.append(expense)
        else:
            later.append(expense)

        if days_left <= 30:
            total_next_30 = total_next_30 + expense.amount

    all_groups = [
        ("Overdue", "overdue", overdue),
        ("Today", "today", due_today),
        ("Next 7 days", "soon", next_7_days),
        ("Next 30 days", "month", next_30_days),
        ("Later", "later", later),
    ]

    groups = []
    for title, key, items in all_groups:
        if len(items) == 0:
            continue
        group_total = ZERO
        for expense in items:
            group_total = group_total + expense.amount
        groups.append({"title": title, "key": key, "items": items, "total": group_total})

    context = {
        "groups": groups,
        "total_next30": total_next_30,
        "has_any": len(active_expenses) > 0,
    }
    return render(request, "expenses/upcoming.html", context)


@login_required
@require_POST
def send_my_reminders(request):
    if not request.user.email:
        messages.error(request, "Add an email address to your account first.")
        return redirect_back(request, "upcoming")

    emails_sent, payments_included = reminders.send_reminders(user=request.user, force=True)

    if emails_sent > 0:
        if payments_included == 1:
            word = "payment"
        else:
            word = "payments"
        messages.success(request, "Reminder email sent to " + request.user.email + " (" + str(payments_included) + " " + word + ").")
    else:
        messages.info(request, "Nothing is inside its reminder window right now, so no email was sent.")
    return redirect_back(request, "upcoming")



@login_required
def payment_history(request):
    payments = Payment.objects.filter(expense__user=request.user).select_related("expense__category")

    search_text = request.GET.get("q", "").strip()
    category_text = request.GET.get("category", "")
    from_text = request.GET.get("from", "")
    to_text = request.GET.get("to", "")

    if search_text:
        payments = payments.filter(Q(expense__name__icontains=search_text) | Q(note__icontains=search_text))

    selected_category = None
    if category_text.isdigit():
        selected_category = int(category_text)
        payments = payments.filter(expense__category_id=selected_category)

    from_date = read_date(from_text)
    if from_date:
        payments = payments.filter(paid_on__gte=from_date)
    to_date = read_date(to_text)
    if to_date:
        payments = payments.filter(paid_on__lte=to_date)

    if request.GET.get("export") == "csv":
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="duedesk-payments.csv"'
        writer = csv.writer(response)
        writer.writerow(["Paid on", "Expense", "Category", "Amount", "Due date", "Note"])
        for payment in payments:
            writer.writerow([payment.paid_on, payment.expense.name, payment.expense.category.name,
                             payment.amount, payment.due_date, payment.note])
        return response

    total = payments.aggregate(total=Sum("amount"))["total"]
    if total is None:
        total = ZERO

    filtered = False
    if search_text or category_text or from_text or to_text:
        filtered = True

    context = {
        "payments": payments[:500],
        "payment_count": payments.count(),
        "total": total,
        "categories": Category.objects.all(),
        "q": search_text,
        "selected_category": selected_category,
        "d_from": from_text,
        "d_to": to_text,
        "filtered": filtered,
    }
    return render(request, "expenses/payments.html", context)



@login_required
def summary(request):
    active_expenses = list(
        RecurringExpense.objects.filter(user=request.user, status="active").select_related("category")
    )

    monthly_total = ZERO
    yearly_total = ZERO
    for expense in active_expenses:
        monthly_total = monthly_total + expense.monthly_cost
        yearly_total = yearly_total + expense.yearly_cost

    breakdown = get_category_breakdown(active_expenses)
    trend_labels, trend_values = get_monthly_payment_totals(request.user, 12)

    most_expensive = sorted(active_expenses, key=get_monthly_cost, reverse=True)[:5]

    frequency_counts = []
    for value, label in FREQUENCY_CHOICES:
        count = 0
        for expense in active_expenses:
            if expense.frequency == value:
                count = count + 1
        if count > 0:
            frequency_counts.append((label, count))

    paid_total = Payment.objects.filter(expense__user=request.user).aggregate(total=Sum("amount"))["total"]
    if paid_total is None:
        paid_total = ZERO

    months_with_payments = 0
    paid_in_trend = 0
    for value in trend_values:
        if value > 0:
            months_with_payments = months_with_payments + 1
            paid_in_trend = paid_in_trend + value
    if months_with_payments > 0:
        average_paid = round(paid_in_trend / months_with_payments, 2)
    else:
        average_paid = 0

    context = {
        "monthly": monthly_total,
        "yearly": yearly_total,
        "daily": (yearly_total / 365).quantize(Decimal("0.01")),
        "breakdown": breakdown,
        "top": most_expensive,
        "active_count": len(active_expenses),
        "paid_total": paid_total,
        "by_freq": frequency_counts,
        "chart_cat": make_category_chart_data(breakdown),
        "chart_trend": {"labels": trend_labels, "values": trend_values},
        "avg_paid": average_paid,
    }
    return render(request, "expenses/summary.html", context)
