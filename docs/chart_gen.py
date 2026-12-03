from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.shared import OxmlElement
from docx.oxml.ns import qn

# ایجاد داکیومنت
doc = Document()

# تنظیم استایل و حاشیه صفحات
sections = doc.sections
for section in sections:
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(0.8)
    section.right_margin = Inches(0.8)

# تنظیم فونت پیش‌فرض
style = doc.styles['Normal']
style.font.name = 'Tahoma'
style.font.size = Pt(10)

def add_rtl_paragraph(text, style_name=None, bold=False):
    p = doc.add_paragraph(style=style_name)
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.right_to_left = True
    run = p.add_run(text)
    run.bold = bold
    return p

def set_table_rtl(table):
    # جهت جدول را راست‌چین (RTL) می‌کند
    tblPr = table._tbl.tblPr
    bidiVisual = OxmlElement('w:bidiVisual')
    tblPr.append(bidiVisual)

def add_table(headers, data):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_rtl(table)
    
    # تنظیم هدر
    hdr_cells = table.rows[0].cells
    for i, header in enumerate(headers):
        cell = hdr_cells[i]
        cell.text = header
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in cell.paragraphs[0].runs:
            run.font.bold = True
            run.font.name = 'Tahoma'
            
    # پر کردن ردیف‌ها
    for row_data in data:
        row_cells = table.add_row().cells
        for i, item in enumerate(row_data):
            if i < len(row_cells):
                cell = row_cells[i]
                cell.text = str(item)
                cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
                for run in cell.paragraphs[0].runs:
                    run.font.name = 'Tahoma'
                    run.font.size = Pt(9) # فونت جداول کمی کوچکتر است
    doc.add_paragraph() # فاصله بعد از جدول

def add_ascii_art(text):
    # اضافه کردن نقشه‌ها با فونت و چیدمان صحیح
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.left_to_right = True
    p.paragraph_format.right_to_left = False
    run = p.add_run(text)
    run.font.name = 'Courier New'
    run.font.size = Pt(9)
    doc.add_paragraph()

# ==========================================
# شروع نوشتن محتوا
# ==========================================

doc.add_heading('دیتاشیت ADC121S021', level=0).alignment = WD_ALIGN_PARAGRAPH.CENTER

doc.add_heading('ویژگی‌ها (FEATURES)', level=1).paragraph_format.right_to_left = True
for item in ['مشخص شده در طیف وسیعی از نرخ‌های نمونه‌برداری.', 'پکیج‌های ۶ پین WSON و SOT-23.', 'مدیریت توان متغیر.', 'منبع تغذیه تک‌قطبی با محدوده ۲.۷ ولت تا ۵.۲۵ ولت.', 'سازگار با SPI™ / QSPI™ / MICROWIRE / DSP.']:
    add_rtl_paragraph(item, style_name='List Bullet')

doc.add_heading('کاربردها (APPLICATIONS)', level=1).paragraph_format.right_to_left = True
for item in ['سیستم‌های قابل حمل.', 'جمع‌آوری داده از راه دور.', 'سیستم‌های ابزار دقیق و کنترل.']:
    add_rtl_paragraph(item, style_name='List Bullet')

