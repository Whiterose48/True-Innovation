**System Prompt / Note for AI:** 
> **คำแนะนำเพิ่มเติมสำหรับการพัฒนาระบบ:** ให้อ่านและวิเคราะห์ข้อมูล Paper จาก NotebookLM ควบคู่ไปด้วย เพื่อนำองค์ความรู้มาออกแบบและปรับจูนระบบ (AI Architecture & Data Pipeline) ให้ออกมาดีที่สุด มีความแม่นยำสูง และตอบโจทย์การใช้งานทางการแพทย์ได้จริง

---

## 1. End-to-End Project Scope (Data Flow & User Journey)

### ต้นน้ำ (Input Layer)
* ผู้ใช้/อสม./Caregiver เปิด LINE OA → กด Rich Menu "เริ่มสแกน" 
* Bot ส่งคำแนะนำท่าถ่ายภาพ 2 ท่า ("อี" เผยเหงือก/ฟัน, "อ้า" เผยลิ้น) 
* ผู้ใช้ถ่ายและส่งภาพผ่าน LINE Messaging API 
* ระบบตรวจสอบคุณภาพภาพเบื้องต้น (blur detection, แสง, มุมกล้อง) ก่อนรับเข้าสู่ pipeline

### กลางน้ำ (Processing Layer)
* Webhook รับภาพ → เก็บลง Bronze Layer (raw image + metadata: LINE user ID, timestamp, station/location)
* YOLO/CNN model ประมวลผลภาพ → ตรวจจับ (a) คราบพลัค/ปัญหาเหงือกจากภาพ "อี" (b) ฝ้าขาว/ความสะอาดลิ้นจากภาพ "อ้า"
* ผลลัพธ์ + confidence score → Silver Layer (cleaned, structured data)
* Business logic เชื่อมผลตรวจกับความเสี่ยงโรคระบบ (rule-based mapping ไปก่อนสำหรับ MVP เช่น ฝ้าขาวหนา+สูงวัย → risk flag ปอดอักเสบจากการสำลัก) → Gold Layer

### ปลายน้ำ (Output Layer)
* **ฝั่งผู้ใช้:** ผลลัพธ์กลับผ่าน Flex Message ทันที (สีเขียว/เหลือง/แดง, คำแนะนำเข้าใจง่าย, ปุ่มนัดหมาย/โทรหา อสม.)
* **ฝั่งสาธารณสุข:** ข้อมูล Gold Layer สรุปเป็น Dashboard บน Power BI (DAX) แสดง heat map ความเสี่ยงตามพื้นที่ อัตราการคัดกรอง แนวโน้มความสัมพันธ์ของโรค

---

## 2. Work Structure & System Architecture

```text
[LINE OA] --webhook--> [Backend API (FastAPI/Node)] --image--> [Object Storage: Bronze]
                             |
                             v
                   [AI Inference Service: YOLO/CNN]
                             |
                             v
                 [ETL: Bronze -> Silver -> Gold] (Medallion, batch/stream)
                             |
                   +---------+---------+
                   v                   v
          [Flex Message Reply]   [DuckDB/Parquet Warehouse]
          (กลับสู่ผู้ใช้ทันที)         |
                                       v
                                [Power BI Dashboard]
                                (สาธารณสุข/อสม.)
```

---

## 3. 48-Hour Prototype Development Plan

### Phase 1 (ชม. 0-8): Setup & Foundation
* **Front-End:** สร้าง LINE OA, Rich Menu, ทดสอบ Flex Message template เปล่า
* **AI:** รวบรวม/เตรียม dataset ภาพช่องปาก (public dataset + self-collect), เริ่ม fine-tune YOLO
* **Data Eng/BI:** ตั้ง schema Bronze/Silver/Gold, เตรียม DuckDB, โครง Power BI report เปล่า

### Phase 2 (ชม. 8-20): Core Build
* **Front-End:** ต่อ webhook รับภาพจริง, สร้าง flow ถ่ายภาพ 2 ท่า
* **AI:** เทรน/ทดสอบโมเดลตรวจพลัค+ฝ้าลิ้น ให้ได้ accuracy ใช้งานได้ (ไม่ต้อง perfect)
* **Data Eng/BI:** เขียน ETL script Bronze→Silver→Gold, เชื่อม DAX measure พื้นฐาน (จำนวนสแกน, % ความเสี่ยง)

### Phase 3 (ชม. 20-32): Integration
* **เชื่อมทุกส่วนเข้าด้วยกัน:** LINE → AI → Data Pipeline → Flex Message ตอบกลับ → Power BI แสดงผลจริง
* ทดสอบ end-to-end กับภาพจริงหลายเคส

