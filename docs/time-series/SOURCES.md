# แหล่งข้อมูลที่แผนอ่าน · production CityMETER

| เรื่อง | รายละเอียด |
|---|---|
| ฐาน | ที่อยู่ API ของ production ตัดออกในฉบับสาธารณะ (OD-T21) · endpoint ในตารางเป็นเส้นทางต่อจากที่อยู่นั้น |
| วันที่อ่าน | 12 ธ.ค. 2569 · เวลาในตารางคือเวลาที่บันทึกไฟล์คำตอบ (ICT) |
| ใช้ทำอะไร | หลักฐานของแผนข้อ 2.1 (production มีชุดเวลาอะไร) และตัวอย่างในข้อ 4.4 |
| คำตอบดิบ | ไม่ได้อยู่ใน repo (TS-00 ห้ามคัดไฟล์ข้อมูลดิบของ production ลง repo) · SHA-256 ใช้เทียบเมื่อดึงซ้ำ · คำตอบเปลี่ยนได้เมื่อ production ออกข้อมูลรอบใหม่ |
| `{ขอนแก่น}` | รหัสพื้นที่ของจังหวัดขอนแก่นใน production (ตัดรหัสออกในฉบับสาธารณะ) |
| ปี | ค่าตามที่ API ตอบ (ค.ศ.) |

## ช่วงเวลาของแต่ละชุด

คำขอ `<ชุด>/temporalRange` 36 รายการ · ตอบปกติ 35 · อีก 1 รายการตอบ HTTP 404

