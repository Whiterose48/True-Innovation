# 🦷 Oral Screening Prototype (OSCC / OPMD)

Python demo of the end-to-end pipeline in `pj.md`: smartphone intraoral image →
quality gate → **Lightweight CNN classifier** (Healthy / OPMD / OSCC) → triage →
LINE Flex Message → Medallion data pipeline (Bronze/Silver/Gold on DuckDB) →
dashboard.

Clinical scope and model choices are grounded in the NotebookLM reference papers
(`pj.md` section 6). **Adjunctive triage tool — not a diagnosis.**

## Architecture

```
image ──► QC gate ──► preprocess ──► LightweightOralCNN ──► triage ──► Flex Message
        (blur/light)  (CLAHE,norm)   (3-class, ~4M params)  (🟢🟡🔴)      (to user)
                            │
                            └──► Bronze ──► Silver ──► Gold (DuckDB) ──► Dashboard
```

| Component | File |
|-----------|------|
| Config / classes / thresholds | `config.py` |
| QC gate + preprocessing | `app/preprocessing.py` |
| Lightweight CNN (VGG+ResNet) | `app/model.py` |
| Inference (MODEL or DEMO) | `app/inference.py` |
| Triage business logic | `app/triage.py` |
| LINE Flex builder | `app/flex.py` |
| Medallion pipeline + orchestration | `app/pipeline.py` |
| FastAPI + LINE webhook | `app/main.py` |
| Training script | `train/train.py` |
| Dashboard (Power BI substitute) | `dashboard/app.py` |

## Quick start

```bash
pip install -r requirements.txt

# 1. End-to-end demo (auto-generates synthetic samples, no LINE needed)
python run_demo.py

# 2. Dashboard
streamlit run dashboard/app.py

# 3. API server (test endpoint without LINE)
uvicorn app.main:app --reload
#   curl -F file=@sample_images/opmd.jpg http://localhost:8000/predict
```

## DEMO vs MODEL mode

- **No `app/weights.pt`** → inference runs a clearly-labeled **DEMO** heuristic
  (derives a pseudo-prediction from image color/texture) so the pipeline is
  fully demonstrable without a trained model. **DEMO output is not clinical.**
- **Train a model** → drop a real dataset in `data/train/{Healthy,OPMD,OSCC}/`
  and run `python -m train.train`. This saves `app/weights.pt` and inference
  auto-switches to **MODEL** mode.

Grab public datasets from `pj.md` section 4. Recommended: 1,000–3,000 images,
class-weighted loss (already wired) to handle OSCC being the rare class.

## LINE integration (live)

Credentials live in `.env` (gitignored). Channel ID `2010633843`, secret already
filled. **You must add the access token:**

1. LINE Developers Console → your channel → **Messaging API** tab →
   *Channel access token (long-lived)* → **Issue** → paste into `.env`:
   ```
   LINE_CHANNEL_ACCESS_TOKEN=<paste here>
   ```
2. Install deps (once): `pip install line-bot-sdk python-dotenv`
3. Register the Rich Menu ("เริ่มสแกน" button):
   ```bash
   python setup_richmenu.py
   ```
4. Run the server + a public HTTPS tunnel:
   ```bash
   uvicorn app.main:app --port 8000
   ngrok http 8000        # copy the https URL
   ```
5. Console → Messaging API → **Webhook URL** = `https://<ngrok>.ngrok.io/webhook`
   → **Verify** → enable *Use webhook*. Turn OFF auto-reply/greeting messages.

**Bot flow:** tap "เริ่มสแกน" → bot sends 2-pose guide (อี / อ้า) → user sends
photo → pipeline replies with the color-coded Flex triage card.

Until the access token is set, `/webhook` returns 503 on purpose; `/predict`,
`run_demo.py`, and the dashboard all keep working.

> **Security:** `.env` holds live credentials — it is gitignored, never commit
> it. Rotate the Channel secret/token in the console if they leak.


# 🦷 Smile Buddy — เอกสารพรีเซนต์ & สถาปัตยกรรม

> ผู้ช่วยคัดกรองสุขภาพช่องปากผ่าน LINE OA — ถ่ายรูปปาก → คัดกรองโรค → เชื่อมโยงไปโรคร่างกาย → ส่งต่อทันตแพทย์
> **เครื่องมือคัดกรอง/ให้ความรู้ ไม่ใช่การวินิจฉัยทางการแพทย์**

---

## 📌 1. โปรเจกต์นี้คืออะไร (Elevator pitch)

