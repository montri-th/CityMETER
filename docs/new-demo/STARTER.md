# เริ่มเดโมใหม่ของ CityMETER · สูตรตั้งต้นที่มีแผงแนวโน้มตั้งแต่วันแรก

| เรื่อง | รายละเอียด |
|---|---|
| คืออะไร | สูตรสร้างเดโมใหม่ของครอบครัว CityMETER จากเดโมต้นแบบ 5 แบบ ให้มีแผง “แนวโน้ม” ตั้งแต่รุ่นแรก และตรวจได้ว่าครบ (งาน TS-71 ของแผนชุดเวลา · แม่แบบ NEW-DEMO · งบไฟล์จากงาน TS-39) |
| ใช้กับ | เดโมใหม่ทุกเว็บในระยะ P7–P9 ของแผนชุดเวลา |
| ไฟล์คู่ | [`starter.json`](starter.json) ฉบับเครื่องอ่าน: ต้นแบบ ขั้นตอน ช่องตัวตน ชุดบริบท ข้อตรวจ · [`scripts/check-new-demo.mjs`](../../scripts/check-new-demo.mjs) ตัวตรวจ |
| รุ่น | 1.2.0 · 25 ธ.ค. 2569 · ชุดกลาง `citymeter-shell` 0.8.1 |
| ถ้าสองไฟล์ขัดกัน | ถือ `starter.json` เป็นหลัก แล้วแก้ทั้งสองไฟล์ในคราวเดียว (`check-new-demo.mjs --self-test` ตรวจว่าตรงกัน) |

`<hub>` ในไฟล์นี้คือ clone ของ `montri-th/CityMETER`

## ลำดับย่อ

1. แจ้งเจ้าของก่อนสร้าง repo (ใช้ชื่อที่เจ้าของอนุมัติ) · ระหว่างรอทำในเครื่องได้
2. เลือกต้นแบบตามตารางข้อ 2 (`archetypes`)
3. คัดไฟล์ของต้นแบบที่ commit ที่ปักด้วย `git archive` ลงโฟลเดอร์ใหม่ แล้ว `git init` (ไม่พาประวัติของต้นแบบมา) · `npm test` ต้องผ่านก่อนแก้
4. แทนตัวตนทุกช่องตามข้อ 4 (`identity`) รุ่นเริ่ม `0.1.0` cache tag ใหม่ค่าเดียว แล้วค้นชื่อ รหัส และที่อยู่ของต้นแบบทั้งโฟลเดอร์ ทุกจุดที่เหลือต้องแทน หรือออกไปพร้อมไฟล์ของชุดข้อมูลต้นแบบ (ข้อ 6 และ 8)
5. ชุดกลาง: `js/shell/` และไฟล์ shared ตรง manifest ทุกไบต์ ใช้รุ่นล่าสุดของครอบครัว
6. ข้อมูล: เอาไฟล์ข้อมูล สคริปต์ และเทสต์ของชุดข้อมูลต้นแบบออก ส่งออกชีตวิจัยเป็น xlsx เก็บ SHA-256 ขนาด และจำนวนแถวในใบรับ ไม่ commit ไฟล์ส่งออก แล้วสร้าง `data/` ด้วย `scripts/build-data.py` · ค่าที่ไม่มีเป็น `no_data`
7. แผงแนวโน้มวันแรก: ชุดของตัวเองเมื่อระเบียนมีวันที่จริง และชุดบริบทที่อ่านผ่าน URL สัมพัทธ์ (`contextSets`)
8. เขียน `AGENTS.md` `PRODUCT_STATEMENT.md` `DATA_METHOD.md` `README.md` `design-intent.json` และ `handoff/` ใหม่ให้เป็นของชุดข้อมูลใหม่ คงกติกาครอบครัวที่ยังใช้
9. ตรวจ: `npm test` · `check-trend.mjs` · `check-new-demo.mjs` (รวมงบไฟล์ข้อ 11) · ดูหน้าไทยและอังกฤษบนจอกว้างและ 393 px
10. เปิด pull request รออนุมัติก่อน merge · ขึ้นเมนูครอบครัวในงาน family sync ของรอบ · ตรวจหน้าจริงหลังขึ้น

## 1. ก่อนเริ่ม