### Phase 4 (ชม. 32-40): Polish & UX
* ปรับ UI Flex Message ให้เป็น Neo-brutalism/2D Flat สีพาสเทล อ่านง่ายสำหรับผู้สูงวัย
* ปรับ Power BI dashboard ให้สวย พร้อมพรีเซนต์
* แก้ bug, edge case (ภาพเบลอ, แสงไม่พอ)

### Phase 5 (ชม. 40-48): Demo Prep
* ซ้อม pitch, เตรียม slide คู่แข่ง/positioning ตามส่วนที่ 1
* เตรียม backup plan (recorded demo) กันเน็ตล่มตอนพรีเซนต์สด
* Final rehearsal ทั้งทีม

---

## 4. Public Datasets for AI Training (Oral Lesions & Diseases)
รวบรวมชุดข้อมูลภาพถ่ายช่องปากสำหรับนำมาใช้ Train/Fine-tune โมเดล YOLO และ CNN:
* Oral Diseases Dataset
* Oral Cancer Lips and Tongue Images
* Oral Lesions Malignancy Detection Dataset
* BIOHIT Tongue Image Dataset

---

## 5. Reference Papers

### 📄 Paper 1: Performance of deep learning models for the classification and object detection of different oral white lesions using photographic images

**Authors:** Siribang-On Piboonniyom Khovidhunkit, Kunchidsong Phosri, Bhornsawan Thanathornwong, Dulyapong Rungraungrayabkul, Suvit Poomrittigul, Treesukon Treebupachatsakul
**Identifiers:** PMID: 40841423 | PMCID: PMC12371035 | DOI: 10.1038/s41598-025-14450-w

#### Abstract
Computer vision adjunctive technology for oral lesion diagnoses has been developed to detect and identify Oral Potentially Malignant Disorders (OPMDs) and non-OPMDs. The early detection of OPMDs can reduce the risk of oral cancer development, improving the survival rate of the patients. This study aims to evaluate the computer vision technique in the white oral lesion domain within the scope of photographic images. Deep learning techniques for the classification of Convolution Neural Networks (CNNs) and transformer neural networks, and one-stage models of YOLOv7 and YOLOv8 were utilized to classify and detect five classes of OPMDs and non-OPMDs oral white lesions including oral leukoplakia, oral lichen planus, pseudomembranous candidiasis, oral ulcers covered with pseudomembrane and other white benign oral lesions. From the evaluation results of classification, the IFormerBase model achieves overperformance compared to CNN models with accuracy, precision, and F1 score of more than 80% on the test set. The best model for object detection is YOLOv7 with 84.5% mean Average Precision (mAP) at Intersection over Union (IoU) threshold of 0.3 and 74.5% at IoU of 0.5 on the test set. Object detection results reveal promising automatic oral lesion identification, which can be further developed to enhance the lesion screening system.

**Keywords:** Cancer; Classification; Deep learning; Object detection; Oral white lesions.
**Copyright:** © 2025. The Author(s).

#### Declarations
* **Conflict of interest statement:** The authors declare no competing interests.
* **Ethics approval and consent to participate:** This study was approved by the Ethical Committee of the Faculty of Dentistry/Faculty of Pharmacy, Mahidol University COA.NO.MU-DT/PY-IRB 2021/092.2010, which was in full compliance with International Guidelines for Human Research Protection including the Helsinki Declaration, the Belmont Report, CIOMS Guideline, and the International Conference on Harmonization in Good Clinical Practice. The date of ethics approval was 20 October 2021. Since the images used in this study were intraoral images, participant identification was not applicable. Informed consent in Thai language was obtained from all the participants in the study.

#### Figures
* **Fig. 1:** Examples of image dataset of…
* **Fig. 2:** Definition of true positive, false…
* **Fig. 3:** Results of confusion matrices of…
* **Fig. 4:** Validation set results of ROC…
* **Fig. 5:** The PR-curve plots of four…
* **Fig. 6:** Example of images detected by…