| endpoint | ช่วงที่ตอบ | ผล | เวลา | ไบต์ | SHA-256 |
|---|---|---|---|---|---|
| `apartment/temporalRange` | CUSTOM: V3 | ตอบปกติ | 11:53:27 | 81 | `f4bee4ed7712fa7d8074845e5f6ea58975abceaabd680ccf3c8a852260802ad8` |
| `building/temporalRange` | CUSTOM: V3 · V4 | ตอบปกติ | 11:53:39 | 86 | `a092fad4b7b905cf333fcce5e1a51f9ce652bbf77e69614dd9768fd79bd9d3e8` |
| `company/temporalRange` | รายเดือน 2024-04 ถึง 2025-04 | ตอบปกติ | 11:53:44 | 106 | `1d6164f3de93ba9b39c3ddc1df94c44def8e21cc91e30beaf9d722ff9114f08f` |
| `condo/temporalRange` | CUSTOM: V3 | ตอบปกติ | 11:53:52 | 81 | `f4bee4ed7712fa7d8074845e5f6ea58975abceaabd680ccf3c8a852260802ad8` |
| `condoOffer/temporalRange` | CUSTOM: V3 | ตอบปกติ | 11:53:39 | 81 | `f4bee4ed7712fa7d8074845e5f6ea58975abceaabd680ccf3c8a852260802ad8` |
| `condoRental/temporalRange` | CUSTOM: V3 | ตอบปกติ | 11:53:37 | 81 | `f4bee4ed7712fa7d8074845e5f6ea58975abceaabd680ccf3c8a852260802ad8` |
| `deed/temporalRange` | CUSTOM: V3 | ตอบปกติ | 11:53:45 | 81 | `f4bee4ed7712fa7d8074845e5f6ea58975abceaabd680ccf3c8a852260802ad8` |
| `detachedhouse/temporalRange` | CUSTOM: V3_1 · V3_0 | ตอบปกติ | 11:53:48 | 90 | `7083eab7c304ac1c977e0af4cef812b2c998984c15237b886c40387a9e63c8ef` |
| `disaster/budget/temporalRange` | — | HTTP 404 Not Found | 11:53:40 | 138 | `93590d713e811d3ba7bb7b5698b5e72c25383564c684a26de21bdd6eed89dbd9` |
| `eia-report/temporalRange` | CUSTOM: V3 | ตอบปกติ | 11:53:26 | 81 | `f4bee4ed7712fa7d8074845e5f6ea58975abceaabd680ccf3c8a852260802ad8` |
| `estate/temporalRange` | CUSTOM: V1 | ตอบปกติ | 11:53:38 | 81 | `3aa559969c6a4fbf39f38b30f994189acc0adb01187eb456f16f8ce9cf1a8d1a` |
| `factory/active/temporalRange` | รายเดือน 2023-08 ถึง 2025-04 | ตอบปกติ | 11:53:50 | 106 | `7e57d6ebd7004704532bd6568ad0ce21b42373fe7b9467d57d47eefbac0fd600` |
| `factory/cancel/temporalRange` | รายเดือน 2023-08 ถึง 2025-04 | ตอบปกติ | 11:53:50 | 106 | `7e57d6ebd7004704532bd6568ad0ce21b42373fe7b9467d57d47eefbac0fd600` |
| `factory/expand/temporalRange` | รายเดือน 2023-08 ถึง 2025-04 | ตอบปกติ | 11:53:49 | 106 | `7e57d6ebd7004704532bd6568ad0ce21b42373fe7b9467d57d47eefbac0fd600` |
| `factory/start/temporalRange` | รายเดือน 2023-08 ถึง 2025-04 | ตอบปกติ | 11:53:51 | 106 | `7e57d6ebd7004704532bd6568ad0ce21b42373fe7b9467d57d47eefbac0fd600` |
| `flashFlood/temporalRange` | 623 เวลา · 2026-05-29 ถึง 2026-12-11 | ตอบปกติ | 11:53:46 | 21,869 | `bec79b89c26dfc917054fc9d1a0c3775adfd56551e4bc9f9bafd0ee81662c02f` |
| `flood-impact/temporalRange` | รายปี 2011 ถึง 2024 | ตอบปกติ | 11:53:30 | 87 | `fd074a5e369b35ef8c0f3f08b6620d5022fd054784a4990bcc51946ec1d499ce` |
| `flood-recent/temporal-range` | 91 วัน · 2025-09-01 ถึง 2025-11-30 | ตอบปกติ | 11:53:35 | 1,246 | `f5ee96eadcd320f13adcef0fa416e88720609cb3ba7015f2e2fc8188b816b7d4` |
| `floodMapDWR/temporalRange` | 2 เวลา · 2026-11-14 ถึง 2026-12-11 | ตอบปกติ | 11:53:32 | 128 | `e70b27c86b26727386874a4d02fb79f047e57000163936010e621df8e372c341` |
| `government-agency/temporal-range` | ไม่มีมิติเวลา (NONE) | ตอบปกติ | 11:53:29 | 111 | `5c2566cbdba6ee0126b62b12cf4f31b0a97fda562126eb75bc2a0443abfba0c7` |
| `hatyaiFlood/temporalRange` | CUSTOM: V3 | ตอบปกติ | 11:53:43 | 81 | `f4bee4ed7712fa7d8074845e5f6ea58975abceaabd680ccf3c8a852260802ad8` |
| `hotel/temporalRange` | CUSTOM: V3 | ตอบปกติ | 11:53:31 | 81 | `f4bee4ed7712fa7d8074845e5f6ea58975abceaabd680ccf3c8a852260802ad8` |
| `landoffer/temporalRange` | CUSTOM: V3 | ตอบปกติ | 11:53:28 | 81 | `f4bee4ed7712fa7d8074845e5f6ea58975abceaabd680ccf3c8a852260802ad8` |
| `localeInsights/temporal-range` | ไม่มีมิติเวลา (NONE) | ตอบปกติ | 11:53:42 | 101 | `a6a068ff75382543d9917e290c0550caf4508e49cf79d5ec3274a6dfbc39c075` |
| `muenRai/temporalRange` | รายเดือน 2025-01 ถึง 2026-12 | ตอบปกติ | 11:53:41 | 107 | `b02cb7e5d08e0ad4f489066b44970ae738aebfd52f7593c924b43cf4201f61ed` |
| `municipality/income/temporalRange` | รายปี 2017 ถึง 2024 | ตอบปกติ | 11:53:30 | 87 | `0e1f793495250f8c78dd9597040824b87c110af674b44ff9b9916e5d64033d40` |
| `office/temporalRange` | CUSTOM: V3 | ตอบปกติ | 11:53:45 | 81 | `f4bee4ed7712fa7d8074845e5f6ea58975abceaabd680ccf3c8a852260802ad8` |
| `population/temporalRange` | รายเดือน 2013-01 ถึง 2026-11 | ตอบปกติ | 11:53:37 | 107 | `1dc33fabf8f7a54f076a0a225d7f7194d42c10b3672340b50579359b2091be29` |
| `quake/temporalRange` | CUSTOM: V3 | ตอบปกติ | 11:53:36 | 81 | `f4bee4ed7712fa7d8074845e5f6ea58975abceaabd680ccf3c8a852260802ad8` |
| `quakeSafe/temporalRange` | CUSTOM: V3 | ตอบปกติ | 11:53:47 | 81 | `f4bee4ed7712fa7d8074845e5f6ea58975abceaabd680ccf3c8a852260802ad8` |
| `school/temporalRange` | รายปี 2007 ถึง 2026 | ตอบปกติ | 11:53:27 | 87 | `bb77089d90ad01f805651fba27c0e7656d1b38127d701e6f5086ce419780eb7c` |
| `shopping-center/temporal-range` | ไม่มีมิติเวลา (NONE) | ตอบปกติ | 11:53:43 | 101 | `a6a068ff75382543d9917e290c0550caf4508e49cf79d5ec3274a6dfbc39c075` |
| `tourism/temporalRange` | รายเดือน 2023-01 ถึง 2026-05 | ตอบปกติ | 11:53:33 | 106 | `c42d963283e160af5ea82ed5723cefa6e7ebae51e028697558751093421c8ef9` |
| `townhouse/temporalRange` | CUSTOM: V3 | ตอบปกติ | 11:53:33 | 81 | `f4bee4ed7712fa7d8074845e5f6ea58975abceaabd680ccf3c8a852260802ad8` |
| `traffic/temporalRange` | CUSTOM: 2025-05-29 · 2025-12-31 | ตอบปกติ | 11:53:34 | 102 | `fece32911f15312e5542a2e7d706c50a6f2a3630ad694d61fe7462638b6a7ecf` |
| `vehicles/temporalRange` | รายเดือน 2020-01 ถึง 2026-10 | ตอบปกติ | 11:53:47 | 107 | `6b391117d3b0470861a3a3175d4d26e03be3836a620c798621f9024b4972fbe6` |

