from django.contrib import admin
from django.urls import path
from rest_framework_simplejwt.views import TokenBlacklistView, TokenRefreshView

from core import api

urlpatterns = [path("admin/", admin.site.urls)] + [
    path("api/" + route + "/", view.as_view())
    for route, view in {
        "register": api.Register,
        "login": api.Login,
        "refresh": TokenRefreshView,
        "logout": TokenBlacklistView,
        "me": api.Me,
        "contact": api.Contact,
        "options": api.Options,
        "colleges": api.ListColleges,
        "colleges/<int:pk>": api.Detail,
        "compare": api.Compare,
        "cutoffs": api.Cutoffs,
        "predict": api.Predict,
        "history": api.PastList,
        "saved": api.Favorites,
        "saved/<int:pk>": api.FavoriteItem,
    }.items()
]