doc.add_heading('توضیحات (DESCRIPTION)', level=1).paragraph_format.right_to_left = True
add_rtl_paragraph('مبدل ADC121S021 یک مبدل آنالوگ به دیجیتال (ADC) ۱۲ بیتی CMOS تک‌کاناله و کم‌مصرف با رابط سریال پرسرعت است. برخلاف رویه مرسوم که عملکرد را فقط در یک نرخ نمونه‌برداری مشخص می‌کنند، ADC121S021 به طور کامل در محدوده نرخ نمونه‌برداری ۵۰ ksps تا ۲۰۰ ksps مشخص شده است. این مبدل بر اساس معماری ثبت تقریب متوالی (Successive-Approximation Register) با یک مدار نمونه‌برداری و نگهداری (Track-and-Hold) داخلی ساخته شده است.')
add_rtl_paragraph('داده‌های خروجی سریال به صورت باینری مستقیم (Straight Binary) هستند و با استانداردهای متعددی مانند SPI™، QSPI™، MICROWIRE و بسیاری از رابط‌های سریال متداول DSP سازگار هستند.')
add_rtl_paragraph('ADC121S021 با یک منبع تغذیه تک‌قطبی در محدوده +۲.۷ ولت تا +۵.۲۵ ولت کار می‌کند. مصرف توان عادی با منبع تغذیه +۳.۶ ولت یا +۵.۲۵ ولت به ترتیب ۱.۵ میلی‌وات و ۷.۹ میلی‌وات است. ویژگی خاموشی (Power-down) مصرف توان را تا حد ۲.۶ میکرووات با استفاده از منبع تغذیه +۵.۲۵ ولت کاهش می‌دهد.')
add_rtl_paragraph('این دستگاه در پکیج‌های ۶ پین WSON و SOT-23 عرضه می‌شود. عملکرد در محدوده دمای صنعتی ۴۰- تا ۸۵+ درجه سانتی‌گراد تضمین شده است.')

doc.add_heading('جدول ۱. مشخصات کلیدی', level=2).paragraph_format.right_to_left = True
add_table(['پارامتر', 'مقدار', 'واحد'], [
    ['DNL', '۰.۴۵+ / ۰.۲۵-', 'LSB (معمول)'],
    ['INL', '۰.۴۵+ / ۰.۴-', 'LSB (معمول)'],
    ['SNR', '۷۲.۳', 'dB (معمول)'],
    ['مصرف توان (منبع ۳.۶ ولت)', '۱.۵', 'mW (معمول)'],
    ['مصرف توان (منبع ۵.۲۵ ولت)', '۷.۹', 'mW (معمول)']
])

doc.add_heading('جدول ۲. جایگزین‌های سازگار با پین', level=2).paragraph_format.right_to_left = True
add_table(['رزولوشن', '۵۰ تا ۲۰۰ ksps', '۲۰۰ تا ۵۰۰ ksps', '۵۰۰ ksps تا ۱ Msps'], [
    ['۱۲ بیت', 'ADC121S021', 'ADC121S051', 'ADC121S101'],
    ['۱۰ بیت', 'ADC101S021', 'ADC101S051', 'ADC101S101'],
    ['۸ بیت', 'ADC081S021', 'ADC081S051', 'ADC081S101']
])
add_rtl_paragraph('(۱) تمام دستگاه‌ها از نظر پین و عملکرد کاملاً سازگار هستند.')

doc.add_heading('دیاگرام اتصالات (Connection Diagram)', level=1).paragraph_format.right_to_left = True
add_ascii_art("""
       _____________
      |             |
VA  --|1          6|-- CS
      |             |
GND --|2          5|-- SDATA
      | ADC121S021  |
VIN --|3          4|-- SCLK
      |_____________|
""")

doc.add_heading('بلوک دیاگرام (Block Diagram)', level=1).paragraph_format.right_to_left = True
add_ascii_art("""
                  +-----------------------+
                  |      12-BIT           |
VIN ---> [ T/H ] ---> SUCCESSIVE          |
                  | APPROXIMATION ADC     |
                  +-----------+-----------+
                              |
                              v
                  +-----------+-----------+
                  |                       | <--- SCLK
                  |     CONTROL LOGIC     | <--- CS
                  |                       | ---> SDATA
                  +-----------------------+
""")

