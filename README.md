<div align="center">

# 🔓 ASUS ROG Phone 7 (`AI2205`) — Offline Bootloader Unlock

### Reverse-Engineered `fastboot oem auth-hash_2` Hash Calculator & Unlock Guide

[![Device](https://img.shields.io/badge/Device-ASUS%20ROG%20Phone%207%20(AI2205)-E60012?style=for-the-badge&logo=asus&logoColor=white)](https://rog.asus.com/)
[![SoC](https://img.shields.io/badge/SoC-Snapdragon%208%20Gen%202%20(SM8550)-3253DC?style=for-the-badge&logo=qualcomm&logoColor=white)](https://www.qualcomm.com/)
[![Firmware](https://img.shields.io/badge/Tested%20FW-WW--33.0820.0810.121-0EA5E9?style=for-the-badge)](https://github.com/KoffikUwU/rog-phone-7-bootloader-unlock)
[![Release](https://img.shields.io/github/v/release/KoffikUwU/rog-phone-7-bootloader-unlock?style=for-the-badge&color=10B981)](https://github.com/KoffikUwU/rog-phone-7-bootloader-unlock/releases/latest)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)
[![Stars](https://img.shields.io/github/stars/KoffikUwU/rog-phone-7-bootloader-unlock?style=for-the-badge&color=F59E0B)](https://github.com/KoffikUwU/rog-phone-7-bootloader-unlock/stargazers)

**ENG** | **[RU](README.ru.md)**

---

*Unlock `fastboot flashing unlock` on **ASUS ROG Phone 7 (`AI2205`)** completely **offline** and **without an ASUS private signing key** — via the built-in ABL OEM flow `oem gen-random` → local hash (`asus_hash.py`) → `flash asuskey2` → `oem auth-hash_2`. Reverse-engineered directly from stock `abl.img` and verified on real hardware.*

</div>

---

> [!WARNING]
> ### ⚠️ Important Notes Before You Begin
> 1. **Unlocking wipes all user data** (factory reset), just like standard `fastboot flashing unlock`. Back up your personal data first.
> 2. **Back up EFS / calibration partitions** as soon as you gain access (`modemst1`, `modemst2`, `fsg`, `fsc`, `persist`, `asuskey*`).
> 3. Tested and verified on firmware **`WW-33.0820.0810.121`** (`ABL 0.0.024.0-9-WW-user`). Newer ABL builds may have changed or patched the OEM command flow.
> 4. Provided strictly for **educational/research purposes and unlocking your own device**. You assume full responsibility for any actions taken.

---

## 📋 Verified Device & Firmware Details

| Parameter | Verified Value |
| :--- | :--- |
| **Model** | **ASUS ROG Phone 7 (`AI2205`)**, WW variant |
| **SoC** | Qualcomm Snapdragon 8 Gen 2 (`SM8550` / `kalama` / `kailua`) |
| **Firmware** | **`WW-33.0820.0810.121`** (Android 13) |
| **Build String** | `WW-AI2205-33.0820.0810.121-REL-2303-M2.6.16.4.2-ASUS_1.1.95-Phone-user-20230414` |
| **Fingerprint** | `qssi-user-13-TKQ1.220928.001-33.0820.0810.121-0-release-keys` |
| **OTA Package** | `Asus_Rog_Phone_7_AI2205_33.0820.0810.121-1.1.95-2303_OTA.zip` (~5.24 GB) |
| **ABL Version** | `ABL VERSION : 0.0.024.0-9-WW-user` |
| **HWID** | `001ca0e100290000` (MSM HWID `0x1ca0e1`, `oem_id 0x0029`, `model_id 0x0000`) |
| **OEM PKHASH** | `e5bcf04e5ea0542ed7ecabd59b6f69be672757617f16687efc16c79a82e70da694d543adc33ea4595ec6d308e1fcacf4` |
| **Host Tooling** | Linux with `python3` + `fastboot` (`android-tools`) |

---

## ⚙️ How It Works (ABL Internals)

The UEFI `LinuxLoader` inside `abl.img` exposes the OEM commands `gen-random`, `auth-hash`, `auth-hash_2`, and `auth-hash_3`. This authorization check **does not use asymmetric signatures**:

1. **`fastboot oem gen-random`** — ABL generates a **32-character hex nonce**, stores it in RAM (`0x329d3a`), sets the "fresh nonce" flag (`0x329c9c = 1`), and prints `(bootloader) Random Num = <nonce>`.
2. **Hash computation** — ABL computes a 64-character ASCII hex digest (`MD5(nonce + salt)` followed by a custom 16-bit ARX post-mixer) into buffer `0x32a05c`.
3. **`fastboot flash asuskey2 <file>`** — In `CmdFlash`, the `asuskey2` handler copies the 64-byte payload directly into RAM buffer `0x32a09d` (`memset(0x32a09d, 0, 0x41); memcpy(0x32a09d, payload, 0x40)`).
4. **`fastboot oem auth-hash_2`** — Compares `memcmp(0x32a05c, 0x32a09d, 0x40)`. On a match, ABL sets `IsAuthorized = 1` (and `IsDebugUnlocked = 1`), permitting **`fastboot flashing unlock`**.

---

## 🚀 Quick Start

> [!TIP]
> You can either clone this repository or download the standalone release bundle from **[Releases (`v1.0.0`)](https://github.com/KoffikUwU/rog-phone-7-bootloader-unlock/releases/latest)**.

```bash
git clone https://github.com/KoffikUwU/rog-phone-7-bootloader-unlock.git
cd rog-phone-7-bootloader-unlock
```

Boot the phone into **Fastboot mode** (`adb reboot bootloader` or hold `Power + Vol-`).

### Option A — Automated Script (Recommended)
```bash
chmod +x unlock.sh asus_hash.py
./unlock.sh
```
Confirm unlock on the phone screen using **`Vol+` / `Power`**.

### Option B — Step-by-Step Manual Flow
```bash
# 0) Verify device is visible in Fastboot
fastboot devices

# 1) Request a fresh 32-hex nonce from ABL
fastboot oem gen-random
# Output: (bootloader) Random Num = <32 hex chars>

# 2) Calculate the 64-byte ASCII hash (key=1 -> salt "12345678" for auth-hash_2)
python3 asus_hash.py <32hex_nonce> 1 hash.bin
# Writes exactly 64 ASCII bytes (no trailing newline) to hash.bin

# 3) Load hash.bin into ABL RAM buffer (0x32a09d)
fastboot flash asuskey2 hash.bin

# 4) Validate authorization
fastboot oem auth-hash_2
# Expected: (bootloader) Authorized Result : PASS

# 5) Unlock bootloader (confirm on phone screen: Vol+ / Power)
fastboot flashing unlock
fastboot reboot
```

### Critical Details
- **Always use `auth-hash_2`**, NOT `auth-hash`: `oem auth-hash` invokes `random_num_generator` (`0x9f92c`) at the start and **regenerates the nonce**, invalidating your computed hash. `auth-hash_2` preserves the nonce generated by `oem gen-random` (requires flag `0x329c9c == 1`).
- **Salts:** `key_select = 1` uses `"12345678"` (`auth-hash_2`); `key_select = 2` uses `"28825252"` (`auth-hash_3`).
- **`hash.bin` must be exactly 64 bytes** (no `\n` at the end) and is valid for a single nonce only.

---

## 🛠️ Troubleshooting

| Fastboot Output | Cause & Fix |
| :--- | :--- |
| `fastboot oem gen-random, first` on `auth-hash_2` | Flag `0x329c9c == 0` (`gen-random` was skipped or `auth-hash` was run) → restart from Step 1 |
| `Authorized Result : FAIL` | Nonce expired/regenerated or wrong `key_select` → run `oem gen-random` again and compute with `key=1` |
| `FAILED (remote: ...)` on `flash asuskey2` | Phone not in fastboot or unexpected slot → check `fastboot getvar current-slot` |
| `Device is already unlocked` | Already unlocked — verify with `fastboot oem device-info` |

---

## 🔬 Technical Reference & Test Vectors

### Public Test Vector
Using the public nonce from ASUS Taiwan "Dungle Unlock" notes ([`docs/dungle_note.md`](docs/dungle_note.md)): `5c5c1001d2fb190a6a6d421fe924645b`

```bash
python3 asus_hash.py 5c5c1001d2fb190a6a6d421fe924645b 1
# -> ff3ed0b0abdc1957be3fa2b1b5a971ebb0157ebe6102e99c503cdb3d3e9b1167  (for auth-hash_2)

python3 asus_hash.py 5c5c1001d2fb190a6a6d421fe924645b 2
# -> 6978844c9e96d0a1dafc2fd1404b6d4899841c69a67e10c85fe173c7c5bf404a  (for auth-hash_3)
```

### "Calculate Hash" Algorithm
1. Compute `MD5(nonce_ascii32 + salt_ascii8).hexdigest()` → 32 ASCII hex bytes (`0x9f484`).
2. For each 16-byte half (offsets `0` and `16`), split into two 8-byte blocks of `4 × u16` (little-endian):
   - Apply **`mix1`** (`0x9f0c8`) to bytes `+0..7`,
   - Apply **`mix2`** (`0x9f154`) to bytes `+8..15`,
   - Write the 4 output `u16` words back in reverse pair order (`o3, o2, o1, o0`).
3. Hex-encode the resulting 32 bytes (`buf.hex()`) → **64 ASCII hex bytes** stored in `0x32a05c`.

### Key Offsets in `mod_07.bin` (PE32+ `LinuxLoader` from `abl.img`)

| File Offset | Symbol / Purpose |
| :--- | :--- |
| `0x9f92c` | `random_num_generator` — `MD5(UUID \|\| TimerStr)` → 32 hex chars in `0x329d3a` |
| `0x9f484` | `cmd_oem_gen_hash(key_select)` — `MD5(nonce + salt)` → 32 hex chars |
| `0x9f1e0` | Post-mixer (`mix1`/`mix2`) → 64 hex chars → `0x32a05c` |
| `0x9f0c8` / `0x9f154` | 16-bit ARX block mixers (`mix1` / `mix2`) |
| `0xa8a0c` | `gen_random` (`oem gen-random`) |
| `0xa8b9c` | `auth_hash` (`oem auth-hash` — regenerates nonce) |
| `0xa8fe0` | `auth_hash2` (`oem auth-hash_2` — preserves nonce, requires `[0x329c9c] == 1`) |
| `0xa93c4` | `auth_hash3` (`oem auth-hash_3`) |
| `0xa02a0` | `CmdFlash` — `asuskey2` branch → `memcpy(0x32a09d, payload, 0x40)` |
| `0x32a05c` / `0x32a09d` | Calculated hash buffer / `asuskey2` buffer (`memcmp(..., 0x40)`) |
| `0x329d3a` / `0x329c9c` | Active nonce buffer / "nonce fresh" flag |

---

## 🐧 What Next? Run Mainline Linux on Your ROG Phone 7!

Once your bootloader is unlocked, check out our companion port running **Mainline Linux 7.3.6 + Arch Linux ARM + KDE Plasma Mobile 6** (144 Hz AMOLED, Adreno 740, Wi-Fi 7, Bluetooth, 4G LTE, stereo speakers, sensors, and deep sleep):

👉 **[KoffikUwU/rog-phone-7-mainline-linux](https://github.com/KoffikUwU/rog-phone-7-mainline-linux)** (Arch ARM + Plasma Mobile 6 distro & `boot_a` shim)  
👉 **[KoffikUwU/linux-asus-ai2205](https://github.com/KoffikUwU/linux-asus-ai2205)** (Mainline Linux `7.3.6` kernel source tree & DTS)