คนไทยเข้าถึงการตรวจช่องปากยาก โดยเฉพาะผู้สูงอายุในชุมชน **Smile Buddy** เปลี่ยน LINE ที่ทุกคนมีอยู่แล้วให้เป็นด่านคัดกรองแรก:
1. ถ่ายรูปปาก 2 ท่า ส่งเข้า LINE
2. AI **หลายโมเดล** คัดกรองโรคช่องปาก + ประเมินความเสี่ยงมะเร็ง
3. **เชื่อมโยงเป็น chain** ไปโรคทางร่างกาย (เบาหวาน หัวใจ ฯลฯ) พร้อมอ้างอิงงานวิจัย
4. แนะนำ + ส่งต่อทันตแพทย์

**จุดต่างในตลาด:** ระบบ oral-AI ส่วนใหญ่ตรวจโรคเดียว (ฟันผุ *หรือ* มะเร็ง) และไม่เชื่อมโยงสุขภาพร่างกาย เรารวม **หลายโรค + oral-systemic chain + เข้าถึงผ่าน LINE ชุมชน + ความซื่อตรง (บอกความมั่นใจจริง ไม่โม้)**

---

## 🎯 2. ตรวจได้กี่โรค

### ตรวจจากภาพได้จริง (7 ภาวะ + สถานะปกติ)
| กลุ่ม | โมเดล | ภาวะที่ตรวจ |
|---|---|---|
| 🦷 โรคฟัน (6) | Model A | ฟันผุ · เหงือกอักเสบ · หินปูน · ฟันเปลี่ยนสี · แผลในช่องปาก · ฟันหายแต่กำเนิด |
| 🔴 รอยโรค/มะเร็ง | Model B | เสี่ยงมะเร็งช่องปาก (OSCC) · ปกติ |

### รู้จักเชิงความรู้ (chain) — 13 ภาวะ
เพิ่ม 🟡 รอยโรคก่อนมะเร็ง (OPMD) · เชื้อราในช่องปาก · ลิ้นอักเสบ · มุมปากอักเสบ · ไลเคนพลานัส
> ⚠️ 4 ภาวะลิ้น/ปาก/ริมฝีปากยัง **ไม่มีในโมเดลตรวจภาพ** (ยังไม่มีข้อมูล train) — อยู่ในชั้นความรู้ พร้อมเปิดใช้เมื่อเก็บข้อมูลเพิ่ม

---

## 🏗️ 3. สถาปัตยกรรมระบบ

```
📱 LINE OA (ผู้ใช้)
      │  ส่งรูป
      ▼
🌐 FastAPI Webhook  ──►  🔒 PDPA gate (consent ก่อนประมวลผล)
      │
      ▼
🧪 QC Gate            → เบลอ/มืด/สว่างเกิน/เล็กเกิน = ปฏิเสธก่อนถึงโมเดล
      │ ผ่าน
      ▼
🎨 Preprocess         → ลด noise → CLAHE → resize 224 → ImageNet normalize
      │
      ▼
🧠 Multi-model
   ├── Model A (โรคฟัน 6 คลาส)
   └── Model B (รอยโรค/มะเร็ง)  ──►  ⚖️ Fusion (มะเร็งมาก่อน + veto)
      │
      ▼
🚦 Triage (เขียว/เหลือง/แดง) → 🔗 Knowledge layer (โรค→โรคระบบ + อ้างอิง)
      │
      ▼
💬 LINE Flex Card (ชื่อโรคตัวใหญ่ + chain + ปุ่มนัดหมาย)
```

**Data pipeline (Medallion บน DuckDB):**
- 🥉 **Bronze** — metadata (ไม่เก็บรูปโดยดีฟอลต์ · ใช้รหัสนิรนามแทน LINE ID)
- 🥈 **Silver** — ผล QC + คำทำนาย + ความมั่นใจ
- 🥇 **Gold** — ผล triage + สถิติสำหรับ dashboard

---

## 🗂️ 4. โครงสร้างข้อมูล & แหล่งข้อมูล

### ชุดข้อมูลที่ใช้ (Kaggle, public)
| โมเดล | ชุดข้อมูล | ใช้จริง |
|---|---|---|
| Model A (ฟัน) | `salmansajid05/oral-diseases` | 6 คลาส, **เอาเฉพาะ original** ตัด augmented, cap 300/คลาส = **1,567 รูป** |
| Model B (มะเร็ง) | `shivam17299/...` + `mohamedgobara/...` | เอาเฉพาะ original ตัด augmented = **454 รูป (leak-free)** |

