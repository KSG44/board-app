import json
from django.core.exceptions import RequestDataTooBig
from django.http import HttpResponse, JsonResponse
from django.middleware.csrf import get_token
from .models import Post


def error(message, status):
    return JsonResponse({"error": message}, status=status)


def method_not_allowed(allowed):
    response = error("지원하지 않는 HTTP 메서드입니다.", 405)
    response["Allow"] = ", ".join(allowed)
    return response


def serialize(post):
    return {
        "id": post.id, "title": post.title, "content": post.content,
        "created_at": post.created_at.isoformat(),
        "updated_at": post.updated_at.isoformat(),
    }


def read_post(request):
    if request.content_type != "application/json":
        return None, error("Content-Type은 application/json이어야 합니다.", 415)
    try:
        data = json.loads(request.body)
    except RequestDataTooBig:
        return None, error("요청 본문이 너무 큽니다.", 413)
    except (ValueError, UnicodeDecodeError):
        return None, error("올바른 JSON이 아닙니다.", 400)
    if not isinstance(data, dict) or set(data) != {"title", "content"}:
        return None, error("title과 content만 포함한 JSON 객체가 필요합니다.", 400)
    for field, limit in (("title", 200), ("content", 10000)):
        value = data[field]
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
            return None, error(f"{field}: 공백을 제외한 1~{limit}자의 문자열이 필요합니다.", 400)
        data[field] = value.strip()
    return data, None


def csrf(request):
    if request.method != "GET":
        return method_not_allowed(["GET"])
    response = JsonResponse({"csrfToken": get_token(request)})
    response["Cache-Control"] = "no-store"
    return response


def health(request):
    if request.method != "GET":
        return method_not_allowed(["GET"])
    return JsonResponse({"status": "ok"})


def posts(request):
    if request.method == "GET":
        return JsonResponse({"posts": [serialize(post) for post in Post.objects.all()]})
    if request.method != "POST":
        return method_not_allowed(["GET", "POST"])
    data, failure = read_post(request)
    if failure is not None:
        return failure
    post = Post.objects.create(**data)
    response = JsonResponse(serialize(post), status=201)
    response["Location"] = f"/api/posts/{post.id}/"
    return response


def post_detail(request, post_id):
    if request.method not in ("GET", "PUT", "DELETE"):
        return method_not_allowed(["GET", "PUT", "DELETE"])
    try:
        post = Post.objects.get(pk=post_id)
    except Post.DoesNotExist:
        return not_found(request)
    if request.method == "GET":
        return JsonResponse(serialize(post))
    if request.method == "DELETE":
        post.delete()
        return HttpResponse(status=204)
    data, failure = read_post(request)
    if failure is not None:
        return failure
    post.title, post.content = data["title"], data["content"]
    post.save()
    return JsonResponse(serialize(post))


def csrf_failure(request, reason=""):
    return error("CSRF 검증 실패: 페이지를 새로고침한 뒤 다시 시도하세요.", 403)


def bad_request(request, exception=None):
    return error("잘못된 요청입니다.", 400)


def not_found(request, exception=None):
    return error("게시글 또는 경로를 찾을 수 없습니다.", 404)


def server_error(request):
    return error("서버 오류가 발생했습니다.", 500)
