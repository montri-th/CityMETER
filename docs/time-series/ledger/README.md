# สมุดรอบข้อมูลรายเดือน · ชุด S7 (แผนชุดเวลา TS-30)

ทุกเดือนเก็บว่าข้อมูลของแต่ละเดโมมีระเบียนกี่รายการในแต่ละจังหวัด อ่านจาก repository ของเดโมที่ commit ที่ระบุ เพื่อให้ครอบครัวเดโมบอกได้ว่าข้อมูลเปลี่ยนอย่างไรเมื่อเก็บครบหลายรอบ · ไฟล์นี้สร้างโดย `scripts/trend/build_ledger.py` ทุกรอบ อย่าแก้ด้วยมือ

| เรื่อง | รายละเอียด |
|---|---|
| รอบในสมุด | 2 รอบ · ล่าสุด 2027-01 อ่าน 1 ม.ค. 2570 18:04 น. |
| แสดงบนหน้าเว็บ | ยังไม่แสดง จนชุดนั้นครบ 3 รอบ (ด่าน G-T3) |
| ขอบเขต | 77 จังหวัดตามตารางพื้นที่ของครอบครัวเดโม (School `data/area-index.json`) และทั้งประเทศ (TH) |
| นับอะไร | ระเบียนในข้อมูลของเดโม ไม่ใช่จำนวนในโลกจริง · จังหวัดที่ไม่มีระเบียนในรอบหนึ่งเป็นศูนย์ของข้อมูลเรา ไม่ใช่คำยืนยันว่าพื้นที่นั้นไม่มี |

## การเปลี่ยนสองชนิด แยกกันเสมอ

| ชนิด | ช่องในไฟล์รอบ | นับอะไร |
|---|---|---|
| ครอบคลุม | `changes.coverage` (`added` · `removed` · `moved`) | ระเบียนที่เข้าหรือออกจากข้อมูล หรือย้ายจังหวัด จากการวิจัยครอบคลุมขึ้น การล้างข้อมูล หรือการแก้ตำแหน่ง · ไม่ใช่การเปิดหรือปิด |
| มีหลักฐาน | `changes.evidenced` (`opened` · `closed`) | ระเบียนที่อยู่ทั้งสองรอบและสถานะในแหล่งเปลี่ยนเป็นเปิดหรือปิดตามกติกาสถานะของชุด (`statusRule`) |

เทียบกันด้วยรหัสรายการของข้อมูลสองรอบที่ commit ของแต่ละรอบ · ระเบียนใหม่ที่เข้ามาพร้อมสถานะเปิดเป็นการครอบคลุม ไม่ใช่ร้านเปิดใหม่ · ชุดที่เป็นยอดรวมรายจังหวัดไม่มีรหัสรายการ จึงแยกชนิดไม่ได้ · ชุดที่ไม่มีช่องสถานะเปิดหรือปิดนับได้เฉพาะชนิดครอบคลุม · รอบแรกยังไม่มีการเปลี่ยน

## ชุดข้อมูลรอบ 2027-01

Observed fact · ที่มา: ไฟล์ข้อมูลของแต่ละเดโมที่ commit ในตาราง อ่าน 1 ม.ค. 2570 18:04 น. · ขอบเขต: จังหวัดและทั้งประเทศ

28 ชุดเริ่มในรอบนี้ อ่าน 2 ม.ค. 2570 10:23 น.: Apparel · Bank · Beauty Clinic · Beauty Stores · Car Service · Cinema and Theatre · Furniture and DIY · Gold Shops · Hobby Stores · Massage and Spa · Nail Salon · Non-bank · Pet · Playground · Salon and Barber · Sport Stores · Market and Food Court · Condominium · Condo for Rent · Condo for Sale · House for Sale · Land for Sale · Shophouse for Rent · Shophouse for Sale · Land Expropriation · Arts and Edutainment · Park · Temple

