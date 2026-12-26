from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, URLValidator
from django.db import models as m
from django.utils import timezone

from .catalog import DATED, FIELDS, LINKS


class Label(m.Model):
    name = m.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name

    class Meta:
        abstract = True


class Exam(Label):
    pass


class Category(Label):
    pass


class Round(Label):
    pass


class Branch(Label):
    code = m.CharField(max_length=20, unique=True)


class College(m.Model):
    code = m.CharField(max_length=24, unique=True)
    name = m.CharField(max_length=180, db_index=True)
    district = m.CharField(max_length=80, db_index=True)
    city = m.CharField(max_length=80)
    affiliation = m.CharField(max_length=160)
    demo = m.BooleanField(default=False)

    def __str__(self):
        return f"{self.code} · {self.name}"


class Offering(m.Model):
    college = m.ForeignKey(College, on_delete=m.CASCADE, related_name="offerings")
    branch = m.ForeignKey(Branch, on_delete=m.PROTECT)

    class Meta:
        unique_together = ("college", "branch")

    def __str__(self):
        return f"{self.college} / {self.branch.code}"


class Historical(m.Model):
    verified_on = m.DateField(null=True, blank=True)
    offering = m.ForeignKey(Offering, on_delete=m.CASCADE)
    year = m.PositiveSmallIntegerField(
        validators=[MinValueValidator(2000), MaxValueValidator(2100)]
    )
    source = m.CharField(max_length=400)

    class Meta:
        abstract = True


class Fee(Historical):
    amount = m.PositiveIntegerField()

    class Meta:
        unique_together = ("offering", "year")


class Cutoff(Historical):
    exam = m.ForeignKey(Exam, on_delete=m.PROTECT)
    category = m.ForeignKey(Category, on_delete=m.PROTECT)
    round = m.ForeignKey(Round, on_delete=m.PROTECT)
    gender = m.CharField(max_length=8, choices=[("Female", "Female"), ("Male", "Male")])
    locality = m.CharField(
        max_length=12,
        choices=[
            ("Local", "Local"),
            ("Non-local", "Non-local"),
            ("Unspecified", "Unspecified"),
        ],
    )
    closing_rank = m.PositiveIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1)]
    )

    class Meta:
        unique_together = (
            "offering",
            "exam",
            "year",
            "category",
            "gender",
            "locality",
            "round",
        )
        indexes = [
            m.Index(fields=["exam", "year", "category", "round", "gender", "locality"])
        ]
        constraints = [
            m.CheckConstraint(
                condition=m.Q(closing_rank__gt=0) | m.Q(closing_rank=None),
                name="positive_rank",
            )
        ]


class Profile(m.Model):
    user = m.OneToOneField(settings.AUTH_USER_MODEL, on_delete=m.CASCADE)
    district = m.CharField(max_length=80, blank=True)


class History(m.Model):
    user = m.ForeignKey(settings.AUTH_USER_MODEL, on_delete=m.CASCADE, null=True)
    created = m.DateTimeField(auto_now_add=True, db_index=True)
    criteria = m.JSONField()
    matches = m.PositiveIntegerField()


class Saved(m.Model):
    user = m.ForeignKey(settings.AUTH_USER_MODEL, on_delete=m.CASCADE)
    college = m.ForeignKey(College, on_delete=m.CASCADE)

    class Meta:
        unique_together = ("user", "college")


class Inquiry(m.Model):
    email = m.EmailField()
    message = m.TextField(max_length=2000)
    created = m.DateTimeField(auto_now_add=True)


class CollegeFact(m.Model):
    college = m.ForeignKey(College, on_delete=m.CASCADE, related_name="facts")
    field = m.CharField(max_length=60, choices=FIELDS)
    branch = m.CharField(max_length=20, blank=True)
    year = m.CharField(max_length=4, blank=True, help_text="Academic starting year")
    value = m.TextField(blank=True, max_length=2000)
    status = m.CharField(
        max_length=10,
        choices=[
            ("verified", "Verified"),
            ("absent", "Confirmed absent"),
            ("review", "Manual review"),
        ],
    )
    source = m.URLField(max_length=600)
    verified_on = m.DateField()

    def clean(self):
        if self.verified_on and self.verified_on > timezone.now().date():
            raise ValidationError("Check verification date.")
        if (self.year or self.field in DATED) and (
            not self.year.isdecimal() or not 1900 <= int(self.year) <= 2100
        ):
            raise ValidationError("Enter the academic starting year.")
        if (
            self.branch
            and not Offering.objects.filter(
                college_id=self.college_id, branch__code=self.branch
            ).exists()
        ):
            raise ValidationError("Unknown branch for this college.")
        if self.status == "verified":
            if not self.value.strip():
                raise ValidationError("Supply a verified value.")
            if self.field in LINKS:
                URLValidator(schemes=["https", "http"])(self.value)
        URLValidator(schemes=["https", "http"])(self.source)

    class Meta:
        unique_together = ("college", "field", "year", "branch", "source")
