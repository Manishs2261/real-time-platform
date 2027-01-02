from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from meeting.models import ChatMessage, Meeting


class Command(BaseCommand):
    help = (
        "Delete old chat messages from ended meetings and trim excess messages "
        "in active/permanent rooms."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--days",
            type=int,
            default=30,
            help="Delete messages older than N days from ended meetings (default: 30).",
        )
        parser.add_argument(
            "--keep-per-active",
            type=int,
            default=200,
            help="Max recent messages to keep per active room (default: 200).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Preview how many messages would be deleted without deleting.",
        )

    def handle(self, *args, **options):
        days = options["days"]
        keep_per_active = options["keep_per_active"]
        dry_run = options["dry_run"]

        cutoff = timezone.now() - timedelta(days=days)

        # 1. Ended meetings: delete messages older than `days`
        ended_qs = ChatMessage.objects.filter(
            meeting__is_active=False,
            created_at__lt=cutoff,
        )
        ended_count = ended_qs.count()

        # 2. Active rooms: keep only the newest `keep_per_active` messages
        excess_ids = []
        for meeting in Meeting.objects.filter(is_active=True):
            old_ids = list(
                ChatMessage.objects.filter(meeting=meeting)
                .order_by("-created_at")
                .values_list("id", flat=True)[keep_per_active:]
            )
            excess_ids.extend(old_ids)

        active_trim_count = len(excess_ids)

        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f"[DRY RUN] Would delete {ended_count} old ended-meeting messages "
                    f"and {active_trim_count} excess active-room messages."
                )
            )
            return

        if ended_count:
            ended_qs.delete()
        if active_trim_count:
            ChatMessage.objects.filter(id__in=excess_ids).delete()

        self.stdout.write(
            self.style.SUCCESS(
                f"Cleanup complete: deleted {ended_count} old ended-meeting messages "
                f"and {active_trim_count} excess active-room messages."
            )
        )
