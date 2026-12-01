from django.urls import path

from . import views

app_name = "proposals"

urlpatterns = [
    path("new/", views.submit, name="submit"),
    path("mine/", views.mine, name="mine"),
    path("manage/", views.ProposalManageView.as_view(), name="manage"),
    path("<int:pk>/", views.ProposalReviewView.as_view(), name="review"),
]
