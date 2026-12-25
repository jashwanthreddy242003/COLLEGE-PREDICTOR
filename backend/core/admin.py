import logging

from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db.models import Avg, Count
from django.shortcuts import redirect, render
from django.urls import path

from . import models as m
from .imports import ingest

admin.site.site_header = "RankPath administration"
admin.site.register(
    [
        m.Profile,
        m.College,
        m.Branch,
        m.Offering,
        m.Fee,
        m.Exam,
        m.Round,
        m.Category,
        m.Saved,
        m.Inquiry,
    ]
)


@admin.register(m.Cutoff)
class CutoffAdmin(admin.ModelAdmin):
    list_display = [
        "offering",
        "exam",
        "year",
        "category",
        "round",
        "gender",
        "locality",
        "closing_rank",
    ]
    list_filter = ["exam", "year", "round", "category"]
    change_list_template = "admin/cutoffs.html"

    def get_urls(self):
        return [
            path("upload/", self.admin_site.admin_view(self.upload), name="upload")
        ] + super().get_urls()

    def upload(self, request):
        if not request.user.is_superuser:
            raise PermissionDenied
        if request.method == "POST":
            try:
                count = ingest(request.FILES["file"])
            except ValueError as exc:
                messages.error(request, str(exc)[:400])
            except Exception:
                logging.getLogger(__name__).exception("Cutoff upload failed")
                messages.error(
                    request,
                    "Import failed. Check the file and database. No changes saved.",
                )
            else:
                messages.success(request, f"Imported {count} records.")
                return redirect("admin:core_cutoff_changelist")
        return render(
            request,
            "admin/upload.html",
            dict(
                self.admin_site.each_context(request), title="Import historical cutoffs"
            ),
        )


@admin.register(m.History)
class Stats(admin.ModelAdmin):
    list_display = ["created", "user", "matches", "criteria"]
    change_list_template = "admin/stats.html"

    def changelist_view(self, request, extra_context=None):
        return super().changelist_view(
            request,
            self.get_queryset(request).aggregate(
                total=Count("id"), average=Avg("matches")
            ),
        )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
