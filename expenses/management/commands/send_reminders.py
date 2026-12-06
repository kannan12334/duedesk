import time

from django.core.management.base import BaseCommand

from expenses import reminders


class Command(BaseCommand):
    help = "Send email reminders for upcoming and overdue payments."

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Send again even if already reminded.")
        parser.add_argument("--loop", action="store_true", help="Keep running and check again and again.")
        parser.add_argument("--hours", type=float, default=6, help="Hours between checks when using --loop.")

    def handle(self, *args, **options):
        while True:
            emails_sent, payments_included = reminders.send_reminders(force=options["force"])
            self.stdout.write(self.style.SUCCESS(f"Sent {emails_sent} email(s) covering {payments_included} payment(s)."))
            if not options["loop"]:
                break
            time.sleep(options["hours"] * 3600)
