# الإصلاح العاجل V3.3.1 - حل أسماء الكيانات: التثبيت والتحديث والتحقق والتراجع

**لا حاجة لإعادة تنزيل أرشيفات V3.3 العشرة.** هذا الإصلاح يستبدل 3 ملفات فقط في مشروع Power BI، ويضيف مجلد `V3.3.1_Hotfix`
(تقارير ونسخ التراجع وأدوات الفحص).

## سبب المشكلة باختصار
كانت استعلامات Power Query التي تقرأ ملفات الكيانات (مجلد `master`) تُحوِّل أي خطأ في القراءة إلى جدول فارغ **بصمت**
(`try ... otherwise Empty`). كما كانت تُقرأ كمصادر بيانات منفصلة عن ملفات الاستشاريين. لذلك عندما فشلت قراءة الملفات في
Power BI Desktop تحمَّل التقرير "بنجاح"، لكن الأسماء ظهرت بالشكل `CNS-01 - not in entity master`.

الملفات نفسها سليمة، والمفاتيح متطابقة (20 من 20). الإصلاح:
- يقرأ الملفات من نفس مصدر بيانات الاستشاريين.
- يُظهر رسالة خطأ واضحة باسم الملف والسبب بدلاً من الأسماء البديلة.

## 1. التثبيت
1. أغلق Power BI Desktop، وأغلق أي ملف CSV من مجلد `master` مفتوح في Excel.
2. فك ضغط `PDC_HSSE_V3.3.1_Entity_Resolution_Hotfix.zip` في **نفس المجلد الأب** المستخدم لـ V3.3 (المقترح `C:\PDC`):
   زر الفأرة الأيمن > Extract All > الوجهة `C:\PDC`.
3. عند السؤال اختر **Replace the files in the destination**. سيتم استبدال 3 ملفات فقط:
   `expressions.tmdl` و `model.tmdl` و `tables\Source_Health.tmdl` داخل
   `01_PowerBI_Project\PDC_KPI_Dashboard.SemanticModel\definition`.

## 2. التحديث
1. افتح `C:\PDC\PDC_HSSE_Executive_Control_Tower_V3.3\01_PowerBI_Project\PDC KPI Dashboard.pbip`.
2. من Home > Transform data > Edit parameters اجعل قيمة `pDataRoot`:
   `C:\PDC\PDC_HSSE_Executive_Control_Tower_V3.3\02_Data_V3.2`
   وهو المجلد الذي يحتوي على `master` و `source` و `documentation`.
3. من File > Options and settings > Data source settings:
   - احذف الإدخالات القديمة لمجلدات PDC أخرى (Clear Permissions).
   - اختر مجلد `02_Data_V3.2` > Edit Permissions > Privacy Level = **Organizational**.
   - إذا ظهرت رسالة الخصوصية فاختر **Organizational**.
4. اضغط Refresh.

## 3. التحقق (اعتماد المالك - لم يُنفَّذ في Power BI Desktop من جهة المطوّر)
| # | المكان | النتيجة المتوقعة |
|---|---|---|
| 1 | فلتر الاستشاري (صفحة Consultant Performance Intelligence) | أسماء كاملة: **Faisal Ahmed Al-Qahtani** (CNS-01)، **Abdullah Fawaz Al-Harbi** (CNS-02)، **Khalid Mohammed Al-Dosari** (CNS-03)، ولا يوجد أي عنصر ينتهي بـ "not in entity master" |
| 2 | Transform data > الاستعلام `Entity_Resolution_Gate` | 6 صفوف كلها **PASS**: الاستشاريون 20/20، والمشاريع 99/99، والمقاولون 12/12، والأقسام 4/4، والمناطق 4/4، و Unresolved = 0 |
| 3 | الاستعلام `Entity_Normalization_Check` | جميع الصفوف الـ 16 = PASS |
| 4 | جدول `Source_Health` (صفحة Model Assurance) | صفوف ملفات الكيانات السبعة = **OK** |
| 5 | Executive Overview | الأسبوع 39 افتراضياً، والأرقام كما في V3.3 (474,903 سجلاً، 39 أسبوعاً) |

## 4. إذا توقف التحديث برسالة `PDC.EntityMaster`
هذا مقصود: الإصلاح يوقف التحديث بدلاً من عرض أسماء بديلة. والرسالة تذكر الملف والسبب:
| الرسالة | السبب | الإجراء |
|---|---|---|
| `Entity master file not found` | `pDataRoot` لا يشير إلى `02_Data_V3.2`، أو لم يُفك ضغط الأرشيف 02 | صحّح `pDataRoot` أو أعد فك ضغط `V3.3_02_Data_Master_and_W39.zip` في `C:\PDC` |
| `required column(s) missing` أو `contains no data rows` | الملف عُدِّل أو حُفظ من Excel | استرجع الملف من الأرشيف 02 |
| `duplicate key(s)` | المعرّف مكرر في الملف | احذف السطر المكرر (قرار المالك) أو استرجع الملف |
| `being used by another process` | الملف مفتوح في Excel | أغلق Excel ثم حدّث |
| `Formula.Firewall` | مستوى الخصوصية غير محدد | الخطوة 2.3 (Organizational) |

## 5. التراجع إلى V3.3
1. أغلق Power BI Desktop.
2. انسخ المجلد
   `C:\PDC\PDC_HSSE_Executive_Control_Tower_V3.3\V3.3.1_Hotfix\ROLLBACK_V3.3_original_files\01_PowerBI_Project`
   إلى `C:\PDC\PDC_HSSE_Executive_Control_Tower_V3.3\` واختر **Replace**. سيعيد ذلك الملفات الثلاثة الأصلية كما كانت تماماً.
   أو أعد فك ضغط `V3.3_01_PowerBI_Project.zip` مع Replace.
3. (اختياري) احذف مجلد `V3.3.1_Hotfix`.
4. افتح المشروع ثم Refresh.
