# ชุดเวลาในเดโม CityMETER · แผนลงมือ ฉบับสาธารณะ

| เรื่อง | รายละเอียด |
|---|---|
| คืออะไร | แผนเพิ่มแผง “แนวโน้ม” ให้เดโม CityMETER ทุกเว็บ ฉบับคนอ่าน (ไฟล์นี้) และฉบับเครื่องอ่าน (`plan.json`) |
| สถานะ | แผนรุ่น 1.15.0 (r16) · 13 ธ.ค. 2569 · งานระยะ P0 เสร็จ · นำร่องระยะ P1 เผยแพร่แล้ว: School (TS-10) · Factory และ Industrial Estate (TS-11) · Administrative Area กับชุดประชากรรายเดือน (TS-12 TS-13) · เดโมทุกเว็บใช้ citymeter-shell 0.7.2 (TS-36) · รอเจ้าของดูนำร่อง (TS-14) ก่อนเริ่มระยะ P2 |
| ขอบเขต | เดโม 23 เว็บบน citymeter.pages.dev · ชุดข้อมูลในทะเบียนที่ยังไม่มีเดโม · ข้อมูลจาก production CityMETER (อ่านอย่างเดียว) |
| กติกาดีไซน์ | LDS 0.9.7 · lds-0.9.7-landometer-standalone-r1 · SHA-256 `d3085cbc…` |

## ทำไมต้องมี

- เดโม 22 เว็บยังไม่มีส่วนแสดงแนวโน้มที่ใช้ร่วมกัน บางเว็บมีมุมเวลาของตัวเอง บางเว็บไม่มีเลย (ปัญหา P-T01 ในแผน)
- ยังไม่มีกติกากลางว่าเมื่อไรพูดว่าเพิ่มขึ้น ลดลง หรือทรงตัว และเมื่อไรห้ามประมาณการ (P-T11)
- คนที่ใช้ข้อมูลตัดสินใจทางธุรกิจอยากรู้ทิศทาง แผนนี้จึงบอกทิศทางที่ผ่านมาด้วยกติกาที่ตรวจได้ ไม่ใช้เส้นทำนาย

## แผนทำอะไร

1. แผง “แนวโน้ม” ชุดเดียวในชุดกลาง `citymeter-shell` วางใต้แผนที่ (จอแคบอยู่ในแผ่นล่าง) · เรียง ประโยคสรุป → กราฟ → ป้ายทิศทาง → บรรทัดที่มา และมีปุ่มดูเป็นตาราง
2. ข้อมูลอยู่ในไฟล์ `citymeter-trend/1` ที่สร้างตอน build จาก production หรือแหล่งทางการ พร้อม SHA-256 ของคำตอบดิบ · เบราว์เซอร์ไม่ดึง production เอง
3. 65 งานใน 10 ระยะ (P0–P9) หนึ่งงานเท่ากับหนึ่ง pull request · นำร่อง 4 งาน TS-10 ถึง TS-13 (School · Factory และ Industrial Estate · Administrative Area · ประชากรตามวัย)
4. ไม่มีเส้นประมาณการ จนกว่าวิธีนั้นผ่านการทดสอบย้อนหลังและเจ้าของอนุมัติ (OD-T5)

## ไฟล์ในโฟลเดอร์นี้

| ไฟล์ | ใช้ทำอะไร |
|---|---|
| `README.md` | อ่านก่อน: เป้าหมาย ลำดับอ่าน กติกาย่อ |
| `plan.json` | แผนฉบับเครื่องอ่าน ฉบับสาธารณะ (ตัดข้อมูลภายในตาม OD-T19 OD-T20 OD-T21 OD-T25 OD-T29) |
| `SOURCES.md` | คำขอไปยัง production ที่แผนอ่าน: endpoint · เวลา · ขนาด · SHA-256 |
| `CHANGELOG.md` | รอบแก้ของแผน |
| `make_public_plan.py` | สคริปต์ที่สร้าง `plan.json` จากแผนฉบับภายใน และหยุดถ้ายังตัดไม่ครบ |

