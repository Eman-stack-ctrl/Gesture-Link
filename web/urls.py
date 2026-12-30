from django.urls import path

import views

# The home page shows the statistics
urlpatterns = [path("", views.statistics_page)]
