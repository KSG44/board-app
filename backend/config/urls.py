from django.urls import path
from posts import views

urlpatterns = [
    path("api/health/", views.health),
    path("api/csrf/", views.csrf),
    path("api/posts/", views.posts),
    path("api/posts/<int:post_id>/", views.post_detail),
]
handler400 = "posts.views.bad_request"
handler404 = "posts.views.not_found"
handler500 = "posts.views.server_error"
