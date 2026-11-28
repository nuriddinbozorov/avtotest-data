#!/usr/bin/env python3
"""
Avto Test — masofaviy ma'lumotlar reposi (avtotest-data) generatori.

Nima qiladi:
  1. (ixtiyoriy, --import-app) ilovadagi assets/data/questions_*.json va
     assets/images/*.webp fayllarini data repoga ko'chiradi (birinchi marta).
  2. Data repodagi JSON larni tekshiradi (parse, ID takrorlanmasligi,
     har bir savolda to'g'ri javob borligi, rasm havolalari).
  3. Rasmlarni ~12 MB li ZIP paketlarga (STORED, siqilmagan — webp allaqachon
     siqilgan) joylaydi. Paketlarga taqsimlash BARQAROR: oldingi manifestdagi
     taqsimot saqlanadi, yangi rasmlar oxirgi paketga qo'shiladi. Shunda bitta
     rasm o'zgarsa faqat bitta paket qayta yuklanadi.
  4. sha256 larni hisoblaydi va manifest.json yozadi.
  5. O'zini data reponing tools/ papkasiga nusxalaydi (repo mustaqil bo'lsin).

Ishlatish:
  # Birinchi marta (ilovadan import):
  python scripts/build_data_repo.py --repo ../avtotest-data --import-app .

  # Keyingi yangilanishlar (data repoda JSON/rasm tahrirlangandan keyin):
  python tools/build_data_repo.py --repo .

  # Data repodagi JSON larni ilovaga ham ko'chirish (yangi reliz oldidan):
  python tools/build_data_repo.py --repo . --sync-app ../avtotestuz

Faqat Python 3.8+ standart kutubxonasi kerak.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import shutil
import sys
import zipfile

LANGS = ("uz", "kr", "ru")
REPO_SLUG = "nuriddinbozorov/avtotest-data"
DEFAULT_MIN_APP_BUILD = 17
PACK_TARGET_BYTES = 12 * 1024 * 1024  # ~12 MB (jsDelivr fayl limiti 20 MB)
PACK_MAX_BYTES = 15 * 1024 * 1024
# ZIP ichidagi vaqt belgisi qat'iy — bir xil mazmun => bir xil sha256.
ZIP_DATE = (2020, 1, 1, 0, 0, 0)
MIRRORS = [
    "https://raw.githubusercontent.com/" + REPO_SLUG + "/{ref}/{path}",
    "https://cdn.jsdelivr.net/gh/" + REPO_SLUG + "@{ref}/{path}",
]


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def die(msg: str) -> None:
    print("XATO: " + msg, file=sys.stderr)
    sys.exit(1)


def import_from_app(app: str, repo: str) -> None:
    src_data = os.path.join(app, "assets", "data")
    src_img = os.path.join(app, "assets", "images")
    os.makedirs(os.path.join(repo, "data"), exist_ok=True)
    os.makedirs(os.path.join(repo, "images"), exist_ok=True)
    for lang in LANGS:
        shutil.copy2(
            os.path.join(src_data, "questions_%s.json" % lang),
            os.path.join(repo, "data", "questions_%s.json" % lang),
        )
    n = 0
    if os.path.isdir(src_img):
        for name in sorted(os.listdir(src_img)):
            if name.lower().endswith(".webp"):
                shutil.copy2(os.path.join(src_img, name), os.path.join(repo, "images", name))
                n += 1
    print("Import: 3 ta JSON, %d ta rasm ko'chirildi." % n)


def validate_questions(repo: str, image_names: set) -> dict:
    info = {}
    id_sets = {}
    for lang in LANGS:
        rel = "data/questions_%s.json" % lang
        path = os.path.join(repo, rel)
        if not os.path.isfile(path):
            die("%s topilmadi" % rel)
        with open(path, encoding="utf-8") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError as e:
                die("%s noto'g'ri JSON: %s" % (rel, e))
        if not isinstance(data, list) or not data:
            die("%s bo'sh yoki massiv emas" % rel)
        ids = []
        for q in data:
            try:
                qid = q["id"]
                q["question"]
                choices = q["choises"]  # asl kalit — typo bilan
                media = q["media"]
            except (KeyError, TypeError) as e:
                die("%s: savol tuzilishi noto'g'ri (%s): %r" % (rel, e, q)[:300])
            if not isinstance(qid, int):
                die("%s: id butun son emas: %r" % (rel, qid))
            if not any(c.get("answer") is True for c in choices):
                print("OGOHLANTIRISH: %s #%s — to'g'ri javob yo'q" % (lang, qid))
            if media.get("exist") and (media.get("name") or "") + ".webp" not in image_names:
                print("OGOHLANTIRISH: %s #%s — rasm topilmadi: %r" % (lang, qid, media.get("name")))
            ids.append(qid)
        if len(ids) != len(set(ids)):
            die("%s: takrorlangan ID lar bor" % rel)
        id_sets[lang] = set(ids)
        info[lang] = {
            "path": rel,
            "sha256": sha256_file(path),
            "bytes": os.path.getsize(path),
            "count": len(data),
        }
    base = id_sets[LANGS[0]]
    for lang in LANGS[1:]:
        if id_sets[lang] != base:
            print("OGOHLANTIRISH: %s va %s ID to'plamlari farq qiladi" % (LANGS[0], lang))
    return info


def plan_packs(prev_packs: list, images: dict) -> list:
    """Oldingi taqsimotni saqlab, rasmlarni paketlarga ajratadi."""
    remaining = set(images)
    packs = []
    for p in prev_packs:
        files = [n for n in p.get("files", []) if n in remaining]
        if files:
            packs.append(files)
            remaining.difference_update(files)

    def size(files):
        return sum(images[n]["bytes"] for n in files)

    for name in sorted(remaining):
        if packs and size(packs[-1]) + images[name]["bytes"] <= PACK_TARGET_BYTES:
            packs[-1].append(name)
        else:
            packs.append([name])
    # Haddan katta paketlarni (masalan, ko'p rasm almashtirilganda) bo'lish
    result = []
    for files in packs:
        cur = []
        for n in files:
            if cur and size(cur) + images[n]["bytes"] > PACK_MAX_BYTES:
                result.append(cur)
                cur = []
            cur.append(n)
        if cur:
            result.append(cur)
    return result


def write_pack(path: str, repo: str, files: list) -> None:
    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_STORED) as z:
        for n in sorted(files):
            zi = zipfile.ZipInfo(n, date_time=ZIP_DATE)
            zi.compress_type = zipfile.ZIP_STORED
            zi.external_attr = 0o644 << 16
            with open(os.path.join(repo, "images", n), "rb") as f:
                z.writestr(zi, f.read())
    os.replace(tmp, path)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True, help="avtotest-data papkasi")
    ap.add_argument("--import-app", help="ilova ildizi — JSON va rasmlarni shu yerdan import qilish")
    ap.add_argument("--sync-app", help="ilova ildizi — data/questions_*.json ni assets/data ga ko'chirish")
    ap.add_argument("--data-version", type=int, help="majburiy dataVersion (default: o'zgarish bo'lsa +1)")
    ap.add_argument("--ref", help="jsDelivr/GitHub ref (default: v{dataVersion})")
    ap.add_argument("--min-app-build", type=int, help="minimal ilova build raqami (default: oldingi yoki %d)" % DEFAULT_MIN_APP_BUILD)
    args = ap.parse_args()

    repo = os.path.abspath(args.repo)
    os.makedirs(repo, exist_ok=True)
    if args.import_app:
        import_from_app(os.path.abspath(args.import_app), repo)

    img_dir = os.path.join(repo, "images")
    if not os.path.isdir(img_dir):
        die("images/ papkasi yo'q (birinchi marta --import-app bilan ishga tushiring)")

    manifest_path = os.path.join(repo, "manifest.json")
    prev = {}
    if os.path.isfile(manifest_path):
        with open(manifest_path, encoding="utf-8") as f:
            prev = json.load(f)

    # 1) Rasmlar
    images = {}
    for name in sorted(os.listdir(img_dir)):
        p = os.path.join(img_dir, name)
        if not os.path.isfile(p):
            continue
        if not name.lower().endswith(".webp"):
            print("OGOHLANTIRISH: webp bo'lmagan fayl o'tkazib yuborildi: images/" + name)
            continue
        if name != name.strip() or "/" in name or "\\" in name:
            die("Noto'g'ri fayl nomi: %r" % name)
        images[name] = {"sha256": sha256_file(p), "bytes": os.path.getsize(p)}

    # 2) Savollar
    questions = validate_questions(repo, set(images))

    # 3) Paketlar
    packs_dir = os.path.join(repo, "packs")
    os.makedirs(packs_dir, exist_ok=True)
    plan = plan_packs(prev.get("imagePacks", []), images)
    pack_entries = []
    used = set()
    for i, files in enumerate(plan, start=1):
        rel = "packs/images_%02d.zip" % i
        path = os.path.join(repo, rel)
        write_pack(path, repo, files)
        used.add(os.path.basename(rel))
        pack_entries.append({
            "path": rel,
            "sha256": sha256_file(path),
            "bytes": os.path.getsize(path),
            "files": sorted(files),
        })
    for stale in os.listdir(packs_dir):
        if stale not in used:
            os.remove(os.path.join(packs_dir, stale))

    # 4) Versiya
    content_sig = hashlib.sha256(json.dumps(
        [questions, {k: v["sha256"] for k, v in images.items()}], sort_keys=True
    ).encode()).hexdigest()
    prev_version = int(prev.get("dataVersion", 0))
    if args.data_version is not None:
        version = args.data_version
    elif prev and prev.get("contentSignature") == content_sig:
        version = prev_version
    else:
        version = prev_version + 1
    ref = args.ref or ("v%d" % version)
    min_build = args.min_app_build or int(prev.get("minAppBuild", DEFAULT_MIN_APP_BUILD))

    manifest = {
        "schema": 1,
        "dataVersion": version,
        "ref": ref,
        "minAppBuild": min_build,
        "generatedAt": (prev.get("generatedAt") if version == prev_version and prev else None)
        or _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat(),
        "contentSignature": content_sig,
        "mirrors": MIRRORS,
        "imagesDir": "images",
        "imagesBytes": sum(v["bytes"] for v in images.values()),
        "questions": questions,
        "imagePacks": pack_entries,
        "images": {k: v["sha256"] for k, v in images.items()},
    }
    with open(manifest_path + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(manifest_path + ".tmp", manifest_path)

    # 5) Skriptni repoga nusxalash
    tools = os.path.join(repo, "tools")
    os.makedirs(tools, exist_ok=True)
    me = os.path.abspath(__file__)
    dst = os.path.join(tools, "build_data_repo.py")
    if os.path.abspath(dst) != me:
        shutil.copy2(me, dst)

    if args.sync_app:
        app_data = os.path.join(os.path.abspath(args.sync_app), "assets", "data")
        for lang in LANGS:
            shutil.copy2(os.path.join(repo, "data", "questions_%s.json" % lang),
                         os.path.join(app_data, "questions_%s.json" % lang))
        print("Ilovaga ko'chirildi: " + app_data)

    print("Tayyor: dataVersion=%d ref=%s minAppBuild=%d" % (version, ref, min_build))
    print("  rasmlar: %d ta, %.1f MB; paketlar: %d ta" % (
        len(images), manifest["imagesBytes"] / 1048576, len(pack_entries)))
    for lang, q in questions.items():
        print("  %s: %d savol, %.2f MB" % (lang, q["count"], q["bytes"] / 1048576))
    if version != prev_version:
        print("\nKeyingi qadam:\n  git add -A && git commit -m \"data v%d\" && git tag %s && git push && git push origin %s"
              % (version, ref, ref))
    else:
        print("\nMazmun o'zgarmagan — dataVersion o'sha-o'sha qoldi.")


if __name__ == "__main__":
    main()
