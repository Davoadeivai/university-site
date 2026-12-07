from django import forms
from django.contrib import admin, messages
from django.db import transaction
from django.db.models import Count, Max
from django.shortcuts import render
from django.utils.html import format_html

from core.admin_jalali import JalaliAdminMixin
from .models import News, Category, Gallery, GalleryAlbum, GalleryCategory


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'category_type', 'order']
    list_editable = ['order']
    list_filter = ['category_type']
    search_fields = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}


@admin.register(News)
class NewsAdmin(JalaliAdminMixin, admin.ModelAdmin):
    list_display = ['title', 'news_type', 'category', 'is_featured', 'is_published', 'views_count', 'published_jalali']
    list_filter = ['news_type', 'category', 'is_featured', 'is_published']
    list_editable = ['is_featured', 'is_published']
    search_fields = ['title', 'summary', 'content']
    list_select_related = ('category', 'author')
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ['views_count']


# ─── گالری ─────────────────────────────────────────────────────────

class MultipleImageInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.ImageField):
    """چند عکس در یک انتخاب؛ هر کدام جداگانه اعتبارسنجی می‌شود."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault('widget', MultipleImageInput(attrs={
            'multiple': True, 'accept': 'image/*', 'class': 'gallery-bulk-input'}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single = super().clean
        if isinstance(data, (list, tuple)):
            return [single(d, initial) for d in data if d]
        return [single(data, initial)] if data else []


def _thumb(photo, size=64):
    if not photo or not photo.image:
        return format_html('<span style="color:#999">—</span>')
    return format_html(
        '<img src="{}" alt="" loading="lazy" style="width:{}px;height:{}px;'
        'object-fit:cover;border-radius:8px;box-shadow:0 1px 4px rgba(0,0,0,.15)">',
        photo.image.url, size, size)


def add_photos_to_album(album, files, photographer=''):
    """عکس‌های آپلودی را به آلبوم اضافه می‌کند؛ ترتیبشان پشت آخرین عکس."""
    last = album.photos.aggregate(m=Max('order'))['m'] or 0
    created = []
    for i, f in enumerate(files, start=1):
        created.append(Gallery.objects.create(
            album=album, image=f, media_type='image',
            photographer=photographer, order=last + i * 10))
    if created and not album.cover_id:
        album.cover = created[0]
        album.save(update_fields=['cover'])
    return created


@admin.register(GalleryCategory)
class GalleryCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'icon_preview', 'albums_total', 'order']
    list_editable = ['order']
    search_fields = ['name']
    prepopulated_fields = {'slug': ('name',)}

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_albums=Count('albums'))

    @admin.display(description='آیکون')
    def icon_preview(self, obj):
        return format_html('<i class="{}"></i>', obj.icon)

    @admin.display(description='تعداد آلبوم', ordering='_albums')
    def albums_total(self, obj):
        return obj._albums


class GalleryAlbumForm(forms.ModelForm):
    bulk_images = MultipleImageField(
        label='افزودن یک‌جای عکس‌ها', required=False,
        help_text='می‌توانید ده‌ها عکس را یک‌جا انتخاب یا اینجا بکشید و رها کنید؛ '
                  'بعد از ذخیره به همین آلبوم اضافه می‌شوند و خودکار کوچک و بهینه می‌شوند.')
    bulk_photographer = forms.CharField(
        label='عکاس این دسته از عکس‌ها', required=False, max_length=120)

    class Meta:
        model = GalleryAlbum
        fields = '__all__'


class GalleryPhotoInline(admin.TabularInline):
    model = Gallery
    fk_name = 'album'
    fields = ['preview', 'image', 'title', 'photographer', 'order', 'is_active']
    readonly_fields = ['preview']
    extra = 0
    ordering = ['order', 'created_at']
    classes = ['gallery-sortable']
    verbose_name = 'عکس'
    verbose_name_plural = 'عکس‌های این مراسم (برای جابه‌جایی، ردیف‌ها را بکشید)'

    @admin.display(description='پیش‌نمایش')
    def preview(self, obj):
        return _thumb(obj, 72)


@admin.register(GalleryAlbum)
class GalleryAlbumAdmin(JalaliAdminMixin, admin.ModelAdmin):
    form = GalleryAlbumForm
    inlines = [GalleryPhotoInline]
    list_display = ['cover_preview', 'title', 'category', 'event_jalali', 'photos_total',
                    'views_count', 'is_featured', 'is_active', 'order']
    list_display_links = ['cover_preview', 'title']
    list_editable = ['is_featured', 'is_active', 'order']
    list_filter = ['category', 'is_active', 'is_featured']
    search_fields = ['title', 'description', 'location']
    list_select_related = ['category', 'cover']
    autocomplete_fields = ['news']
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ['views_count', 'public_link']
    actions = ['make_active', 'make_inactive', 'make_featured']
    fieldsets = [
        ('مشخصات مراسم', {'fields': ['title', 'slug', 'category', 'event_date', 'location',
                                      'description', 'news']}),
        ('افزودن عکس', {'fields': ['bulk_images', 'bulk_photographer'],
                        'description': 'عکس‌های مراسم را یک‌جا بارگذاری کنید.'}),
        ('نمایش', {'fields': ['cover', 'is_featured', 'is_active', 'order',
                              'views_count', 'public_link']}),
    ]

    class Media:
        css = {'all': ['css/admin_gallery.css']}
        js = ['js/admin_gallery.js']

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_photos=Count('photos'))

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'cover':
            # فقط عکس‌های همین آلبوم می‌توانند جلدش باشند
            match = getattr(request, 'resolver_match', None)
            album_id = match.kwargs.get('object_id') if match else None
            kwargs['queryset'] = (
                Gallery.objects.filter(album_id=album_id).order_by('order', 'created_at')
                if album_id else Gallery.objects.none())
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        files = form.cleaned_data.get('bulk_images') or []
        if files:
            with transaction.atomic():
                created = add_photos_to_album(
                    form.instance, files, form.cleaned_data.get('bulk_photographer', ''))
            self.message_user(request, f'{len(created)} عکس به «{form.instance}» اضافه شد.',
                              messages.SUCCESS)

    @admin.display(description='جلد')
    def cover_preview(self, obj):
        return _thumb(obj.cover_photo, 56)

    @admin.display(description='تاریخ مراسم', ordering='event_date')
    def event_jalali(self, obj):
        from core.jalali import format_jalali_date
        return format_jalali_date(obj.event_date, 'short') or '—'

    @admin.display(description='عکس‌ها', ordering='_photos')
    def photos_total(self, obj):
        return obj._photos

    @admin.display(description='نشانی در سایت')
    def public_link(self, obj):
        if not obj.pk:
            return '—'
        return format_html('<a href="{0}" target="_blank" rel="noopener">{0}</a>',
                           obj.get_absolute_url())

    @admin.action(description='نمایش آلبوم‌های انتخابی در سایت')
    def make_active(self, request, queryset):
        self.message_user(request, f'{queryset.update(is_active=True)} آلبوم فعال شد.')

    @admin.action(description='پنهان‌کردن آلبوم‌های انتخابی')
    def make_inactive(self, request, queryset):
        self.message_user(request, f'{queryset.update(is_active=False)} آلبوم پنهان شد.')

    @admin.action(description='ویژه‌کردن آلبوم‌های انتخابی')
    def make_featured(self, request, queryset):
        self.message_user(request, f'{queryset.update(is_featured=True)} آلبوم ویژه شد.')


class MoveToAlbumForm(forms.Form):
    album = forms.ModelChoiceField(
        GalleryAlbum.objects.all(), required=False, label='آلبوم مقصد',
        empty_label='— بدون آلبوم (سایر تصاویر) —')


@admin.register(Gallery)
class GalleryAdmin(JalaliAdminMixin, admin.ModelAdmin):
    list_display = ['thumb', 'display_title', 'album', 'media_type', 'order', 'is_active',
                    'created_jalali']
    list_display_links = ['thumb', 'display_title']
    list_filter = ['album', 'album__category', 'media_type', 'is_active',
                   ('album', admin.EmptyFieldListFilter)]
    list_editable = ['album', 'order', 'is_active']
    list_select_related = ['album']
    search_fields = ['title', 'description', 'album__title', 'photographer']
    actions = ['move_to_album', 'remove_from_album', 'set_as_cover', 'make_inactive']
    fields = ['album', 'image', 'title', 'description', 'photographer', 'media_type',
              'video_url', 'order', 'is_active']

    @admin.display(description='تصویر')
    def thumb(self, obj):
        return _thumb(obj, 56)

    @admin.display(description='عنوان', ordering='title')
    def display_title(self, obj):
        return str(obj)

    @admin.action(description='انتقال به آلبوم / مراسم …')
    def move_to_album(self, request, queryset):
        if 'apply' in request.POST:
            form = MoveToAlbumForm(request.POST)
            if form.is_valid():
                album = form.cleaned_data['album']
                last = (album.photos.aggregate(m=Max('order'))['m'] or 0) if album else 0
                with transaction.atomic():
                    for i, photo in enumerate(queryset.order_by('order', 'created_at'), 1):
                        photo.album = album
                        photo.order = last + i * 10
                        photo.save(update_fields=['album', 'order'])
                    if album and not album.cover_id:
                        album.cover = album.photos.order_by('order').first()
                        album.save(update_fields=['cover'])
                target = f'«{album}»' if album else '«سایر تصاویر»'
                self.message_user(request, f'{queryset.count()} عکس به {target} منتقل شد.',
                                  messages.SUCCESS)
                return None
        else:
            form = MoveToAlbumForm()
        return render(request, 'admin/news/gallery/move_to_album.html', {
            **self.admin_site.each_context(request),
            'title': 'انتقال عکس‌ها به آلبوم',
            'opts': self.model._meta,
            'form': form,
            'photos': queryset,
            'action_checkbox_name': admin.helpers.ACTION_CHECKBOX_NAME,
        })

    @admin.action(description='بیرون آوردن از آلبوم')
    def remove_from_album(self, request, queryset):
        GalleryAlbum.objects.filter(cover__in=queryset).update(cover=None)
        n = queryset.update(album=None)
        self.message_user(request, f'{n} عکس از آلبومش خارج شد.')

    @admin.action(description='جلد آلبوم خودش شود')
    def set_as_cover(self, request, queryset):
        done = 0
        for photo in queryset.filter(album__isnull=False).select_related('album'):
            GalleryAlbum.objects.filter(pk=photo.album_id).update(cover=photo)
            done += 1
        self.message_user(request, f'{done} عکس جلد آلبومشان شدند.' if done
                          else 'عکس انتخابی در هیچ آلبومی نیست.', messages.INFO)

    @admin.action(description='غیرفعال‌کردن عکس‌های انتخابی')
    def make_inactive(self, request, queryset):
        self.message_user(request, f'{queryset.update(is_active=False)} عکس غیرفعال شد.')
