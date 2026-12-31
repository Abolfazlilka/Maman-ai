# حریم خصوصی | Privacy

مامان فقط حین جلسهٔ فعال، نام برنامه، مدت بی‌کاری و برای برخی برنامه‌ها عنوان پنجره را می‌خواند. تصویر صفحه، محتوای کلیدها و تاریخچهٔ مرورگر ثبت نمی‌شوند. عنوان تب ممکن است اطلاعات حساس داشته باشد.

- تاریخ و زمان، هدف زمانی، تعداد تذکر و ثانیه‌های هر گروه برای ۵۰۰ جلسهٔ آخر نگهداری می‌شود. نام هدف جلسه در گزارش نیست. نام کارها، نام انتخابی، قوانین و تنظیمات محلی‌اند.
- ثبت زمان حواس‌پرتی به تفکیک نام برنامه و یادگیری نام برنامه از اصلاح‌ها دو گزینهٔ جدا و پیش‌فرض خاموش‌اند. برای حذف داده‌های قبلی از «پاک کردن گزارش‌ها» و «پاک کردن حافظهٔ اصلاح‌ها» استفاده کنید.
- تحلیل Ollama در هر اجرا خاموش است. در صورت فعال‌سازی، هدف و حداکثر ۱۵۰ نویسه از عنوان تب به سرویس محلی ارسال می‌شود. مسئولیت پیکربندی سرویس با کاربر است.
- بررسی به‌روزرسانی دستی یا اختیاری در شروع برنامه از API گیت‌هاب استفاده می‌کند. گیت‌هاب نشانی اینترنتی و نسخهٔ برنامه را می‌بیند. نصب خودکار انجام نمی‌شود.
- داده‌ها در `%LOCALAPPDATA%\MamanAI` یا پوشهٔ `data` کنار برنامهٔ پرتابل قرار دارند. گزارش خطا فقط نوع استثنا و شمارهٔ خط دارد. پشتیبان JSON رمزگذاری نشده و شامل کارها و تنظیمات است. خروجی CSV و PDF فقط آمار جلسه را دارند.
- حذف نصب، داده‌های کاربر را پاک نمی‌کند. برای حذف کامل، برنامه را ببندید و پوشهٔ داده و نسخه‌های پشتیبان خود را حذف کنید.

During active sessions the app reads foreground process names, idle time and selected window titles. No screen captures or keystrokes are recorded. Up to 500 aggregate session reports are stored locally. Tasks, preferences and rules are local. Learning app names and recording distraction time per app require separate opt-ins. Optional Ollama analysis sends the goal and up to 150 characters of a browser title to localhost. Optional GitHub checks disclose IP and app version. JSON backups are unencrypted. Quit and remove the data directory and any backups to erase all data.