- repo ใหม่ใน `montri-th` สร้างได้หลังแจ้งเจ้าของแล้วเท่านั้น ระหว่างรอทำในโฟลเดอร์ในเครื่องได้ทุกขั้นจนถึงข้อ 9
- อ่าน [`docs/time-series/README.md`](../time-series/README.md) · [`trend.schema.json`](../time-series/trend.schema.json) (สัญญาไฟล์ `citymeter-trend/1`) · [`scripts/check-trend.mjs`](../../scripts/check-trend.mjs)
- การ merge เข้า `main` คือการเผยแพร่ ต้องได้อนุมัติจากเจ้าของทุกครั้ง

## 2. เลือกต้นแบบ

| แบบ | ต้นแบบที่ commit | รุ่น | ภาษา | แผงแนวโน้ม | ใช้เมื่อ |
|---|---|---|---|---|---|
| ร้านที่มีแบรนด์ | Optical Shops `montri-th/opticalshops` @ `e5bc53c` | 0.1.9 | th en | ยังไม่มี | ร้านของแบรนด์ที่อยู่ในย่าน ศูนย์การค้า และจังหวัด จำนวนหลักร้อยถึงหลักพันแห่ง |
| จุดจำนวนมาก | Grocery `montri-th/grocery` @ `e83e5eb` | 0.5.2 | th | อ่าน `population` | สถานที่หลายหมื่นแห่งหลายแบรนด์ ที่แผนที่และจำนวนตามพื้นที่เล่าเรื่อง |
| เขตปกครอง | Administrative Area `montri-th/administrativearea` @ `35344d8` | 0.7.0 | th en | ของตัวเอง 18 ชุด | ชุดข้อมูลของพื้นที่ (จังหวัด อปท. แขวง) ไม่ใช่ของสถานที่ หรือชุดที่เผยแพร่ชุดบริบทให้เดโมอื่นอ่าน |
| สถานที่ฝั่ง Living | Hospital `montri-th/hospital` @ `54d5cb2` | 0.7.1 | th en | อ่าน `population.age-60-plus` · `population.age-15-59` · `population.age-0-14` | สถานที่ที่ให้บริการคน (สถานพยาบาล โรงเรียน บริการ) โดยมีคนในพื้นที่เป็นบริบท |
| ฝั่ง Land | Housing Estate `montri-th/housingestate` @ `f7e08eb` | 0.4.2 | th en | ของตัวเอง ปีเปิดตัวจากระเบียน + อ่าน `population` | โครงการหรือไซต์ที่ระเบียนมีวันที่ เช่น ปีเปิดตัว (ประวัติของสิ่งที่อยู่ในระเบียนวันนี้ ไม่ใช่ทั้งอดีต) |

- Optical Shops ยังไม่มีแผงแนวโน้มที่ commit นี้: คัด `js/trend-view.js` และ `tests/trend-view.test.js` ของ Grocery แล้วเขียน `trendAt` ใหม่ตามการเลือกพื้นที่ของหน้า (Optical Shops มีแค่จังหวัด: รหัสจังหวัดจาก `at=` หรือ `TH`) ต่อเข้าหน้าแบบที่ `js/app.js` ของ Grocery ทำ (`state.trend` · ตัวโหลดไฟล์ · `trendCtx` · ชิปช่วงเวลา) และเพิ่มส่วนแนวโน้มใน `renderOverview` ของ `js/panel.js` โดยให้ที่มาของไฟล์อยู่ใน `<span>` ของตัวเองในบรรทัดท้าย คำแปลของหัวข้อใส่ใน `js/lang-en.js` และส่ง `lang: LANG` จาก `js/shell/i18n.js`
- Grocery ที่ commit นี้ประกาศภาษาไทยอย่างเดียว เดโมใหม่ต้องเพิ่มภาษาอังกฤษ (ข้อ 8)
- ไฟล์ที่ได้จากต้นแบบ ถ้ามีลิงก์ที่มีรหัสชีต เอกสาร หรือไฟล์ Drive ให้ลบออก แล้วบอกแหล่งด้วยชื่อชุดข้อมูลและวันที่แทน (ข้อตรวจ `hygiene`)

## 3. คัดไฟล์ของต้นแบบ

```sh
git clone https://github.com/montri-th/<ต้นแบบ>.git /tmp/<ต้นแบบ>
mkdir <เดโมใหม่>
git -C /tmp/<ต้นแบบ> archive <commit> | tar -x -C <เดโมใหม่>
cd <เดโมใหม่> && git init -b main
npm test
```