### 🚨 การจัดการ data leakage (จุดที่กรรมการชอบถาม)
ชุดข้อมูลมีทั้ง original + **augmented ที่ทำไว้ล่วงหน้า** ถ้าสุ่มแบ่ง train/val ภาพ augment ของรูปเดียวกันจะหลุดไปทั้ง 2 ฝั่ง → **val พองเกินจริง** เราจึง **ตัด augmented ออกทั้งหมด** ใช้เฉพาะ original แล้วให้ตอนเทรน augment เองแบบ on-the-fly

---

## 🧠 5. การเทรนโมเดล

### เทคนิคที่ใช้ (ทุกอันมีเหตุผล)
- ♻️ **Transfer learning** — MobileNetV3 ที่ pretrain บน ImageNet แล้วเปลี่ยนหัว (ข้อมูลเราหลักร้อย-พัน เทรนใหม่จากศูนย์ไม่ขึ้น)
- 🧊 **2-phase (freeze → fine-tune)** — เทรนหัวก่อน แล้วค่อยปลดล็อกทั้งตัวที่ LR ต่ำลง 10 เท่า
- ⚖️ **Class-weighted loss** — OSCC เป็นคลาสหายาก ถ่วงน้ำหนักไม่ให้โมเดลมองข้าม
- 🎯 **Label smoothing (0.1)** — กันโมเดล "มั่นใจ 100% ปลอมๆ" ทำให้เลขความมั่นใจซื่อตรง
- 🔀 **Augmentation** — หมุน ±15° / พลิก / เลื่อน-ซูม / ปรับแสง-คอนทราสต์
- 🪞 **Train/serve consistency** — ตอนเทรนใช้ denoise+CLAHE **ตัวเดียวกัน**กับตอนใช้จริง (กัน train/serve skew)
- 🏆 **เลือก checkpoint ด้วย val macro-F1** ไม่ใช่ accuracy (สำคัญกับข้อมูล imbalance)
- ✂️ **Stratified split** — แบ่ง val แบบรักษาสัดส่วนทุกคลาส

### ผลลัพธ์จริง 📊
| โมเดล | val macro-F1 | หมายเหตุ |
|---|---|---|
| Model A (ฟัน 6 คลาส) | **0.826** | ulcer 0.95 · hypodontia 0.91 · discoloration 0.82 · caries 0.75 · calculus 0.71 · gingivitis 0.55 |
| Model B (มะเร็ง 2 คลาส) | **~0.81** | OSCC recall ~82-88% (พลาดมะเร็งน้อย = สำคัญสุด) |

⚡ **ความเร็ว:** ~175 ms/รูป (2 โมเดล บน CPU/MPS) · น้ำหนักไฟล์ 17 MB/โมเดล

---

## ⚖️ 6. ทำไมต้อง MobileNetV3 — เทียบให้เห็นภาพ

| โมเดล | พารามิเตอร์ | เหมาะกับข้อมูลน้อย | เร็วบน CPU/มือถือ | สรุป |
|---|---|:---:|:---:|---|
| **MobileNetV3-Large** ✅ | **5.5M** | ✅ (pretrained) | ✅✅ | **เลือกตัวนี้** |
| EfficientNet-B0 | 5.3M | ✅ | ✅ | ทางเลือกใกล้เคียง (ดีรองลงมา) |
| ResNet-50 | 25.6M | ⚠️ | ❌ (หนัก 5×) | แม่นพอกันแต่เกินจำเป็น + ช้า |
| ViT-B/16 | 86.6M | ❌ (กินข้อมูลมหาศาล) | ❌ | overfit บนข้อมูลเราแน่นอน |
| CNN เขียนเอง (from-scratch) | 3.5M | ❌ (ไม่ pretrained) | ✅✅ | **ลองแล้ว = เดาสุ่ม** (ข้อมูลน้อยเกิน) |

### เหตุผลที่เลือก (ตรงกับ use case)
1. 🪶 **เบา + เร็ว** → รันบนเครื่องราคาถูก/มือถือได้ (175ms) เหมาะ **คัดกรองชุมชน อสม.**
2. 🎓 **Pretrained** → ทำงานได้บนข้อมูลหลักร้อย-พัน (เราไม่มีหมื่น-แสนรูปแบบที่ ViT ต้องการ)
3. 🔬 **พิสูจน์แล้ว** — ตอนแรกลอง CNN เขียนเอง (ไม่ pretrained) ได้ผล ~เดาสุ่ม พอเปลี่ยนเป็น MobileNetV3 (pretrained) F1 กระโดดขึ้น 0.8+
4. ⚖️ ResNet/ViT แม่นพอกันหรือดีกว่านิดเดียว **แต่หนักและช้ากว่ามาก** — ไม่คุ้มกับบริบทชุมชน