#### Similar Articles
* **AI-based analysis of oral lesions using novel deep convolutional neural networks for early detection of oral cancer.** Warin K, et al. *PLoS One.* 2022 Aug 24;17(8):e0273508. (PMID: 36001628)
* **Advancements in diagnosing oral potentially malignant disorders: leveraging Vision transformers for multi-class detection.** Vinayahalingam S, et al. *Clin Oral Investig.* 2024 Jun 8;28(7):364. (PMID: 38849649)
* **Performance of deep convolutional neural network for classification and detection of oral potentially malignant disorders in photographic images.** Warin K, et al. *Int J Oral Maxillofac Surg.* 2022 May;51(5):699-704. (PMID: 34548194)
* **[Progress in clinicopathological diagnosis of oral potentially malignant disorders].** Cui Y, et al. *Hua Xi Kou Qiang Yi Xue Za Zhi.* 2025 Jun 1;43(3):314-324. (PMID: 40523811)
* **Deep learning for early diagnosis of oral cancer via smartphone and DSLR image analysis: a systematic review.** Thakuria T, et al. *Expert Rev Med Devices.* 2024 Dec;21(12):1189-1204. (PMID: 39587051)

#### Cited By
* **Automated deep learning detection of orthodontically induced external apical root resorption in maxillary incisors on panoramic radiographs.** Özden S, et al. *Prog Orthod.* 2026 Feb 26;27(1):7. (PMID: 41741904)

#### References
1. Zahid, E., Bhatti, O., Zahid, M. A. & Stubbs, M. Overview of common oral lesions. Malays Fam Physician. 17 (3), 9–21 (2022).
2. Mortazavi, H. et al. Oral white lesions: an updated clinical diagnostic decision tree. Dent. J. (Basel). 7 (1), 15 (2019).
3. Hellstein, J. W. & Marek, C. L. Candidiasis: red and white manifestations in the oral cavity. Head Neck Pathol.13 (1), 25–32 (2019).
4. Philipone, E. M. & Peters, S. M. Ulcerative and inflammatory lesions of the oral mucosa. Oral Maxillofac. Surg. Clin. North. Am.35 (2), 219–226 (2023).
5. van der Waal, I. Oral leukoplakia, the ongoing discussion on definition and terminology. Med. Oral Patol. Oral Cir. Bucal. 20 (6), e685–e692 (2015).

---

### 📄 Paper 2: Evaluation of Artificial Intelligence-Based Diagnostic Tools for Accurate Detection and Classification of Oral Lesions: A Clinical Study

**Authors:** Khushali Shah, Ankit Dhimole, Neetu Pandey, Robium Naorem, Rangoli Srivastava, Sameer Gupta
**Identifiers:** PMID: 41522941 | PMCID: PMC12788545 | DOI: 10.4103/jpbs.jpbs_1229_25

#### Abstract
* **Background:** Early detection and accurate classification of oral lesions are essential for effective clinical management and prevention of malignant transformation. Recent advancements in artificial intelligence (AI) have led to the development of diagnostic tools aimed at enhancing clinical decision-making.
* **Methods:** A prospective clinical study was conducted involving 180 patients presenting with suspicious oral lesions at a tertiary dental care center. Digital images of lesions were captured and analyzed using an AI-powered diagnostic software trained on a dataset of over 10,000 labeled images. Each case was also evaluated by two oral pathologists, followed by histopathological confirmation. Sensitivity, specificity, accuracy, and Cohen's kappa coefficient were calculated to assess diagnostic concordance.
* **Results:** The AI system achieved an overall diagnostic accuracy of 91.1% (±4.3), sensitivity of 93.6%, and specificity of 89.2%. The concordance between AI and histopathological diagnosis was substantial (κ =0.83; P < 0.001). The highest performance was observed in detecting leukoplakia (95.2% accuracy) and oral lichen planus (92.4%). Misclassification occurred primarily in cases of mild dysplasia and nonspecific ulcerations.
* **Conclusion:** The AI-based diagnostic tool demonstrated high diagnostic accuracy and substantial agreement with histopathological findings. It shows promise as a chairside adjunct to enhance clinical decision-making and early detection of potentially malignant oral lesions.

**Keywords:** AI; detection; oral lesions.
**Copyright:** © 2025 Journal of Pharmacy and Bioallied Sciences.

#### Declarations
* **Conflict of interest statement:** There are no conflicts of interest.

