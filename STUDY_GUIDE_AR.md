# دليل الفهم الكامل: مشروع CS489 Phase 2 (Team 53 / Project 7)

اقرأه بالترتيب. كل قسم بيبني على اللي قبله.

---

## 1. فكرة المشروع في 60 ثانية

**المشكلة:** الـ Data Centers فيها آلاف الـ Hard Disks. الهارد لما بيبوظ فجأة بتضيع داتا ويحصل توقف. الحل إننا نتنبأ بالعطل قبلها بـ 7 أو 30 يوم عشان الفريق يغيّر الهارد بدري.

**الداتا:** شركة Backblaze بتنشر يوميا قراءات SMART لكل هارد عندها (SMART هي قراءات صحة الهارد، زي عدد الـ sectors التالفة ودرجة الحرارة وساعات التشغيل). إحنا استخدمنا:
- 8 ملفات ZIP ربعية (2022 و2023)، حجمها 7.46 GB.
- موديل واحد من الهاردات: `ST4000DM000` (Seagate).
- 7 قراءات SMART: رقم 5 و9 و187 و188 و194 و197 و198.

**الصعوبة الأساسية (Class Imbalance):** من كل 1,633 يوم هارد، يوم واحد بس بيسبق عطل (0.061%). لو الموديل قال "سليم" على كله هيبقى دقته 99.9% بس بيفوّت كل الأعطال. عشان كده الـ Accuracy مقياس غلط هنا.

**الحل المقترح:**
1. **Baseline:** LightGBM بيبص على قراءة اليوم الحالي بس (Snapshot) من غير أوزان.
2. **Proposed:** نضيف حاجتين:
   - **Temporal features:** الفرق بين قراءة النهارده وقراءة امبارح (`delta_1d`) وقراءة من 7 أيام (`delta_7d`). ده بيكشف التدهور (مثلا الـ bad sectors بتزيد بسرعة).
   - **Balanced class weights:** نخلي الموديل يهتم بالأعطال النادرة أكتر.
3. **Alert threshold:** نختار الحد اللي بعده نعمل إنذار بحيث الإنذارات الكاذبة (False Positive Rate) متعدّيش 0.1% على الـ validation، وبعدين نثبّته ونجربه على الـ test. ده بيحاكي الواقع: المهندس مش عايز آلاف الإنذارات الغلط.

---

## 2. النتائج (Models & Results)

الجدول ده من `metrics.json` الحقيقي على EC2:

| الحالة | Average Precision | Recall عند 0.1% FPR | Test FPR الفعلي | هاردات اتحذرت |
|---|---|---|---|---|
| 7 أيام Baseline | 0.83% | 10.38% | 0.185% (عدّى الميزانية) | 80/488 |
| 7 أيام Snapshot+Weighted | 7.67% | 17.82% | 0.073% | 132/488 |
| 7 أيام Temporal فقط | 1.19% | 15.22% | 0.530% (عدّى) | 140/488 |
| **7 أيام Proposed** | **10.50%** | **25.66%** | **0.065%** | **181/488** |
| 30 يوم Baseline | 7.76% | 14.54% | 0.158% (عدّى) | 163/489 |
| 30 يوم Snapshot+Weighted | 13.04% | 12.28% | 0.072% | 148/489 |
| 30 يوم Temporal فقط | 7.11% | 12.86% | 0.139% (عدّى) | 163/489 |
| **30 يوم Proposed** | **17.14%** | **15.15%** | **0.074%** | **199/489** |

**إزاي تقرأه:**
- **Average Precision (AP):** بيقيس جودة الترتيب لما الأعطال نادرة جدا. من 0.83% لـ 10.50% يعني حوالي 12.7 ضعف في الـ 7 أيام.
- **Recall:** من كل الأعطال الحقيقية، كام % مسكناه. من 10.4% لـ 25.7%.
- **Test FPR:** نسبة الأيام السليمة اللي إنذرنا عليها غلط. الميزانية 0.1%. الـ Baseline عدّاها (0.185%) والـ Proposed تحتها (0.065%).
- **ليه الـ ablation (4 حالات)؟** عشان نثبت إن الاتنين مع بعض هما اللي بيحسّنوا. لو Temporal لوحده بيعدّي الميزانية (0.530%)، ولو Weighted لوحده AP قليل. الدمج هو الأحسن.

