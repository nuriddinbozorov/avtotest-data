# avtotest-data

**Avto Test** ilovasi uchun masofaviy ma'lumotlar: savollar JSON fayllari va savol rasmlari.
Ilova bu repodan rasmlarni bir marta yuklab oladi va keyin offline ishlatadi, shuningdek
savollar/rasmlardagi tuzatishlarni ilova relizisiz oladi.

> Savollar JSON ilova ichida ham bor (offline asos). Bu repodagi versiya faqat
> `dataVersion` kattaroq bo'lsa va to'liq tekshiruvdan (sha256 + JSON parse) o'tsa ishlatiladi.

## Tuzilma

```
manifest.json              # ilova birinchi shu faylni o'qiydi (main branch)
data/questions_uz.json     # savollar (lotin)
data/questions_kr.json     # savollar (kirill)
data/questions_ru.json     # savollar (rus)
images/<nom>.webp          # har bir rasm alohida (bitta rasmni yuklash uchun)
packs/images_NN.zip        # rasmlar ~12 MB li paketlarda (birinchi to'liq yuklash uchun)
tools/build_data_repo.py   # manifest va paketlarni qayta quruvchi skript
```

## Ilova qanday ishlaydi

1. `https://raw.githubusercontent.com/nuriddinbozorov/avtotest-data/main/manifest.json`
   (zaxira: `https://cdn.jsdelivr.net/gh/nuriddinbozorov/avtotest-data@main/manifest.json`) ni o'qiydi —
   ishga tushganda, ko'pi bilan 12 soatda bir marta.
2. Kontent fayllari **o'zgarmas tag** (`ref`, masalan `v2`) bo'yicha `mirrors` ro'yxatidagi
   manzillardan olinadi: `{ref}` va `{path}` almashtiriladi.
3. Agar `dataVersion` ilovadagidan katta va ilova build raqami `>= minAppBuild` bo'lsa —
   o'zgargan JSON va rasmlar yuklanadi, tekshiriladi va bir zumda (atomik) almashtiriladi.
   Yangi savollar ilova keyingi safar ochilganda ko'rinadi.

## Ma'lumotni yangilash tartibi

1. Kerakli o'zgarishni kiriting:
   - savol matni/izohini tuzatish: `data/questions_{uz,kr,ru}.json` ni tahrirlang;
   - yangi rasm: `images/` ga `<nom>.webp` qo'shing va JSON da `"media": {"exist": true, "name": "<nom>"}` yozing
     (nom kengaytmasiz);
   - rasmni almashtirish: `images/<nom>.webp` faylini ustidan yozing.

   **Diqqat:** savol `id` larini HECH QACHON o'zgartirmang — foydalanuvchilarning saqlangan savollari va
   natijalari `id` ga bog'langan. JSON kaliti `"choises"` (asl typo) shundayligicha qoladi.
2. Skriptni ishga tushiring (Python 3.8+):
   ```
   python tools/build_data_repo.py --repo .
   ```
   Skript JSON larni tekshiradi, paketlarni qayta quradi, sha256 larni hisoblaydi va
   `dataVersion` ni avtomatik 1 ga oshiradi (mazmun o'zgarmagan bo'lsa — oshirmaydi).
   Ogohlantirishlarni o'qib chiqing.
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

- `--min-app-build N` — eski ilovalar bu ma'lumotni olmasin (masalan, JSON formatini o'zgartirsangiz).
- `--data-version N`, `--ref NOM` — versiya/tagni qo'lda belgilash.
- `--sync-app ../avtotestuz` — data repodagi JSON larni ilovaning `assets/data/` papkasiga ham ko'chiradi
  (yangi ilova relizi oldidan, ilova ichidagi offline asos ham yangilansin).

## Cheklovlar

- jsDelivr GitHub uchun bitta fayl limiti 20 MB — paketlar ~12 MB dan oshmaydi.
- jsDelivr GitHub reposi umumiy hajmini 50 MB bilan cheklashi mumkin; shuning uchun asosiy manba
  `raw.githubusercontent.com`, jsDelivr — zaxira. Tartibni `manifest.json` dagi `mirrors` orqali
  ilova relizisiz o'zgartirish mumkin (skriptdagi `MIRRORS` ro'yxati).
- `.gitattributes` satr oxirlarini o'zgartirishni o'chiradi — sha256 to'g'ri chiqishi uchun uni olib tashlamang.