#### Similar Articles
* **Assessing AI-Based Software's Precision in Identifying Oral Lesions from Radiographs.** Babkair HA, et al. *J Pharm Bioallied Sci.* 2025 Jun;17(Suppl 2):S1255-S1257. (PMID: 40655742)
* **Diagnostic Performance of AI-Powered Histopathology: Can Machines Match Oral Pathologists in Identifying Epithelial Dysplasia?** Abdul NS, et al. *J Pharm Bioallied Sci.* 2025 Dec;17(Suppl 4):S3186-S3188. (PMID: 41522969)
* **Comparison of humans versus mobile phone-powered artificial intelligence for the diagnosis and management of pigmented skin cancer in secondary care: a multicentre, prospective, diagnostic, clinical trial.** Menzies SW, et al. *Lancet Digit Health.* 2023 Oct;5(10):e679-e691. (PMID: 37775188)
* **Are Artificial Intelligence Models Reliable for Clinical Application in Pediatric Fracture Detection on Radiographs? A Systematic Review and Meta-analysis.** Ximenes GF, et al. *Clin Orthop Relat Res.* 2026 Feb 1;484(2):371-385. (PMID: 40839831)
* **Diagnostic accuracy of artificial intelligence assisted clinical imaging in the detection of oral potentially malignant disorders and oral cancer: a systematic review and meta-analysis.** Li J, et al. *Int J Surg.* 2024 Aug 1;110(8):5034-5046. (PMID: 38652301)

#### References
1. Patil S, Albogami S, Hosmani J, Mujoo S, Kamil MA, Mansour MA, et al. Artificial intelligence in the diagnosis of oral diseases: Applications and pitfalls. Diagnostics (Basel) 2022;12:1029.
2. Dhopte A, Bagde H. Smart smile: Revolutionizing dentistry with artificial intelligence. Cureus. 2023;15:e41227.
3. Talpur S, Azim F, Rashid M, Syed SA, Talpur BA, Khan SJ. Uses of different machine learning algorithms for diagnosis of dental caries. J Healthc Eng. 2022;2022:5032435.
4. Agrawal P, Nikhade P. Artificial intelligence in dentistry: Past, present, and future. Cureus. 2022;14:e27405.
5. Bonny T, Al Nassan W, Obaideen K, Al Mallahi MN, Mohammad Y, El-Damanhoury HM. Contemporary role and applications of artificial intelligence in dentistry. F1000Res. 2023;12:1179.

### Read in NotebookLLM
https://notebooklm.google.com/notebook/549c1f66-dce7-41da-aa51-8d5a3f3ac4a2

---

## 6. Recheck & Evidence-Grounded Plan (จาก NotebookLM Papers)

> **Recheck note:** เอกสารอ้างอิงทั้งหมด (Paper 1–2) และ Public Datasets ในส่วนที่ 4 มุ่งเป้าที่ **OSCC / OPMD (มะเร็งช่องปาก & รอยโรคก่อนมะเร็ง)** ไม่ใช่คราบพลัค/ความสะอาดลิ้น → ความเสี่ยงโรคระบบ ที่เขียนไว้เดิมในส่วนที่ 1
> **Decision (ยืนยันแล้ว):** **Pivot คลินิกสโคปเป็น OSCC/OPMD Cancer Screening** ให้ตรงกับหลักฐานและ dataset — AI จำแนก Healthy / OPMD / OSCC และทำ early triage (เขียว/เหลือง/แดง → ส่งต่อพบทันตแพทย์)
> ส่วนที่ 1–3 เดิมยังใช้ได้ในเชิง data-flow/architecture แต่ **เป้า AI, class schema, และข้อความ Flex Message ให้ยึดตามส่วนที่ 6 นี้เป็นหลัก**

### 6.1 Model Strategy — Classification-First (ไม่ใช่ Detection-First)

หลักฐานชี้ว่า **classification แม่นและเสถียรกว่า object detection** สำหรับภาพถ่ายช่องปาก MVP จึงควรนำด้วย classifier แล้วค่อยเสริม detection ไว้ทำ localization/visualization เท่านั้น

| งาน | โมเดลแนะนำ | ตัวเลขที่รายงาน | หมายเหตุ |
|------|-----------|----------------|----------|
| **Classification (แกนหลัก MVP)** | **Custom Lightweight CNN** (VGG-style + ResNet shortcuts) | Accuracy 93.44%, macro-recall 92.67%, specificity 96.15% | **4.1M params, ~720MB peak GPU, 14.9ms inference** — เหมาะ mobile/low-resource ชนะ ResNet-50 |
| Classification (ถ้าต้อง accuracy สูงสุด) | **DenseNet-169** | AUC 1.00 (OSCC), 0.98 (OPMD) | โมเดลใหญ่กว่า ใช้เป็น server-side ได้ |
| Classification (baseline) | ResNet-101 | F1 87.07% (lesion vs no-lesion), 78.30% (referral vs no) | ทางเลือก triage แบบ 2-class |
| **Object Detection (เสริม, optional)** | **Faster R-CNN** | AUC 0.88 (OSCC), 0.64 (OPMD), F1 รวม 41.35% | detection ที่ดีสุดแต่ score ยังต่ำ ใช้ทำ bounding box โชว์ตำแหน่งเท่านั้น |
| ❌ **หลีกเลี่ยง** | **YOLOv5** | เร็ว 0.07s/frame แต่ **AUC 0.34 บน OPMD** | พลาดรอยโรคก่อนมะเร็งที่ subtle — ไม่เหมาะเป็นตัวตัดสิน |