**إعدادات الموديل:** 100 trees، 31 leaves، learning rate 0.05، seed 42، thread 2.

**تقسيم الداتا زمنيا (Chronological، عشان مفيش تسريب من المستقبل):**
- Train: يناير–أغسطس 2022
- Validation: أكتوبر–ديسمبر 2022
- Test: فبراير–ديسمبر 2023

**مشكلة اكتشفناها في الداتا:** ملف `2022-12-10.csv` جواه بيانات 11 ديسمبر. استبعدناه وحذفنا الـ windows اللي بتعدّي التاريخ ده. ده بيورّي إننا دققنا في الداتا.

**الوقت والتكلفة:** الـ job كله 29 دقيقة و18 ثانية على EC2 `t3.medium` (سعره 0.0418$/ساعة)، يعني حوالي 0.02$. استهلاك الرام الأقصى 3.38 GB.

---

## 3. شرح الكود (كل ملف وكل function)

### `prototype.py` (الباتش: تحميل وتجهيز وتدريب وتقييم)
| Function | بتعمل إيه |
|---|---|
| `load(paths, derivative, models, source_gaps)` | بتقرا ملفات الـ ZIP واحد واحد (chunks من 200 ألف صف عشان الرام)، بتفلتر موديل `ST4000DM000`، بتشيل التكرارات، وبتتأكد مفيش تواريخ ناقصة غير اللي إحنا عارفينها. |
| `split(frame, args)` | بتقسّم زمنيا (train/val/test) وبتحسب الـ label: اليوم "موجب" لو في عطل خلال الـ 7 أو 30 يوم الجاية. بتشيل يوم العطل وبعده، وبتشيل الأيام اللي مفيش متابعة كاملة بعدها. |
| `features(part)` | بتحسب الـ lag deltas (فرق 1 يوم وفرق 7 أيام) للـ 7 قراءات، يعني 14 feature جديدة. لو اليوم السابق مش موجود بالظبط بتسيبها NaN. |
| `measure(test, validation, scores, ...)` | بتحسب AP وROC-AUC، وبتختار الـ threshold على الـ validation عند FPR ≤ ميزانية (0.01% و0.1% و1%)، وبتطبقه على الـ test وتحسب recall وprecision وlead time. |
| `parse_s3_uri` و`resolve_archives` | لو الـ input بيبدأ بـ `s3://` بتنزّله من S3 مباشرة بـ boto3 باستخدام الـ IAM Role. |
| `upload_s3_outputs` | بترفع النتايج: ملفات `.csv.gz` على `processed/` والباقي على `results/`، مع تشفير AES256. |
| `main` | بتقرا الـ arguments، بتحسب hash لكل ZIP، وبتشغّل التجربة للـ 7 والـ 30 يوم. |
| `run_experiment` | بتدرّب الـ 4 موديلات، بتحفظ الموديلات والـ `metrics.json`، وبترفعهم لـ S3. |

### `plot_results.py`
function واحدة `main(path)`: بتقرا `metrics.json` وبترسم 3 رسومات (AP وRecall وFPR) للـ 4 حالات في `comparison.png`، وخط أحمر عند 0.1% لميزانية الـ FPR.

