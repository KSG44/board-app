from django.test import Client, TestCase
from .models import Post


class PostApiTests(TestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.token = self.client.get('/api/csrf/').json()['csrfToken']

    def write(self, path, method, data=None):
        return getattr(self.client, method)(
            path, data=data, content_type='application/json', HTTP_X_CSRFTOKEN=self.token,
        )

    def test_crud(self):
        created = self.write('/api/posts/', 'post', {'title': '첫 글', 'content': '본문'})
        self.assertEqual(created.status_code, 201)
        path = created['Location']

        posts = self.client.get('/api/posts/').json()['posts']
        self.assertEqual([post['title'] for post in posts], ['첫 글'])
        self.assertEqual(self.client.get(path).json()['content'], '본문')

        updated = self.write(path, 'put', {'title': '수정', 'content': '새 내용'})
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(self.client.get(path).json()['title'], '수정')

        self.assertEqual(self.write(path, 'delete').status_code, 204)
        self.assertEqual(self.client.get(path).status_code, 404)

    def test_validation(self):
        for data in ({'title': '', 'content': '본문'}, {'title': '제목'}):
            with self.subTest(data=data):
                response = self.write('/api/posts/', 'post', data)
                self.assertEqual(response.status_code, 400)
        self.assertFalse(Post.objects.exists())

    def test_csrf_required_for_all_writes(self):
        post = Post.objects.create(title='제목', content='본문')
        for path, method in (('/api/posts/', 'post'), (f'/api/posts/{post.pk}/', 'put'),
                             (f'/api/posts/{post.pk}/', 'delete')):
            response = getattr(self.client, method)(path, data='{}', content_type='application/json')
            self.assertEqual(response.status_code, 403)
            self.assertIn('error', response.json())
        self.assertEqual(Post.objects.count(), 1)