- `git archive` คัดเฉพาะไฟล์ที่ track ใน commit นั้น ไม่พาประวัติ ไฟล์ทดลอง หรือ `.cache/` ของต้นแบบมา
- `npm test` ครั้งแรกต้องผ่านก่อนแก้อะไร เป็นจุดตั้งต้นที่รู้ว่าดี
- ไม่ fork และไม่ push ขึ้น repo ของต้นแบบ

## 4. แทนตัวตน

| ไฟล์ | ช่องที่ต้องแทน |
|---|---|
| `package.json` | `name` (= productId รูปแบบ `citymeter-<id>`) · `version` |
| `design-intent.json` | `productVersion` |
| `handoff/product-brief.json` | `productId` · `productVersion` · `repository` · `liveUrl` · `delivery.cacheTag` และ `releaseTag` เมื่อมี · ช่องอื่นที่มีที่อยู่ของต้นแบบ (เช่น `citymeterPagesUrl` `familyUrl`) |
| `handoff/product-statement.json` · `handoff/implementation-plan.json` (เมื่อมี) | `productId` · `productVersion` |
| `handoff/handoff.schema.json` (เมื่อมี) | `properties.productId.const` |
| `index.html` | `<title>` และ `og:title` (`<ชื่อ> · CityMETER`) · ชื่อในแถบหัว (`.product-name`) `h1#dataset-title` และลิงก์ช่วยเหลือ (`เว็บ <ชื่อ>`) · `og:url` และลิงก์ `hreflang` · `data-public` `data-name` `data-theme-key` (`citymeter-<id>-theme`) `data-reading` `data-reading-en` `data-boundary` `data-boundary-en` ของ `launch.js` · ลิงก์ไปหน้าเว็บและ repo · ลิงก์ CityMETER (`?d=<ชุดข้อมูล>` เฉพาะเมื่อชุดข้อมูลมีใน production) · `citymeter:languages` · ทุก `?v=` รวม import map |
| `js/app.js` (เมื่อมี) | `THEME_KEY` ให้เท่า `data-theme-key` |
| `scripts/build-handoff.mjs` (เมื่อมี) | `productId` · `repository` · `liveUrl` |
| `scripts/verify-live.mjs` (เมื่อมี) | ค่าเริ่มต้นของ `--base` |
| `site.webmanifest` | `name` (`<ชื่อ> · CityMETER`) · `short_name` (`<ชื่อ>`) |
| `tests/` | เทสต์ที่ปัก productId ของต้นแบบ (เช่น `tests/release.test.js` ของ Hospital) |

- รุ่นแรกคือ `0.1.0` เท่ากันใน `package.json` · `design-intent.json` · JSON ของ `handoff/` ทุกไฟล์
- เสร็จแล้วค้นชื่อ รหัส (`citymeter-<ต้นแบบ>`) และที่อยู่ของต้นแบบทั้งโฟลเดอร์ ทุกจุดที่เหลือต้องแทน หรือออกไปพร้อมไฟล์ของชุดข้อมูลต้นแบบ (ข้อ 6 และ 8) · ข้อตรวจ `identity` ดูจุดที่เครื่องอ่าน
- cache tag รูปแบบ `?v=<YYYYMMDD>-r1` ค่าเดียวทุกที่ใน `index.html` · import ใน `js/` นอก `js/shell/` ที่มี tag (แบบของ Grocery) ใช้ tag แรกเดียวกัน
- `data-theme-key` เป็น `citymeter-<id>-theme` คือชื่อที่หน้าใช้จำธีมที่ผู้อ่านเลือกสำหรับเดโมนี้

## 5. ชุดกลาง

- `js/shell/` และไฟล์ใน `shared` ของ `js/shell/manifest.json` (`navigation.css` · `trend.css` · `subareas.css` · ฟอนต์ไอคอน) เป็นไบต์เดียวกันทุกเดโม
- ถ้าต้นแบบใช้ชุดกลางเก่ากว่ารุ่นล่าสุดของครอบครัว ให้คัด `js/shell/` ไฟล์ shared และ `tests/shell.test.js` จากเดโมที่ใช้รุ่นล่าสุด
- ห้ามแก้ไฟล์ชุดกลางใน repo เดียว ถ้าต้องแก้ ทำเป็นรุ่นชุดกลางใหม่ของทั้งครอบครัว
- ตรวจด้วย `node <hub>/scripts/check-new-demo.mjs . --family <เดโมในครอบครัว>`
- สถานที่ในศูนย์: ถ้าข้อมูลมีรหัสสถานที่ของ CityMETER · Shopping Center หรือมีจุดที่ตั้งในอาคารของศูนย์ ให้หน้าใช้ `js/shell/venue-campus.js` วาดอาคารทุกหลังของไซต์ที่ตรวจแล้ว (อ่าน `../shoppingcenter/data/venue-sites.json` ผ่าน URL สัมพัทธ์ ไม่คัดลอกไฟล์) · `installVenueCampus` สำหรับหน้าที่มีชั้นอาคารของศูนย์อยู่แล้ว · `installSiteCampus` สำหรับหน้าที่ไม่มี · ตัวอย่างการต่ออยู่ใน Optical Shops (`js/buildings.js`) และ Restaurant (`js/app.js` `campusPlaces`)