### `inference_app.py` (الخدمة اللي شغالة على الـ EC2 في الـ ASG)
| العنصر | بيعمل إيه |
|---|---|
| `LightGBMTextBooster` | بيقرا ملف الموديل `.txt` ويمشي على الشجر بنفسه (بدون مكتبة lightgbm). اتأكدنا إن الفرق صفر عن المكتبة الأصلية. عملناه كده عشان نشغّله على Lambda بدون حزم تقيلة. |
| `query_imdsv2` | بيسأل الـ EC2 عن الـ instance-id والـ AZ بطريقة IMDSv2 الآمنة (بتوكن). |
| `CloudTelemetrySink` | بيقرا من S3، وبيكتب كل توقع كملف JSON في `results/live-predictions/`، وبيبعت Metrics لـ CloudWatch وLogs لـ CloudWatch Logs. |
| `ModelRegistry` | بيحمّل الموديلات والـ thresholds من S3 وقت التشغيل. `evaluate()` بيحسب سكور الـ Proposed والـ Baseline للـ 7 والـ 30 يوم وبيقرر الحالة. |
| `build_handler` | عنده `GET /` (صفحة الويب)، `GET /health` (فحص الـ ALB)، `POST /api/predict` (التوقع)، `POST /api/stress` (حمل CPU للاختبار). |
| `main` | بيشغّل السيرفر على بورت 8080. |

**الحالات الثلاث للتوقع:**
- `CRITICAL ALERT`: السكور أعلى من threshold الـ 0.1% FPR.
- `WATCHLIST`: أعلى من threshold الـ 1% بس أقل من الـ 0.1%.
- `HEALTHY`: غير كده.

### `lambda_handler.py`
بتاخد ملف JSON فيه قراءات مجموعة هاردات من S3، بتقيّمهم بنفس الموديل، وتكتب تقرير في `results/lambda-alerts/` وتبعت Metrics لـ CloudWatch. **ملحوظة صريحة:** الـ Lambda بتتشغّل يدويا (invoke)، مش مربوطة بـ S3 trigger تلقائي.

### `load_test.py`
بيبعت طلبات للـ ALB بالتوازي ويعد كل طلب راح لأنهي AZ وأنهي instance (عشان نثبت إن الـ load balancing شغال). ولو شغلته بـ `--stress-seconds` بيبعت طلبات تقيلة لحد ما الـ CPU يعدّي 50% فالـ ASG يزوّد instances.

### `ec2.sh` و`deploy_aws_demo.sh`
- `ec2.sh`: بيحمّل الـ ZIPs وبيشغّل التجربة على EC2 ويرفع النتايج.
- `deploy_aws_demo.sh`: أمر واحد بيعمل كل حاجة: بيكتشف الـ roles، ينشر الـ CloudFormation، يرفع الموديلات والكود على S3، يشغّل الـ Lambda، وبيجرّب الـ ALB.

### `cloudformation.yaml`
ملف واحد بيبني كل البنية (VPC وSubnets وSGs وALB وASG وS3 وLambda وCloudWatch). تفاصيله في القسم 5.

---

## 4. الرسمة (Architecture Diagram) بالتفصيل

اقرا الرسمة من فوق لتحت:

1. **AWS Cloud ← Region `us-east-1` (N. Virginia):** كل حاجة جوه منطقة واحدة.
2. **Availability Zone A (`us-east-1a`) و B (`us-east-1b`):** مركزين بيانات منفصلين فعليا. لو واحد وقع التاني يكمل. ده أساس الـ High Availability.
3. **VPC `10.0.0.0/16`:** شبكتنا الخاصة. فيها 65 ألف عنوان IP، وبتمتد على الـ AZ الاتنين.
4. **Internet Gateway (IGW):** البوابة بين الـ VPC والإنترنت. من غيره مفيش حد بره يوصل.
5. **Public subnets (2):** `10.0.0.0/24` في AZ A و`10.0.2.0/24` في AZ B. ده اللي له route للإنترنت عن طريق الـ IGW. فيها:
   - الـ **ALB** (على الـ subnetين الاتنين).
   - الـ **NAT Gateway** (في Public subnet 1 بس).
