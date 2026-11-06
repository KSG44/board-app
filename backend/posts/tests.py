import json
from django.test import Client, TestCase, override_settings
from .models import Post


class PostApiTests(TestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.token = self.client.get('/api/csrf/').json()['csrfToken']

    def write(self, path, method='post', data=None, **kwargs):
        return getattr(self.client, method)(
            path, data=json.dumps(data),
            content_type='application/json', HTTP_X_CSRFTOKEN=self.token, **kwargs,
        )

    def test_crud(self):
        self.assertEqual(self.client.get('/api/posts/').json(), {'posts': []})
        created = self.write('/api/posts/', data={'title': ' 첫 글 ', 'content': ' 본문\n둘째 줄 '})
        self.assertEqual(created.status_code, 201)
        path = created['Location']
        self.assertEqual(created.json()['title'], '첫 글')
        self.assertEqual(self.client.get(path).json()['content'], '본문\n둘째 줄')
        self.assertEqual(len(self.client.get('/api/posts/').json()['posts']), 1)
        updated = self.write(path, 'put', {'title': '수정', 'content': '새 내용'})
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(self.client.get(path).json()['title'], '수정')
        self.assertGreaterEqual(updated.json()['updated_at'], created.json()['updated_at'])
        deleted = self.write(path, 'delete')
        self.assertEqual(deleted.status_code, 204)
        self.assertEqual(deleted.content, b'')
        self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(Post.objects.count(), 0)

    def test_validation(self):
        invalid = [None, [], 'text', {}, {'title': 'a'},
                   {'title': 1, 'content': 'b'}, {'title': 'a', 'content': None},
                   {'title': '  ', 'content': 'b'}, {'title': 'a', 'content': '\n '},
                   {'title': 'a' * 201, 'content': 'b'},
                   {'title': 'a', 'content': 'b' * 10001},
                   {'title': 'a', 'content': 'b', 'id': 99}]
        for body in invalid:
            with self.subTest(body_type=type(body).__name__):
                response = self.write('/api/posts/', data=body)
                self.assertEqual(response.status_code, 400)
                self.assertIn('error', response.json())
        self.assertEqual(Post.objects.count(), 0)

    def test_invalid_json_and_content_type(self):
        for body in ('{', b'\xff'):
            response = self.client.post('/api/posts/', data=body, content_type='application/json',
                                        HTTP_X_CSRFTOKEN=self.token)
            self.assertEqual(response.status_code, 400)
        response = self.client.post('/api/posts/', data='title=a', content_type='text/plain',
                                    HTTP_X_CSRFTOKEN=self.token)
        self.assertEqual(response.status_code, 415)

    @override_settings(DATA_UPLOAD_MAX_MEMORY_SIZE=20)
    def test_body_limit(self):
        response = self.write('/api/posts/', data={'title': 'x' * 21, 'content': 'y'})
        self.assertEqual(response.status_code, 413)

    def test_invalid_update_preserves_data(self):
        post = Post.objects.create(title='원본', content='본문')
        response = self.write(f'/api/posts/{post.pk}/', 'put', {'title': '', 'content': '변경'})
        self.assertEqual(response.status_code, 400)
        post.refresh_from_db()
        self.assertEqual((post.title, post.content), ('원본', '본문'))

    def test_missing_post(self):
        for method in ('get', 'put', 'delete'):
            response = self.client.get('/api/posts/999/') if method == 'get' else self.write('/api/posts/999/', method)
            self.assertEqual(response.status_code, 404)
            self.assertIn('error', response.json())

    def test_csrf_required_for_all_writes(self):
        post = Post.objects.create(title='제목', content='본문')
        for path, method in (('/api/posts/', 'post'), (f'/api/posts/{post.pk}/', 'put'),
                             (f'/api/posts/{post.pk}/', 'delete')):
            response = getattr(self.client, method)(path, data='{}', content_type='application/json')
            self.assertEqual(response.status_code, 403)
            self.assertIn('error', response.json())
        self.assertEqual(Post.objects.count(), 1)

    def test_cross_origin_write_rejected(self):
        response = self.write('/api/posts/', data={'title': 'a', 'content': 'b'},
                              HTTP_ORIGIN='https://untrusted.example')
        self.assertEqual(response.status_code, 403)

    def test_methods(self):
        for path, method in (('/api/posts/', 'delete'), ('/api/posts/1/', 'post'),
                             ('/api/csrf/', 'post'), ('/api/health/', 'post')):
            response = self.write(path, method)
            self.assertEqual(response.status_code, 405)
            self.assertIn('Allow', response)

    def test_newest_first_and_unicode(self):
        first = Post.objects.create(title='이전 글', content='본문')
        second = Post.objects.create(title='<script>alert(1)</script>', content='한글 😀')
        posts = self.client.get('/api/posts/').json()['posts']
        self.assertEqual([post['id'] for post in posts], [second.pk, first.pk])
        self.assertEqual(posts[0]['content'], '한글 😀')

    def test_health_and_unknown_route(self):
        self.assertEqual(self.client.get('/api/health/').json(), {'status': 'ok'})
        response = self.client.get('/api/unknown/')
        self.assertEqual(response.status_code, 404)
        self.assertIn('error', response.json())
