**ENG** | [RU](README.ru.md)

# ASUS ROG Phone 7 (AI2205) — Bootloader Unlock without ASUS Key

Offline unlock method for `fastboot flashing unlock` on the ROG Phone 7 (`AI2205`) using the built-in ABL OEM flow (`oem gen-random` -> local hash -> `flash asuskey2` -> `oem auth-hash_2`). Reverse-engineered from stock `abl.img` (Ghidra) and verified on hardware.

Unlocking wipes user data (standard factory reset). Tested on `WW-33.0820.0810.121` — newer ABL builds may behave differently. For research and unlocking your own device; use at your own risk.

Standalone scripts and checksums are also in [Releases](https://github.com/KoffikUwU/rog-phone-7-bootloader-unlock/releases/latest).

## Tested device & firmware

| | |
|---|---|
| Device | ASUS ROG Phone 7 (`AI2205`, WW) |
| SoC | Qualcomm Snapdragon 8 Gen 2 (`SM8550` / `kalama` / `kailua`) |
| Firmware | `WW-33.0820.0810.121` (Android 13) |
| Build | `WW-AI2205-33.0820.0810.121-REL-2303-M2.6.16.4.2-ASUS_1.1.95-Phone-user-20230414` |
| Fingerprint | `qssi-user-13-TKQ1.220928.001-33.0820.0810.121-0-release-keys` |
| OTA | `Asus_Rog_Phone_7_AI2205_33.0820.0810.121-1.1.95-2303_OTA.zip` (~5.24 GB) |
| ABL | `ABL VERSION : 0.0.024.0-9-WW-user` |
| HWID | `001ca0e100290000` (MSM HWID `0x1ca0e1`, `oem_id 0x0029`, `model_id 0x0000`) |
| OEM PKHASH | `e5bcf04e5ea0542ed7ecabd59b6f69be672757617f16687efc16c79a82e70da694d543adc33ea4595ec6d308e1fcacf4` |
| Host | Linux with `python3` and `fastboot` (`android-tools`) |

## How ABL checks it

`LinuxLoader` in `abl.img` implements `oem gen-random`, `auth-hash`, `auth-hash_2`, and `auth-hash_3`. No asymmetric signature is checked:

1. `fastboot oem gen-random` generates a 32-char hex nonce, writes it to RAM (`0x329d3a`), sets flag `0x329c9c = 1`, and prints `(bootloader) Random Num = <nonce>`.
2. ABL calculates a 64-char hex digest (`MD5(nonce + salt)` + 16-bit ARX post-mixer) into `0x32a05c`.
3. `fastboot flash asuskey2 <file>` hits a dedicated branch in `CmdFlash` that copies 64 bytes of payload into `0x32a09d` (`memset(0x32a09d, 0, 0x41); memcpy(0x32a09d, payload, 0x40)`).
4. `fastboot oem auth-hash_2` runs `memcmp(0x32a05c, 0x32a09d, 0x40)`. If equal, `IsAuthorized = 1` (and `IsDebugUnlocked = 1`), unlocking `fastboot flashing unlock`.

## Usage

Boot the phone into fastboot (`adb reboot bootloader` or `Power + Vol-`).

Automated script:

```bash
git clone https://github.com/KoffikUwU/rog-phone-7-bootloader-unlock.git
cd rog-phone-7-bootloader-unlock
./unlock.sh
```

Or manually:

```bash
fastboot devices

# 1. Get nonce
fastboot oem gen-random
# (bootloader) Random Num = <32 hex chars>

# 2. Compute 64-byte ASCII hash (key=1 -> salt "12345678", for auth-hash_2)
python3 asus_hash.py <32hex> 1 hash.bin

# 3. Write hash into ABL RAM buffer (0x32a09d)
fastboot flash asuskey2 hash.bin

# 4. Authorize
fastboot oem auth-hash_2
# (bootloader) Authorized Result : PASS

# 5. Unlock (confirm on screen with Vol+ / Power)
fastboot flashing unlock
fastboot reboot
```

Notes:
- Use `auth-hash_2`, **not** `auth-hash`. `auth-hash` calls `random_num_generator` (`0x9f92c`) right at the start and overwrites the nonce before comparing. `auth-hash_2` keeps the nonce from `gen-random` (requires `0x329c9c == 1`).
- Salts: `key=1` -> `12345678` (`auth-hash_2`); `key=2` -> `28825252` (`auth-hash_3`).
- `hash.bin` must be exactly 64 ASCII bytes with no trailing newline. One nonce = one hash.

### Common errors

| Output | Meaning |
|---|---|
| `fastboot oem gen-random, first` on `auth-hash_2` | Flag `0x329c9c == 0` (`gen-random` skipped or `auth-hash` ran) -> start over from step 1 |
| `Authorized Result : FAIL` | Stale/regenerated nonce or wrong key -> run `gen-random` again and recompute with `key=1` |
| `FAILED (remote: ...)` on `flash asuskey2` | Not in fastboot or wrong slot -> check `fastboot getvar current-slot` |
| `Device is already unlocked` | Already unlocked (`fastboot oem device-info`) |

## Test vector

Public nonce from ASUS Taiwan "Dungle Unlock" notes ([docs/dungle_note.md](docs/dungle_note.md)): `5c5c1001d2fb190a6a6d421fe924645b`.

```
python3 asus_hash.py 5c5c1001d2fb190a6a6d421fe924645b 1
-> ff3ed0b0abdc1957be3fa2b1b5a971ebb0157ebe6102e99c503cdb3d3e9b1167  (auth-hash_2)

python3 asus_hash.py 5c5c1001d2fb190a6a6d421fe924645b 2
-> 6978844c9e96d0a1dafc2fd1404b6d4899841c69a67e10c85fe173c7c5bf404a  (auth-hash_3)
```

## Hash algorithm & ABL offsets

Input: 32 ASCII hex nonce; `key_select` 1 -> `12345678`, 2 -> `28825252`.

1. `MD5(nonce_ascii32 + salt_ascii8).hexdigest()` -> 32 ASCII hex bytes (`0x9f484`).
2. For each 16-byte half (`base = 0, 16`), treat bytes `+0..7` and `+8..15` as `4 x u16` little-endian:
   - `mix1` (`0x9f0c8`) on `+0..7`: `t0=d+a; t1=t0+b; t2=d+c; t3=c+b; q=ror16(t0,14)+6; r=ror16(t1,7)+7; s=ror16(t3,15); p=ror16(t2,12)` -> `(r^q, r^s, p^s, r^q^p)`
   - `mix2` (`0x9f154`) on `+8..15`: `t0=d+a; t2=d+c; t3=c+b; w=b+t0+9; y=bswap16(t3)+2; p13=ror16(t2,13)+3; A=ror16(t0,10)+3` -> `(A^w, w^y, p13^y, A^p13)`
   - Write back in reversed pair order (`o3, o2, o1, o0`).
3. `buf.hex()` -> 64 ASCII hex bytes -> `0x32a05c`.

File offsets in `mod_07.bin` (PE32+ `LinuxLoader` from `abl.img`):

| Offset | Function / buffer |
|---|---|
| `0x9f92c` | `random_num_generator` — `MD5(UUID \|\| TimerStr)` -> 32 hex in `0x329d3a` |
| `0x9f484` | `cmd_oem_gen_hash(key_select)` — MD5+salt -> hex32 |
| `0x9f1e0` | post-mix (`mix1`/`mix2`) -> 64 hex -> `0x32a05c` |
| `0x9f0c8` / `0x9f154` | 16-bit ARX mixers |
| `0xa8a0c` | `gen_random` (`oem gen-random`) |
| `0xa8b9c` | `auth_hash` (`oem auth-hash`, regenerates nonce) |
| `0xa8fe0` | `auth_hash2` (`oem auth-hash_2`, keeps nonce, checks `[0x329c9c]==1`) |
| `0xa93c4` | `auth_hash3` (`oem auth-hash_3`) |
| `0xa02a0` | `CmdFlash` — `asuskey2` branch -> `memcpy(0x32a09d, payload, 0x40)` |
| `0x32a05c` / `0x32a09d` | calculated hash / `asuskey2` buffer (`memcmp(..., 0x40)`) |
| `0x329d3a` / `0x329c9c` | nonce buffer / fresh-nonce flag |

## Related

- [rog-phone-7-mainline-linux](https://github.com/KoffikUwU/rog-phone-7-mainline-linux) — Arch Linux ARM + KDE Plasma Mobile 6 port for ROG Phone 7
- [linux-asus-ai2205](https://github.com/KoffikUwU/linux-asus-ai2205) — Mainline Linux `7.3.6` kernel tree & DTS for ROG Phone 7
