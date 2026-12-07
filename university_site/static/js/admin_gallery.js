/* صفحهٔ آلبوم در ادمین
 * ۱. ناحیهٔ کشیدن‌ورهاکردن برای بارگذاری یک‌جای عکس‌ها، با پیش‌نمایش و حذف تکی
 * ۲. مرتب‌سازی عکس‌های آلبوم با کشیدن ردیف‌ها؛ فیلد «ترتیب» خودکار پر می‌شود
 */
(function () {
    'use strict';

    function setupDrop(input) {
        var zone = document.createElement('label');
        zone.className = 'gallery-drop';
        zone.innerHTML = '<i class="fas fa-cloud-upload-alt"></i>' +
            '<strong>عکس‌ها را اینجا رها کنید</strong><br>' +
            '<small>یا کلیک کنید و چند عکس را با هم انتخاب کنید</small>';
        var previews = document.createElement('div');
        previews.className = 'gallery-drop-previews';
        var count = document.createElement('div');
        count.className = 'gallery-drop-count';

        input.parentNode.insertBefore(zone, input);
        zone.appendChild(input);
        zone.after(previews);
        previews.after(count);

        var files = [];

        function sync() {
            var dt = new DataTransfer();
            files.forEach(function (f) { dt.items.add(f); });
            input.files = dt.files;
            previews.innerHTML = '';
            files.forEach(function (f, i) {
                var fig = document.createElement('figure');
                var img = document.createElement('img');
                img.alt = f.name;
                img.src = URL.createObjectURL(f);
                img.onload = function () { URL.revokeObjectURL(img.src); };
                var btn = document.createElement('button');
                btn.type = 'button';
                btn.title = 'حذف از فهرست';
                btn.textContent = '×';
                btn.addEventListener('click', function () { files.splice(i, 1); sync(); });
                fig.appendChild(img);
                fig.appendChild(btn);
                previews.appendChild(fig);
            });
            count.textContent = files.length
                ? files.length + ' عکس آمادهٔ بارگذاری — دکمهٔ ذخیره را بزنید.'
                : '';
        }

        function add(list) {
            Array.prototype.forEach.call(list, function (f) {
                if (/^image\//.test(f.type)) files.push(f);
            });
            sync();
        }

        input.addEventListener('change', function () {
            var picked = Array.prototype.slice.call(input.files);
            files = [];
            add(picked);
        });
        ['dragenter', 'dragover'].forEach(function (ev) {
            zone.addEventListener(ev, function (e) {
                e.preventDefault();
                zone.classList.add('is-over');
            });
        });
        ['dragleave', 'drop'].forEach(function (ev) {
            zone.addEventListener(ev, function (e) {
                e.preventDefault();
                zone.classList.remove('is-over');
            });
        });
        zone.addEventListener('drop', function (e) {
            if (e.dataTransfer && e.dataTransfer.files) add(e.dataTransfer.files);
        });
    }

    function setupSort(tbody) {
        var dragging = null;

        function rows() {
            return Array.prototype.filter.call(tbody.querySelectorAll('tr.form-row.has_original'),
                function (tr) { return !tr.classList.contains('empty-form'); });
        }

        function renumber() {
            rows().forEach(function (tr, i) {
                var input = tr.querySelector('td.field-order input');
                if (input) input.value = (i + 1) * 10;
            });
        }

        rows().forEach(function (tr) {
            var cell = tr.querySelector('td.field-preview') || tr.cells[0];
            if (cell && !cell.querySelector('.gallery-sort-handle')) {
                var h = document.createElement('i');
                h.className = 'fas fa-grip-vertical gallery-sort-handle';
                h.title = 'برای جابه‌جایی بکشید';
                cell.prepend(h);
            }
            // فقط از ستون پیش‌نمایش کشیده می‌شود تا ورودی‌ها قابل‌انتخاب بمانند
            cell.addEventListener('mousedown', function () { tr.draggable = true; });
            tr.addEventListener('dragstart', function (e) {
                dragging = tr;
                tr.classList.add('is-dragging');
                e.dataTransfer.effectAllowed = 'move';
            });
            tr.addEventListener('dragend', function () {
                tr.draggable = false;
                tr.classList.remove('is-dragging');
                rows().forEach(function (r) { r.classList.remove('drop-before'); });
                dragging = null;
                renumber();
            });
            tr.addEventListener('dragover', function (e) {
                if (!dragging || dragging === tr) return;
                e.preventDefault();
                var box = tr.getBoundingClientRect();
                var after = e.clientY > box.top + box.height / 2;
                tbody.insertBefore(dragging, after ? tr.nextSibling : tr);
            });
        });
    }

    document.addEventListener('DOMContentLoaded', function () {
        document.querySelectorAll('input.gallery-bulk-input').forEach(setupDrop);
        // جدول عکس‌های آلبوم: هر tbody که ستون پیش‌نمایش و ترتیب دارد
        var seen = [];
        document.querySelectorAll('td.field-preview').forEach(function (td) {
            var tbody = td.closest('tbody');
            if (tbody && seen.indexOf(tbody) < 0 && tbody.querySelector('td.field-order')) {
                seen.push(tbody);
                setupSort(tbody);
            }
        });
    });
})();