## 6. ข้อมูล

- เอาไฟล์ข้อมูล สคริปต์ และเทสต์ที่เป็นของชุดข้อมูลต้นแบบออก คงไฟล์ของครอบครัวไว้ (ชุดกลาง แผงแนวโน้ม เทสต์ของการออกรุ่น)
- ส่งออกชีตวิจัยของชุดข้อมูลเป็น xlsx เก็บไว้นอก repo (`.cache/` อยู่ใน `.gitignore` ของต้นแบบแล้ว) แล้วจด SHA-256 ขนาด จำนวนแถว และเวลาส่งออกในใบรับ
- `scripts/build-data.py` อ่านไฟล์ส่งออกแล้วสร้าง `data/` · หยุดเมื่อ SHA-256 ไม่ตรงใบรับ · ไม่แก้ไฟล์ใน `data/` ด้วยมือ
- ค่าที่ไม่มีเป็น `no_data` ไม่ใช่ 0 · จับคู่พื้นที่ด้วยรหัสทางการ ไม่จับด้วยชื่อ
- จำนวนสถานที่บนหน้าต้องเท่าแถวที่ผ่านเกณฑ์ของไฟล์ส่งออก · แถวที่ยังไม่ผ่านเกณฑ์แสดงด้วยพร้อมสถานะ และนับแยกเสมอ
- ไม่เผยแพร่เบอร์โทร อีเมล บัญชี LINE ที่อยู่ และชื่อบุคคล · ลิงก์ที่มีข้อมูลเหล่านี้อยู่ในที่อยู่เว็บให้กันไว้ แล้วบอกบนหน้าว่ามีแหล่งแต่ไม่แสดงลิงก์

## 7. แผงแนวโน้มตั้งแต่วันแรก

เดโมใหม่ทุกเว็บมีแผงแนวโน้มอย่างน้อยหนึ่งชุดตั้งแต่รุ่นแรก ทำได้สองทาง ใช้คู่กันได้

| ทาง | เมื่อไร | ต้นแบบให้ดู |
|---|---|---|
| ชุดของตัวเอง | ระเบียนมีวันที่จริง หรือแหล่งมีข้อมูลย้อนหลัง | Administrative Area สร้าง `data/trend/*.json` ด้วย `scripts/build-trend.py` · Housing Estate สร้างปีเปิดตัวในหน้าจากระเบียน (ชนิด S5 เหตุการณ์ ไม่มีคำบอกทิศทาง) |
| ชุดบริบท | ทุกเดโม | Grocery และ Housing Estate อ่านคนในทะเบียน · Hospital อ่านกลุ่มอายุ 60 ปีขึ้นไป 15–59 และ 0–14 |

ชุดบริบทที่ Administrative Area เผยแพร่ (OD-T7) อ่านด้วย URL สัมพัทธ์กับหน้า `<CODE>` คือรหัสจังหวัดหรือ `TH`