6. **Private subnets (2):** `10.0.1.0/24` في AZ A و`10.0.3.0/24` في AZ B. مفيهاش IP عام، ومحدش من بره يوصلها مباشرة. فيها الـ EC2 instances بتاعة الـ ASG.
7. **ALB (Application Load Balancer):** نقطة الدخول الوحيدة. بيستقبل طلبات HTTP على بورت 80 ويوزعها على الـ EC2 على بورت 8080.
8. **Auto Scaling Group:** مجموعة EC2 (من 2 لـ 4) موزعة على الـ private subnetين.
9. **S3 Gateway VPC Endpoint:** طريق داخلي من الـ private subnets لـ S3 من غير ما تخرج للإنترنت.
10. **الخدمات الإدارية على اليمين:** CloudFormation وIAM وSSM وCloudWatch وS3 وLambda وCloudShell. دي خدمات AWS مش جوه الـ VPC.
11. **الـ Lab VPC المنفصل (تحت):** الـ EC2 `t3.medium` اللي دربنا عليه الموديل كان instance جاهز من AWS Academy، في VPC تاني (`vpc-024f...`) مش بتاعنا. وصلناها بالـ S3 عن طريق الـ IAM role بتاع الـ Lab.

**مسار الطلب (Data Flow):**
`المستخدم ← IGW ← ALB (public) ← EC2 (private، بورت 8080) ← S3 عن طريق VPC Endpoint`
ومن EC2 ← CloudWatch (logs وmetrics).

**مسار الداتا (Batch):**
`Backblaze (HTTPS) ← CloudShell ← S3 raw/ ← EC2 (تدريب) ← S3 processed/ و results/`

---

## 5. الخدمات واحدة واحدة

### 5.1 EC2 (Compute) وعندنا كام واحد؟
| الـ Instance | النوع | بيعمل إيه | فين |
|---|---|---|---|
| **Batch Trainer** (1) | `t3.medium` (2 vCPU, 4GB, 30GB gp3 مشفّر) | تحميل الداتا وتدريب الـ 4 موديلات | الـ Lab VPC |
| **ASG nodes** (2، ممكن توصل 4) | `t3.micro` | يشغّلوا الويب والـ API للتوقع | private subnets في AZ A وB |

**ليه t3.medium للتدريب؟** استهلاك الرام وصل 3.38 GB فاحتجنا 4GB. وهي أرخص خيار يكفي.
**ليه t3.micro للـ ASG؟** التوقع خفيف (الموديل في الرام)، فمش محتاجين أكتر.
**ليه EBS gp3 مشفر؟** عشان الـ SSD سريع وأرخص من gp2، والتشفير حماية للبيانات.

### 5.2 S3 (Storage) وعندنا كام bucket؟
bucket واحد في الـ stack بتاعنا: `cs489-phase2-diskpred-851725168010-us-east-1` وفيه:
- `raw/`: داتا Backblaze الخام.
- `processed/`: ملفات train/validation/test المجهزة.
- `results/`: الموديلات و`metrics.json` والرسومات ونتايج الـ API والـ Lambda.
- `code/`: كود `inference_app.py` اللي الـ EC2 بيسحبه وقت الإقلاع.

(في تجربة 10 ديسمبر كان فيه bucket تاني اتمسح مع انتهاء الـ session.)

**إعدادات الأمان والتكلفة:**
- **Block Public Access** (4 إعدادات): ممنوع أي وصول عام.
- **SSE-S3 (AES-256):** تشفير تلقائي.
- **Versioning:** كل نسخة بتتحفظ لو اتمسح أو اتعدّل حاجة بالغلط.
- **Lifecycle:** ملفات `raw/` بعد 30 يوم تروح لـ `STANDARD_IA` (أرخص للتخزين النادر الاستخدام).

### 5.3 Security Groups: إيه هي وعندنا كام؟
**الـ Security Group = جدار ناري على مستوى الـ instance.** بيحدد مين يدخل على أنهي بورت. قاعدتها "مسموح بس اللي مكتوب".

عندنا 3:
| الـ SG | القاعدة | ليه |
|---|---|---|
| **ALB SG** | بورت 80 من أي مكان (`0.0.0.0/0`) | الويب لازم يتفتح لأي حد. |
| **EC2 App SG** | بورت 8080 **من الـ ALB SG بس** | الـ EC2 مالوش أي مدخل غير عن طريق الـ ALB. |
| **Lab Instance SG** (جاهز من الـ Lab) | بيتدار عن طريق SSM | للـ Batch Trainer. |

