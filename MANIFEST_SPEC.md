# manifest.json spetsifikatsiyasi (schema 1)

Bu hujjat `manifest.json` ni chiqaradigan har qanday vosita (CLI skript `tools/build_data_repo.py`,
veb admin panel) uchun shartnoma. **Asosiy manba — skript**: ikkalasi farq qilsa, skript to'g'ri
hisoblanadi va bu hujjat yangilanadi. Ilova (Flutter, `RemoteDataService`) shu qoidalarga tayanadi.

## 1. Umumiy qoidalar

- Fayl: repo ildizidagi `manifest.json`, UTF-8, JSON obyekt. Ilova uni **`main` branch** dan o'qiydi;
  qolgan barcha fayllar (`questions`, `imagePacks`, `images`) **`ref` tag** dan olinadi.
- `schema` hozir faqat `1`. Ilova boshqa qiymatni ko'rsa manifestni e'tiborsiz qoldiradi.
  Faqat ixtiyoriy maydon qo'shish — schema ni oshirmaydi. Majburiy maydon semantikasini o'zgartirish
  — yangi schema (eski ilovalar uni o'qimaydi).
- Noma'lum maydonlar ilova tomonidan e'tiborsiz qoldiriladi. Ixtiyoriy maydon noto'g'ri turda bo'lsa
  ham ilova buzilmaydi (maydon yo'q deb hisoblanadi).
- Savol `id` lari hech qachon o'zgartirilmaydi va qayta ishlatilmaydi (foydalanuvchi natijalari
  `id` ga bog'langan). JSON dagi kalit `"choises"` (asl typo) — shundayligicha.

## 2. Maydonlar

| Maydon | Turi | Majburiy | Tavsif |
|---|---|---|---|
| `schema` | int | ha | `1` |
| `dataVersion` | int | ha | Mazmun versiyasi. Har bir e'lon qilingan o'zgarishda **qat'iy +1** (1, 2, 3 …). Ilova ichidagi asos — `bundledDataVersion` (hozir 1). |
| `ref` | string | ha | Git tag nomi, odatda `"v{dataVersion}"`. Shu tag barcha kontent fayllarini o'z ichiga olishi kerak. |
| `minAppBuild` | int | yo'q (0) | Shu build dan eski ilovalar savollar yangilanishini olmaydi (rasmlarni nomi bo'yicha baribir oladi). |
| `generatedAt` | string ISO-8601 UTC | yo'q | Manifest qurilgan vaqt. Mazmun o'zgarmasa o'zgarmaydi. |
| `publishedAt` | string ISO-8601 UTC | yo'q | Shu `dataVersion` e'lon qilingan vaqt. Ilova oynada ko'rsatishi mumkin. |
| `critical` | bool | yo'q (false) | `true` — ilova foydalanuvchidan so'ramasdan fonda qo'llaydi va keyin xabar beradi. Faqat shoshilinch tuzatishlar uchun. |
| `notes` | object `{"uz","kr","ru": string}` | yo'q | Foydalanuvchiga ko'rsatiladigan izoh. Har bir til ixtiyoriy; bo'sh satrlar yozilmaydi. Ilova foydalanuvchi tilini, bo'lmasa `uz` → `ru` → `kr` ni ko'rsatadi. Oddiy matn (markdown emas), 1–3 jumla. |
| `changes` | object | yo'q | Oldingi versiyaga nisbatan o'zgarishlar (3-bo'lim). |
| `history` | array | yo'q | Oxirgi ≤30 versiya: `[{dataVersion, publishedAt, critical, changes?, notes?}]`, `dataVersion` bo'yicha kamayish tartibida; birinchi element joriy versiyaning o'zi. Bir necha versiya ortda qolgan ilova jami o'zgarishni shundan hisoblaydi. |
| `contentSignature` | string hex | yo'q | `sha256(json.dumps([questions, images], sort_keys=True))` (Python default ajratgichlari bilan). Faqat generator "mazmun o'zgardimi" deb solishtirishi uchun; ilova ishlatmaydi. |
| `mirrors` | string[] | yo'q | URL shablonlari, tartib bo'yicha urinib ko'riladi. `{ref}` va `{path}` almashtiriladi (`path` segmentlari URL-encode qilinadi). Bo'sh bo'lsa ilovadagi standart ro'yxat. Hozir: raw.githubusercontent.com, keyin jsDelivr. |
| `imagesDir` | string | yo'q (`"images"`) | Alohida rasmlar papkasi. |
| `imagesBytes` | int | yo'q | Barcha rasmlar hajmi yig'indisi (o'rtacha rasm hajmini taxminlash uchun). |
| `questions` | object | ha | `{"uz"|"kr"|"ru": {path, sha256, bytes, count}}` — uchala til **majburiy**, aks holda ilova yangilanishni qo'llamaydi. `path` — `data/questions_{lang}.json`; `count` — massivdagi savollar soni (ilova tekshiradi). |
| `imagePacks` | array | ha (bo'sh bo'lishi mumkin) | `[{path, sha256, bytes, files: [nom…]}]` (4-bo'lim). |
| `images` | object | ha | `{"<nom>.webp": "<sha256>"}` — repodagi BARCHA rasmlar. Shu ro'yxatda yo'q rasmni ilova "mavjud emas" deb hisoblaydi. |

### `changes` obyekti

```json
"changes": { "from": 1, "added": [1280, 1281], "updated": [15, 402], "removed": [] }
```

- `from` (int) — qaysi versiyaga nisbatan hisoblangan (odatda `dataVersion - 1`).
- `added` — `from` da yo'q, endi bor savol ID lari; `updated` — ikkalasida bor, lekin mazmuni
  farq qiladi; `removed` — `from` da bor, endi yo'q. Butun sonlar, o'sish tartibida, takrorsiz.
- Ilova `current < v ≤ dataVersion` oralig'idagi har bir versiya uchun `changes` topsa (joriy
  `changes` + `history`), ularni ketma-ket birlashtiradi va sonlarni ko'rsatadi; birortasi
  yetishmasa — faqat `notes` ko'rsatiladi.

## 3. O'zgarishlarni hisoblash (savol xeshi)

Har bir savol ID uchun xesh:

```
hash(id) = sha256( canonical_json({ "uz": Q_uz, "kr": Q_kr, "ru": Q_ru, "image": IMG }) )
```

- `Q_lang` — shu tildagi savol obyekti JSON fayldagidek (yo'q bo'lsa `null`).
- `IMG` — savolda `media.exist == true` bo'lsa, `uz`, `kr`, `ru` tartibida birinchi topilgan tildagi `media.name + ".webp"`
  faylining sha256 si (manifest `images` dan; fayl yo'q bo'lsa `"missing:<name>"`), aks holda `null`.
  Ya'ni rasm almashtirilsa ham savol `updated` bo'ladi.
- `canonical_json` — kalitlar leksikografik tartibda (Unicode kod nuqtasi), ajratgichlar `,` va `:`
  (bo'shliqsiz), ASCII bo'lmagan belgilar escape qilinmaydi, UTF-8. (Python:
  `json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))`.)

Xeshlar `data/questions_index.json` da saqlanadi:

```json
{ "schema": 1, "dataVersion": 2,
  "items": { "<id>": "<hash>", ... },
  "base": { "dataVersion": 1, "items": { ... } } }
```

- `items` — joriy (manifestdagi) versiya xeshlari; `base` — `changes` qaysi versiyaga nisbatan
  hisoblangan bo'lsa, o'sha versiya xeshlari (yo'q bo'lsa `null`).
- Yangi versiya qurishda diff bazasi: index `dataVersion == oldingi versiya` bo'lsa uning `items`;
  joriy versiya qayta qurilayotgan bo'lsa (tag hali yo'q) — index `base`; index umuman bo'lmasa —
  oldingi `ref` tagidagi JSON lardan qayta hisoblanadi; bu ham bo'lmasa `changes` yozilmaydi.
- Xeshlarni faqat bir xil kanonikalashtirish bilan olingan xeshlar bilan solishtiring. Admin panel
  boshqa tilda (JS) hisoblasa, shu qoidaga aniq amal qilsin yoki diffni o'zi saqlagan oldingi
  JSON bilan bevosita hisoblasin — natija (`added/updated/removed`) bir xil bo'lishi shart.

## 4. Rasmlar va paketlar

- Rasm nomi: `<nom>.webp`, bu yerda `<nom>` = savol JSON dagi `media.name` (kengaytmasiz, odatda
  savol raqami, masalan `12334`). Faqat `.webp`; nomda `/`, `\`, bosh/oxirgi bo'shliq bo'lmaydi.
  Har bir rasm `images/<nom>.webp` sifatida alohida ham turadi (bitta rasmni yuklash uchun).
- Paket: `packs/images_NN.zip` (NN — ikki xonali, 01 dan, paketlar ro'yxatidagi o'rni bo'yicha).
  ZIP **STORED** (siqilmagan), yozuvlar nom bo'yicha tartiblangan, papkasiz (tekis nomlar),
  har yozuv vaqti `2020-01-01 00:00:00`, `external_attr = 0o644 << 16`. Shu tufayli bir xil mazmun
  doim bir xil sha256 beradi.
- Paketga taqsimlash **barqaror**:
  1. oldingi manifestdagi har bir paketning `files` ro'yxatidan hali mavjud rasmlar o'sha paketda,
     o'sha tartibda qoladi (bo'sh qolgan paket tashlanadi);
  2. yangi rasmlar (nom bo'yicha tartiblangan) oxirgi paketga qo'shiladi, toki paket hajmi
     12 MiB (12 582 912 bayt) dan oshmasa; oshsa — yangi paket ochiladi;
  3. 15 MiB (15 728 640 bayt) dan oshib ketgan paket ketma-ket bo'laklarga bo'linadi.
  Manifestdagi `files` — nom bo'yicha tartiblangan. Natijada bitta rasm o'zgarsa faqat bitta
  paketning sha256 si o'zgaradi (ilova `.part` faylni sha256 bo'yicha keshlaydi).
- Paket hajmi 20 MB dan oshmasin (jsDelivr fayl limiti).

## 5. sha256 qoidalari

- Barcha `sha256` — fayl baytlarining kichik harfli hex SHA-256 si, aynan repoda (va tagda) turgan
  baytlar bo'yicha. `.gitattributes` (`* -text`) satr oxiri konvertatsiyasini o'chiradi — buni
  saqlang.
- `questions.*.bytes` / `imagePacks.*.bytes` — aniq fayl hajmi (ilova `Range` bilan davom ettirishda
  va tekshirishda ishlatadi).
- Ilova har bir yuklangan faylni sha256 bo'yicha tekshiradi; ZIP ichidagi har bir rasm ham
  `images` dagi sha256 bilan tekshiriladi. Mos kelmasa — keyingi mirror.

## 6. Versiya, ref va tag qoidalari

1. Mazmun (`questions` fayllari yoki `images` sha256 lari) o'zgarmasa — `dataVersion`, `ref`,
   `generatedAt` va barcha ixtiyoriy maydonlar o'zgarmaydi; manifest bayt-bayt bir xil qoladi.
2. Mazmun o'zgarsa — `dataVersion = oldingi + 1`, `ref = "v" + dataVersion`. Istisno: oldingi
   manifestning `ref` tagi hali yaratilmagan bo'lsa (e'lon qilinmagan), o'sha versiya qayta
   quriladi (versiya oshmaydi, `changes` o'sha bazaga nisbatan).
3. E'lon qilish tartibi: commit → `git tag <ref>` → tag va `main` ni push. Tag **o'zgarmas** —
   e'lon qilingan tagni hech qachon ko'chirmang yoki qayta yozmang (CDN keshlaydi).
   `main` dagi `manifest.json` faqat tag push qilingandan keyin (yoki bir vaqtda) yangilanishi kerak:
   aks holda ilova yangi fayllarni topa olmaydi va keyinroq qayta urinadi.
4. `critical`, `notes`, `publishedAt` faqat yangi versiya bilan birga o'zgaradi. Ilova manifestni
   12 soatda bir marta o'qiydi va faqat `dataVersion` oshganini sezadi.
5. `history` ga yangi element boshiga qo'shiladi (shu versiya uchun eski element bo'lsa
   almashtiriladi), ≤30 ta saqlanadi.

## 7. Ilova xatti-harakati (qisqacha)

- `dataVersion > joriy` va `minAppBuild ≤ build`: `critical` → fonda qo'llaydi; aks holda
  "Bazada yangilanish bor" (har versiya uchun bir marta avtomatik oyna, keyin banner/Sozlamalar).
- Qo'llash: uchala JSON yuklanadi → sha256 → to'liq parse (`count`, ID takrorlanmasligi) → atomik
  almashtirish. Offline rejimda faol manifestdagidan farq qiladigan rasmlar ham birga yuklanadi;
  online rejimda — savol ochilganda.
- Yuklangan savollar o'qilmasa, ilova o'zidagi asos JSON ga qaytadi.
