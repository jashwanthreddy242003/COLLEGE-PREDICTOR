from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.db import IntegrityError, transaction
from django.db.models import (
    Case,
    Exists,
    F,
    Max,
    Min,
    OuterRef,
    Prefetch,
    Q,
    Value,
    When,
    Window,
)
from django.db.models.functions import RowNumber
from rest_framework import exceptions, generics, permissions
from rest_framework import serializers as s
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .catalog import SECTIONS
from .evidence import published
from .models import (
    Branch,
    Category,
    College,
    Cutoff,
    Exam,
    Fee,
    History,
    Inquiry,
    Offering,
    Profile,
    Round,
    Saved,
)

SC_NAMES = (
    "SC",
    "SC-I",
    "SC-II",
    "SC-III",
    "SC1",
    "SC2",
    "SC3",
    "SC-1",
    "SC-2",
    "SC-3",
)


def student_category(name):
    return "SC" if name.upper() in SC_NAMES else name


class Login(TokenObtainPairView):
    throttle_scope = "credentials"


class Registration(s.ModelSerializer):
    class Meta:
        model = User
        fields = ["username", "password"]
        extra_kwargs = {
            "password": {
                "write_only": True,
                "trim_whitespace": False,
                "max_length": 128,
            }
        }

    def validate(self, data):
        validate_password(data["password"], User(username=data["username"]))
        return data

    @transaction.atomic
    def create(self, data):
        try:
            user = User.objects.create_user(**data)
        except IntegrityError:
            raise s.ValidationError("Username already exists.")
        Profile.objects.create(user=user)
        return user


class Register(generics.CreateAPIView):
    permission_classes = [permissions.AllowAny]
    throttle_scope = "credentials"
    serializer_class = Registration


class Student(s.ModelSerializer):
    username = s.ReadOnlyField(source="user.username")

    class Meta:
        model = Profile
        fields = ["username", "district"]


class Me(generics.RetrieveUpdateAPIView):
    serializer_class = Student

    def get_object(self):
        return Profile.objects.get_or_create(user=self.request.user)[0]


class Message(s.ModelSerializer):
    class Meta:
        model = Inquiry
        fields = ["email", "message"]


class Contact(generics.CreateAPIView):
    permission_classes = [permissions.AllowAny]
    throttle_scope = "credentials"
    serializer_class = Message