**النقطة الجامدة:** مفيش ولا SG فاتح SSH (بورت 22). الدخول الإداري بيتم عن طريق **SSM Session Manager** (من غير بورت مفتوح ولا مفتاح).

### 5.4 IAM (الصلاحيات)
**IAM = مين يقدر يعمل إيه في AWS.**
- بنستخدم **Roles مش Users ولا Access Keys:**
  - `LabInstanceProfile`: بيتربط بالـ EC2 فبياخد صلاحيات مؤقتة تلقائيا.
  - `LabRole`: بيتربط بالـ Lambda.
- **مفيش ولا مفتاح سري في الكود أو GitHub.** الكود بيشتغل بـ boto3 وبيسحب الصلاحيات من الـ Role تلقائيا.
- **IMDSv2 (`HttpTokens=required`):** الـ EC2 بيجيب بياناته بتوكن، ودي بتمنع هجمات سرقة الـ credentials.

**الصراحة:** الـ Rubric بيطلب "IAM user لكل عضو" و"least-privilege". AWS Academy بيمنع إنشاء Users ومبيدّيش غير `LabRole` (صلاحياته واسعة). ده قيد من الـ Lab مش تقصير منّا، وقولوا كده صراحة للمعيد.

### 5.5 VPC والـ Subnets والـ Gateways
**VPC:** شبكة معزولة ليكم لوحدكم جوه AWS.

| المكون | فين | بيعمل إيه |
|---|---|---|
| **Internet Gateway** | مربوط بالـ VPC | بوابة الإنترنت (دخول وخروج للـ public subnets). |
| **NAT Gateway** | Public subnet 1 (AZ A) | بيسمح للـ EC2 اللي في private subnets **تخرج** للإنترنت (تحديثات مثلا) من غير ما حد بره يقدر **يدخل** عليها. |
| **ALB** | Public subnet 1 و2 | نقطة الدخول. |
| **EC2 (ASG)** | Private subnet 1 و2 | الشغل الفعلي. |
| **S3 VPC Endpoint** | مربوط بالـ Private route table | طريق داخلي ومجاني لـ S3. |

**Route Tables (التوجيه):**
- Public RT: `0.0.0.0/0 → Internet Gateway`.
- Private RT: `0.0.0.0/0 → NAT Gateway` + مسار S3 → الـ Endpoint.

**نقطة ضعف تعرفها قبل ما يسألوا:** عندنا NAT واحد بس في AZ A. لو AZ A وقعت، الـ EC2 اللي في AZ B هيفقد الخروج للإنترنت (بس التوقع هيفضل شغال لأن S3 عن طريق الـ Endpoint). في الإنتاج بنحط NAT في كل AZ، وإحنا اخترنا واحد لتوفير التكلفة.

### 5.6 Scalability و Availability: طبقناهم إزاي؟
**Availability (الإتاحة):**
1. الـ EC2 على **AZ مختلفين**. لو AZ وقع، التاني بيكمل.
2. الـ ALB بيعمل **Health Check** على `/health` كل 15 ثانية. لو instance مبقاش healthy بيتشال من التوزيع.
3. الـ ASG عنده `HealthCheckType: ELB`، فلو instance باظ بيعمل واحد جديد بداله تلقائيا.
4. أقل عدد دايما 2 (واحد في كل AZ).

**Scalability (التوسع):**
- الـ ASG: `Min 2 / Desired 2 / Max 4`.
- **Target Tracking Policy:** متوسط الـ CPU المطلوب 50%. لو عدّى، بيزوّد instances (لحد 4). لو نزل بيقلّل.
- **Launch Template:** وصفة الـ instance (AMI Amazon Linux 2023، النوع، الـ SG، الـ IAM، الـ user-data اللي بيسحب الكود من S3 ويشغّله كـ systemd service).