| ชุด | ไฟล์ | หน่วย | ช่วง | พื้นที่ |
|---|---|---|---|---|
| `population` คนในทะเบียน | `../administrativearea/data/trend/population-pack/<CODE>.json` | คน | รายเดือน | ไฟล์ละจังหวัด (77 ไฟล์) ไฟล์เดียวมีครบ 5 ชุดของคนในทะเบียน: ประเทศ จังหวัด และอำเภอหรือเขตของจังหวัด (928 อำเภอ/เขต รวมทุกไฟล์) · TH.json มีประเทศอย่างเดียว |
| `population.age-0-14` คนอายุ 0–14 ปี | `../administrativearea/data/trend/population-pack/<CODE>.json` | คน | รายเดือน | ไฟล์ละจังหวัด (77 ไฟล์) ไฟล์เดียวมีครบ 5 ชุดของคนในทะเบียน: ประเทศ จังหวัด และอำเภอหรือเขตของจังหวัด (928 อำเภอ/เขต รวมทุกไฟล์) · TH.json มีประเทศอย่างเดียว |
| `population.age-15-59` คนอายุ 15–59 ปี | `../administrativearea/data/trend/population-pack/<CODE>.json` | คน | รายเดือน | ไฟล์ละจังหวัด (77 ไฟล์) ไฟล์เดียวมีครบ 5 ชุดของคนในทะเบียน: ประเทศ จังหวัด และอำเภอหรือเขตของจังหวัด (928 อำเภอ/เขต รวมทุกไฟล์) · TH.json มีประเทศอย่างเดียว |
| `population.age-60-plus` คนอายุ 60 ปีขึ้นไป | `../administrativearea/data/trend/population-pack/<CODE>.json` | คน | รายเดือน | ไฟล์ละจังหวัด (77 ไฟล์) ไฟล์เดียวมีครบ 5 ชุดของคนในทะเบียน: ประเทศ จังหวัด และอำเภอหรือเขตของจังหวัด (928 อำเภอ/เขต รวมทุกไฟล์) · TH.json มีประเทศอย่างเดียว |
| `population.female-15-59` ผู้หญิงอายุ 15–59 ปี | `../administrativearea/data/trend/population-pack/<CODE>.json` | คน | รายเดือน | ไฟล์ละจังหวัด (77 ไฟล์) ไฟล์เดียวมีครบ 5 ชุดของคนในทะเบียน: ประเทศ จังหวัด และอำเภอหรือเขตของจังหวัด (928 อำเภอ/เขต รวมทุกไฟล์) · TH.json มีประเทศอย่างเดียว |
| `visitors` ผู้เยี่ยมเยือน | `../administrativearea/data/trend/visitors.json` | คน-ครั้ง | รายเดือน | 77 จังหวัด (ไม่มีเส้นของประเทศ) |
| `visitors-year` ผู้เยี่ยมเยือนรายปี | `../administrativearea/data/trend/visitors-year.json` | คน-ครั้ง | รายปี | 77 จังหวัด (ไม่มีเส้นของประเทศ) |
| `vehicles-new` รถจดทะเบียนใหม่ รย.1–3 | `../administrativearea/data/trend/vehicles-new.json` | คัน | รายเดือน | ประเทศและ 77 จังหวัด |
| `vehicles-new-motorcycle` รถจักรยานยนต์จดทะเบียนใหม่ รย.12 | `../administrativearea/data/trend/vehicles-new-motorcycle.json` | คัน | รายเดือน | ประเทศและ 77 จังหวัด |
| `vehicles-new-all` รถจดทะเบียนใหม่ทุกประเภทตาม พ.ร.บ.รถยนต์ | `../administrativearea/data/trend/vehicles-new-all.json` | คัน | รายเดือน | ประเทศและ 77 จังหวัด |
| `companies` นิติบุคคลจดทะเบียนใหม่และเลิก · new และ dissolved | `../administrativearea/data/trend/companies.json` | ราย | รายเดือน | ประเทศและ 77 จังหวัด |
| `companies-capital` ทุนจดทะเบียนของนิติบุคคลจดใหม่ | `../administrativearea/data/trend/companies-capital.json` | ล้านบาท | รายเดือน | ประเทศและ 77 จังหวัด |
| `local-revenue` รายได้ อปท. ในจังหวัด | `../administrativearea/data/trend/local-revenue.json` | ล้านบาท | รายปี (ปีงบประมาณ) | 77 จังหวัด (ไม่มีเส้นของประเทศ) · BKK อยู่นอกขอบเขตของแหล่ง (out_of_scope) |
| `births-deaths` คนเกิดและคนตาย · births และ deaths | `../administrativearea/data/trend/births-deaths.json` | คน | รายปี | ประเทศและ 77 จังหวัด |
| `moves` การย้ายเข้าและย้ายออกตามทะเบียนบ้าน · in และ out | `../administrativearea/data/trend/moves.json` | ครั้ง | รายปี | 77 จังหวัด (ไม่มีเส้นของประเทศ) |
| `employment` ผู้มีงานทำ (เฉลี่ยทั้งปี) | `../administrativearea/data/trend/employment.json` | พันคน | รายปี | ประเทศและ 77 จังหวัด |
| `electricity-residential` ไฟฟ้าที่บ้านอยู่อาศัยใช้ | `../administrativearea/data/trend/electricity-residential.json` | ล้านหน่วย (GWh) | รายปี | ประเทศและ 77 จังหวัด |
| `electricity-business` ไฟฟ้าที่กิจการใช้ | `../administrativearea/data/trend/electricity-business.json` | ล้านหน่วย (GWh) | รายปี | ประเทศและ 77 จังหวัด |

