from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.utils.text import slugify
from core.imaging import ShrinkImagesMixin


class Category(models.Model):
    CATEGORY_CHOICES = [
        ('academic', 'آموزشی'),
        ('research', 'پژوهشی'),
        ('cultural', 'فرهنگی'),
        ('administrative', 'اداری'),
        ('competitions', 'مسابقات'),
        ('conferences', 'همایش‌ها'),
        ('announcement', 'اطلاعیه'),
    ]
    name = models.CharField(_('نام دسته'), max_length=100)
    slug = models.SlugField(unique=True, allow_unicode=True)
    category_type = models.CharField(_('نوع'), max_length=30, choices=CATEGORY_CHOICES, default='academic')
    icon = models.CharField(_('آیکون'), max_length=100, default='fas fa-newspaper')
    color = models.CharField(_('رنگ'), max_length=20, default='primary')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = _('دسته‌بندی')
        verbose_name_plural = _('دسته‌بندی‌ها')
        ordering = ['order']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('news:list') + f'?category={self.slug}'


class News(ShrinkImagesMixin, models.Model):
    shrink_images = {'image': 1600}

    TYPE_CHOICES = [
        ('news', 'خبر'),
        ('announcement', 'اطلاعیه'),
        ('event', 'رویداد'),
    ]
    title = models.CharField(_('عنوان'), max_length=300)
    slug = models.SlugField(unique=True, allow_unicode=True, blank=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True,
                                  verbose_name=_('دسته‌بندی'), related_name='news')
    news_type = models.CharField(_('نوع'), max_length=20, choices=TYPE_CHOICES, default='news')
    summary = models.TextField(_('خلاصه'), max_length=500)
    content = models.TextField(_('محتوا'))
    image = models.ImageField(_('تصویر'), upload_to='news/', blank=True, null=True)
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name=_('نویسنده'))
    is_featured = models.BooleanField(_('خبر برجسته'), default=False)
    is_published = models.BooleanField(_('منتشرشده'), default=True)
    views_count = models.PositiveIntegerField(_('تعداد بازدید'), default=0)
    published_at = models.DateTimeField(_('تاریخ انتشار'), auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('خبر')
        verbose_name_plural = _('اخبار')
        ordering = ['-published_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title, allow_unicode=True)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('news:detail', args=[self.slug])


def _unique_slug(model, instance, base: str, field: str = 'slug') -> str:
    """اسلاگ یکتا؛ اگر تکراری بود ‎-۲‎، ‎-۳‎ … پشتش می‌آید."""
    base = (slugify(base, allow_unicode=True) or 'album')[:200]
    slug, n = base, 2
    qs = model.objects.exclude(pk=instance.pk)
    while qs.filter(**{field: slug}).exists():
        slug = f'{base}-{n}'
        n += 1
    return slug


class GalleryCategory(models.Model):
    """دستهٔ آلبوم‌ها — مثلاً «مراسم رسمی»، «فرهنگی»، «ورزشی»."""

    name = models.CharField(_('نام دسته'), max_length=100)
    slug = models.SlugField(_('نامک'), unique=True, allow_unicode=True, blank=True,
                            help_text=_('خالی بماند، از روی نام ساخته می‌شود.'))
    icon = models.CharField(_('آیکون'), max_length=60, default='fas fa-folder',
                            help_text=_('کلاس Font Awesome، مثلاً fas fa-graduation-cap'))
    description = models.CharField(_('توضیح کوتاه'), max_length=250, blank=True)
    order = models.PositiveIntegerField(_('ترتیب'), default=0)

    class Meta:
        verbose_name = _('دستهٔ گالری')
        verbose_name_plural = _('دسته‌های گالری')
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _unique_slug(GalleryCategory, self, self.name)
        super().save(*args, **kwargs)


class GalleryAlbum(models.Model):
    """یک مراسم یا رویداد؛ پوشه‌ای که عکس‌های همان مراسم در آن جمع‌اند."""

    title = models.CharField(_('عنوان مراسم / آلبوم'), max_length=200)
    slug = models.SlugField(_('نامک'), max_length=220, unique=True, allow_unicode=True,
                            blank=True, help_text=_('خالی بماند، از روی عنوان ساخته می‌شود.'))
    category = models.ForeignKey(GalleryCategory, on_delete=models.SET_NULL, null=True,
                                 blank=True, related_name='albums',
                                 verbose_name=_('دسته'))
    description = models.TextField(_('شرح مراسم'), blank=True)
    event_date = models.DateField(_('تاریخ برگزاری'), null=True, blank=True)
    location = models.CharField(_('محل برگزاری'), max_length=200, blank=True)
    cover = models.ForeignKey('Gallery', on_delete=models.SET_NULL, null=True, blank=True,
                              related_name='+', verbose_name=_('عکس جلد'),
                              help_text=_('اگر خالی بماند، اولین عکس آلبوم جلد می‌شود.'))
    news = models.ForeignKey(News, on_delete=models.SET_NULL, null=True, blank=True,
                             related_name='albums', verbose_name=_('خبر مرتبط'),
                             help_text=_('خبر همین مراسم؛ در صفحهٔ آلبوم و خبر به هم لینک می‌شوند.'))
    is_featured = models.BooleanField(_('آلبوم ویژه'), default=False,
                                      help_text=_('در بالای صفحهٔ گالری بزرگ نمایش داده می‌شود.'))
    is_active = models.BooleanField(_('نمایش در سایت'), default=True)
    order = models.PositiveIntegerField(_('ترتیب'), default=0,
                                        help_text=_('عدد کوچک‌تر جلوتر؛ هم‌ترتیب‌ها بر اساس تاریخ.'))
    views_count = models.PositiveIntegerField(_('بازدید'), default=0, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _('آلبوم / مراسم')
        verbose_name_plural = _('آلبوم‌ها و مراسم‌ها')
        ordering = ['order', '-event_date', '-created_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _unique_slug(GalleryAlbum, self, self.title)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('core:gallery_album', args=[self.slug])

    def public_photos(self):
        return self.photos.filter(is_active=True, media_type='image').exclude(image='').order_by('order', 'created_at')

    @property
    def cover_photo(self):
        """عکس جلد انتخابی، وگرنه اولین عکس فعال."""
        if self.cover_id and self.cover and self.cover.image and self.cover.is_active:
            return self.cover
        return self.public_photos().first()


class Gallery(ShrinkImagesMixin, models.Model):
    shrink_images = {'image': 1600}

    MEDIA_TYPES = [('image', 'تصویر'), ('video', 'ویدئو')]
    album = models.ForeignKey(GalleryAlbum, on_delete=models.SET_NULL, null=True, blank=True,
                              related_name='photos', verbose_name=_('آلبوم / مراسم'),
                              help_text=_('عکس بدون آلبوم در بخش «سایر تصاویر» گالری می‌آید.'))
    title = models.CharField(_('عنوان'), max_length=200, blank=True)
    media_type = models.CharField(_('نوع'), max_length=10, choices=MEDIA_TYPES, default='image')
    image = models.ImageField(_('تصویر'), upload_to='gallery/', blank=True, null=True)
    video_url = models.URLField(_('لینک ویدئو'), blank=True)
    description = models.TextField(_('توضیحات'), blank=True)
    photographer = models.CharField(_('عکاس'), max_length=120, blank=True)
    order = models.PositiveIntegerField(_('ترتیب'), default=0)
    is_active = models.BooleanField(_('فعال'), default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('تصویر گالری')
        verbose_name_plural = _('تصاویر گالری')
        ordering = ['-created_at']

    def __str__(self):
        return self.title or (self.album.title if self.album_id else '') or f'تصویر #{self.pk}'

    @property
    def caption(self):
        return self.title or (self.album.title if self.album_id else '')
