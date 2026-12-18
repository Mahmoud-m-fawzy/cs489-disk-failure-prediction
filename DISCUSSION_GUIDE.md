# دليل المناقشة السريع (CS489 Phase 2 — Project #7 / Team #53)

ده الدليل الكامل للي تعملوه النهاردة وقبل ما تدخلوا لمهندس أحمد ياسر بـ 15 دقيقة عشان تضمنوا الـ **20/20** بإذن الله.

---

## الخطوة 1: رفع الكود على GitHub (بياخد دقيقة واحدة — عشان درجة A4)

المشروع متجهز بالكامل بـ `git init` وأول `commit` جاهز! كل اللي عليك:
1. افتح [https://github.com/new](https://github.com/new) من حساب `Mahmoud-m-fawzy`.
2. سمّي الريبو بالظبط: **`cs489-disk-failure-prediction`** وخليه **Public** (من غير ما تعلم على Add README أو .gitignore).
3. افتح PowerShell جوه فولدر `d:\Cloud Project\Phace_2` وشغّل الأمرين دول:

```powershell
git remote add origin https://github.com/Mahmoud-m-fawzy/cs489-disk-failure-prediction.git
git push -u origin main
```
*(لو اخترت اسم ريبو مختلف أو حساب تاني، قولّي أغيرلك اللينك في الـ Report والـ Slides في ثانية).*

---

## الخطوة 2: ورق الطباعة والتسليم (Submission & Print)

1. **اطبع ورقة الـ Rubric جاهزة ببياناتكم (معاك نسخة Word و PDF جاهزة للطباعة فوراً):**
   - الملفات: `CS489_Rubric_Sheet_Team53_Filled.pdf` (أو `.docx`)
   - مكتوب فيه:
     - **Project Name:** `Disk Failure Prediction in Cloud Data Centres Under Extreme Class Imbalance`
     - **Project / Topic Number:** `7` — **Team Number:** `53`
     - `Ali Ahmed Nouraldahr Ibrahim Elsayed Alshawil` (`248971`)
     - `Mahmoud Mohamed Mahmoud Fawzy Ali` (`241805`)
2. **ملفات التسليم (Deliverables قبل ديدلاين 19 ديسمبر):**
   - التقرير النهائي: `CS489_Phase2_IEEE_Report.docx` و `CS489_Phase2_IEEE_Report.pdf`
   - العرض التقديمي (13 سلايد فيها كل السكرين شوتس الحية): `CS489_Phase2_Presentation.pptx`
   - رسمة AWS الرسمية: `aws_architecture.drawio` و `aws_architecture.png`
   - السكرين شوتس الحية المجمعة: فولدر `runs/aws-live-2026-12-18/`

> **تنبيه مهم جداً وقت عرض الـ Live ALB URL:** المتصفح Chrome على جهازك عمل block لروابط HTTP العادية لـ `*.elb.amazonaws.com` (`net::ERR_BLOCKED_BY_CLIENT` بسبب extension/antivirus أو سياسة HTTPS-first). لو فتح معاك رسالة blocked قدام المعيد:
> - جرب تعطيل الـ ad-blocker مؤقتاً أو افتح الرابط في **Firefox / Incognito** أو على الموبايل، **أو** وريه الـ API شغال لايف فوراً من PowerShell بالأمر:
>   `curl.exe -s http://cs489-phase2-alb-1517541096.us-east-1.elb.amazonaws.com/health`
>   أو `python load_test.py http://cs489-phase2-alb-1517541096.us-east-1.elb.amazonaws.com --requests 20 --concurrency 2`!

---

## الخطوة 3: فتح الـ AWS Console وتشغيل الـ Infrastructure قبل المناقشة بـ 15 دقيقة

بما إن م. أحمد ياسر طلب في الإيميل التاني إن **الـ AWS Console يكون مفتوح على الـ Infrastructure بتاعتكم قبل ما تدخلوا المناقشة**:

1. افتح **AWS Academy Learner Lab** واضغط **Start Lab** واستنى لحد ما الدائرة تبقى خضرا، واضغط **AWS** عشان يفتح الـ AWS Console.
2. افتح **AWS CloudShell** (الأيقونة `>_` اللي فوق جنب شريط البحث في الـ AWS Console).
3. انسخ والصق الـ 3 سطور دول بس:

```bash
git clone https://github.com/Mahmoud-m-fawzy/cs489-disk-failure-prediction.git
cd cs489-disk-failure-prediction
bash deploy_aws_demo.sh
```

4. خلال **3 لـ 4 دقايق** السكريبت هيبني الـ Stack كله أوتوماتيك وهيطلعلك في الآخر لينك الـ **Live ALB Web Dashboard (`http://cs489-phase2-alb-...amazonaws.com`)**!

---

## الخطوة 4: الـ Tabs اللي تفتحها وتسيبها جاهزة قدام المعيد في المتصفح

افتح الـ 7 Tabs دول بالترتيب قبل ما تدخلوا:

1. **Tab 1 — Live ALB Web Dashboard (`http://cs489-phase2-alb-...`)**:
   - دوس قدام المعيد على **Healthy Drive Preset** (هيطلع `HEALTHY / NORMAL` ~4.9%)، وبعدها دوس على **Imminent Failure Preset** (هيطلع **`CRITICAL ALERT (0.1% FPR Budget)`** بنسبة `98.81%` في حين إن الـ Baseline القديم جاب `2.53%` بس ومعرفش يمسك العطل!).
   - وريه فوق على اليمين رقم الـ **EC2 Instance** والـ **Availability Zone (`us-east-1a` أو `us-east-1b`)** — ولما تعمل Refresh أو تشغل `load_test.py` الطلبات بتتوزع على الـ 2 AZs!
2. **Tab 2 — CloudFormation Console** (`Stacks -> cs489-phase2-stack -> Resources`):
   - عشان ياخد البونص كامل (`C3: +1`) ويشوف إن كل حاجة مبنية IaC مش يدوي.
3. **Tab 3 — VPC Console** (`Your VPCs -> cs489-phase2-vpc -> Resource map`):
   - الـ **Resource map** في صفحة الـ VPC بيعرض جرافيك رهيب لـ `2 Public Subnets` + `2 Private Subnets` + `NAT Gateway` + `Internet Gateway` + `S3 Gateway Endpoint` مطابق لرسمتنا في الـ Presentation بالظبط (`B1` + `B5`)!
4. **Tab 4 — EC2 Console** (`Instances` + `Load Balancers` + `Auto Scaling Groups`):
   - يشوف الـ 2 EC2 instances شغالين في Private Subnets من غير Public IP ومن غير SSH port 22 (`B2` + `B4` + `B6`).
5. **Tab 5 — S3 Console** (`cs489-phase2-diskpred-...`):
   - وريه تقسيمة الفولدرات (`raw/`, `processed/`, `results/`)، وافتح تبويب **Properties** وريه إن **Bucket Versioning = Enabled**، و **Default Encryption = SSE-S3**، وتبويب **Permissions -> Block all public access = On**، وتبويب **Management -> Lifecycle rules (`STANDARD_IA`)** (`B3`).
   - وافتح `results/live-predictions/` عشان يشوف ملف الـ JSON اللي اتكتب حالاً بـ `boto3` لما دوستوا زرار التنبؤ قدامه!
6. **Tab 6 — AWS Lambda Console** (`cs489-phase2-smart-alert-evaluator`):
   - عشان ياخد بونص الـ Lambda كامل (`C2: +1`) ويشوف الكود ونتيجة التشغيل في `results/lambda-alerts/`.
7. **Tab 7 — CloudWatch Console** (`Dashboards -> cs489-phase2-DiskFailure-Dashboard` + `Alarms` + `Log groups -> /cs489/phase2/disk-failure-prediction`):
   - عشان ياخد درجة `B7` كاملة!

---

## الخطوة 5: أهم أسئلة متوقعة في المناقشة وإجابتها النموذجية

- **س: ليه اخترتم `t3.medium` في الـ Batch Training؟**
  - ج: لأن بيانات الـ `ST4000DM000` بعد الفلترة حوالي 11.2 مليون صف، واستهلاك الرام الفعلي (`Peak RSS`) وصل `3.38 GiB`، فـ `t3.medium` (`2 vCPUs, 4 GiB RAM` مع `30 GiB gp3 EBS`) كانت أنسب وأوفر اختيار (`$0.0418/hr`، يعني التجربة كلها كلفت `$0.0204` في 29 دقيقة)، وفي الـ Online Inference استخدمنا `t3.micro` ورا Auto Scaling Group لتقليل التكلفة.
- **س: إزاي بتضمنوا الأمان وإن مفيش Credentials متسربة ولا SSH مفتوح؟**
  - ج: مفيش أي Access Keys في الكود أو Git؛ الـ EC2 بيستخدم **IAM Instance Profile مع IMDSv2 (`HttpTokens=required`)**، والـ Security Group بتاعة الـ EC2 قافلة بورت 22 (SSH) تماماً وبتقبل بس بورت `8080` من الـ Security Group بتاعة الـ ALB فقط، والدخول الإداري بيتم عن طريق **AWS Systems Manager Session Manager (SSM)**.
- **س: إزاي الـ EC2 في الـ Private Subnet بيكلم S3؟**
  - ج: عن طريق **S3 Gateway VPC Endpoint** مربوط بالـ Private Route Table، فالترافيك بين EC2 و S3 بيمشي جوه شبكة AWS الداخلية مجاناً ومن غير ما يعدي على الـ NAT Gateway أو الإنترنت.
- **س: ليه الموديل المقترح (`Temporal + Balanced Class Weights`) أحسن من الـ Baseline؟**
  - ج: لأن نسبة الأعطال في الداتا الحقيقية `0.061%` بس (عطل لكل 1633 يوم سليم). الـ Baseline غير الموزون بيعتمد على قراءة اليوم الحالي بس وبيكسر ميزانية الإنذارات الكاذبة (`0.185% > 0.1%`). لما ضفنا فروق التدهور الزمنية (`1-day` و `7-day deltas`) مع `balanced class weights`، الـ Average Precision زاد **12.7 ضعف** (`0.83% -> 10.50%`) ومسكنا **37.1% من الهاردات اللي باظت قبل ما تبوظ بمتوسط 7 أيام** مع الحفاظ على الإنذارات الكاذبة عند `0.065%` (أقل من سقف الـ `0.1%`).
