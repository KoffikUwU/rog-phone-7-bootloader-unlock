<div align="center">

# 🔓 ASUS ROG Phone 7 (`AI2205`) — Офлайн-разблокировка загрузчика

### Реверс-гайд и калькулятор хеша `fastboot oem auth-hash_2` без ключа ASUS

[![Device](https://img.shields.io/badge/Device-ASUS%20ROG%20Phone%207%20(AI2205)-E60012?style=for-the-badge&logo=asus&logoColor=white)](https://rog.asus.com/)
[![SoC](https://img.shields.io/badge/SoC-Snapdragon%208%20Gen%202%20(SM8550)-3253DC?style=for-the-badge&logo=qualcomm&logoColor=white)](https://www.qualcomm.com/)
[![Firmware](https://img.shields.io/badge/Tested%20FW-WW--33.0820.0810.121-0EA5E9?style=for-the-badge)](https://github.com/KoffikUwU/rog-phone-7-bootloader-unlock)
[![Release](https://img.shields.io/github/v/release/KoffikUwU/rog-phone-7-bootloader-unlock?style=for-the-badge&color=10B981)](https://github.com/KoffikUwU/rog-phone-7-bootloader-unlock/releases/latest)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)
[![Stars](https://img.shields.io/github/stars/KoffikUwU/rog-phone-7-bootloader-unlock?style=for-the-badge&color=F59E0B)](https://github.com/KoffikUwU/rog-phone-7-bootloader-unlock/stargazers)

**[ENG](README.md)** | **RU**

---

*Как разблокировать `fastboot flashing unlock` на **ASUS ROG Phone 7 (`AI2205`)** полностью **офлайн** и **без приватного ключа ASUS** — через встроенный в ABL механизм `oem gen-random` → расчёт хеша (`asus_hash.py`) → `flash asuskey2` → `oem auth-hash_2`. Всё разобрано напрямую из `abl.img` и проверено на живом смартфоне.*

</div>

---

> [!WARNING]
> ### ⚠️ Важно прочитать перед стартом
> 1. **Разблокировка загрузчика стирает пользовательские данные** (factory reset), как обычный `fastboot flashing unlock`. Заранее сделай бэкап нужных файлов.
> 2. Как только получишь доступ, **сразу сделай бэкап разделов EFS и калибровок** (`modemst1`, `modemst2`, `fsg`, `fsc`, `persist`, `asuskey*`).
> 3. Проверено и подтверждено на прошивке **`WW-33.0820.0810.121`** (`ABL 0.0.024.0-9-WW-user`). В более новых версиях ABL поведение OEM-команд могло измениться.
> 4. Материалы опубликованы в исследовательских целях и для разблокировки собственного устройства. Всю ответственность за действия с аппаратом ты несёшь сам.

---

## 📋 На чём проверено

| Параметр | Значение |
| :--- | :--- |
| **Модель** | **ASUS ROG Phone 7 (`AI2205`)**, регион WW |
| **SoC** | Qualcomm Snapdragon 8 Gen 2 (`SM8550` / `kalama` / `kailua`) |
| **Прошивка** | **`WW-33.0820.0810.121`** (Android 13) |
| **Полная строка сборки** | `WW-AI2205-33.0820.0810.121-REL-2303-M2.6.16.4.2-ASUS_1.1.95-Phone-user-20230414` |
| **Fingerprint** | `qssi-user-13-TKQ1.220928.001-33.0820.0810.121-0-release-keys` |
| **OTA-архив** | `Asus_Rog_Phone_7_AI2205_33.0820.0810.121-1.1.95-2303_OTA.zip` (≈5.24 ГБ) |
| **Версия ABL** | `ABL VERSION : 0.0.024.0-9-WW-user` |
| **HWID** | `001ca0e100290000` (MSM HWID `0x1ca0e1`, `oem_id 0x0029`, `model_id 0x0000`) |
| **OEM PKHASH** | `e5bcf04e5ea0542ed7ecabd59b6f69be672757617f16687efc16c79a82e70da694d543adc33ea4595ec6d308e1fcacf4` |
| **Инструменты на ПК** | Linux с `python3` и `fastboot` (`android-tools`) |

---

## ⚙️ Как это работает (внутри ABL)

В UEFI-модуле `LinuxLoader` из `abl.img` есть встроенные OEM-команды `gen-random`, `auth-hash`, `auth-hash_2` и `auth-hash_3`. Проверка авторизации **не использует асимметричную цифровую подпись**:

1. **`fastboot oem gen-random`** — ABL генерирует **32-символьный hex-nonce**, кладёт его в RAM (`0x329d3a`), выставляет флаг «свежий nonce» (`0x329c9c = 1`) и выводит `(bootloader) Random Num = <nonce>`.
2. **Расчёт хеша** — ABL вычисляет 64-символьный ASCII hex-хеш (`MD5(nonce + соль)` + 16-битный ARX-миксер) и сохраняет его в буфер `0x32a05c`.
3. **`fastboot flash asuskey2 <file>`** — в `CmdFlash` отдельная ветка `asuskey2` копирует переданные 64 байта прямо в RAM-буфер `0x32a09d` (`memset(0x32a09d, 0, 0x41); memcpy(0x32a09d, payload, 0x40)`).
4. **`fastboot oem auth-hash_2`** — делает `memcmp(0x32a05c, 0x32a09d, 0x40)`. При совпадении выставляет `IsAuthorized = 1` (и `IsDebugUnlocked = 1`), после чего разрешается **`fastboot flashing unlock`**.

---

## 🚀 Пошаговая инструкция

> [!TIP]
> Можно клонировать репозиторий целиком или скачать готовый архив со скриптами со страницы **[Releases (`v1.0.0`)](https://github.com/KoffikUwU/rog-phone-7-bootloader-unlock/releases/latest)**.

```bash
git clone https://github.com/KoffikUwU/rog-phone-7-bootloader-unlock.git
cd rog-phone-7-bootloader-unlock
```

Переведи телефон в **Fastboot** (`adb reboot bootloader` или зажми `Power + Vol-`).

### Способ A — Автоматический скрипт (рекомендуется)
```bash
chmod +x unlock.sh asus_hash.py
./unlock.sh
```
Подтверди разблокировку на экране телефона кнопками **`Vol+` / `Power`**.

### Способ B — Вручную по шагам
```bash
# 0) Убедиться, что телефон виден в fastboot
fastboot devices

# 1) Получить свежий 32-символьный nonce
fastboot oem gen-random
# Ответ: (bootloader) Random Num = <32 hex-символа>

# 2) Посчитать 64-байтный ASCII-хеш (key=1 — соль "12345678" для auth-hash_2)
python3 asus_hash.py <32hex_nonce> 1 hash.bin
# Записывает ровно 64 байта ASCII (без переноса строки) в hash.bin

# 3) Загрузить hash.bin в RAM-буфер ABL (0x32a09d)
fastboot flash asuskey2 hash.bin

# 4) Пройти авторизацию
fastboot oem auth-hash_2
# Ожидается: (bootloader) Authorized Result : PASS

# 5) Разблокировать загрузчик (подтвердить на экране: Vol+ / Power)
fastboot flashing unlock
fastboot reboot
```

### Важные нюансы
- **Использовать строго `auth-hash_2`**, а не `auth-hash`: команда `oem auth-hash` в самом начале заново вызывает `random_num_generator` (`0x9f92c`) и **перегенерирует nonce**, из-за чего хеш сразу становится невалидным. `auth-hash_2` nonce не трогает, но требует `0x329c9c == 1` (выставляется командой `oem gen-random`).
- **Соли:** `key_select = 1` → `"12345678"` (для `auth-hash_2`); `key_select = 2` → `"28825252"` (для `auth-hash_3`).
- Файл `hash.bin` должен быть **ровно 64 байта** (без `\n` в конце). Один nonce — один хеш.

---

## 🛠️ Если что-то пошло не так

| Ответ fastboot | Причина и решение |
| :--- | :--- |
| `fastboot oem gen-random, first` на `auth-hash_2` | Флаг `0x329c9c == 0` (не было `gen-random` или случайно вызван `auth-hash`) → повторить с шага 1 |
| `Authorized Result : FAIL` | Nonce устарел/сбросился или неверный `key_select` → снова `oem gen-random` и пересчитать с `key=1` |
| `FAILED (remote: ...)` на `flash asuskey2` | Телефон не в fastboot или неожиданный слот → проверить `fastboot getvar current-slot` |
| `Device is already unlocked` | Загрузчик уже разблокирован — проверь `fastboot oem device-info` |

---

## 🔬 Технический разбор и тестовые векторы

### Публичный тестовый вектор
Nonce из публичной заметки ASUS Taiwan («Dungle Unlock», см. [`docs/dungle_note.md`](docs/dungle_note.md)): `5c5c1001d2fb190a6a6d421fe924645b`

```bash
python3 asus_hash.py 5c5c1001d2fb190a6a6d421fe924645b 1
# -> ff3ed0b0abdc1957be3fa2b1b5a971ebb0157ebe6102e99c503cdb3d3e9b1167  (для auth-hash_2)

python3 asus_hash.py 5c5c1001d2fb190a6a6d421fe924645b 2
# -> 6978844c9e96d0a1dafc2fd1404b6d4899841c69a67e10c85fe173c7c5bf404a  (для auth-hash_3)
```

### Алгоритм «Calculate hash»
1. Вычисляется `MD5(nonce_ascii32 + salt_ascii8).hexdigest()` → 32 байта ASCII hex (`0x9f484`).
2. Для каждой 16-байтной половины (смещения `0` и `16`) берутся два блока по 8 байт (`4 × u16` little-endian):
   - **`mix1`** (`0x9f0c8`) применяется к байтам `+0..7`,
   - **`mix2`** (`0x9f154`) применяется к байтам `+8..15`,
   - 4 выходных `u16` записываются обратно в обратном порядке пар (`o3, o2, o1, o0`).
3. Итоговые 32 байта переводятся в hex (`buf.hex()`) → **64 байта ASCII hex** в буфер `0x32a05c`.

### Ключевые адреса (`mod_07.bin` = PE32+ `LinuxLoader` из `abl.img`)

| Смещение в файле | Назначение |
| :--- | :--- |
| `0x9f92c` | `random_num_generator` — `MD5(UUID \|\| TimerStr)` → 32 hex в `0x329d3a` |
| `0x9f484` | `cmd_oem_gen_hash(key_select)` — `MD5(nonce + соль)` → 32 hex |
| `0x9f1e0` | Пост-миксер (`mix1`/`mix2`) → 64 hex → `0x32a05c` |
| `0x9f0c8` / `0x9f154` | 16-битные ARX-миксеры (`mix1` / `mix2`) |
| `0xa8a0c` | `gen_random` (`oem gen-random`) |
| `0xa8b9c` | `auth_hash` (`oem auth-hash` — перегенерирует nonce) |
| `0xa8fe0` | `auth_hash2` (`oem auth-hash_2` — не трогает nonce, требует `[0x329c9c] == 1`) |
| `0xa93c4` | `auth_hash3` (`oem auth-hash_3`) |
| `0xa02a0` | `CmdFlash` — ветка `asuskey2` → `memcpy(0x32a09d, payload, 0x40)` |
| `0x32a05c` / `0x32a09d` | Буфер вычисленного хеша / буфер `asuskey2` (`memcmp(..., 0x40)`) |
| `0x329d3a` / `0x329c9c` | Буфер активного nonce / флаг «nonce свежий» |

---

## 🐧 Что дальше? Полноценный Mainline Linux на ROG Phone 7!

После разблокировки загрузчика можно поставить полноценный **Mainline Linux 7.3.6 + Arch Linux ARM + KDE Plasma Mobile 6** (144 Гц AMOLED, Adreno 740, Wi-Fi 7, Bluetooth, 4G LTE, стереодинамики, датчики и глубокий сон):

👉 **[KoffikUwU/rog-phone-7-mainline-linux](https://github.com/KoffikUwU/rog-phone-7-mainline-linux)** (дистрибутив Arch ARM + Plasma Mobile 6 и `boot_a` шим)  
👉 **[KoffikUwU/linux-asus-ai2205](https://github.com/KoffikUwU/linux-asus-ai2205)** (исходники mainline-ядра Linux `7.3.6` и DTS)
