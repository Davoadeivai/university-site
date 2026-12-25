"""مرکز هوش مصنوعی و نوآوری: محتوا، جایگاه در منو و صفحهٔ محصولات."""
from django.contrib.staticfiles import finders
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from core.models import ViceAchievement, VicePresidency
from core.vices import build


class AiViceTests(TestCase):
    def setUp(self):
        cache.clear()
        self.vice = VicePresidency.objects.get(vice_type='ai_innovation')
        self.url = reverse('core:ai_center')

    def test_content_is_seeded(self):
        kinds = list(self.vice.units.values_list('kind', flat=True))
        self.assertEqual(
            [kinds.count(k) for k in ('group', 'lab', 'program', 'core')],
            [12, 6, 3, 4])
        self.assertEqual(self.vice.projects.count(), 10)

    def test_page_shows_everything(self):
        html = self.client.get(self.url).content.decode()
        for unit in self.vice.units.all():
            self.assertIn(unit.name, html)
        for product in self.vice.projects.all():
            self.assertIn(product.get_absolute_url(), html)
        self.assertIn('<h1>مرکز هوش مصنوعی و نوآوری</h1>', html)
        self.assertNotIn('معاونت هوش مصنوعی', html)

    def test_every_product_page_opens_and_has_its_image(self):
        for product in self.vice.projects.all():
            with self.subTest(product=product.slug):
                self.assertTrue(finders.find(product.default_image))
                page = self.client.get(product.get_absolute_url())
                self.assertContains(page, product.title)
                self.assertContains(page, product.image_url)

    def test_it_sits_among_the_vices_not_the_presidency(self):
        row = build()[-1]
        self.assertEqual((row['label'], row['url']),
                         ('مرکز هوش مصنوعی و نوآوری', self.url))
        html = self.client.get(reverse('core:home')).content.decode()
        start = html.index('href="%s"' % reverse('core:presidency_office'))
        vices = html.index('nav-dd-vices')
        self.assertNotIn(self.url, html[start:vices])
        self.assertIn(self.url, html[vices:])

    def test_old_vice_links_redirect(self):
        self.assertRedirects(
            self.client.get(reverse('core:vice_detail', args=['ai_innovation'])),
            self.url, status_code=301)
        product = self.vice.projects.first()
        self.assertRedirects(
            self.client.get(reverse('core:vice_product',
                                    args=['ai_innovation', product.slug])),
            product.get_absolute_url(), status_code=301)

    def test_its_head_is_not_listed_as_a_deputy(self):
        VicePresidency.objects.filter(pk=self.vice.pk).update(full_name='دکتر تست')
        page = self.client.get(reverse('core:presidency'))
        self.assertNotIn(self.vice, page.context['deputies'])

    def test_head_photo_and_biography_are_on_the_page(self):
        page = self.client.get(self.url)
        for text in ('دکتر محمد عنبری', 'رئیس مرکز هوش مصنوعی و نوآوری',
                     'بیوگرافی', 'dr-anbari.webp'):
            self.assertContains(page, text)
        self.assertTrue(finders.find(self.vice.default_photo))
        self.assertContains(self.client.get(reverse('core:vices_list')),
                            'dr-anbari.webp')

    def test_nameless_deputy_is_not_listed_as_a_person(self):
        VicePresidency.objects.filter(pk=self.vice.pk).update(full_name='')
        page = self.client.get(reverse('core:presidency'))
        self.assertNotIn(self.vice, page.context['deputies'])

    def test_hidden_or_unknown_product_is_404(self):
        product = self.vice.projects.first()
        ViceAchievement.objects.filter(pk=product.pk).update(is_active=False)
        self.assertEqual(
            self.client.get(product.get_absolute_url()).status_code, 404)
        self.assertEqual(self.client.get(self.url + 'nope/').status_code, 404)


class AiCenterAdminTests(TestCase):
    """در پنل فرم‌های خودش را دارد."""

    def setUp(self):
        from django.contrib.auth.models import User
        self.client.force_login(
            User.objects.create_superuser('root', 'r@x.ir', 'x'))
        self.center = VicePresidency.objects.get(vice_type='ai_innovation')
        self.product = self.center.projects.get(slug='ecomind')

    def _get(self, name, *args):
        return self.client.get(reverse('admin:core_' + name, args=args))

    def test_vice_lists_no_longer_carry_it(self):
        for name in ('vicepresidency', 'viceunit', 'viceachievement'):
            with self.subTest(name=name):
                page = self._get(name + '_changelist')
                self.assertEqual(page.context['cl'].queryset.count(), 0)
        self.assertNotContains(self._get('vicepresidency_add'),
                               'value="ai_innovation"')

    def test_everything_is_in_its_own_section(self):
        page = self.client.get(
            reverse('admin:core_aicenter_changelist'), follow=True)
        self.assertContains(page, 'نام رئیس مرکز')
        self.assertEqual(
            self._get('aicenterunit_changelist').context['cl'].queryset.count(), 25)
        self.assertEqual(
            self._get('aicenterproduct_changelist').context['cl'].queryset.count(), 10)
        self.assertContains(
            self._get('aicenterproduct_change', self.product.pk), 'اکومایند')

    def test_a_new_product_lands_on_the_page(self):
        response = self.client.post(
            reverse('admin:core_aicenterproduct_add'),
            {'title': 'محصول تازه', 'slug': 'taze', 'order': 20,
             'is_active': 'on'})
        self.assertEqual(response.status_code, 302)
        self.assertContains(self.client.get(reverse('core:ai_center')),
                            'محصول تازه')

    def test_dashboard_files_it_under_the_vices(self):
        from core.templatetags.admin_dashboard import _section_for
        for key in ('aicenter', 'aicenterunit', 'aicenterproduct'):
            self.assertEqual(_section_for(key), 'معاونت‌ها')

    def test_presidency_pages_mention_it_only_in_the_menu(self):
        link = 'href="%s"' % reverse('core:ai_center')
        for name in ('core:presidency', 'core:presidency_office'):
            html = self.client.get(reverse(name)).content.decode()
            self.assertEqual(html.count(link), 1)