- เดโมทั้งหมดอยู่ข้างกันทั้งบน citymeter.pages.dev และ GitHub Pages URL สัมพัทธ์จึงใช้ได้ทั้งสองที่ · ไม่คัดลอกไฟล์ ไม่เรียก production
- คนในทะเบียน 5 ชุดอยู่ในไฟล์เดียวต่อพื้นที่ (`citymeter-trend-pack/1` แทนไฟล์แยก 5 ไฟล์ตั้งแต่ชุดกลาง 0.7.4) เปิดไฟล์ครั้งเดียวแล้วเลือกชุดด้วย `trendFromPack(pack, '<measure>')` ของ `js/shell/trend.js` แบบ `js/trend-view.js` ของ Grocery และ Hospital
- ชุดสองส่วน (`companies` `births-deaths` `moves`) อ่านทิศทางทีละส่วนด้วย `readings` ของชุดกลาง ไม่รวมสองส่วนเป็นตัวเลขเดียว
- `moves` มีบรรทัดนิยามว่าเป็นการแจ้งย้ายตามทะเบียนบ้าน ไม่ใช่จำนวนคนที่อยู่จริง · `employment` บอกว่าเป็นค่าประมาณจากการสำรวจภาวะการทำงาน · ตัวอย่างหน้าที่อ่านครบ 6 มุมมองคือ `js/context-trends.js` ของ Shopping Center และ Commercial District
- ชุดบริบทคือบริบทของพื้นที่ หัวข้อต้องบอกว่าเป็นบริบทของพื้นที่ ไม่ใช่ตัวเลขของสถานที่หรือลูกค้า
- ไฟล์ของตัวเองผ่าน `check-trend.mjs` · คำบอกทิศทางตามกติกาใน `js/shell/trend.js` · ไม่มีเส้นประมาณการ (OD-T5) · หนึ่งนิยามต่อหนึ่งเส้น
- หนึ่งหน้าจอมีบรรทัดที่มาบรรทัดเดียว ซึ่งบอกแหล่งของไฟล์แนวโน้มด้วย
- สมุดรอบข้อมูลของหน้ารวม ([`docs/time-series/ledger/`](../time-series/ledger/)) นับระเบียนของเดโมตั้งแต่รอบแรก และแสดงบนเดโมเมื่อครบ 3 รอบ (TS-30)
- ไฟล์ที่ต้องมี `js/trend-view.js` และ `tests/trend-view.test.js` · ต่อเข้าหน้าใน `js/app.js` และ `js/panel.js` แบบต้นแบบ

## 8. เอกสารและภาษา

- `AGENTS.md` เขียนใหม่ให้เป็นของชุดข้อมูลใหม่ คงกติกาครอบครัว (ชุดกลาง ภาษา สี LDS noindex บรรทัดที่มา) ตัดกติกาเฉพาะชุดข้อมูลของต้นแบบออก
- `PRODUCT_STATEMENT.md` · `DATA_METHOD.md` (นิยาม หน่วย ช่วง และแหล่งของทุกชุดในแผงแนวโน้ม) · `README.md` · `design-intent.json` · `handoff/` เป็นของเดโมใหม่ทั้งหมด
- ภาษาอังกฤษ: คำแปลของเดโม (`js/lang-en.js` แบบ Optical Shops Administrative Area Hospital และ Housing Estate) ครอบคลุมทุกหน้าก่อน แล้วจึงใส่ `<meta name="citymeter:languages" content="th en">`
- ทุกตัวเลขบอก ชุดข้อมูล · แหล่ง · วันที่ · ขอบเขต · LDS 0.9.7 สเกล 41 ค่า สีเดียวกันทั้งสองธีม · พื้นที่เป็น ไร่ หรือ ตร.กม. · ของรองไม่บังเนื้อหา · noindex
- ไฟล์สาธารณะ commit และ pull request ไม่ยกคำพูดของเจ้าของ (เขียนว่า “ตามที่เจ้าของขอ”) ไม่มีรหัสชีตหรือไฟล์ Drive ไม่มีข้อมูลบุคคลหรือ credential

