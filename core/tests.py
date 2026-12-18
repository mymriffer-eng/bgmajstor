from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Category, City, ProfessionalProfile


class CityDropdownOrderingTests(TestCase):
	def test_city_dropdowns_are_alphabetical_and_exclude_inactive_cities(self):
		City.objects.create(name='София', slug='sofia', order=-1)
		City.objects.create(name='Варна', slug='varna', order=10)
		City.objects.create(name='Бургас', slug='burgas', order=20)
		City.objects.create(name='Асеновград', slug='asenovgrad', is_active=False)

		for page in ('home', 'search'):
			with self.subTest(page=page):
				response = self.client.get(reverse(page))
				self.assertEqual(response.status_code, 200)
				self.assertEqual(
					list(response.context['cities'].values_list('name', flat=True)),
					['Бургас', 'Варна', 'София'],
				)
				content = response.content.decode()
				self.assertLess(content.index('value="burgas"'), content.index('value="varna"'))
				self.assertLess(content.index('value="varna"'), content.index('value="sofia"'))
				self.assertNotIn('value="asenovgrad"', content)


class ProfessionalProfileEditTests(TestCase):
	def setUp(self):
		self.user = User.objects.create_user(
			username='owner@example.com',
			email='owner@example.com',
			password='test-password',
		)
		self.category = Category.objects.create(
			name='Електричар',
			slug='elektrichar',
			meta_title='Електричар',
			meta_description='Професионални електро услуги.',
			h1_title='Електричар',
			description='Електро услуги.',
		)
		self.profile = ProfessionalProfile.objects.create(
			user=self.user,
			title='Електричар в София',
			slug='elektrichar-v-sofiya',
			description='Първоначално описание.',
			email='owner@example.com',
			city='София',
		)
		self.profile.categories.add(self.category)
		self.edit_url = reverse('edit_professional_profile', kwargs={'slug': self.profile.slug})

	def test_owner_can_edit_profile(self):
		self.client.login(username='owner@example.com', password='test-password')

		response = self.client.post(self.edit_url, {
			'title': 'Обновен електричар',
			'description': 'Обновено описание.',
			'categories': [self.category.id],
			'phone': '+359888123456',
			'email': 'owner@example.com',
			'website': '',
			'facebook': '',
			'city': 'София',
			'address': '',
		})

		self.assertRedirects(response, reverse('professional_profile', kwargs={'slug': self.profile.slug}))
		self.profile.refresh_from_db()
		self.assertEqual(self.profile.title, 'Обновен електричар')

	def test_other_user_cannot_edit_profile(self):
		other_user = User.objects.create_user('other@example.com', password='test-password')
		self.client.force_login(other_user)

		response = self.client.get(self.edit_url)

		self.assertEqual(response.status_code, 404)


class ProfessionalProfileDeleteTests(TestCase):
	def setUp(self):
		self.user = User.objects.create_user(
			username='owner-delete@example.com',
			email='owner-delete@example.com',
			password='test-password',
		)
		self.category = Category.objects.create(
			name='Маляр',
			slug='malyar',
			meta_title='Маляр',
			meta_description='Малярски услуги.',
			h1_title='Маляр',
			description='Малярски услуги.',
		)
		self.profile = ProfessionalProfile.objects.create(
			user=self.user,
			title='Маляр в Пловдив',
			slug='malyar-v-plovdiv',
			description='Описание.',
			email='owner-delete@example.com',
			city='Пловдив',
		)
		self.profile.categories.add(self.category)
		self.delete_url = reverse('delete_professional_profile', kwargs={'slug': self.profile.slug})

	def test_owner_can_delete_profile(self):
		self.client.login(username='owner-delete@example.com', password='test-password')

		response = self.client.post(self.delete_url)

		self.assertRedirects(response, reverse('home'))
		self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
		self.assertFalse(ProfessionalProfile.objects.filter(pk=self.profile.pk).exists())

	def test_other_user_cannot_delete_profile(self):
		other_user = User.objects.create_user('other-delete@example.com', password='test-password')
		self.client.force_login(other_user)

		response = self.client.post(self.delete_url)

		self.assertEqual(response.status_code, 404)
