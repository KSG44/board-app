"""Run CRUD through NGINX or a locally running API, using only Python stdlib."""
import http.cookiejar
import json
import sys
import urllib.error
import urllib.request

base_url = (sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8080').rstrip('/')
client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
token = ''


def request(path, method='GET', data=None, expected=200):
    headers = {}
    if method != 'GET':
        headers['X-CSRFToken'] = token
    if data is not None:
        headers['Content-Type'] = 'application/json'
    req = urllib.request.Request(base_url + path,
                                 data=None if data is None else json.dumps(data).encode(),
                                 headers=headers, method=method)
    try:
        response = client.open(req, timeout=10)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        body = response.read()
        assert response.status == expected, (method, path, response.status, body)
        return json.loads(body) if body else None


def main():
    global token
    token = request('/api/csrf/')['csrfToken']
    assert request('/api/health/')['status'] == 'ok'
    post = request('/api/posts/', 'POST', {'title': 'CRUD 테스트', 'content': '한글 본문'}, 201)
    path = f"/api/posts/{post['id']}/"
    try:
        assert any(item['id'] == post['id'] for item in request('/api/posts/')['posts'])
        assert request(path)['content'] == '한글 본문'
        request(path, 'PUT', {'title': '수정한 제목', 'content': '수정한 본문'})
        assert request(path)['title'] == '수정한 제목'
    finally:
        request(path, 'DELETE', expected=204)
    request(path, expected=404)
    print('PASS: 목록 → 작성 → 상세 → 수정 → 삭제 → 404 (CSRF 포함)')


if __name__ == '__main__':
    main()