**الصراحة:** الـ Rubric عايز scaling "تحت load". عندنا `load_test.py --stress-seconds 180` بيعمل الحمل ده. لازم تشغّله قبل المناقشة وتورّيهم الـ Activity tab في الـ ASG، وإلا بيتقيّم "set up but not tested". وكمان نقطة `/api/stress` اتضافت بعد النشر الأول، فلازم تعيدوا `deploy_aws_demo.sh` (بيرفع الكود الجديد) وتعملوا Instance Refresh أو تستنوا instances جداد.

### 5.7 CloudWatch إيه هو؟
**CloudWatch = نظام المراقبة في AWS.** ليه 4 حاجات:
1. **Metrics:** أرقام على مدار الوقت (CPU وعدد طلبات الـ ALB وعدد الـ hosts السليمة). ضفنا Metrics خاصة بينا: `PredictionsCount` و`HighRiskDiskAlerts` و`LambdaDrivesEvaluated`.
2. **Logs:** نصوص من التطبيق. التطبيق بيكتب كل توقع في Log group `/cs489/phase2/disk-failure-prediction`.
3. **Dashboard:** صفحة رسومات (عندنا 3 رسومات: CPU وطلبات الـ ALB والـ metrics الخاصة).
4. **Alarms (عندنا اتنين):**
   - `HighCpuAlarm`: لو متوسط CPU للـ ASG أكتر من 70% لمدة دقيقتين.
   - `UnhealthyHostAlarm`: لو في instance واحد على الأقل unhealthy.

**الصراحة:** الـ Alarms مش مربوطة بـ SNS يعني مش بتبعت إيميل، بتتغير حالتها بس. والـ Logs اتأكدنا إن الكود بيكتب فيها لكن لازم تفتح الـ Log group قبل المناقشة وتتأكد إنه فيه أحداث.

### 5.8 CloudFormation و Lambda و CloudShell و SSM
- **CloudFormation:** بتكتب البنية كلها في ملف YAML ويبنيها AWS. فايدته إنك تعيد بناءها في 3 دقايق بدل ساعات يدوي. (Bonus C3)
- **Lambda:** كود بيشتغل من غير سيرفر، وبتدفع بالثانية. بتقيّم دفعة هاردات من S3. (Bonus C2)
- **CloudShell:** terminal جوه المتصفح بنشغّل منه كل الأوامر.
- **SSM Session Manager:** دخول آمن على الـ EC2 من غير SSH.

---

## 6. الـ Rubric سطر سطر: هيسألوا إيه وتجاوب إيه

| البند | هيسألوا | الإجابة |
|---|---|---|
| **A1** المشكلة والفكرة | إيه المشكلة؟ ومين غيركم عملها؟ | توقع عطل الهارد قبلها بـ 7 و30 يوم مع ميزانية إنذارات كاذبة 0.1%. في 5 أبحاث 2025-2026 (DFPoLD وSDGR-Net وغيرهم)، ومعظمهم بيستخدم داتا منقاة أو random split. إحنا شغالين على داتا حقيقية بتقسيم زمني. |
| **A2** الـ Prototype | بيشتغل فعلا؟ | آه: تدريب على 7.46GB حقيقية على EC2 + API حي على ALB يرجع توقع فعلي. |
| **A3** النتايج | الفرق بين الـ Baseline والـ Proposed؟ | الجدول في القسم 2. AP من 0.83% لـ 10.50%. والـ Baseline بيكسر ميزانية الـ FPR. |
| **A4** Reproducibility | أعيد النتايج إزاي؟ | الـ GitHub فيه README بالأوامر. والـ seed ثابت (42). |
| **B1** الرسمة | الرسمة مطابقة؟ | آه، وموضّح فيها إن الـ Batch Trainer في Lab VPC منفصل. |
| **B2** EC2 | شغلكم الفعلي على EC2؟ | آه، `t3.medium` اشتغل 29 دقيقة (فيه سكرين شوت CPU وصل 99.95% ولوج `exit=0`). |
| **B3** S3 وEBS | تنظيم وأمان؟ | `raw/processed/results`، Block Public Access، SSE-S3، Versioning، Lifecycle، والكود بيقرا ويكتب S3 مباشرة بـ boto3. |
| **B4** IAM | مفاتيح؟ | مفيش مفاتيح، Roles بس، IMDSv2. قيد الـ Academy على الـ users. |
| **B5** VPC | ليه public وprivate؟ | الـ ALB لازم يتشاف من الإنترنت، لكن الـ EC2 محتاجة حماية فتتحط private وبتوصل S3 عن طريق Endpoint. |
| **B6** Scaling | وريني الـ scaling | شغّل `load_test.py --stress-seconds 180` وافتح ASG ← Activity. |
| **B7** CloudWatch | Dashboard وLogs وAlarm؟ | آه: Dashboard وLog group واتنين Alarms. |
| **C2/C3** | Lambda وCloudFormation | موجودين ومنشورين. |
| **C1** | Containers | موجود `Dockerfile` في الريبو، بس **مش اتبنى ولا اتشغّل على ECS**، فمتقولوش إنه اتنفّذ. |