## ลำดับอ่าน

- คน: ไฟล์นี้ → `SOURCES.md` → `plan.json` ส่วน `tasks` ของงานที่จะทำ
- AI coding agent: `plan.json` → `aiContext` (ต้องทำและห้ามทำ) → `tasks` เลือกงานที่งานใน `dependsOn` เสร็จแล้ว → `dataContracts` → `decision.ownerDecisions` ที่งานนั้นอ้าง → `SOURCES.md`
- ทุกงานมี `steps` `acceptance` `verify` `doNot` และ `prompt` ที่วางให้ agent ได้ทันที · merge เข้า `main` คือ production ต้องได้อนุมัติจากเจ้าของทุกครั้ง

## กติกาบอกทิศทาง (ย่อจากแผนข้อ 4.4)

| เรื่อง | กติกา |
|---|---|
| ลำดับการอ่าน | ค่าที่วัดได้ → เทียบพื้นที่แม่ → ตีความ |
| ช่วงเวลา | ชิป 1 ปี · 5 ปี · 10 ปี · ทั้งหมด ใช้ได้เฉพาะช่วงที่นิยามเดียวกัน |
| ทิศทาง รายเดือน | ผลรวม 12 เดือนล่าสุดเทียบ 12 เดือนก่อนหน้า ต้องมีค่าวัดได้อย่างน้อย 22 จาก 24 เดือน |
| ทิศทาง รายปี | ปีล่าสุดเทียบปีต้นช่วง ต้องมีค่าวัดได้ทุกปีในช่วง |
| ทรงตัว | ทั้งช่วงเปลี่ยนไม่เกิน ±2% (ค่าตั้งต้น ปรับได้ต่อตัวชี้วัด) |
| ความสม่ำเสมอ | ต่อเนื่อง 80% ขึ้นไป · เป็นส่วนใหญ่ 60–79% · ขึ้นลงสลับ ต่ำกว่า 60% · แสดงตัวนับจริงคู่เสมอ |
| คำที่ใช้ | เพิ่มขึ้น · ทรงตัว · ลดลง · ข้อมูลยังไม่พอ |
| นิยาม | หนึ่งเส้นใช้นิยามและขอบเขตเดียว ช่วงที่นิยามเปลี่ยนแยกเป็นอีกช่วงพร้อมเครื่องหมายรอยต่อ |
| สถานะค่า | ทุกจุดมีสถานะตาม EVID-05 · ค่าที่ไม่มีไม่ใช่ศูนย์ · เดือนหลังเดือนล่าสุดของแหล่งเป็น `not_yet` |
| สี | ชุดสี `landometer-series-10-v8` · แผนที่การเปลี่ยนแปลงใช้ `delta` ที่มีจุดกลาง 0% · สเกลใช้ LUT 41 ค่าเต็ม |
| ปี | จอไทยแสดง พ.ศ. · จออังกฤษแสดง ค.ศ. · ที่อยู่หน้าและไฟล์ใช้ ค.ศ. แบบ `yyyy` หรือ `yyyy-mm` |
| บรรทัดที่มา | ใต้กราฟ: ชุดข้อมูล · แหล่ง · ช่วงเวลาและวันที่อ่าน · ขอบเขต |
| ประมาณการ | ไม่มี จนกว่าผ่านการทดสอบย้อนหลังและเจ้าของอนุมัติ (OD-T5) |

ตัวอย่างจากข้อมูลจริง (Observed fact): นักเรียน สพฐ. อ.ชนบท จ.ขอนแก่น 5,163 คนในปี 2559 เหลือ 3,804 คนในปี 2569 ลดลง 26.3% และลดลง 10 ใน 10 ปี จึงได้ป้าย “ลดลง · ต่อเนื่อง” · ในช่วงเดียวกันทั้งจังหวัดลดลง 14.2% ทั้งประเทศลดลง 9.3%

ที่มา: CityMETER School · ทะเบียนนักเรียน สพฐ. (typeId 111) ผ่าน production `school/info/lv0` และ `school/info/lv1/{ขอนแก่น}` · ปี 2559–2569 · อ่าน 12 ธ.ค. 2569 11:58–11:59 น. · อำเภอ จังหวัด และประเทศ