| ชุด | นับอะไร | ระเบียน | จังหวัดที่มี | ไม่ระบุจังหวัด | จังหวัดจากชื่อ | รุ่นและ commit | กติกาสถานะ |
|---|---|---:|---:|---:|---:|---|---|
| `administrativearea` Administrative Area | หน่วยปกครอง (อปท. และแขวง) ในข้อมูลเดโม | 7,954 | 77 | 0 | 0 | 0.19.0 · `300cff2` | — |
| `camera` Camera Shops | จุดขายร้านกล้องในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว | 253 | 64 | 0 | 253 | 0.7.37 · `09ec6d0` | — |
| `commercialdistrict` Commercial District | ย่านที่รับเข้าทะเบียนแล้วในข้อมูลเดโม (ไม่นับย่านรอพิจารณา) | 1,022 | 77 | 0 | 0 | 0.25.0 · `419ffa5` | — |
| `company` Company | สถานประกอบการนิติบุคคล (สำนักงานใหญ่และสาขา) ตามยอดรวมรายจังหวัดของเดโม | 1,047,140 | 77 | 115 | 0 | 0.6.14 · `0cf3c58` | — |
| `factory` Factory | โรงงานในข้อมูลเดโม | 74,047 | 77 | 0 | 0 | 0.11.20 · `61d595e` | เปิด: `ดำเนินการ`<br>ปิด: `จำหน่าย` · `หยุดดำเนินการ`<br>ยังไม่เปิด: `ได้รับใบอนุญาต` |
| `fitness` Fitness | จุดบริการฟิตเนสและสตูดิโอในข้อมูลเดโม | 800 | 48 | 39 | 0 | 0.7.21 · `57b278a` | เปิด: `listed`<br>ปิด: `closed`<br>ยังไม่เปิด: `announced` |
| `governmentoffice` Government Office | ที่ทำการหน่วยงานรัฐทุกกลุ่มในข้อมูลเดโม | 440,005 | 77 | 0 | 0 | 0.9.19 · `190f232` | — |
| `grocery` Grocery | ร้านค้าปลีกอาหารที่มีจุดในข้อมูลเดโม | 27,607 | 77 | 0 | 0 | 0.5.23 · `31202c8` | — |
| `hospital` Hospital | สถานพยาบาลในข้อมูลเดโม | 41,828 | 77 | 0 | 0 | 0.8.17 · `f0bace0` | — |
| `hotel` Hotel | ที่พักในข้อมูลเดโม | 30,701 | 77 | 0 | 0 | 0.8.22 · `8e721ab` | — |
| `housingestate` Housing Estate | ระเบียนจัดสรรที่ดินตามยอดรวมรายจังหวัดของเดโม | 19,753 | 77 | 0 | 0 | 0.4.19 · `0519a37` | — |
| `industrialestate` Industrial Estate | นิคมและเขตอุตสาหกรรมในข้อมูลเดโม | 106 | 21 | 0 | 0 | 1.5.16 · `61d595e` | — |
| `luxurybrands` Luxury Brands | จุดขายแบรนด์หรูในข้อมูลเดโม จังหวัดตามตารางจังหวัดของเดโม | 1,063 | 39 | 0 | 1,063 | 0.9.12 · `e2d3b75` | เปิด: `not_revalidated` · `provider_listed_not_field_verified` · `source_listed`<br>ปิด: `permanently closed` |
| `office` Office | ระเบียนสำนักงานในข้อมูลเดโม | 608 | 77 | 0 | 0 | 0.7.20 · `a8ba563` | — |
| `opticalshops` Optical Shops | จุดขายร้านแว่นในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว | 4,356 | 77 | 0 | 4,356 | 0.3.2 · `c8eb52d` | — |
| `pharmacy` Pharmacy | ร้านยาในข้อมูลเดโม | 23,246 | 77 | 111 | 0 | 0.5.33 · `13d6f59` | เปิด: `not_field_verified`<br>ยังไม่เปิด: `source_future_opening_review` |
| `restaurant` Restaurants | ร้านอาหารในข้อมูลเดโม | 70,214 | 7 | 0 | 0 | 0.13.39 · `2de2da3` | — |
| `road` Road | ช่วงถนนในทะเบียนของเดโม | 18,091 | 77 | 0 | 0 | 0.9.16 · `bfb1c03` | — |
| `school` School | สถานศึกษาในข้อมูลเดโม | 40,828 | 77 | 0 | 0 | 0.7.21 · `2a47c8a` | เปิด: `open`<br>ปิด: `closed` |
| `shoppingcenter` Shopping Center | สถานที่ค้าปลีกที่เดโมนับ (countable) | 6,597 | 77 | 25 | 267 | 0.29.0 · `ca04f51` | เปิด: `supply`<br>ปิด: `closed`<br>ยังไม่เปิด: `planned` |
| `touristdestination` Tourist Destination | แหล่งท่องเที่ยว กิจกรรม และชุมชนในข้อมูลเดโม | 16,849 | 77 | 0 | 0 | 0.3.20 · `b4a25e8` | — |
| `transit` Transit | สถานีรถไฟฟ้าและรถไฟในข้อมูลเดโม | 305 | 17 | 0 | 0 | 0.5.19 · `c5aa962` | เปิด: `operating`<br>ยังไม่เปิด: `construction` |
| `university` University | หน่วยมหาวิทยาลัยรายจังหวัดในข้อมูลเดโม | 303 | 68 | 0 | 0 | 0.1.51 · `afd89cf` | — |
| `apparel` Apparel | รายการร้านเสื้อผ้าในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว | 3,338 | 76 | 32 | 3,306 | 0.3.13 · `045d0ca` | เปิด: `source_listed_not_field_verified`<br>ปิด: `permanently closed`<br>ยังไม่เปิด: `announced_not_open` |
| `bank` Bank | รายการสาขาธนาคารในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว | 7,280 | 77 | 9 | 7,271 | 0.4.8 · `e6075a7` | เปิด: `source_listed_not_field_verified`<br>ปิด: `permanently closed`<br>ยังไม่เปิด: `announced_not_open` |
| `beautyclinic` Beauty Clinic | รายการคลินิกความงามในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว | 1,323 | 74 | 5 | 1,318 | 0.3.13 · `06053b4` | เปิด: `source_listed_not_field_verified`<br>ปิด: `permanently closed`<br>ยังไม่เปิด: `announced_not_open` |
| `beautystores` Beauty Stores | รายการร้านเครื่องสำอางและความงามในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว | 4,876 | 77 | 43 | 4,833 | 0.3.13 · `dd0966a` | เปิด: `source_listed_not_field_verified`<br>ปิด: `permanently closed`<br>ยังไม่เปิด: `announced_not_open` |
| `carservice` Car Service | รายการศูนย์บริการรถยนต์ในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว | 5,961 | 77 | 40 | 5,921 | 0.3.14 · `70a4c31` | เปิด: `source_listed_not_field_verified`<br>ปิด: `permanently closed`<br>ยังไม่เปิด: `announced_not_open` |
| `cinematheatre` Cinema and Theatre | รายการโรงภาพยนตร์และโรงละครในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว | 390 | 72 | 0 | 390 | 0.3.12 · `9c21454` | เปิด: `source_listed_not_field_verified`<br>ปิด: `permanently closed`<br>ยังไม่เปิด: `announced_not_open` |
| `furniture` Furniture and DIY | รายการร้านเฟอร์นิเจอร์ ของแต่งบ้าน และเครื่องครัวในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว | 4,301 | 77 | 0 | 4,301 | 0.3.14 · `f522e89` | เปิด: `source_listed_not_field_verified`<br>ปิด: `permanently closed`<br>ยังไม่เปิด: `announced_not_open` |
| `goldshops` Gold Shops | รายการร้านทองในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว | 2,953 | 77 | 0 | 2,953 | 0.3.13 · `c5a5ea1` | เปิด: `source_listed_not_field_verified`<br>ปิด: `permanently closed`<br>ยังไม่เปิด: `announced_not_open` |
| `hobbystores` Hobby Stores | รายการร้านงานอดิเรกในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว | 3,329 | 77 | 7 | 3,322 | 0.3.13 · `fbe0f71` | เปิด: `source_listed_not_field_verified`<br>ปิด: `permanently closed`<br>ยังไม่เปิด: `announced_not_open` |
| `massagespa` Massage and Spa | รายการร้านนวด สปา และออนเซ็นในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว | 1,703 | 47 | 14 | 1,689 | 0.3.12 · `345cd9f` | เปิด: `source_listed_not_field_verified`<br>ปิด: `permanently closed`<br>ยังไม่เปิด: `announced_not_open` |
| `nail` Nail Salon | รายการร้านทำเล็บในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว | 315 | 27 | 14 | 301 | 0.3.12 · `ec2abd2` | เปิด: `source_listed_not_field_verified`<br>ปิด: `permanently closed`<br>ยังไม่เปิด: `announced_not_open` |
| `nonbank` Non-bank | รายการสาขานอนแบงก์ในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว | 24,838 | 77 | 0 | 24,838 | 0.1.7 · `2586b4a` | เปิด: `source_listed_not_field_verified`<br>ปิด: `permanently closed`<br>ยังไม่เปิด: `announced_not_open` |
| `pet` Pet | รายการร้านและบริการสัตว์เลี้ยงในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว | 883 | 51 | 59 | 824 | 0.3.12 · `dcfe7bf` | เปิด: `source_listed_not_field_verified`<br>ปิด: `permanently closed`<br>ยังไม่เปิด: `announced_not_open` |
| `playground` Playground | รายการสนามเด็กเล่นและศูนย์กิจกรรมครอบครัวในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว | 574 | 44 | 4 | 570 | 0.3.13 · `92a0c07` | เปิด: `source_listed_not_field_verified`<br>ปิด: `permanently closed`<br>ยังไม่เปิด: `announced_not_open` |
| `salonbarber` Salon and Barber | รายการร้านทำผมและบาร์เบอร์ในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว | 822 | 44 | 30 | 792 | 0.3.13 · `893483f` | เปิด: `source_listed_not_field_verified`<br>ปิด: `permanently closed`<br>ยังไม่เปิด: `announced_not_open` |
| `sportstores` Sport Stores | รายการร้านอุปกรณ์กีฬาในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว | 1,099 | 53 | 4 | 1,095 | 0.3.13 · `1aeacbb` | เปิด: `source_listed_not_field_verified`<br>ปิด: `permanently closed`<br>ยังไม่เปิด: `announced_not_open` |
| `marketfoodcourt` Market and Food Court | ตลาดและศูนย์อาหารในข้อมูลเดโม | 4,361 | 77 | 25 | 0 | 0.1.15 · `717cdca` | เปิด: `official_listing_not_field_verified` · `operating_source_evidence`<br>ปิด: `closed_source_evidence`<br>ยังไม่เปิด: `future_project` |
| `condominium` Condominium | อาคารชุดในข้อมูลเดโม | 8,559 | 51 | 0 | 0 | 0.3.4 · `c1ca929` | — |
| `condorent` Condo for Rent | ประกาศให้เช่าห้องชุดในข้อมูลเดโม ตามจังหวัดของอาคาร | 11,999 | 28 | 0 | 0 | 0.1.0 · `2dbf3cd` | — |
| `condosale` Condo for Sale | ประกาศขายห้องชุดในข้อมูลเดโม ตามจังหวัดของอาคาร | 10,372 | 34 | 0 | 0 | 0.1.0 · `b8b1497` | — |
| `housesale` House for Sale | ประกาศขายบ้านในข้อมูลเดโม ตามจังหวัดของหมู่บ้านหรือตำบล | 10,712 | 72 | 0 | 0 | 0.1.0 · `515e07f` | — |
| `landsale` Land for Sale | ประกาศขายที่ดินในข้อมูลเดโม | 5,249 | 76 | 0 | 0 | 0.1.2 · `7125607` | — |
| `shophouserent` Shophouse for Rent | ประกาศให้เช่าอาคารพาณิชย์ในข้อมูลเดโม | 1,280 | 63 | 0 | 0 | 0.3.6 · `9009625` | — |
| `shophousesale` Shophouse for Sale | ประกาศขายอาคารพาณิชย์ในข้อมูลเดโม | 2,317 | 77 | 0 | 0 | 0.3.6 · `efd862f` | — |
| `landexpropriation` Land Expropriation | พระราชกฤษฎีกาเวนคืนที่ดินในข้อมูลเดโม | 1,817 | 77 | 857 | 0 | 0.5.6 · `7ab9705` | — |
| `artsedutainment` Arts and Edutainment | สถานที่ศิลปะและแหล่งเรียนรู้ในข้อมูลเดโม | 1,307 | 76 | 2 | 0 | 0.1.15 · `8b45250` | — |
| `park` Park | สวนในทะเบียนของเดโม ทั้งที่นับและที่รอหลักฐาน | 2,722 | 77 | 0 | 0 | 0.3.8 · `258e8d4` | — |
| `temple` Temple | ศาสนสถานในทะเบียนของเดโม | 53,045 | 77 | 37 | 0 | 0.2.12 · `e8ba397` | — |

