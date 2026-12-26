[ENG](README.md) | **RU**

# ASUS ROG Phone 7 (AI2205) — разблокировка загрузчика без ключа ASUS

Реверс-гайд: как разблокировать `fastboot flashing unlock` на ROG Phone 7 (`AI2205`) офлайн и без приватного ключа ASUS — через встроенный в ABL механизм `oem gen-random` -> свой хеш -> `fastboot flash asuskey2` -> `oem auth-hash_2`. Всё разобрано из `abl.img` (Ghidra) и проверено на живом телефоне.

Разблокировка стирает данные (обычный factory reset). Проверено на прошивке `WW-33.0820.0810.121` — на более новых ABL поведение может отличаться. Всё делаешь на свой страх и риск.

Скрипты и контрольные суммы также лежат в [Releases](https://github.com/KoffikUwU/rog-phone-7-bootloader-unlock/releases/latest).

## На чём проверено

| | |
|---|---|
| Модель | ASUS ROG Phone 7 (`AI2205`, WW) |
| SoC | Qualcomm Snapdragon 8 Gen 2 (`SM8550` / `kalama` / `kailua`) |
| Прошивка | `WW-33.0820.0810.121` (Android 13) |
| Сборка | `WW-AI2205-33.0820.0810.121-REL-2303-M2.6.16.4.2-ASUS_1.1.95-Phone-user-20230414` |
| Fingerprint | `qssi-user-13-TKQ1.220928.001-33.0820.0810.121-0-release-keys` |
| OTA | `Asus_Rog_Phone_7_AI2205_33.0820.0810.121-1.1.95-2303_OTA.zip` (~5.24 ГБ) |
| ABL | `ABL VERSION : 0.0.024.0-9-WW-user` |
| HWID | `001ca0e100290000` (MSM HWID `0x1ca0e1`, `oem_id 0x0029`, `model_id 0x0000`) |
| OEM PKHASH | `e5bcf04e5ea0542ed7ecabd59b6f69be672757617f16687efc16c79a82e70da694d543adc33ea4595ec6d308e1fcacf4` |
| ПК | Linux с `python3` и `fastboot` (`android-tools`) |

## Что происходит внутри ABL

В `LinuxLoader` из `abl.img` есть OEM-команды `gen-random`, `auth-hash`, `auth-hash_2` и `auth-hash_3`. Криптоподпись не используется:

1. `fastboot oem gen-random` — ABL генерирует 32-символьный hex-nonce, кладёт в RAM (`0x329d3a`), выставляет флаг `0x329c9c = 1` и печатает `(bootloader) Random Num = <nonce>`.
2. ABL сам считает от этого nonce 64-символьный хеш (`MD5(nonce + соль)` + 16-битный ARX-миксер) и кладёт в `0x32a05c`.
3. `fastboot flash asuskey2 <file>` — в `CmdFlash` ветка `asuskey2` копирует 64 байта payload в RAM-буфер `0x32a09d` (`memset(0x32a09d, 0, 0x41); memcpy(0x32a09d, payload, 0x40)`).
4. `fastboot oem auth-hash_2` делает `memcmp(0x32a05c, 0x32a09d, 0x40)`. При совпадении выставляет `IsAuthorized = 1` (и `IsDebugUnlocked = 1`), после чего работает `fastboot flashing unlock`.

## Инструкция

Переведи телефон в fastboot (`adb reboot bootloader` или `Power + Vol-`).

Автоматически скриптом:

```bash
git clone https://github.com/KoffikUwU/rog-phone-7-bootloader-unlock.git
cd rog-phone-7-bootloader-unlock
./unlock.sh
```

Либо вручную по шагам:

```bash
fastboot devices

# 1. Получить nonce
fastboot oem gen-random
# (bootloader) Random Num = <32 hex-символа>

# 2. Посчитать 64-байтный ASCII-хеш (key=1 — соль "12345678", нужна для auth-hash_2)
python3 asus_hash.py <32hex> 1 hash.bin

# 3. Записать хеш в RAM-буфер ABL (0x32a09d)
fastboot flash asuskey2 hash.bin

# 4. Пройти авторизацию
fastboot oem auth-hash_2
# (bootloader) Authorized Result : PASS

# 5. Разблокировать (подтвердить на экране: Vol+ / Power)
fastboot flashing unlock
fastboot reboot
```

Важные детали:
- Использовать именно `auth-hash_2`, а не `auth-hash`: `auth-hash` в самом начале заново вызывает `random_num_generator` (`0x9f92c`) и перегенерирует nonce, ломая наш хеш. `auth-hash_2` nonce не трогает, но требует `0x329c9c == 1` (выставляет `gen-random`).
- Соли: `key=1` -> `12345678` (`auth-hash_2`); `key=2` -> `28825252` (`auth-hash_3`).
- `hash.bin` должен быть ровно 64 байта ASCII без `\n` в конце. Один nonce — один хеш.

### Если что-то пошло не так

| Ответ | Что значит |
|---|---|
| `fastboot oem gen-random, first` на `auth-hash_2` | Флаг `0x329c9c == 0` (не было `gen-random` или вызвали `auth-hash`) -> повторить с шага 1 |
| `Authorized Result : FAIL` | Nonce устарел/сбросился или неверный key -> снова `gen-random` и пересчитать с `key=1` |
| `FAILED (remote: ...)` на `flash asuskey2` | Не в fastboot или другой слот -> проверить `fastboot getvar current-slot` |
| `Device is already unlocked` | Уже разблокирован (`fastboot oem device-info`) |

## Тестовый вектор

Публичный nonce из заметки ASUS Taiwan («Dungle Unlock», [docs/dungle_note.md](docs/dungle_note.md)): `5c5c1001d2fb190a6a6d421fe924645b`.

```
python3 asus_hash.py 5c5c1001d2fb190a6a6d421fe924645b 1
-> ff3ed0b0abdc1957be3fa2b1b5a971ebb0157ebe6102e99c503cdb3d3e9b1167  (для auth-hash_2)

python3 asus_hash.py 5c5c1001d2fb190a6a6d421fe924645b 2
-> 6978844c9e96d0a1dafc2fd1404b6d4899841c69a67e10c85fe173c7c5bf404a  (для auth-hash_3)
```

## Алгоритм и адреса в ABL

Вход: 32 ASCII-символа hex nonce; `key_select` 1 -> `12345678`, 2 -> `28825252`.

1. `MD5(nonce_ascii32 + salt_ascii8).hexdigest()` -> 32 байта ASCII hex (`0x9f484`).
2. Для каждой 16-байтной половины (`base = 0, 16`) байты `+0..7` и `+8..15` берутся как `4 x u16` (little-endian):
   - `mix1` (`0x9f0c8`) к `+0..7`: `t0=d+a; t1=t0+b; t2=d+c; t3=c+b; q=ror16(t0,14)+6; r=ror16(t1,7)+7; s=ror16(t3,15); p=ror16(t2,12)` -> `(r^q, r^s, p^s, r^q^p)`
   - `mix2` (`0x9f154`) к `+8..15`: `t0=d+a; t2=d+c; t3=c+b; w=b+t0+9; y=bswap16(t3)+2; p13=ror16(t2,13)+3; A=ror16(t0,10)+3` -> `(A^w, w^y, p13^y, A^p13)`
   - Запись обратно в обратном порядке пар (`o3, o2, o1, o0`).
3. `buf.hex()` -> 64 байта ASCII hex -> `0x32a05c`.

Файловые офсеты в `mod_07.bin` (PE32+ `LinuxLoader` из `abl.img`):

| Адрес | Назначение |
|---|---|
| `0x9f92c` | `random_num_generator` — `MD5(UUID \|\| TimerStr)` -> 32 hex в `0x329d3a` |
| `0x9f484` | `cmd_oem_gen_hash(key_select)` — MD5+соль -> hex32 |
| `0x9f1e0` | пост-микс (`mix1`/`mix2`) -> 64 hex -> `0x32a05c` |
| `0x9f0c8` / `0x9f154` | 16-битные ARX-миксеры |
| `0xa8a0c` | `gen_random` (`oem gen-random`) |
| `0xa8b9c` | `auth_hash` (`oem auth-hash`, перегенерирует nonce) |
| `0xa8fe0` | `auth_hash2` (`oem auth-hash_2`, не трогает nonce, проверяет `[0x329c9c]==1`) |
| `0xa93c4` | `auth_hash3` (`oem auth-hash_3`) |
| `0xa02a0` | `CmdFlash` — ветка `asuskey2` -> `memcpy(0x32a09d, payload, 0x40)` |
| `0x32a05c` / `0x32a09d` | буфер вычисленного хеша / буфер `asuskey2` (`memcmp(..., 0x40)`) |
| `0x329d3a` / `0x329c9c` | nonce / флаг свежего nonce |

## Связанные репо

- [rog-phone-7-mainline-linux](https://github.com/KoffikUwU/rog-phone-7-mainline-linux) — порт Arch Linux ARM + KDE Plasma Mobile 6 для ROG Phone 7
- [linux-asus-ai2205](https://github.com/KoffikUwU/linux-asus-ai2205) — дерево mainline-ядра Linux `7.3.6` и DTS для ROG Phone 7