## พูดได้ และห้ามพูด (แผนข้อ 4.5)

| พูดได้ | ห้ามพูด |
|---|---|
| ตัวเลขในทะเบียนของแหล่งเพิ่มหรือลดเท่าไรระหว่างสองช่วงที่บอกชัด | ยอดขาย กำไร หรือคนเดินในอนาคต |
| พื้นที่นี้เปลี่ยนเร็วกว่าหรือช้ากว่าจังหวัดหรือประเทศในช่วงเดียวกัน | ประวัติที่ประกอบจากวันที่ในระเบียนคือการเติบโตของตลาด |
| กี่ปีหรือกี่เดือนที่ตัวเลขไปทางเดียวกัน | จำนวนในทะเบียนของเราที่เพิ่มขึ้นคือร้านเปิดใหม่ |
| เดือนไหนคึกหรือเงียบตามรายการของแหล่ง | ช่วงที่นิยามต่างกันเป็นแนวโน้มเดียวกัน |
| แหล่งตั้งเป้าเปิดอะไรเมื่อไร (ตามถ้อยคำของแหล่ง) | ทิศทางที่ผ่านมาจะเป็นแบบเดิมต่อไป |

## ฉบับสาธารณะนี้ตัดอะไรออก (OD-T19 OD-T20 OD-T21 OD-T25 OD-T29)

repo นี้เป็นสาธารณะ เจ้าของจึงให้ `plan.json` เป็นฉบับที่ตัดข้อมูลภายในออกจากแผนฉบับภายในตามตารางนี้ (คำตัดสิน OD-T19 OD-T20 OD-T21 OD-T25 OD-T29):