> **แก้จากแผนเดิม:** ส่วนที่ 2–3 ระบุ "YOLO/CNN" เป็นแกน — ให้เปลี่ยนเป็น **Lightweight CNN classifier เป็นแกน**, YOLO/Faster R-CNN เป็น optional visualization layer

### 6.2 Image Preprocessing & Quality-Control Pipeline

ทำ QC ก่อนเข้าโมเดลเสมอ (สอดคล้อง "blur detection" ในส่วนที่ 1):

1. **Quality gate (input):** reject ภาพเบลอ/หลุดโฟกัส/แสงไม่พอ ก่อนถึงโมเดล — แนะนำถ่ายใต้แสงธรรมชาติหรือไฟ dental chair
2. **Noise reduction:** median filter + Gaussian smoothing (ลด salt-and-pepper + high-freq noise โดยรักษาขอบรอยโรค)
3. **Contrast:** **CLAHE** tiles 8×8, clip limit 2.0 (เพิ่ม local contrast ไม่ขยาย noise พื้นหลัง)
4. **Normalize + resize:** rescale pixel → normalize ด้วย **ImageNet mean/std**; resize **224×224** (classification) หรือ **256×256** (detection)
5. **Augmentation (เฉพาะตอน train):** rotation ±15°, flips, zoom 0.9–1.1×, translation 10–20%, brightness/contrast shift — กัน overfitting

### 6.3 Dataset, Class Schema & Imbalance

* **จำนวนภาพ:** โมเดลที่สำเร็จ fine-tune บน **~980–3,000 ภาพ annotated**; ตั้งเป้าขั้นต่ำ **1,000–3,000 ภาพ**
* **Class schema (เลือก 1):**
  * 3-class: **Healthy / OPMD / OSCC** (แนะนำสำหรับ MVP)
  * 4-class: **Healthy / Benign / OPMD / OSCC**
* **Class imbalance:** ข้อมูลจริงเอียงหนัก (ตัวอย่าง OPMD 46.5% แต่ OSCC เพียง 4.3%)
  * รักษาสัดส่วน class ให้เท่ากันข้าม train/val/test split
  * ใช้ **weighted loss** ลงโทษ error ของ minority class (OSCC) หนักขึ้น

### 6.4 Deployment — Adjunctive, ไม่ใช่ Autonomous

* AI = **decision-support** ชู red-flag, จัด differential diagnosis, ทำ early triage ใน chat app — **คนตัดสินสุดท้าย** (GP/ทันตแพทย์)
* เหตุผล: AI ยังไม่เท่าผู้เชี่ยวชาญ board-certified, reasoning ตกในเคส atypical, เสี่ยง automation bias + hallucination
* **ถ้าเสริม LLM (multimodal):** ต้องส่ง **ภาพ + ประวัติผู้ป่วย (text) พร้อมกัน** — image-only ได้ ~58% แต่ multimodal พุ่งเป็น **86–96%**
* Flex Message triage: 🟢 ปกติ / 🟡 เฝ้าระวัง–นัดติดตาม / 🔴 red-flag–ส่งต่อทันที (ห้ามใช้คำวินิจฉัยชี้ขาด)

### 6.5 ปรับ 48-Hour Plan (delta จากส่วนที่ 3)

* **Phase 1 (AI):** โหลด dataset OSCC/OPMD (ส่วนที่ 4) จัด 3-class split รักษาสัดส่วน, ตั้ง preprocessing pipeline (6.2) → เริ่ม fine-tune **Lightweight CNN** (ไม่ใช่ YOLO)
* **Phase 2 (AI):** train classifier + **weighted loss**, วัด accuracy/recall/specificity ต่อ class; Faster R-CNN ไว้ทีหลังถ้ามีเวลา
* **Phase 3 (Integration):** LINE → QC gate → classifier → Flex triage; ทดสอบภาพจริงหลาย class โดยเฉพาะ OSCC (minority)
* **Phase 4 (Polish):** เพิ่ม Grad-CAM heatmap โชว์ว่าโมเดลดูบริเวณ mucosa จริง (สร้าง clinical trust ตอน pitch)
* **Demo framing:** ย้ำ "adjunctive triage tool" + ตัวเลขจาก paper (DenseNet AUC 1.00, custom CNN 14.9ms) เป็นจุดขาย