> 💡 ประเด็นขาย: "เราเลือกโมเดลตาม **ข้อจำกัดจริงของ use case** (ข้อมูลน้อย + ต้องรันที่ชุมชน) ไม่ใช่เลือกตัวใหญ่สุดเพราะดูเท่"

---

## 🔗 7. จุดต่างหลัก — เชื่อมโยงโรคช่องปาก → โรคร่างกาย

ชั้นความรู้ (curate + อ้างอิงงานวิจัยจริง ไม่ใช่ AI เดา) — 13 ภาวะ เช่น:

| โรคช่องปาก | เชื่อมโยงไป (chain) | หลักฐาน |
|---|---|---|
| เหงือกอักเสบ/ปริทันต์ | 🩸 **เบาหวาน** (สองทาง) | เสี่ยงเบาหวาน RR≈1.26 · รักษาปริทันต์ลด HbA1c ~0.4% |
| " | ❤️ **หัวใจ/หลอดเลือด** | AHA/EFP consensus |
| " | 🫁 **ปอดอักเสบ (ผู้สูงอายุ)** | สำลัก — ดูแลช่องปากช่วยลด |
| ปื้นขาว (OPMD) | 🔴 **มะเร็งช่องปาก** | กลายเป็นมะเร็ง 6.6-9.7% |
| เชื้อราในช่องปาก | 🩸 **เบาหวาน**/ภูมิคุ้มกันต่ำ | น้ำตาลสูง = เชื้อราโต |
| ลิ้นอักเสบ | 🩸 **โลหิตจาง** (ขาด B12/เหล็ก) | สัญญาณคลาสสิก |

> ทุกการ์ดมี **"ℹ️ ความสัมพันธ์จากงานวิจัย ไม่ใช่การวินิจฉัยรายบุคคล"** + ปุ่มส่งต่อทันตแพทย์

---

## 🔒 8. ความเป็นส่วนตัว (PDPA)

รูปในช่องปาก + LINE ID = ข้อมูลส่วนบุคคล/สุขภาพ ทำ privacy-by-design:
- ✅ **ขอความยินยอมก่อน** ประมวลผล (แตะปุ่มเดียว)
- ✅ **ไม่เก็บ LINE ID จริง** — ใช้ salted hash
- ✅ **ไม่เก็บรูป** โดยดีฟอลต์ (ประมวลผลแล้วลบ)
- ✅ **ลบข้อมูลได้** ("ลบข้อมูลของฉัน") + retention 30 วัน

---

## 🎤 9. สิ่งที่ต้องพรีเซนต์ (Demo flow)

1. **ปัญหา** 🎯 — คนไทย/ผู้สูงอายุเข้าถึงการตรวจช่องปากยาก มะเร็งช่องปากเจอช้า = รักษายาก
2. **ทางแก้** 💡 — คัดกรองผ่าน LINE ที่ทุกคนมี ใช้ง่ายสำหรับผู้สูงอายุ (ตัวใหญ่ ปุ่มใหญ่)
3. **เดโมสด** 📱 — แอดเพื่อน → กด "✅ ยินยอม" → เมนู "เริ่มสแกน" → ส่งรูป → **ผล: ชื่อโรคตัวใหญ่ + chain + อ้างอิง**
4. **เทคนิค** 🧠 — multi-model + transfer learning + data leakage handling + calibration
5. **จุดต่าง** 🔗 — oral-systemic chain (มีวิจัยรองรับ) + ความซื่อตรง
6. **ความรับผิดชอบ** 🔒 — PDPA + "คัดกรอง ไม่ใช่วินิจฉัย" + roadmap สู่ validation จริง

> 🗣️ **ประโยคเปิด:** "เราไม่ได้ทำ AI ที่อ้างว่าวินิจฉัยมะเร็งได้ 100% — เราทำเครื่องมือคัดกรองที่ **ซื่อตรง เข้าถึงง่าย และส่งต่อหาหมอ** เพื่อให้คนเจอความผิดปกติเร็วขึ้น"

---

## ❓ 10. คำถามกรรมการ (เตรียมคำตอบ)

**Q: แม่นยำแค่ไหน?**
A: val macro-F1 ~0.82-0.83 บนชุดทดสอบ แต่ตรงไปตรงมา — บนรูปมือถือจริง (คนละ domain กับภาพคลินิกที่เทรน) จะต่ำกว่า เราจึงกรอบเป็น **คัดกรอง + ส่งต่อหมอเสมอ** ไม่เคลมวินิจฉัย

