"""گالری: آلبوم‌های مراسم، بارگذاری یک‌جا، انتقال عکس‌ها و صفحهٔ عمومی."""
import datetime
import io
import shutil
import tempfile

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from news.models import Gallery, GalleryAlbum, GalleryCategory

TMP_MEDIA = tempfile.mkdtemp()


def jpeg(name='p.jpg', color=(120, 30, 40)):
    from PIL import Image
    buf = io.BytesIO()
    Image.new('RGB', (40, 30), color).save(buf, 'JPEG')
    return SimpleUploadedFile(name, buf.getvalue(), content_type='image/jpeg')


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class GalleryAlbumTests(TestCase):

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def setUp(self):
        cache.clear()
        self.cat = GalleryCategory.objects.create(name='مراسم رسمی')
        self.album = GalleryAlbum.objects.create(
            title='جشن فارغ‌التحصیلی', category=self.cat,
            event_date=datetime.date(2025, 6, 10), location='سالن اجتماعات')
        self.p1 = Gallery.objects.create(album=self.album, image=jpeg(), order=10)
        self.p2 = Gallery.objects.create(album=self.album, image=jpeg(), order=20,
                                         title='اهدای لوح')
        self.loose = Gallery.objects.create(image=jpeg(), title='نمای پردیس')

    def test_slugs_are_persian_and_unique(self):
        twin = GalleryAlbum.objects.create(title='جشن فارغ‌التحصیلی')
        self.assertNotEqual(twin.slug, self.album.slug)
        self.assertTrue(twin.slug.startswith(self.album.slug))

    def test_cover_falls_back_to_first_photo(self):
        self.assertEqual(self.album.cover_photo, self.p1)
        self.album.cover = self.p2
        self.album.save()
        self.assertEqual(self.album.cover_photo, self.p2)

    def test_gallery_page_lists_albums_and_loose_photos(self):
        html = self.client.get(reverse('core:gallery')).content.decode()
        self.assertIn('جشن فارغ‌التحصیلی', html)
        self.assertIn(self.album.get_absolute_url(), html)
        self.assertIn('نمای پردیس', html)
        self.assertIn('مراسم رسمی', html)

    def test_category_filter(self):
        other = GalleryAlbum.objects.create(title='مسابقهٔ فوتسال')
        Gallery.objects.create(album=other, image=jpeg())
        html = self.client.get(reverse('core:gallery'), {'cat': self.cat.slug}).content.decode()
        self.assertIn('جشن فارغ‌التحصیلی', html)
        self.assertNotIn('مسابقهٔ فوتسال', html)

    def test_empty_albums_are_hidden(self):
        GalleryAlbum.objects.create(title='آلبوم خالی')
        html = self.client.get(reverse('core:gallery')).content.decode()
        self.assertNotIn('آلبوم خالی', html)

    def test_album_page_shows_photos_in_order_and_counts_views(self):
        url = self.album.get_absolute_url()
        res = self.client.get(url)
        self.assertEqual(res.status_code, 200)
        html = res.content.decode()
        self.assertLess(html.index('data-src="' + self.p1.image.url), html.index('data-src="' + self.p2.image.url))
        self.assertIn('data-gallery', html)
        self.album.refresh_from_db()
        self.assertEqual(self.album.views_count, 1)

    def test_hidden_album_is_404(self):
        self.album.is_active = False
        self.album.save()
        self.assertEqual(self.client.get(self.album.get_absolute_url()).status_code, 404)


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class GalleryAdminTests(TestCase):

    def setUp(self):
        self.admin = User.objects.create_superuser('boss', 'b@example.com', 'pw')
        self.client.force_login(self.admin)

    def test_bulk_upload_creates_album_photos_and_cover(self):
        res = self.client.post(reverse('admin:news_galleryalbum_add'), {
            'title': 'روز دانشجو',
            'slug': '',
            'order': 0,
            'is_active': 'on',
            'bulk_images': [jpeg('a.jpg'), jpeg('b.jpg'), jpeg('c.jpg')],
            'bulk_photographer': 'روابط عمومی',
            'photos-TOTAL_FORMS': 0, 'photos-INITIAL_FORMS': 0,
            'photos-MIN_NUM_FORMS': 0, 'photos-MAX_NUM_FORMS': 1000,
        })
        self.assertEqual(res.status_code, 302, res.content[:2000])
        album = GalleryAlbum.objects.get(title='روز دانشجو')
        self.assertEqual(album.photos.count(), 3)
        self.assertTrue(all(p.photographer == 'روابط عمومی' for p in album.photos.all()))
        self.assertIsNotNone(album.cover)

    def test_move_photos_to_album_action(self):
        album = GalleryAlbum.objects.create(title='همایش ملی')
        photos = [Gallery.objects.create(image=jpeg()) for _ in range(2)]
        url = reverse('admin:news_gallery_changelist')
        ids = [p.pk for p in photos]
        page = self.client.post(url, {'action': 'move_to_album', '_selected_action': ids})
        self.assertContains(page, 'آلبوم مقصد')
        self.client.post(url, {'action': 'move_to_album', '_selected_action': ids,
                               'apply': '1', 'album': album.pk})
        self.assertEqual(album.photos.count(), 2)
        album.refresh_from_db()
        self.assertIsNotNone(album.cover)

    def test_album_change_page_renders(self):
        album = GalleryAlbum.objects.create(title='افتتاحیه')
        Gallery.objects.create(album=album, image=jpeg())
        res = self.client.get(reverse('admin:news_galleryalbum_change', args=[album.pk]))
        self.assertContains(res, 'admin_gallery.js')
        self.assertContains(res, 'gallery-bulk-input')