doc.add_heading('توضیحات پین‌ها (Pin Descriptions)', level=1).paragraph_format.right_to_left = True
add_table(['شماره پین', 'نام', 'توضیحات'], [
    ['۳', 'VIN', 'ورودی آنالوگ. این سیگنال می‌تواند از ۰ ولت تا VA متغیر باشد.'],
    ['۴', 'SCLK', 'ورودی کلاک دیجیتال. این کلاک مستقیماً فرآیندهای تبدیل و خواندن را کنترل می‌کند.'],
    ['۵', 'SDATA', 'خروجی داده دیجیتال. نمونه‌های خروجی با لبه‌های نزولی پین SCLK از این پین کلاک خارج می‌شوند.'],
    ['۶', 'CS', 'انتخاب تراشه (Chip select). با لبه نزولی CS، فرآیند تبدیل آغاز می‌شود.'],
    ['۱', 'VA', 'پین تغذیه مثبت. این پین باید به یک منبع آرام +۲.۷ ولت تا +۵.۲۵ ولت متصل شده و با یک خازن ۱ میکروفارادی و یک خازن مونولیتیک ۰.۱ میکروفارادی به GND بایپس شود.'],
    ['۲', 'GND', 'مسیر بازگشت زمین برای تغذیه و سیگنال‌ها.'],
    ['PAD', 'GND', 'فقط برای پسوند پکیج CISD(X)، توصیه می‌شود که پد مرکزی به زمین متصل شود.']
])

doc.add_heading('حداکثر مقادیر مطلق (Absolute Maximum Ratings)', level=1).paragraph_format.right_to_left = True
add_table(['پارامتر', 'مقدار'], [
    ['ولتاژ تغذیه آنالوگ (VA)', '۰.۳- ولت تا ۶.۵ ولت'],
    ['ولتاژ هر پین دیجیتال نسبت به GND', '۰.۳- ولت تا ۶.۵ ولت'],
    ['ولتاژ هر پین آنالوگ نسبت به GND', '۰.۳- ولت تا (VA + ۰.۳ ولت)'],
    ['جریان ورودی در هر پین', '±۱۰ میلی‌آمپر'],
    ['جریان ورودی پکیج', '±۲۰ میلی‌آمپر'],
    ['مصرف توان در TA = ۲۵ درجه سانتی‌گراد', 'به پاورقی (۵) مراجعه کنید'],
    ['حساسیت به ESD (HBM)', '۳۵۰۰ ولت'],
    ['حساسیت به ESD (MM)', '۳۰۰ ولت'],
    ['دمای اتصال (Junction)', '+۱۵۰ درجه سانتی‌گراد'],
    ['دمای نگهداری', '۶۵- درجه تا +۱۵۰ درجه سانتی‌گراد']
])

doc.add_heading('شرایط عملیاتی (Operating Ratings)', level=1).paragraph_format.right_to_left = True
add_table(['پارامتر', 'مقدار'], [
    ['محدوده دمای عملیاتی', '۴۰- درجه ≤ TA ≤ +۸۵ درجه سانتی‌گراد'],
    ['ولتاژ تغذیه (VA)', '+۲.۷ ولت تا +۵.۲۵ ولت'],
    ['محدوده ولتاژ پین‌های ورودی دیجیتال', '۰.۳- ولت تا +۵.۲۵ ولت'],
    ['محدوده ولتاژ پین‌های ورودی آنالوگ', '۰ ولت تا VA'],
    ['فرکانس کلاک', '۲۵ کیلوهرتز تا ۲۰ مگاهرتز'],
    ['نرخ نمونه‌برداری', 'تا ۱ Msps']
])

doc.add_heading('مقاومت حرارتی (Thermal Resistance)', level=2).paragraph_format.right_to_left = True
add_table(['پکیج', 'θJA (مقاومت حرارتی)'], [
    ['۶ پین WSON', '۹۴ درجه سانتی‌گراد / وات'],
    ['۶ پین SOT-23', '۲۶۵ درجه سانتی‌گراد / وات']
])

doc.add_heading('مشخصات الکتریکی مبدل (Electrical Characteristics)', level=1).paragraph_format.right_to_left = True