**Q: ใช้กับคนไข้จริงได้เลยไหม?**
A: ยัง — เป็น prototype/สื่อสุขศึกษา การเป็นเครื่องมือแพทย์จริงต้องผ่าน IRB + เก็บข้อมูลจริง + validation (sensitivity/specificity) + ขึ้นทะเบียน อย. (มี `CLINICAL_ROADMAP.md`)

**Q: ทำไมไม่ใช้ ResNet/ViT ที่แม่นกว่า?**
A: ดูตารางเทียบ — ViT ต้องข้อมูลหมื่น-แสนรูป (เรามีพัน = overfit), ResNet หนัก 5× ช้ากว่า MobileNetV3 แม่นพอ + เบา + เร็ว = เหมาะ use case ชุมชน

**Q: ข้อมูลน้อยไป overfit ไหม?**
A: จัดการแล้ว — augmentation + label smoothing + val split + ตัด augmented กัน leakage แต่ยอมรับว่าข้อมูลจำกัด → ทางแก้จริงคือเก็บข้อมูลเพิ่ม

**Q: ถ้าส่งรูปที่ไม่ใช่ปากล่ะ?**
A: มี QC gate กรองเบลอ/มืด แต่ยอมรับว่ายังไม่มี "detector ว่าเป็นปากไหม" = งานต่อไป

**Q: ต่างจากแอปที่มีในตลาดยังไง?**
A: ส่วนใหญ่ตรวจโรคเดียว + ไม่โยงสุขภาพร่างกาย เรารวมหลายโรค + oral-systemic chain + LINE ชุมชน + ความซื่อตรง (วิทยาศาสตร์ oral-systemic ไม่ใหม่ แต่การรวมร่าง+เข้าถึงคือจุดต่าง)

**Q: กี่โมเดล ทำไมหลายตัว?**
A: 2 โมเดลผู้เชี่ยวชาญ (ฟัน / รอยโรค-มะเร็ง) คนละ domain รวมด้วย fusion แบบ "มะเร็งมาก่อน" เพื่อความปลอดภัย + โชว์ผลทั้ง 2 โปร่งใส

**Q: ความมั่นใจ 90% แปลว่าถูก 90% ไหม?**
A: ไม่ — เป็นความมั่นใจของโมเดล ไม่ใช่ความถูกต้อง เราเขียนกำกับชัดในการ์ด และ calibrate ด้วย label smoothing แล้ว

---

## ⚠️ 11. ข้อจำกัด & แผนต่อไป (พูดเองก่อนโดนถาม = ได้ใจ)

**ข้อจำกัดที่ยอมรับ:**
- 📉 Domain shift: เทรนภาพคลินิก ใช้จริงรูปมือถือ → แม่นยำจริงต่ำกว่าตัวเลข val
- 🧾 ข้อมูลน้อย (พันรูป) + ยังไม่ validate ทางคลินิก
- 🦠 Model A ไม่มีคลาส "ปกติ" (ข้อมูลมีแต่รูปเป็นโรค)
- 👅 ลิ้น/ริมฝีปาก = มีในชั้นความรู้ ยังตรวจภาพไม่ได้

**แผนต่อไป:**
1. 🤝 จับมือคณะทันตะ/รพ. เก็บ **รูปมือถือจริง** label โดยทันตแพทย์
2. 🔬 validation study วัด sensitivity/specificity
3. 🌐 deploy ถาวร (Railway/Render) + hosting จริง
4. 🧩 เพิ่ม detector ลิ้น/ปาก + risk-fusion (ถามพฤติกรรม: บุหรี่/เบาหวาน)

---

## 🗂️ ภาคผนวก — ไฟล์สำคัญ
| ไฟล์ | หน้าที่ |
|---|---|
| `app/main.py` | FastAPI webhook + consent flow |
| `app/preprocessing.py` | QC gate + preprocess |
| `app/model.py` · `train/train.py` | สถาปัตยกรรม + สคริปต์เทรน |
| `app/inference.py` | โหลด 2 โมเดล + fusion |
| `app/oral_systemic.py` | ชั้นความรู้ 13 ภาวะ + อ้างอิง |
| `app/flex.py` | การ์ด LINE (ผล/สแกน/นัดหมาย) |
| `app/privacy.py` | PDPA (consent/hash/ลบข้อมูล) |
| `prep_data.py` · `prep_dental.py` | เตรียมข้อมูล (ตัด leakage) |
| `serve.sh` | รันเซิร์ฟเวอร์ self-healing |
| `CLINICAL_ROADMAP.md` | เส้นทางสู่การใช้จริง |
