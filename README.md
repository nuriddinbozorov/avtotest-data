# avtotest-data

**Avto Test** ilovasi uchun masofaviy ma'lumotlar: savollar JSON fayllari va savol rasmlari.
Ilova bu repodan rasmlarni oladi (offline rejimda — hammasini bir marta, online rejimda — kerak
bo'lganda bittadan) va savollar/rasmlardagi tuzatishlarni ilova relizisiz oladi.

> Savollar JSON ilova ichida ham bor (offline asos). Bu repodagi versiya faqat
> `dataVersion` kattaroq bo'lsa, foydalanuvchi rozi bo'lsa (yoki `critical`) va to'liq
> tekshiruvdan (sha256 + JSON parse) o'tsa ishlatiladi.

Manifest formatining to'liq tavsifi (veb admin panel ham shunga amal qiladi):
**[MANIFEST_SPEC.md](MANIFEST_SPEC.md)**. Formatning asosiy manbasi — `tools/build_data_repo.py`.

## Tuzilma

```
manifest.json              # ilova birinchi shu faylni o'qiydi (main branch)
data/questions_uz.json     # savollar (lotin)
data/questions_kr.json     # savollar (kirill)
data/questions_ru.json     # savollar (rus)
data/questions_index.json  # har bir savol xeshi — keyingi versiyada "changes" ni hisoblash uchun
images/<nom>.webp          # har bir rasm alohida (bitta rasmni yuklash uchun)
packs/images_NN.zip        # rasmlar ~12 MB li paketlarda (offline versiyani yuklash uchun)
tools/build_data_repo.py   # manifest va paketlarni qayta quruvchi skript
MANIFEST_SPEC.md           # manifest formati spetsifikatsiyasi
```

## Ilova qanday ishlaydi

1. `https://raw.githubusercontent.com/nuriddinbozorov/avtotest-data/main/manifest.json`
   (zaxira: `https://cdn.jsdelivr.net/gh/nuriddinbozorov/avtotest-data@main/manifest.json`) ni o'qiydi —
   ishga tushganda (ko'pi bilan 12 soatda bir marta) va Sozlamalar → "Ma'lumotlar bazasi" →
   "Yangilanishni tekshirish" bosilganda.
2. Kontent fayllari **o'zgarmas tag** (`ref`, masalan `v2`) bo'yicha `mirrors` ro'yxatidagi
   manzillardan olinadi: `{ref}` va `{path}` almashtiriladi.
3. Agar `dataVersion` ilovadagidan katta va ilova build raqami `>= minAppBuild` bo'lsa:
   - oddiy holatda — **"Bazada yangilanish bor"** oynasi chiqadi: nechta yangi / tuzatilgan savol
     (`changes`, `history`), izoh (`notes`, foydalanuvchi tilida) va yuklanadigan hajm.
     "Yuklash" bosilsa — fayllar yuklanadi, tekshiriladi va atomik almashtiriladi, savollar ilovani
     qayta ochmasdan yangilanadi. "Keyinroq" bosilsa — Bosh ekranda banner qoladi;
   - `"critical": true` bo'lsa — so'ramasdan fonda qo'llanadi va keyin "Baza avtomatik yangilandi"
     xabari ko'rsatiladi. Faqat shoshilinch tuzatishlar (masalan, noto'g'ri javob) uchun ishlating.
4. Rasmlar: foydalanuvchi birinchi ochishda rejim tanlaydi — **offline** (barcha paketlar yuklanadi,
   yangilanishda yangi/almashtirilgan rasmlar ham birga yuklanadi) yoki **online** (rasm savol
   ochilganda yuklanadi va diskda qoladi; almashtirilgan rasm keyingi ko'rishda yangilanadi).

## Ma'lumotni yangilash tartibi

1. Kerakli o'zgarishni kiriting:
   - savol matni/izohini tuzatish: `data/questions_{uz,kr,ru}.json` ni tahrirlang;
   - yangi rasm: `images/` ga `<nom>.webp` qo'shing va JSON da `"media": {"exist": true, "name": "<nom>"}` yozing
     (nom kengaytmasiz);
   - rasmni almashtirish: `images/<nom>.webp` faylini ustidan yozing.

   **Diqqat:** savol `id` larini HECH QACHON o'zgartirmang — foydalanuvchilarning saqlangan savollari va
   natijalari `id` ga bog'langan. JSON kaliti `"choises"` (asl typo) shundayligicha qoladi.
2. Skriptni ishga tushiring (Python 3.8+), foydalanuvchiga ko'rsatiladigan izoh bilan:
   ```
   python tools/build_data_repo.py --repo . \
       --notes-uz "12 ta yangi savol qo'shildi, 3 ta savol tuzatildi" \
       --notes-kr "12 та янги савол қўшилди, 3 та савол тузатилди" \
       --notes-ru "Добавлено 12 новых вопросов, исправлено 3"
   ```
   Skript JSON larni tekshiradi, paketlarni qayta quradi, sha256 larni hisoblaydi,
   `dataVersion` ni avtomatik 1 ga oshiradi (mazmun o'zgarmagan bo'lsa — oshirmaydi va hech narsani
   o'zgartirmaydi) hamda oldingi versiyaga nisbatan `changes` (qo'shilgan / tuzatilgan / olib
   tashlangan savol ID lari) ni hisoblaydi. Ogohlantirishlarni o'qib chiqing.

   Izohsiz ham bo'ladi — ilova baribir sonlarni ko'rsatadi. Tag hali yaratilmagan bo'lsa va
   skriptni yana ishga tushirsangiz, versiya oshmaydi — o'sha versiya qayta quriladi
   (o'zgarishlar baribir oxirgi e'lon qilingan versiyaga nisbatan hisoblanadi).
3. Commit, tag va push (tag nomi skript chiqargan `ref` bilan bir xil bo'lishi shart):
   ```
   git add -A
   git commit -m "data v2: ..."
   git tag v2
   git push origin main
   git push origin v2
   ```
   Avval tagni, keyin main ni push qilsangiz ham bo'ladi — muhimi ikkalasi ham push qilinsin.
   Tag push qilinmasa ilova yangi fayllarni topa olmaydi (keyinroq qayta urinadi).

### Foydali parametrlar

- `--notes-uz`, `--notes-kr`, `--notes-ru` — "Bazada yangilanish bor" oynasidagi izoh (har til uchun).
- `--critical` — shoshilinch: ilovalar so'ramasdan qo'llaydi. Ehtiyot bo'ling — foydalanuvchi trafigini sarflaydi.
- `--min-app-build N` — eski ilovalar bu ma'lumotni olmasin (masalan, JSON formatini o'zgartirsangiz).
- `--data-version N`, `--ref NOM` — versiya/tagni qo'lda belgilash.
- `--sync-app ../avtotestuz` — data repodagi JSON larni ilovaning `assets/data/` papkasiga ham ko'chiradi
  (yangi ilova relizi oldidan, ilova ichidagi offline asos ham yangilansin; keyin ilovadagi
  `AppConstants.bundledDataVersion` ni shu `dataVersion` ga tenglang).

## Cheklovlar

- jsDelivr GitHub uchun bitta fayl limiti 20 MB — paketlar ~12 MB dan oshmaydi.
- jsDelivr GitHub reposi umumiy hajmini 50 MB bilan cheklashi mumkin; shuning uchun asosiy manba
  `raw.githubusercontent.com`, jsDelivr — zaxira. Tartibni `manifest.json` dagi `mirrors` orqali
  ilova relizisiz o'zgartirish mumkin (skriptdagi `MIRRORS` ro'yxati).
- `.gitattributes` satr oxirlarini o'zgartirishni o'chiradi — sha256 to'g'ri chiqishi uchun uni olib tashlamang.
- `data/questions_index.json` ni o'chirmang (o'chsa, skript oldingi tagdagi JSON lardan tiklaydi;
  u ham bo'lmasa `changes` yozilmaydi va ilova sonlarni ko'rsatmaydi).
