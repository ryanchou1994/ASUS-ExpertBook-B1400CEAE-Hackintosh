# Status table

Every cell comes from records of tests on the machine. An item not listed in the table = not tested.

## Test environment

| Item | Details |
|---|---|
| Model | ASUS ExpertBook B1400CEAE |
| Processor / iGPU | Intel Core i7-1165G7 (Tiger Lake) / Iris Xe |
| Memory | Onboard 16GB DDR4-3200 (single channel) |
| System | macOS 26.7.3 (Tahoe) |
| Boot program | OpenCore 1.0.8, SMBIOS MacBookPro16,2 |
| Install location | External USB SSD (the internal NVMe and SATA drives are hidden with `class-code`; the original system is left untouched) |
| Config version | `config/config.plist` (corresponds to the version in daily use on the machine) |

## Features

| Feature | Status | Relies on | Notes |
|---|---|---|---|
| Graphics acceleration (Metal) | Works | WhateverXe 0.8.7 + WhateverXe Graphics 0.4.6 + AMFIAnchor | DVMT pre-allocation is only 64MB; `-igfxdvmt` and two framebuffer properties are required |
| Built-in screen brightness (slider) | Works | Hand-written SSDT-PNLF (`_UID 19`) | |
| Brightness hotkeys | Works | BrightnessKeys + hand-written SSDT-BRTK | Fn has to be pressed; the indicator banner is a bit late |
| Trackpad: moving, tap-to-click, two-finger right-click | Works (polling mode) | VoodooI2C master build + VoodooI2CHID | Release 2.9.1 does not recognize this generation of chip |
| Trackpad: physical press (press until it clicks) | Does not work | — | See known issue 1 |
| Keyboard | Works | VoodooPS2Controller | |
| Speakers | Works | AppleALC 1.9.8 + SimpleHDA 1.0.2, `alcid=48` | macOS 26 no longer has AppleHDA; SimpleHDA is what brings it back |
| Built-in microphone | Works | TGLDmic 0.5.0 (kext + HAL plugin) | Has to be selected manually under Sound → Input |
| Headphone jack | Not tested | — | No headphones on hand |
| Wi-Fi | Works (measured upload 303 / download 275 Mbps) | itlwm 2.3.0 + HeliPort 1.5.0 | |
| Bluetooth | Works | IntelBluetoothFirmware 2.4.0 + IntelBTPatcher + BlueToolFixup 2.7.2 + two NVRAM keys | |
| Wired network | Not tested | IntelMausi 1.0.8 (already in the config) | Not tested with a cable connected |
| Battery display | Works | VirtualSMC + SMCBatteryManager | |
| USB high-speed ports | Works (both 5 and 10 Gbps were tested) | USBToolBox + a custom port map; CpuTscSync | Before the clock problem was fixed, disk reads failed over and over |
| Camera | Works (Photo Booth shows a picture) | Native UVC | |
| Streaming video | Partially verified | — | A trailer on tv.apple.com played in Safari with picture and sound; whether the trailer carries copyright protection was not checked |
| Boot menu | Works; enters macOS automatically after 5 seconds | OpenCore | Ctrl+Enter has to be pressed once in the menu first, to set the default item |

## Sleep

This firmware's S3 is itself broken (it also cannot wake under Linux), so this was switched to light sleep (Deep Idle).

| Item | Status | Notes |
|---|---|---|
| Falling asleep (the menu, `pmset sleepnow`, closing the lid) | Works | S0ixStandby 0.6.11 + SSDT-DEEPIDLE + hand-written SSDT-PEPD |
| Scheduled wake | Works | One whole night, 88 rounds, 10 minutes asleep each round: 88/88 woke on time, 0 crashes, the clock did not jump |
| Power-button wake | Works | |
| Keyboard wake | Works | DeepIdleInputWake 1.1.1 has to be added |
| Lid-open wake | Does not work | See known issue 4 |
| Trackpad wake | Does not work | See known issue 2 |
| Deepest power-saving state (S0ix) | Not reached (0 %) | |
| Power use of sleep on battery with the lid closed | Drains a lot | Measured once: fell asleep on a full charge with the lid closed, lost about 14–18 % per hour, and was empty after about 5 and a half to a little over 6 hours. See known issue 8 |

## Known issues

1. **The physical trackpad press does nothing.** Tap-to-click works (after login). A newer VoodooI2C master build was tried, and interrupt mode was tried; the result is the same either way. Will not fix.
2. **When the screen is dark or the laptop is asleep, touching the trackpad does not wake it.** Press a key. With the screen dark, this happens even right after boot with no sleep in between, so it is unrelated to light sleep; the cause is unresolved (pitfall 19). While asleep, the inference is that DeepIdleInputWake does not recognize this trackpad (its device name `ETPD` is not in the auto-detection list, and the plugin's trackpad fields are all 0); not verified (pitfall 23). Will not fix.
3. **A short press of the power button while awake does not put the laptop to sleep.** The system receives it, but press and release arrive almost at the same moment and are ignored as an accidental touch. Will not fix. To sleep, use the menu or close the lid.
4. **Opening the lid does not wake the laptop.** Press the power button or a key. `acpi/experimental/SSDT-LIDWAKE.dsl` can wake the laptop when the lid opens, but on this laptop it throws the motherboard clock off (off by a few minutes on every wake; it has been off by tens of hours), so it is not in the config.
5. **The headphone jack has not been tested.**
6. **About 15 % of scheduled wakes are not written to the hardware.** Every one of them was made up by a background short wake within 9 minutes, and the laptop still woke on time. No effect on use. Expect it in automated tests.
7. **Do not add the `-s0ixd3` boot argument.** On this laptop, once it is added, the GPU restarts about every 10 seconds.
8. **Sleep on battery with the lid closed does not last long.** Measured once: it fell asleep at 100 %, then the hourly background short wakes recorded the charge as 100 %, 100 %, 83 %, 65 %, 46 %, 27 %. The next scheduled short wake never showed up, and on reboot the system recorded one "failure during sleep" (the typical record of power being cut because the battery is empty). The later stretch (83 %→27 %) works out to about 18 % per hour, about the same as idle power use while awake. From falling asleep to the last record it is about 14 % per hour (the first two records still showed 100 %, which may be a retained value the system displays; not verified). Presumably related to not having reached the deepest power-saving state (S0ix 0 %); not verified. Shut it down before carrying it around, or let it sleep on AC power.

## Performance

Geekbench 6.7.0: single-core 1689 / multi-core 3744 (on AC power, package power about 12W, single-channel memory). The power cap is set by the firmware: about 15W on battery, about 12W while plugged in and charging.

## Other

- This laptop has only one USB-C port, and it is the charging port. The external drive has to be plugged into USB-A, otherwise that is the same as unplugging the charger.