# جدول مشخصات استاتیک
doc.add_heading('مشخصات استاتیک مبدل', level=2).paragraph_format.right_to_left = True
add_table(['پارامتر', 'شرایط تست', 'معمول', 'محدودیت‌ها', 'واحد'], [
    ['', 'رزولوشن بدون کدهای گمشده', '', '۱۲', 'بیت'],
    ['INL', 'عدم خطی بودن انتگرالی\nVA = +۲.۷ تا +۳.۶ ولت', '+۰.۴۵ / -۰.۴۰', '±۱.۰', 'LSB'],
    ['', 'عدم خطی بودن انتگرالی\nVA = +۴.۷۵ تا +۵.۲۵ ولت', '+۰.۵۵ / -۰.۴۰', '', 'LSB'],
    ['DNL', 'عدم خطی بودن تفاضلی\nVA = +۲.۷ تا +۳.۶ ولت', '+۰.۴۵ / -۰.۲۵', '+۱.۰ / -۰.۸', 'LSB'],
    ['', 'عدم خطی بودن تفاضلی\nVA = +۴.۷۵ تا +۵.۲۵ ولت', '+۰.۶۰ / -۰.۳۰', '', 'LSB'],
    ['VOFF', 'خطای آفست\nVA = +۲.۷ تا +۳.۶ ولت', '-۰.۱۸', '±۱.۲', 'LSB'],
    ['', 'خطای آفست\nVA = +۴.۷۵ تا +۵.۲۵ ولت', '-۰.۲۶', '', 'LSB'],
    ['GE', 'خطای بهره\nVA = +۲.۷ تا +۳.۶ ولت', '-۰.۷۵', '±۱.۵', 'LSB'],
    ['', 'خطای بهره\nVA = +۴.۷۵ تا +۵.۲۵ ولت', '-۱.۶', '', 'LSB']
])

# جدول مشخصات دینامیک
doc.add_heading('مشخصات دینامیک مبدل', level=2).paragraph_format.right_to_left = True
add_table(['پارامتر', 'شرایط تست', 'معمول', 'محدودیت‌ها', 'واحد'], [
    ['SINAD', 'نسبت سیگنال به نویز به علاوه اعوجاج\nVA = +۲.۷ تا +۵.۲۵ ولت', '۷۲', '۷۰', 'dBFS (حداقل)'],
    ['SNR', 'نسبت سیگنال به نویز\nVA = +۲.۷ تا +۵.۲۵ ولت', '۷۲.۳', '۷۰.۸', 'dBFS (حداقل)'],
    ['THD', 'اعوجاج هارمونیک کل\nVA = +۲.۷ تا +۵.۲۵ ولت', '-۸۳', '', 'dBFS'],
    ['SFDR', 'محدوده دینامیکی بدون سیگنال ناخواسته\nVA = +۲.۷ تا +۵.۲۵ ولت', '۸۵', '', 'dB'],
    ['ENOB', 'تعداد بیت‌های موثر\nVA = +۲.۷ تا +۵.۲۵ ولت', '۱۱.۷', '۱۱.۳', 'بیت (حداقل)'],
    ['IMD', 'اعوجاج مدولاسیون متقابل، مرتبه دوم\nVA = +۵.۲۵ ولت', '-۸۳', '', 'dBFS'],
    ['', 'اعوجاج مدولاسیون متقابل، مرتبه سوم\nVA = +۵.۲۵ ولت', '-۸۲', '', 'dBFS'],
    ['FPBW', 'پهنای باند توان کامل ۳- دسی‌بل (VA = +۵ ولت)', '۱۱', '', 'مگاهرتز'],
    ['', 'پهنای باند توان کامل ۳- دسی‌بل (VA = +۳ ولت)', '۸', '', 'مگاهرتز']
])