รวม 51 ชุด 2,051,401 ระเบียน (ห้ามอ่านเป็นยอดรวมของเมือง เพราะแต่ละชุดนับคนละสิ่ง)

## ข้อจำกัดที่ต้องรู้

- `company`: ยอดรวมรายจังหวัดของเดโม ไม่มีรหัสรายการ จึงแยกชนิดการเปลี่ยนไม่ได้
- `housingestate`: ยอดรวมรายจังหวัดของเดโม ไม่มีรหัสรายการ จึงแยกชนิดการเปลี่ยนไม่ได้
- `governmentoffice`: รวมกลุ่มการศึกษา ศาสนา และชุมชนที่อยู่ในไฟล์แยก (data/groups/)
- `restaurant`: ข้อมูลของเดโมครอบคลุม 7 จังหวัด
- `road`: นับแถวช่วงถนนใน data/road.json (sections) ไม่ใช่ยอดระเบียนของทะเบียนวิจัย และไม่รวมยอดถนนท้องถิ่นรายจังหวัด
- `shoppingcenter`: จังหวัดจากรหัสจังหวัดของจุด ถ้าไม่มีใช้ชื่อจังหวัดในที่อยู่ตามรายชื่อทางการ
- `condorent`: เดโมไม่เก็บรหัสของประกาศแต่ละใบ จึงแยกชนิดการเปลี่ยนไม่ได้ · นับทุกประกาศที่อ่าน รวมประกาศที่อาจเป็นห้องเดียวกัน (condosale และ housesale แบบเดียวกัน)
- `landexpropriation`: พระราชกฤษฎีกาที่ผ่านหลายจังหวัดหรือยังไม่รู้จังหวัด นับเฉพาะทั้งประเทศ
- `park`: นับทั้งทะเบียน จำนวนที่หน้าเว็บนับน้อยกว่านี้ เพราะนับเฉพาะสวนที่มีหลักฐานว่าเปิดให้ใช้
- ไม่อยู่ในสมุดเพราะไม่ใช่ทะเบียนที่นับเป็นรายการ: `population` (จำนวนคนรายพื้นที่) · `resident` (จำนวนคนรายพื้นที่และรายอาคาร) · `roadaccessibility` (ค่าของช่องตารางทั่วประเทศ)
- จังหวัดอ่านจากรหัส ยกเว้น Camera Shops, Optical Shops และเดโมร้าน 16 ชุดที่เริ่มในรอบ 2027-01 ซึ่งแถวมีแต่ชื่อจังหวัด Luxury Brands ที่ใช้ตารางจังหวัดของเดโมเอง และ Shopping Center ที่ไม่มีรหัสจังหวัดบางแถว: ใช้ชื่อเทียบรายชื่อทางการแบบตรงทุกตัวอักษร ชื่อที่ไม่ตรงนับเฉพาะทั้งประเทศ
- Road ใช้อักษรย่อจังหวัดของตัวเอง สองจังหวัดต่างจากตารางพื้นที่ของครอบครัว (UTD แทน UTT · NRT แทน NST) สมุดแปลงผ่านรหัสจังหวัดของกรมการปกครอง

