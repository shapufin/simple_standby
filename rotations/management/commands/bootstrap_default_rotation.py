from django.core.management.base import BaseCommand

from rotations.services import seed_default_week


class Command(BaseCommand):
    help = "Create a default standby rotation week with starter entries if none exists."

    def handle(self, *args, **options):
        if seed_default_week.__module__:
            from rotations.models import StandbyRotationWeek

            if StandbyRotationWeek.objects.exists():
                self.stdout.write(self.style.WARNING("A rotation already exists. No new seed data was created."))
                return

        week = seed_default_week()
        self.stdout.write(self.style.SUCCESS(f"Created default standby rotation: {week.title}"))