class Options(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        data = {
            key: model.objects.order_by("name").values_list("name", flat=True)
            for key, model in [
                ("exam", Exam),
                ("category", Category),
                ("round", Round),
                ("branch", Branch),
            ]
        }
        data["category"] = sorted({student_category(name) for name in data["category"]})
        data.update(
            district=College.objects.order_by("district")
            .values_list("district", flat=True)
            .distinct(),
            gender=[v for v, _ in Cutoff.gender.field.choices],
            locality=list(
                Cutoff.objects.order_by("locality")
                .values_list("locality", flat=True)
                .distinct()
            )
            or [v for v, _ in Cutoff.locality.field.choices],
            years=Cutoff.objects.order_by("-year")
            .values_list("year", flat=True)
            .distinct(),
            demo=Cutoff.objects.filter(offering__college__demo=True).exists(),
        )
        return Response(data)


class Program(s.ModelSerializer):
    branch = s.StringRelatedField()
    fees = s.SerializerMethodField()

    def get_fees(self, obj):
        return [
            {
                "year": f.year,
                "amount": f.amount,
                "source": f.source,
                "verified_on": f.verified_on,
            }
            for f in obj.fee_set.all()
        ]

    class Meta:
        model = Offering
        fields = ["id", "branch", "fees"]


class Campus(s.ModelSerializer):
    offerings = Program(many=True)
    is_saved = s.BooleanField(read_only=True, default=False)

    class Meta:
        model = College
        fields = "__all__"


colleges = College.objects.order_by("name", "pk").prefetch_related(
    Prefetch(
        "offerings",
        queryset=Offering.objects.select_related("branch").prefetch_related(
            Prefetch("fee_set", queryset=Fee.objects.order_by("-year"))
        ),
    )
)


def annotated(request):
    if not request.user.is_authenticated:
        return colleges
    return colleges.annotate(
        is_saved=Exists(
            Saved.objects.filter(user=request.user, college_id=OuterRef("pk"))
        )
    )


class ListColleges(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = Campus

    def get_queryset(self):
        p = self.request.query_params
        q = p.get("search", "").strip()
        rows = annotated(self.request).filter(
            Q(name__icontains=q) | Q(code__icontains=q) | Q(city__icontains=q)
        )
        conditions = {
            field: p[key]
            for key, field in [
                ("district", "district"),
                ("branch", "offerings__branch__name"),
                ("exam", "offerings__cutoff__exam__name"),
            ]
            if p.get(key)
        }
        return rows.filter(**conditions).distinct()


class Research(Campus):
    facts = s.SerializerMethodField()
    sections = s.SerializerMethodField()

    def get_sections(self, obj):
        return SECTIONS

    def get_facts(self, obj):
        return [
            {
                k: getattr(r, k)
                for k in (
                    "field",
                    "branch",
                    "year",
                    "value",
                    "status",
                    "source",
                    "verified_on",
                )
            }
            for r in published(obj.facts.all())
        ]


class Detail(generics.RetrieveAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = Research

    def get_queryset(self):
        return annotated(self.request).prefetch_related("facts")


class Compare(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        ids = s.ListField(
            child=s.IntegerField(min_value=1, max_value=2**63 - 1),
            min_length=2,
            max_length=4,
        ).run_validation(request.GET.getlist("id"))
        rows = list(annotated(request).filter(pk__in=ids).prefetch_related("facts"))
        if len(rows) != len(ids):
            raise exceptions.ValidationError("Choose two to four distinct colleges.")
        return Response(Research(rows, many=True).data)


class Record(s.ModelSerializer):
    college = s.ReadOnlyField(source="offering.college.name")
    code = s.ReadOnlyField(source="offering.college.code")
    college_id = s.ReadOnlyField(source="offering.college_id")
    city = s.ReadOnlyField(source="offering.college.city")
    district = s.ReadOnlyField(source="offering.college.district")
    affiliation = s.ReadOnlyField(source="offering.college.affiliation")
    demo = s.ReadOnlyField(source="offering.college.demo")
    branch = s.StringRelatedField(source="offering.branch")
    category = s.SerializerMethodField()

    def get_category(self, obj):
        return student_category(obj.category.name)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if hasattr(instance, "rank_low"):
            data["closing_rank"] = instance.rank_low
            data["closing_rank_max"] = instance.rank_high
        return data

    exam = s.StringRelatedField()
    round = s.StringRelatedField()

    class Meta:
        model = Cutoff
        exclude = ["offering"]


records = Cutoff.objects.select_related(
    "exam", "round", "category", "offering__college", "offering__branch"
)


def combine_sc(rows):
    """Collapse public rows before pagination while retaining the original records."""
    group = [
        F("exam_id"),
        F("year"),
        F("round_id"),
        F("offering_id"),
        F("locality"),
        F("gender"),
        Case(
            When(category__name__in=SC_NAMES, then=Value("SC")),
            default=F("category__name"),
        ),
    ]
    return rows.annotate(
        rank_low=Window(Min("closing_rank"), partition_by=group),
        rank_high=Window(Max("closing_rank"), partition_by=group),
        position=Window(RowNumber(), partition_by=group, order_by=F("id").asc()),
    ).filter(position=1)


def order_ranks(rows, field, direction):
    if direction not in ("asc", "desc"):
        raise exceptions.ValidationError({"rank_order": "Choose asc or desc."})
    rank = F(field)
    sort = (
        rank.asc(nulls_last=True) if direction == "asc" else rank.desc(nulls_last=True)
    )
    return rows.order_by(sort, "pk")


class Cutoffs(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = Record

    def get_queryset(self):
        p = self.request.GET
        rows = records.order_by("-year", "pk")
        if "college" in p:
            rows = rows.filter(
                offering__college_id=s.IntegerField(
                    min_value=1, max_value=2**63 - 1
                ).run_validation(p["college"])
            )
        if p.get("branch"):
            rows = rows.filter(offering__branch__name=p["branch"])
        if p.get("gender"):
            gender = s.ChoiceField(choices=Cutoff.gender.field.choices)
            rows = rows.filter(gender=gender.run_validation(p["gender"]))
        if p.get("category"):
            names = SC_NAMES if p["category"] == "SC" else [p["category"]]
            rows = rows.filter(category__name__in=names)
        rows = combine_sc(rows)
        if "rank_order" in p:
            return order_ranks(rows, "rank_low", p["rank_order"])
        return rows


class Inputs(s.Serializer):
    year = s.IntegerField(min_value=2001, max_value=2101)
    rank = s.IntegerField(min_value=1, max_value=2147483647)
    exam = s.SlugRelatedField(slug_field="name", queryset=Exam.objects.all())
    category = s.CharField(max_length=100)

    def validate_category(self, value):
        label = student_category(value)
        choices = SC_NAMES if label == "SC" else [label]
        if not Category.objects.filter(name__in=choices).exists():
            raise s.ValidationError("Unknown category.")
        return label

    round = s.SlugRelatedField(slug_field="name", queryset=Round.objects.all())
    gender = s.ChoiceField(choices=Cutoff.gender.field.choices)
    locality = s.ChoiceField(choices=Cutoff.locality.field.choices)
    district = s.CharField(required=False, max_length=80)
    branch = s.SlugRelatedField(
        slug_field="name", queryset=Branch.objects.all(), required=False
    )
    max_fee = s.IntegerField(min_value=0, max_value=2147483647, required=False)
    include_ambitious = s.BooleanField(default=False)


def chance(rank, closing):
    if rank * 10 <= closing * 8:
        return "Safe"
    if rank <= closing:
        return "Moderate"
    return "Ambitious"


class Predict(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        form = Inputs(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data.copy()
        year = data.pop("year") - 1
        rank = data.pop("rank")
        cap = data.pop("max_fee", None)
        include_ambitious = data.pop("include_ambitious")
        if "district" in data:
            data["offering__college__district"] = data.pop("district")
        if "branch" in data:
            data["offering__branch"] = data.pop("branch")
        category = data.pop("category")
        rows = records.filter(
            year=year,
            category__name__in=SC_NAMES if category == "SC" else [category],
            **data,
        )
        missing = rows.filter(closing_rank=None).count()
        rows = rows.exclude(closing_rank=None)
        if cap is not None:
            rows = rows.filter(offering__fee__year=year, offering__fee__amount__lte=cap)
        if category == "SC":
            rows = combine_sc(rows)
        rank_field = "rank_low" if category == "SC" else "closing_rank"
        if not include_ambitious:
            # Compare the full SC range only after grouping the source records.
            rows = rows.filter(**{rank_field + "__gte": rank})
        rows = order_ranks(
            rows,
            rank_field,
            request.GET.get("rank_order", "asc"),
        )
        rows = rows.prefetch_related(
            Prefetch("offering__fee_set", queryset=Fee.objects.filter(year=year))
        )
        pager = PageNumberPagination()
        page = pager.paginate_queryset(rows, request)
        results = []
        for row in page:
            fee = next(iter(row.offering.fee_set.all()), None)
            results.append(
                dict(
                    Record(row).data,
                    fee=fee.amount if fee else None,
                    fee_source=fee.source if fee else None,
                    chance=chance(rank, getattr(row, "rank_low", row.closing_rank)),
                )
            )
        count = pager.page.paginator.count
        if pager.page.number == 1 and "rank_order" not in request.GET:
            History.objects.create(
                user=request.user if request.user.is_authenticated else None,
                criteria=form.data
                if request.user.is_authenticated
                else {"exam": form.data["exam"], "year": year + 1},
                matches=count,
            )
        return Response(
            {"results": results, "count": count, "missing": missing, "year": year}
        )


class Past(s.ModelSerializer):
    def to_representation(self, instance):
        data = super().to_representation(instance)
        criteria = data["criteria"]
        if "category" in criteria:
            data["criteria"] = {
                **criteria,
                "category": student_category(criteria["category"]),
            }
        return data

    class Meta:
        model = History
        fields = ["id", "criteria", "created", "matches"]


class PastList(generics.ListAPIView):
    serializer_class = Past

    def get_queryset(self):
        return History.objects.filter(user=self.request.user).order_by(
            "-created", "-pk"
        )


class Favorites(generics.ListAPIView):
    serializer_class = Campus

    def get_queryset(self):
        return annotated(self.request).filter(saved__user=self.request.user)


class FavoriteItem(APIView):
    def put(self, request, pk):
        college = generics.get_object_or_404(College, pk=pk)
        Saved.objects.get_or_create(user=request.user, college=college)
        return Response(status=204)

    def delete(self, request, pk):
        Saved.objects.filter(user=request.user, college_id=pk).delete()
        return Response(status=204)