# جدول مشخصات ورودی آنالوگ و دیجیتال
doc.add_heading('مشخصات ورودی آنالوگ و دیجیتال', level=2).paragraph_format.right_to_left = True
add_table(['پارامتر', 'شرایط تست', 'معمول', 'محدودیت‌ها', 'واحد'], [
    ['VIN', 'محدوده ورودی', '۰ تا VA', '', 'ولت'],
    ['IDCL', 'جریان نشتی DC', '', '±۱', 'میکروآمپر (حداکثر)'],
    ['CINA', 'ظرفیت خازنی ورودی (حالت ردیابی)', '۳۰', '', 'پیکوفاراد'],
    ['', 'ظرفیت خازنی ورودی (حالت نگهداری)', '۴', '', 'پیکوفاراد'],
    ['VIH', 'ولتاژ بالا ورودی (VA = +۵.۲۵ ولت)', '', '۲.۴', 'ولت (حداقل)'],
    ['', 'ولتاژ بالا ورودی (VA = +۳.۶ ولت)', '', '۲.۱', 'ولت (حداقل)'],
    ['VIL', 'ولتاژ پایین ورودی (VA = +۵ ولت)', '', '۰.۸', 'ولت (حداکثر)'],
    ['', 'ولتاژ پایین ورودی (VA = +۳ ولت)', '', '۰.۴', 'ولت (حداکثر)'],
    ['IIN', 'جریان ورودی (VIN = ۰ ولت یا VA)', '±۰.۱', '±۱', 'میکروآمپر (حداکثر)'],
    ['CIND', 'ظرفیت خازنی ورودی دیجیتال', '۲', '۴', 'پیکوفاراد (حداکثر)']
])

# جدول مشخصات خروجی دیجیتال
doc.add_heading('مشخصات خروجی دیجیتال', level=2).paragraph_format.right_to_left = True
add_table(['پارامتر', 'شرایط تست', 'معمول', 'محدودیت‌ها', 'واحد'], [
    ['VOH', 'ولتاژ بالا خروجی (ISOURCE = ۲۰۰ میکروآمپر)', 'VA - ۰.۰۷', 'VA - ۰.۲', 'ولت (حداقل)'],
    ['', 'ولتاژ بالا خروجی (ISOURCE = ۱ میلی‌آمپر)', 'VA - ۰.۱', '', 'ولت'],
    ['VOL', 'ولتاژ پایین خروجی (ISINK = ۲۰۰ میکروآمپر)', '۰.۰۳', '۰.۴', 'ولت (حداکثر)'],
    ['', 'ولتاژ پایین خروجی (ISINK = ۱ میلی‌آمپر)', '۰.۱', '', 'ولت'],
    ['IOZH, IOZL', 'جریان نشتی TRI-STATE®', '±۰.۱', '±۱۰', 'میکروآمپر (حداکثر)'],
    ['COUT', 'ظرفیت خازنی خروجی TRI-STATE®', '۲', '۴', 'پیکوفاراد (حداکثر)'],
    ['', 'کدگذاری خروجی', '', '', 'باینری مستقیم']
])

# جدول مشخصات منبع تغذیه
doc.add_heading('مشخصات منبع تغذیه', level=2).paragraph_format.right_to_left = True
add_table(['پارامتر', 'شرایط تست', 'معمول', 'محدودیت‌ها', 'واحد'], [
    ['VA', 'ولتاژ تغذیه', '', '۲.۷ تا ۵.۲۵', 'ولت'],
    ['IA', 'جریان تغذیه عادی (VA = +۵.۲۵ ولت)', '۱.۵', '۲.۸', 'میلی‌آمپر (حداکثر)'],
    ['', 'جریان تغذیه عادی (VA = +۳.۶ ولت)', '۰.۴۰', '۱.۲', 'میلی‌آمپر (حداکثر)'],
    ['', 'جریان تغذیه خاموشی (fSCLK = ۰ مگاهرتز)', '۵۰۰', '', 'نانوآمپر'],
    ['', 'جریان تغذیه خاموشی (fSCLK = ۴ مگاهرتز)', '۶۰', '', 'میکروآمپر'],
    ['PD', 'مصرف توان عادی (VA = +۵.۲۵ ولت)', '۷.۹', '۱۴.۷', 'میلی‌وات (حداکثر)'],
    ['', 'مصرف توان عادی (VA = +۳.۶ ولت)', '۱.۵', '۴.۳', 'میلی‌وات (حداکثر)'],
    ['', 'مصرف توان خاموشی (fSCLK = ۰ مگاهرتز)', '۲.۶', '', 'میکرووات'],
    ['', 'مصرف توان خاموشی (fSCLK = ۴ مگاهرتز)', '۳۱۵', '', 'میکرووات']
])