---

## 7. أسئلة ممكن تيجي وإجاباتها

**س: ليه LightGBM؟** سريع، بيتعامل مع القيم الفاضية (NaN) من غير ما نعمل imputation، وممتاز مع الداتا الجدولية.

**س: ليه مستخدمتوش random split؟** لأن ده بيسرّب المستقبل للتدريب. التقسيم الزمني بيحاكي الواقع: نتدرب على الماضي ونتوقع المستقبل.

**س: يعني إيه FPR وليه ثبتّوه على validation؟** FPR نسبة الإنذارات الكاذبة. بنختار الـ threshold على الـ validation وبنثبّته. لو اخترناه على الـ test كنا بنغش لأن الموديل شاف الإجابة.

**س: ليه Recall بس 25%؟ ده قليل.** عشان الميزانية صارمة (0.1% FPR). لو سمحنا بـ 1% FPR الـ recall بيوصل 54%. ده trade-off تشغيلي.

**س: النتايج دي حقيقية؟** آه، من `metrics.json` الأصلي المرفوع على الـ GitHub، ومحفوظ معاه hash لكل ملف ZIP.

**س: ليه مستخدمتوش Auto Scaling للتدريب؟** التدريب job واحد بيخلص في 29 دقيقة (batch)، فمفيش داعي. الـ ASG للـ inference الـ online.

**س: ليه IAM Role وليه ده أحسن من Access Key؟** الـ Key ممكن يتسرب في الكود. الـ Role بيدي صلاحيات مؤقتة بتتجدد وبتتلغي لوحدها.

**س: إيه الفرق بين Security Group وNACL؟** الـ SG على مستوى الـ instance وبيحفظ الحالة (stateful). الـ NACL على مستوى الـ subnet ومش بيحفظ الحالة. إحنا استخدمنا SG بس.

**س: فين التكلفة؟** التدريب كله حوالي 0.02$. الـ NAT Gateway هو الأغلى (حوالي 0.045$/ساعة) فبتوقفوا الـ stack بعد العرض.

**س: إيه اللي ممكن يتحسّن؟** أكتر من موديل هارد (cross-model)، أكتر من seed مع confidence intervals، HTTPS بشهادة ACM، NAT في كل AZ، ربط الـ Alarms بـ SNS، وتشغيل الـ Docker على ECS.

---

## 8. 7 حاجات لازم تعرفها قبل ما تدخلوا (الأخطاء الشائعة)

1. الـ Sandbox بيقفل بعد 3 ساعات: شغّلوا `deploy_aws_demo.sh` قبل العرض بـ 15 دقيقة.
2. الـ ALB على HTTP مش HTTPS، وممكن Chrome يعمل block، استخدموا Firefox أو Incognito.
3. شغّلوا الـ stress test قبل الدخول بـ 5 دقايق.
4. افتحوا Log group وتأكدوا فيه أحداث.
5. متقولوش إن الـ Docker اشتغل. هو ملف جاهز بس.
6. اتفقوا مين بيشرح إيه. الـ Rubric عايز كل عضو يقدر يشرح.
7. راجعوا جدول "مين عمل إيه" في التقرير (Table IV) وعدّلوه لو مش مطابق للواقع.
