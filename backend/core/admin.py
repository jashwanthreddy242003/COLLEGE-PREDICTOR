import logging
from secrets import token_hex
from time import time

from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import path
from openpyxl import Workbook

from . import models as m
from .imports import COLLEGE_FIELDS, college_preview, ingest

admin.site.site_header = "RankPath administration"
admin.site.register(
    [
        m.Profile,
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


@admin.register(m.College)
class CollegeAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "city", "district", "affiliation", "demo")
    search_fields = ("code", "name", "city", "district")
    list_filter = ("demo",)
    change_list_template = "admin/colleges.html"

    def get_urls(self):
        return [
            path(
                "upload/",
                self.admin_site.admin_view(self.upload),
                name="college_upload",
            ),
        ] + super().get_urls()

    def upload(self, request):
        if not self.has_add_permission(request):
            raise PermissionDenied
        if request.method == "GET" and request.GET.get("template") == "xlsx":
            book = Workbook()
            sheet = book.active
            sheet.title = "Colleges"
            sheet.append(COLLEGE_FIELDS)
            sheet.freeze_panes = "A2"
            for column, width in zip("ABCDEF", (18, 46, 24, 24, 36, 12), strict=True):
                sheet.column_dimensions[column].width = width
            response = HttpResponse(
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
            response["Content-Disposition"] = 'attachment; filename="colleges.xlsx"'
            book.save(response)
            return response
        context = {
            **self.admin_site.each_context(request),
            "title": "Import colleges",
            "fields": COLLEGE_FIELDS,
        }
        if request.method == "POST":
            pending = request.session.pop("college_preview", None)
            if "confirm" in request.POST:
                if (
                    not pending
                    or pending["token"] != request.POST["confirm"]
                    or time() > pending["expires"]
                ):
                    messages.error(
                        request, "Preview expired or replaced. Upload the file again."
                    )
                else:
                    try:
                        with transaction.atomic():
                            m.College.objects.bulk_create(
                                [m.College(**row) for row in pending["rows"]],
                                batch_size=250,
                            )
                    except IntegrityError:
                        messages.error(
                            request,
                            "College codes conflict. No colleges imported. Check codes and preview again.",
                        )
                    else:
                        messages.success(
                            request, f"Imported {len(pending['rows'])} colleges."
                        )
                        return redirect("admin:core_college_changelist")
            elif "file" in request.FILES:
                try:
                    rows, errors = college_preview(request.FILES["file"])
                except ValueError as exc:
                    messages.error(request, str(exc)[:400])
                except Exception:
                    logging.getLogger(__name__).exception(
                        "College file could not be read"
                    )
                    messages.error(
                        request,
                        "Cannot read file. Use UTF-8 CSV or a valid XLSX workbook.",
                    )
                else:
                    if errors:
                        context["errors"] = errors
                    else:
                        token = token_hex(16)
                        request.session["college_preview"] = {
                            "rows": rows,
                            "token": token,
                            "expires": time() + 900,
                        }
                        context.update(rows=rows[:10], count=len(rows), token=token)
        return render(request, "admin/college_upload.html", context)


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
    list_filter = ["exam", "year", "round", "category", "gender", "offering__branch"]
    search_fields = (
        "offering__college__code",
        "offering__college__name",
        "offering__branch__code",
    )
    list_select_related = (
        "offering__college",
        "offering__branch",
        "exam",
        "category",
        "round",
    )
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


@admin.register(m.CollegeFact)
class FactAdmin(admin.ModelAdmin):
    list_display = (
        "college",
        "field",
        "branch",
        "year",
        "value",
        "status",
        "verified_on",
    )
    list_filter = ("status", "field", "year")
    search_fields = ("college__code", "college__name", "value", "source")
    change_list_template = "admin/facts.html"
    autocomplete_fields = ("college",)

    def get_urls(self):
        return [
            path("upload/", self.admin_site.admin_view(self.upload), name="fact_upload")
        ] + super().get_urls()

    def upload(self, request):
        from .catalog import SECTIONS
        from .evidence import HEADER, insert_facts, read_facts

        if not self.has_add_permission(request):
            raise PermissionDenied
        if request.GET.get("template"):
            book = Workbook()
            book.active.append(HEADER)
            response = HttpResponse(
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
            response["Content-Disposition"] = 'attachment; filename="facts.xlsx"'
            book.save(response)
            return response
        if request.method == "POST":
            try:
                file = request.FILES.get("file")
                if not file or file.size > 5000000:
                    raise ValueError("Select a file under 5 MB.")
                n = insert_facts(read_facts(file))
                messages.success(request, f"Added {n} facts.")
                return redirect("admin:core_collegefact_changelist")
            except ValueError as e:
                messages.error(request, str(e))
            except Exception:
                logging.getLogger(__name__).exception("Fact import failed")
                messages.error(request, "Check workbook and data. Nothing imported.")
        return render(
            request,
            "admin/import_facts.html",
            dict(
                self.admin_site.each_context(request),
                title="Import sourced college facts",
                sections=SECTIONS,
            ),
        )
