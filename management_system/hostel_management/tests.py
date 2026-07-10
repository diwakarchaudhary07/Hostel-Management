from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class DashboardViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            email='admin@example.com',
            password='Test@12345',
            first_name='Admin',
            last_name='User',
        )

    def test_dashboard_view_requires_login_and_renders(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)

        self.client.login(username='admin@example.com', password='Test@12345')
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dashboard')
        self.assertContains(response, 'SU Logo')

    def test_login_page_renders(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sign in')

    def test_student_dashboard_shows_student_view(self):
        user = get_user_model().objects.create_user(
            email='student@example.com',
            password='Test@12345',
            first_name='Student',
            last_name='User',
            role='student',
            email_verified=True,
        )
        self.client.login(username='student@example.com', password='Test@12345')
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Student Dashboard')
