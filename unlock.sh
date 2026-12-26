#!/usr/bin/env bash
# ASUS ROG Phone 7 (AI2205, WW-33.0820.0810.121) — разблокировка загрузчика
# Метод: oem gen-random -> asus_hash.py(key=1, соль 12345678) -> flash asuskey2 -> oem auth-hash_2 -> flashing unlock
# Телефон должен быть в fastboot. Запускать на ПК (Linux, есть fastboot и python3).
set -u

HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
PY="${PY:-python3}"

command -v fastboot >/dev/null || { echo "нет fastboot (android-tools)"; exit 1; }
fastboot devices | grep -q . || { echo "телефон не в fastboot (fastboot devices пусто)"; exit 1; }

echo "== 1/5  oem gen-random =="
OUT="$(fastboot oem gen-random 2>&1)"
echo "$OUT"
NONCE="$(printf '%s' "$OUT" | grep -oE 'Random Num *= *[0-9a-fA-F]{32}' | grep -oE '[0-9a-fA-F]{32}' | head -1)"
[ -n "$NONCE" ] || { echo "не нашёл Random Num в выводе"; exit 1; }
echo "nonce: $NONCE"

echo "== 2/5  расчёт хеша (key=1, соль 12345678) =="
"$PY" "$HERE/asus_hash.py" "$NONCE" 1 "$HERE/hash.bin" || exit 1

echo "== 3/5  fastboot flash asuskey2 hash.bin =="
fastboot flash asuskey2 "$HERE/hash.bin" || exit 1

echo "== 4/5  fastboot oem auth-hash_2 =="
AUTH="$(fastboot oem auth-hash_2 2>&1)"
echo "$AUTH"
printf '%s' "$AUTH" | grep -q "PASS" || { echo "НЕ PASS — повтори с шага 1 (новый gen-random)"; exit 1; }

echo "== 5/5  fastboot flashing unlock (подтверди на экране: Vol+ / Power) =="
fastboot flashing unlock

echo "готово. после перезагрузки: fastboot oem device-info -> unlocked: yes"