## 9. ตรวจ

```sh
npm test
node <hub>/scripts/check-trend.mjs data/trend/*.json --areas data/area-index.json
node <hub>/scripts/check-new-demo.mjs . --family <เดโมในครอบครัว>
```

บรรทัดที่สองใช้เมื่อเดโมมีไฟล์แนวโน้มของตัวเอง (`--areas` เมื่อมี `data/area-index.json`) · ตัวตรวจคืน 0 เมื่อผ่านทุกข้อ

| ข้อ | ตรวจอะไร |
|---|---|
| `files` | มีไฟล์ครบตาม `requiredFiles` |
| `shell` | ไฟล์ใน `js/shell/` และไฟล์ shared ตรง SHA-256 ใน manifest และรุ่นชุดกลางเท่า `shell.version` (ใส่ `--family` เพื่อเทียบ manifest กับเดโมอื่นของครอบครัว) |
| `discovery` | `index.html` มี `robots` `noindex, nofollow` |
| `languages` | `index.html` ประกาศไทยและอังกฤษ (`citymeter:languages` = `th en`) |
| `versions` | รุ่นเดียวกันใน `package.json` `design-intent.json` และ JSON ของ `handoff/` ทุกไฟล์ · cache tag ใน `index.html` มีค่าเดียว ตรง `releaseTag` และ `delivery.cacheTag` ถ้ามี |
| `identity` | productId เดียวกันทุกจุดที่เครื่องอ่าน · ชื่อเดโมเดียวกันทุกจุดของหน้าและ `site.webmanifest` · `repository` `liveUrl` `data-public` และลิงก์ใน `index.html` เป็นที่อยู่ของเดโมนี้ · `data-theme-key` ตรง `THEME_KEY` · ไม่หลงเหลือ productId หรือ theme key ของต้นแบบ |
| `trend` | `js/trend-view.js` ใช้ `./shell/trend.js` และมีไฟล์ของตัวเองใน `data/trend/` หรืออ่านชุดบริบทอย่างน้อยหนึ่งชุด |
| `trend-files` | ทุกไฟล์ใน `data/trend/` ผ่าน `checkTrend` ของ `scripts/check-trend.mjs` (ยกเว้นไฟล์ receipts) และตรวจที่อยู่กับ `data/area-index.json` ถ้ามี |
| `hygiene` | ไม่มีไฟล์ตาราง (`.xlsx` `.xls` `.ods`) และไม่มีรหัสของชีต เอกสาร หรือไฟล์ Drive ทั้งในลิงก์และแบบเปล่า ในไฟล์ของเดโม |
| `campus` | ถ้าไฟล์ใน `data/` อ้างรหัสสถานที่ของ CityMETER · Shopping Center (`SC-…`) หน้าต้องใช้ `./shell/venue-campus.js` วาดอาคารทั้งไซต์ของศูนย์ |
| `budget` | จำนวนไฟล์ที่พอร์ทัลจะเผยแพร่สำหรับเดโมนี้ไม่เกิน `fileBudget.perDemo` (250) นับตามข้อ 11 |

ดูด้วยตา: ไทยและอังกฤษ บนจอกว้างและ 393 px ทั้งธีมสว่างและมืด ไม่มีข้อความล้นหรือถูกบัง ชิปสูงอย่างน้อย 44 px ตัวอักษรเล็กสุด 12 px · บนโทรศัพท์เปิดแผงเต็มก่อนดูส่วนแนวโน้ม

## 10. ส่งงาน

- push ขึ้น repo ใหม่หลังแจ้งเจ้าของแล้ว เปิด pull request แล้วรอเจ้าของอนุมัติก่อน merge
- ขึ้นเมนูครอบครัวในงาน family sync ของรอบ: รายชื่อในชุดกลาง หน้า “ดูเดโมทั้งหมด” ของหน้ารวม และระบบเผยแพร่ของ citymeter.pages.dev ในคราวเดียว
- หลังขึ้นจริง ตรวจหน้า live: ไฟล์ตรง commit ทุกไบต์ และดูด้วยตาตามข้อ 9

## 11. งบจำนวนไฟล์