| ตัดอะไร | ช่องที่พบในรุ่นนี้ | แทนด้วย | จำนวน |
|---|---|---|---|
| คำพูดของเจ้าของ | `decision.ownerDecisions[].ownerWords` · `decision.ownerLog[].words` · `decision.ownerQuotedCautions.words[]` · `document.request.words` | `[ตัดออกในฉบับสาธารณะ: คำพูดของเจ้าของ]` | 63 |
| ข้อความในเครื่องหมายคำพูดที่ยกจากคำพูดของเจ้าของ | `dataContracts.module.implementation[]` · `dataContracts.module.layout[]` · `decision.ownerDecisions[].meaning` · `decision.ownerLog[].changed` · `decision.ownerLog[].interpretation` | `“[ตัดออก]”` | 12 |
| ลิงก์แชต ChatGPT | `followUpJobs[].chat` | `[ตัดออกในฉบับสาธารณะ: ลิงก์แชต]` | 6 |
| รหัสไฟล์ Google Drive และ Google Sheets | `document.sources[].id` · `sourceUpgrade[].target` · `tasks[].repoPaths[]` | `[ตัดออกในฉบับสาธารณะ: รหัสไฟล์ Drive]` | 11 |
| ชื่อ repo ภายในของ production | `document.sources[].ref` · `repo.notVerifiedHere[]` · `repo.pins` (ชื่อช่องย่อย) · `surfaces[].th` · `tasks[].doNot[]` | `[ตัดออกในฉบับสาธารณะ: ชื่อ repo ภายใน]` | 5 |
| path ใน repo ภายในของ production | `tasks[].readFirst[]` · `tasks[].repoPaths[]` | `[ตัดออกในฉบับสาธารณะ: path ใน repo ภายใน]` | 13 |
| ชื่อไฟล์ใน repo ภายในของ production ที่พบนอก path | `dataContracts.module.address` · `dataContracts.module.production_match` · `dataContracts.productionSeries[].chart` · `tasks[].steps[]` | `[ตัดออกในฉบับสาธารณะ: ชื่อไฟล์ใน repo ภายใน]` | 6 |
| commit ของ repo ภายในของ production | `document.sources[].commit` · `repo.pins.*.commit` | `[ตัดออกในฉบับสาธารณะ: commit ของ repo ภายใน]` | 2 |
| ชื่อฟอรัมของทีม | `decision.ownerLog[].changed` · `document.sources[].ref` · `notVerified[]` · `sourceUpgrade[].candidates` · `taskTemplates.NEW-DEMO.steps[]` · `tasks[].createPaths[]` และอีก 1 ช่อง | `[ตัดออกในฉบับสาธารณะ: ชื่อฟอรัมของทีม]` | 13 |
| ที่อยู่ API ของ production | `document.sources[].ref` | `[ตัดออกในฉบับสาธารณะ: ที่อยู่ API ของ production]` | 3 |
| แผนของระบบภายใน: ช่อง ระยะ งาน ด่าน ผิว และคำตัดสินที่ขวางเฉพาะงานเหล่านั้น · ชื่อระบบภายในในข้อความ | ช่องบนสุดหนึ่งช่อง (ชื่อและค่า) · `aiContext.mustNever[]` · `aiContext.oneLine` · `dataContracts.registryHygiene[]` · `decision.ownerDecisions[].decision` · `decision.ownerDecisions[].meaning` และอีก 40 ช่อง | `[ตัดออกในฉบับสาธารณะ: ระบบภายใน]` | 87 |
| รายการและงานรายเดโมของเดโมใหม่ · ชื่อเดโมใหม่ในข้อความ | `decision.ownerDecisions[].options[]` · `decision.ownerDecisions[].question` · `decision.ownerDecisions[].recommendation` · `decision.ownerDecisions[].rejectedAlternatives[]` · `newDemos.planned[].removed` · `sourceUpgrade[].demos` และอีก 11 ช่อง | `[ตัดออกในฉบับสาธารณะ: เดโมใหม่]` | 76 |
| วันที่ของเดโมใหม่ | `decision.ownerDecisions[].decision` · `decision.ownerDecisions[].meaning` · `decision.ownerDecisions[].options[]` · `phases[].start` · `tasks[].earliestFinish` · `tasks[].earliestStart` | `[ตัดออกในฉบับสาธารณะ: วันที่ของเดโมใหม่]` | 58 |
| ชื่อบริการที่ไม่เปิดสาธารณะ | `decision.ownerDecisions[].authorChoice` · `decision.ownerDecisions[].options[]` · `decision.ownerDecisions[].question` · `notVerified[]` · `problems[].text` · `tasks[].statusTh` | `[ตัดออกในฉบับสาธารณะ: ชื่อบริการที่ไม่เปิดสาธารณะ]` | 7 |
| ชื่อเจ้าของ | `decision.ownerDecisions[].decidedBy` · `decision.ownerLog[].by` · `document.owner` · `gates[].signoff` | แทนด้วยคำว่า `เจ้าของ` | 68 |
| กติกาการตัดของแผนฉบับภายใน (มีชื่อที่ตัด) | `publicCopyRules` | ตัดทั้งช่อง | 1 |

นอกจากที่ตารางนี้บอก ทุกช่องเหมือนแผนฉบับภายในทุกตัวอักษร · ป้าย VERBATIM หรือ PARTIAL ของช่องที่ตัดเปลี่ยนเป็น `REMOVED_IN_PUBLIC_COPY` · ช่อง `publicCopy` บอกไฟล์ต้นทาง รุ่น และ SHA-256 (`de15fd2a1c43579a…` · 430,475 ไบต์)

## ตรวจ

```sh
# ผู้ที่มีแผนฉบับภายใน: สร้างซ้ำแล้วต้องได้ไฟล์เดียวกันทุกไบต์
python3 docs/time-series/make_public_plan.py <แผนฉบับภายใน>.json /tmp/plan.json
cmp /tmp/plan.json docs/time-series/plan.json
# ชื่อที่ต้องตัดอยู่ในช่อง publicCopyRules ของแผนฉบับภายใน สคริปต์นี้จึงไม่มีชื่อเหล่านั้น

# ตรวจหน้ารวมทั้ง repo (หน้ารวมไม่มี npm test)
npm run check
```