## ข้อมูลรายพื้นที่

`info/lv0` ให้ค่าระดับประเทศและจังหวัด · `info/lv1/{ขอนแก่น}` ให้ค่าระดับอำเภอและตำบลของขอนแก่น

| endpoint | ผล | เวลา | ไบต์ | SHA-256 |
|---|---|---|---|---|
| `school/info/lv0` | ตอบปกติ | 11:58:24 | 4,213,518 | `840a6bd8f087009acd4b207b8aa1f0c27a73916a52531cfa00e7672a3bbb2781` |
| `company/info/lv0` | ตอบปกติ | 11:58:26 | 217,454 | `ddf95aa566d2df775894c630bffc055b9b3224410613731452cb0ba0beeb9e72` |
| `factory/start/info/lv0` | ตอบปกติ | 11:58:25 | 334,393 | `cdca02012d1da85e257a50172d06703ee38d55fb2984084b9a17ea6936832e78` |
| `factory/expand/info/lv0` | ตอบปกติ | 13:26:23 | 165,056 | `c9ef08468340d47bae73846672b3f62d45cbbb7632e66a535800415ff37deda2` |
| `factory/cancel/info/lv0` | ตอบปกติ | 13:26:24 | 254,956 | `aa96bcb3b85d0001478ee05bb040c5c4614022d8322347f3d2c9662af78cc337` |
| `population/info/lv0` | ตอบปกติ | 11:58:23 | 13,817,722 | `55d116f458177f13030b6ad33494c427b48b4a6348cc0ccdfb2436ed98c17377` |
| `vehicles/info/lv0` | ตอบปกติ | 11:58:28 | 18,988,897 | `ef13421a65084283ea78b003319116e3abc9ad8d3b4fa2c9c032dc9b32ec0e7b` |
| `municipality/income/info/lv0` | ตอบปกติ | 11:58:29 | 127,117 | `452a409c601cf44613cbb9de3007a7b2d04926bff0ad3f9cbf7abf33053d8c26` |
| `tourism/info/lv0` | ไฟล์ว่าง 0 ไบต์ (ครั้งถัดมาตอบ HTTP 500) | 12:00:04 | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `tourism/info/lv0` | HTTP 500 Internal Server Error | 12:00:24 | 137 | `0ccba279afbddef2da2ce95caf29b975cc8448e8f89fcd8724e7b5c36cd4dbbf` |
| `tourism/info/lv0` | HTTP 500 Internal Server Error · ไม่ได้บันทึก query | 12:00:31 | 137 | `3157c1324719e10f5642d5fdbb2dc7d011ecc89943a094fd7da5795375834a83` |
| `tourism/info/lv0?periodMode=MONTHLY&datasetY=2026&datasetM=5` | HTTP 500 Internal Server Error | 12:58:47 | 137 | `b2cff9e573ae2c14fc4c9055f7827d05c56f68f33b2c824725ae8142fbb28c22` |
| `tourism/info/lv0?periodMode=YEARLY&datasetY=2025` | HTTP 500 Internal Server Error | 12:58:48 | 137 | `5d4814907693ef76bb1497eb02604972e465709fb420c7bd67d6d07352ae5df5` |
| `base/info/lv1/{ขอนแก่น}` | ตอบปกติ | 12:01:30 | 111,741 | `9baa0e8e4f7d915fe45af286aa689b1d703a79806c4a47230f88ee9ee96758ea` |
| `school/info/lv1/{ขอนแก่น}` | ตอบปกติ | 11:59:56 | 6,549,031 | `1040b8683abbda2ef409e1450cc0db8bd5e2fe6efbc8031d1fc316b96c81113b` |
| `factory/start/info/lv1/{ขอนแก่น}` | ตอบปกติ | 11:59:57 | 51,784 | `c34c9d078b24625a91bf875a8fa17cf60229e493bbbf6955a458d6bfda85ad60` |
| `municipality/income/info/lv1/{ขอนแก่น}` | ตอบปกติ | 11:59:59 | 367,983 | `8228ecf1174184dbe2969c63c88d4a2a269ec42e60a004bcfa7f177c456b0e9c` |
| `vehicles/info/lv1/{ขอนแก่น}` | ตอบปกติ · แถวว่าง (`rows: []`) | 11:59:58 | 152 | `289060465a0a0b11a18735d1a3be6fe56b811e73fd004a8c5ca076c9d5c9d3b7` |
| `population/info/lv1/{ขอนแก่น}?currentDetailType=D` | ตอบปกติ | 12:00:03 | 3,809,310 | `203a365d38363f912f15b7561150a42b060fb96a86c999123e476f69099696e1` |
| `population/info/lv1/{ขอนแก่น}` | ตอบปกติ · ไม่ได้บันทึก query · เนื้อเป็นระดับตำบลของขอนแก่น ตรงรายชื่อตำบลของ `base/info/lv1` 199 จาก 199 | 11:58:58 | 22,078,952 | `f1580e69f40dd597c3cc0ca48e3cfc19e5b56ca3cb347fff506a143090d4738a` |

## แหล่งอื่นที่แผนอ้าง

- `plan.json` → `document.sources`: commit ของเดโมแต่ละ repo · ทะเบียนชุดข้อมูล (SHA-256) · ผลตรวจแต่ละรอบ · LDS 0.9.7
- `plan.json` → `sourceUpgrade`: แหล่งทางการที่ใช้ยกระดับชุดเวลา 5 จุด (ระยะ P6) พร้อมช่วงเวลา สิทธิ์ และผลตรวจ