citymeter.pages.dev อยู่บน Cloudflare Pages แบบไม่เสียเงิน ซึ่งรับได้ไม่เกิน 20,000 ไฟล์ต่อการเผยแพร่ ระบบเผยแพร่เตือนเมื่อเกิน 19,500 ไฟล์และหยุดเมื่อเกิน 20,000 (งาน TS-39)

| เรื่อง | ค่า |
|---|---|
| ไฟล์ของพอร์ทัล 16 ธ.ค. 2569 22:08 น. | 13,838 ไฟล์ · ว่างถึงเส้นเตือน 5,662 · ถึงเพดาน 6,162 |
| งบต่อเดโมใหม่ (`fileBudget.perDemo`) | 250 ไฟล์ นับแบบพอร์ทัล |
| เดโมใหม่ที่เพิ่มได้ที่งบนี้ | 22 เดโมก่อนถึงเส้นเตือน · 24 เดโมก่อนถึงเพดาน (เมื่อเดโมเดิมไม่เพิ่มไฟล์) |
| เดโมที่มีอยู่ 22 เดโม | น้อยสุด 105 · มัธยฐาน 297 · มากสุด 3,708 ไฟล์ · อยู่ในงบ 6 เดโม |

งบต่ำกว่าเดโมส่วนใหญ่ที่มีอยู่ เพราะที่ว่างที่เหลือต้องพอสำหรับเดโมใหม่ทั้งระยะ P7–P9

วิธีนับ (ข้อตรวจ `budget` นับแบบเดียวกับการประกอบพอร์ทัล ตรงกับการประกอบจริงทั้ง 22 เดโม ณ 16 ธ.ค. 2569):

- นับไฟล์หน้า `index.html` `site.webmanifest` `DATA_METHOD.md` `PRODUCT_STATEMENT.md` `design-intent.json` `llms.txt` ไฟล์ `.css` ที่ราก และทุกไฟล์ใน `assets/` `data/` `js/` `vendor/`
- ไฟล์ใน `assets/` `js/` `vendor/` และ `.css` ที่รากนับสองครั้ง เพราะพอร์ทัลเผยแพร่สำเนาตามรุ่นอีกชุดให้เบราว์เซอร์เก็บไว้ได้นาน
- ไม่นับ `js/shell/` และ `assets/lds/` ซึ่งพอร์ทัลเผยแพร่ครั้งเดียวใช้ร่วมทุกเดโม · ไม่นับ `tests/` `scripts/` `handoff/` และไฟล์อื่นที่พอร์ทัลไม่เผยแพร่

เมื่อเกินงบ:

- ลดไฟล์ใน `assets/` ก่อน เพราะนับสองครั้ง เช่น รวมไอคอนหรือโลโก้เป็นไฟล์เดียว
- รวมไฟล์ข้อมูลย่อยเป็นไฟล์ที่ใหญ่ขึ้นแบบ Commercial District 0.11.0 และอ่านชุดบริบทจาก Administrative Area แทนการคัดลอก
- ยังเกินอยู่ ต้องได้อนุมัติจากเจ้าของก่อนเผยแพร่

ตัวเลขของพอร์ทัลในข้อนี้ปรับทุกครั้งที่ออก starter รุ่นใหม่ โดยนับจากการประกอบพอร์ทัลรอบล่าสุด

## ผ่านเมื่อ

- `npm test` ผ่าน
- แผงแนวโน้มมีอย่างน้อยหนึ่งชุดพร้อมบรรทัดที่มาครบ
- ไทยและอังกฤษ บน desktop และ 393 px ไม่มีข้อความล้นหรือถูกบัง
- จำนวนสถานที่ตรงชีตวิจัยที่ส่งออก
- พื้นที่ที่เป็นศูนย์ไม่มีป้ายบนแผนที่ · สถานที่ในศูนย์ที่มีไซต์ตรวจแล้วเห็นอาคารทั้งไซต์
- `check-new-demo.mjs` ผ่านทุกข้อ
- จำนวนไฟล์ไม่เกินงบในข้อ 11 หรือเจ้าของอนุมัติให้เกิน

## ห้าม

- ไม่สร้าง repo ก่อนแจ้งเจ้าของ
- ไม่เรียกจำนวนในทะเบียนที่เพิ่มว่าเป็นการเปิดร้าน (P-T07)
- ไม่แต่งประวัติให้ชุดที่ไม่มีวันที่
- ไม่เรียกชุดบริบทว่าจำนวนลูกค้า
- ไม่ใส่ราคา สัญญา หรือ pipeline
