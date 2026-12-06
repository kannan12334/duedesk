from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("expenses/", views.expense_list, name="expense_list"),
    path("expenses/new/", views.expense_create, name="expense_create"),
    path("expenses/<int:pk>/", views.expense_detail, name="expense_detail"),
    path("expenses/<int:pk>/edit/", views.expense_edit, name="expense_edit"),
    path("expenses/<int:pk>/delete/", views.expense_delete, name="expense_delete"),
    path("expenses/<int:pk>/pause/", views.expense_pause, name="expense_pause"),
    path("expenses/<int:pk>/resume/", views.expense_resume, name="expense_resume"),
    path("expenses/<int:pk>/cancel/", views.expense_cancel, name="expense_cancel"),
    path("expenses/<int:pk>/pay/", views.expense_pay, name="expense_pay"),
    path("upcoming/", views.upcoming, name="upcoming"),
    path("payments/", views.payment_history, name="payments"),
    path("summary/", views.summary, name="summary"),
    path("reminders/send/", views.send_my_reminders, name="send_reminders"),
]
