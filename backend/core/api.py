from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.db import IntegrityError, transaction
from django.db.models import Exists, OuterRef, Prefetch, Q
from rest_framework import exceptions, generics, permissions
from rest_framework import serializers as s
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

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
        data.update(
            district=College.objects.order_by("district")
            .values_list("district", flat=True)
            .distinct(),
            gender=[v for v, _ in Cutoff.gender.field.choices],
            locality=[v for v, _ in Cutoff.locality.field.choices],
            years=Cutoff.objects.order_by("-year")
            .values_list("year", flat=True)
            .distinct(),
            demo=College.objects.filter(demo=True).exists(),
        )
        return Response(data)


class Program(s.ModelSerializer):
    branch = s.StringRelatedField()
    fees = s.SerializerMethodField()

    def get_fees(self, obj):
        return [
            {"year": f.year, "amount": f.amount, "source": f.source}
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


class Detail(generics.RetrieveAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = Campus

    def get_queryset(self):
        return annotated(self.request)


class Compare(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        ids = s.ListField(
            child=s.IntegerField(min_value=1, max_value=2**63 - 1),
            min_length=2,
            max_length=3,
        ).run_validation(request.GET.getlist("id"))
        rows = list(annotated(request).filter(pk__in=ids))
        if len(rows) != len(ids):
            raise exceptions.ValidationError("Choose two or three distinct colleges.")
        return Response(Campus(rows, many=True).data)


class Record(s.ModelSerializer):
    college = s.ReadOnlyField(source="offering.college.name")
    code = s.ReadOnlyField(source="offering.college.code")
    college_id = s.ReadOnlyField(source="offering.college_id")
    city = s.ReadOnlyField(source="offering.college.city")
    district = s.ReadOnlyField(source="offering.college.district")
    affiliation = s.ReadOnlyField(source="offering.college.affiliation")
    demo = s.ReadOnlyField(source="offering.college.demo")
    branch = s.StringRelatedField(source="offering.branch")
    category = s.StringRelatedField()
    exam = s.StringRelatedField()
    round = s.StringRelatedField()

    class Meta:
        model = Cutoff
        exclude = ["offering"]


records = Cutoff.objects.select_related(
    "exam", "round", "category", "offering__college", "offering__branch"
)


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
        return rows


class Inputs(s.Serializer):
    year = s.IntegerField(min_value=2001, max_value=2101)
    rank = s.IntegerField(min_value=1, max_value=2147483647)
    exam = s.SlugRelatedField(slug_field="name", queryset=Exam.objects.all())
    category = s.SlugRelatedField(slug_field="name", queryset=Category.objects.all())
    round = s.SlugRelatedField(slug_field="name", queryset=Round.objects.all())
    gender = s.ChoiceField(choices=Cutoff.gender.field.choices)
    locality = s.ChoiceField(choices=Cutoff.locality.field.choices)
    district = s.CharField(required=False, max_length=80)
    branch = s.SlugRelatedField(
        slug_field="name", queryset=Branch.objects.all(), required=False
    )
    max_fee = s.IntegerField(min_value=0, max_value=2147483647, required=False)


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
        if "district" in data:
            data["offering__college__district"] = data.pop("district")
        if "branch" in data:
            data["offering__branch"] = data.pop("branch")
        rows = records.filter(year=year, **data)
        missing = rows.filter(closing_rank=None).count()
        rows = rows.exclude(closing_rank=None)
        if cap is not None:
            rows = rows.filter(offering__fee__year=year, offering__fee__amount__lte=cap)
        rows = rows.order_by("-closing_rank", "pk").prefetch_related(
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
                    chance=chance(rank, row.closing_rank),
                )
            )
        count = pager.page.paginator.count
        if pager.page.number == 1:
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