## ไฟล์

| ไฟล์ | คืออะไร |
|---|---|
| `rounds/<yyyy-mm>.json` | บันทึกของแต่ละรอบ: commit ไฟล์ที่อ่านพร้อม SHA-256 จำนวนรายจังหวัด รหัสรายการ (SHA-256 ของรายการเรียงแล้ว) สถานะ และการเปลี่ยนสองชนิด |
| `<ชุด>.json` | `citymeter-trend/1` ชุด S7 หนึ่งไฟล์ต่อหนึ่งชุด สร้างจากทุกรอบ |

## เก็บรอบใหม่

```sh
# DIR มี clone ของทุก repository เดโมของ montri-th ชื่อตาม repository
python3 -I scripts/trend/build_ledger.py --sources DIR --round yyyy-mm      # อ่าน origin/main ของทุกเดโม
python3 -I scripts/trend/build_ledger.py --sources DIR --round yyyy-mm --add  # เติมเฉพาะชุดที่รอบนั้นยังไม่มี
python3 -I scripts/trend/build_ledger.py --sources DIR --check              # อ่านทุกรอบซ้ำที่ commit เดิม แล้วเทียบไบต์
python3 -I scripts/trend/build_ledger.py --self-test                        # กติกาแยกชนิดการเปลี่ยน
node scripts/check-trend.mjs docs/time-series/ledger/*.json
```
