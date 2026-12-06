from django.contrib import admin

from .models import Category, Payment, RecurringExpense


class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "icon", "color")


class RecurringExpenseAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "category", "amount", "frequency", "next_due_date", "status")
    list_filter = ("status", "frequency", "category")
    search_fields = ("name", "user__username")


class PaymentAdmin(admin.ModelAdmin):
    list_display = ("expense", "amount", "paid_on", "due_date")
    list_filter = ("paid_on",)


admin.site.register(Category, CategoryAdmin)
admin.site.register(RecurringExpense, RecurringExpenseAdmin)
admin.site.register(Payment, PaymentAdmin)