# جدول مشخصات AC
doc.add_heading('مشخصات الکتریکی AC', level=2).paragraph_format.right_to_left = True
add_table(['پارامتر', 'شرایط تست', 'معمول', 'محدودیت‌ها', 'واحد'], [
    ['fSCLK', 'فرکانس کلاک', '', '۱.۰ تا ۴.۰', 'مگاهرتز'],
    ['fS', 'نرخ نمونه‌برداری', '', '۵۰ تا ۲۰۰', 'ksps'],
    ['DC', 'چرخه وظیفه SCLK', '۵۰', '۴۰ تا ۶۰', 'درصد'],
    ['tACQ', 'زمان مورد نیاز برای جمع‌آوری داده', '', '۳۵۰', 'نانوثانیه (حداکثر)'],
    ['tQUIET', 'زمان آرامش', '', '۵۰', 'نانوثانیه (حداقل)'],
    ['tAD', 'تاخیر دیافراگم', '۳', '', 'نانوثانیه'],
    ['tAJ', 'لرزش دیافراگم', '۳۰', '', 'پیکوثانیه']
])

doc.add_heading('مشخصات زمان‌بندی (Timing Specifications)', level=1).paragraph_format.right_to_left = True
add_table(['پارامتر', 'شرایط تست', 'معمول', 'محدودیت‌ها', 'واحد'], [
    ['tCS', 'حداقل عرض پالس CS', '', '۱۰', 'نانوثانیه (حداقل)'],
    ['tSU', 'زمان راه‌اندازی CS به SCLK', '', '۱۰', 'نانوثانیه (حداقل)'],
    ['tEN', 'تاخیر از CS تا غیرفعال شدن TRI-STATE', '', '۲۰', 'نانوثانیه (حداکثر)'],
    ['tACC', 'زمان دسترسی به داده (VA = +۲.۷ تا +۳.۶ ولت)', '', '۴۰', 'نانوثانیه (حداکثر)'],
    ['', 'زمان دسترسی به داده (VA = +۴.۷۵ تا +۵.۲۵ ولت)', '', '۲۰', 'نانوثانیه (حداکثر)'],
    ['tCL', 'عرض پالس پایین SCLK', '', '۰.۴ × tSCLK', 'نانوثانیه (حداقل)'],
    ['tCH', 'عرض پالس بالا SCLK', '', '۰.۴ × tSCLK', 'نانوثانیه (حداقل)'],
    ['tH', 'زمان نگهداری داده (VA = +۲.۷ تا +۳.۶ ولت)', '', '۷', 'نانوثانیه (حداقل)'],
    ['', 'زمان نگهداری داده (VA = +۴.۷۵ تا +۵.۲۵ ولت)', '', '۵', 'نانوثانیه (حداقل)'],
    ['tDIS', 'لبه نزولی SCLK تا امپدانس بالا (VA = +۲.۷ تا +۳.۶ ولت)', '', '۲۵ / ۶', 'نانوثانیه (حداکثر/حداقل)'],
    ['', 'لبه نزولی SCLK تا امپدانس بالا (VA = +۴.۷۵ تا +۵.۲۵ ولت)', '', '۲۵ / ۵', 'نانوثانیه (حداکثر/حداقل)'],
    ['tPOWER-UP', 'زمان روشن شدن از خاموشی کامل', '۱', '', 'میکروثانیه']
])

doc.add_heading('دیاگرام‌های زمان‌بندی (Timing Diagrams)', level=1).paragraph_format.right_to_left = True
add_ascii_art("""
                  (Reference Voltage)
                       1.6V
                        |
                       +++
                       | |
                     IOL=200uA
                       | |
                       +-+
                      /   \\
                    -|     |+    (Diode Bridge)
    To Output Pin ---|     |--- 
                    +|     |-
                      \\   /
                       +-+
                       | |
                     IOH=200uA
                       | |
                       +++
                        |
                       GND
                       
       (Capacitor CL = 25pF is connected between output pin and ground)
""")

doc.save('ADC121S021_Farsi_Complete.docx')
print("فایل Word کامل با موفقیت ساخته شد!")
