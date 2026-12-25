# Installing macOS 26 Tahoe on the ASUS ExpertBook B1400CEAE (Tiger Lake): pitfalls and fixes

> Compiled from the implementation notes of 2026-12. Each entry has "how it was found" and "how the fix was confirmed" attached.
> Entries accumulated in the order they happened: where an earlier entry says something was "not yet tested", the later result in the [status table](STATUS.md) and in the later entries is what counts.

## Machine and outcome overview

| Item | Details |
|---|---|
| Model | ASUS ExpertBook B1400CEAE |
| Processor / iGPU | Intel Core i7-1165G7 (Tiger Lake-LP) / Iris Xe (8086:9A49) |
| Memory | Onboard 16GB DDR4-3200 (single channel, plus one empty SO-DIMM slot) |
| Audio | Intel Smart Sound (8086:A0C8) + Realtek ALC256; the built-in microphone is a digital microphone (DMIC) |
| Wireless | Intel AX201 (Wi-Fi 8086:A0F0 / Bluetooth 8087:0026) |
| Trackpad | ELAN, I2C-HID (ACPI `\_SB.PC00.I2C1.ETPD`, controller 8086:A0E9, GPIO `INT34C5`) |
| System | macOS 26.7.3 (Tahoe, the last macOS release that supports Intel), OpenCore 1.0.8, SMBIOS MacBookPro16,2 |
| Install location | External USB SSD (the internal NVMe and SATA drives are hidden with `class-code`; the original Linux is left untouched) |

Whether each feature works, and what it relies on: see the [status table](STATUS.md).

## Pitfall list

Each entry is formatted as: **symptom → cause → fix → how it was confirmed**.

### 1. The first boot gets stuck: the whole DSDT fails to load

- Symptom: verbose shows `[\_SB_.PC00.XHCI.RHUB.HS10] Namespace lookup failure` and `[DSDT] table load failed`, and after that a lot of devices cannot be found.
- Cause: the OEM DSDT declares USB port `HS10` inside a conditional block, then references it unconditionally later. Linux and Windows tolerate this; macOS does not.
- Fix: an OpenCore `ACPI → Patch` changed that `Scope` to `If` (one byte) at the time. The config now contains the later, improved version; see entry 21.
- Known side effect: the boot log has one `ACPI Error: Method parse/execution failed [\] … AE_TYPE` every time. It does not affect use. It had not been cleared at the time; it was cleared later, in entry 21.

### 2. A few minutes after boot it stops, or the installer disk cannot be found (the prohibitory symbol appears): it was actually the clock going backwards

- Symptom: sometimes it stops in user space, sometimes USB disk-read errors retry endlessly, sometimes it freezes a few minutes after the Apple logo. A freeze on the graphical screen does not show an error.
- How it was found: back in Linux, the macOS panic record was decoded from `/sys/firmware/efi/efivars/AAPL,PanicInfo*` (a bitstream of 7 bits per character). The content is `assertion failed: now >= *pkt_enq_time`.
- Cause: the firmware leaves a TSC offset on CPU0, and the other cores are 0. Linux logs `[Firmware Bug]: TSC ADJUST: CPU0: … force to 0` at boot and fixes it itself. macOS does not.
- Fix: add acidanthera's CpuTscSync.
- Related: it had seemed that "this external enclosure just does not work in a high-speed port". After the clock was fixed, the high-speed ports work (both 5 Gbps and 10 Gbps were tested).

### 3. Installation reboots automatically several times; if nobody is watching, it boots back into the original system

- Installation is staged, and it reboots automatically at the end of each stage. If the boot order prefers the internal drive, with nobody pressing a key it returns to Linux, and the installation sits there waiting.
- How to tell (under Linux): the firmware variables `IASCurrentInstallPhase` and `efi-boot-device` point at `com.apple.installer\boot.efi` = still in the middle of installation.
- Fix: under Linux, `efibootmgr -o` puts the external drive first. There is no need to enter the BIOS.

### 4. Setup Assistant stuck on the "Automatic Updates" page

- Symptom: after pressing "Continue" it spins for more than 15 minutes. The system is actually alive (ping gets a reply).
- Workaround: force power off, boot with an OpenCore config that **does not load the Wi-Fi driver**, finish Setup Assistant offline, then boot back into the config that has the network. The cause was not found.
- Suggestion: keep two OpenCore setups on the external drive (main / minimal). The minimal one got the install out of trouble twice on the night of the installation.
- The first thing after reaching the desktop is to turn automatic updates off: `softwareupdate --schedule off`, then set the four keys `AutomaticCheckEnabled`, `AutomaticDownload`, `AutomaticallyInstallMacOSUpdates` and `CriticalUpdateInstall` of `/Library/Preferences/com.apple.SoftwareUpdate` to false (the author left `ConfigDataInstall` at true).

### 5. Graphics acceleration: follow the order in the WhateverXe instructions

- The order is: first change OpenCore (enable WhateverXe / AMFIAnchor / AMFIAnchorInjector, `csr-active-config=03080000`, boot-args `-allow3d -disablegfxfirmware`) → boot → install the Graphics pkg → reboot again.
- This laptop's DVMT pre-allocation is only 64MB: also add `-igfxdvmt` and the two properties `framebuffer-patch-enable` / `framebuffer-stolenmem`.
- The install environment itself can draw a picture even with no Intel graphics driver, so do not turn it on during installation.
- This laptop did not hit "the built-in screen goes black when the driver takes over", so `-wex-tgl-edp-keep` is not needed.
- Check: `system_profiler SPDisplaysDataType` changes from "No Kext Loaded / VRAM 7 MB" to "Intel Iris Xe Graphics / 1536 MB / Metal".

### 6. The trackpad does nothing at all: release VoodooI2C does not recognize this generation of chip

- How it was found: `kextstat` shows only `VoodooI2CServices`; the main driver is not loaded at all. Comparing Info.plist: release 2.9.1 (2024-11) does not have the `0xA0E8` series in its PCI match table, and VoodooGPIO does not recognize `INT34C5` either.
- Cause: support for Tiger Lake / Alder Lake / Raptor Lake was merged into master only in 2026-10 (#586), and no new release has come out since.
- Fix: use a CI build artifact from upstream master. The OpenCore config does not need to change (the plugin layout is the same).
- Tap-to-click is a macOS setting (`com.apple.AppleMultitouchTrackpad Clicking`), off by default. Right-click is a two-finger tap, not a press at the bottom-right corner.

### 7. No sound from the speakers: macOS 26 no longer has AppleHDA

- Symptom: AppleALC is loaded and `alc-layout-id` is set, but the system has no audio device at all.
- Cause: Tahoe's `/System/Library/Extensions/` has no `AppleHDA.kext`, so AppleALC has nothing to patch.
- Fix: add SimpleHDA (it brings the old AppleHDA back), in the order Lilu → AppleALC → SimpleHDA, and `DisableLinkeditJettison` is required.
- License note: SimpleHDA contains Apple proprietary binaries and **must not be included in the repository**. Only the download location may be written down.
- ALC256 has 33 configurations. On this laptop the speakers produce sound with `alcid=48`. The headphone jack has not been checked yet.

### 8. Built-in microphone: the digital microphone does not go through the audio chip

- Fix: TGLDmic (place the kext after AppleALC, boot-args `-tgldmic`, then install its HAL plugin pkg).
- Three checks: `ioreg -l -w0 -c TGLDmic` shows `BootResult = "OK FW_READY"`; record 2 seconds with the included `tgldmic-probe` and look at the volume values; after the pkg is installed, "Internal Microphone (TGLDmic)" appears, and it has to be selected manually under Sound → Input.

### 9. The brightness slider: the SSDT-PNLF shipped with OpenCore cannot be used as it is

- Cause: the sample hardcodes the GPU path `\_SB.PCI0.GFX0`. On this laptop it is `\_SB.PC00.GFX0`.
- Fix: hand-write an SSDT that contains only a `PNLF` device, and use 19 for `_UID` (WhateverXe source `kern_backlight_profile.hpp` selects its brightness profile when `uid==19`).

### 10. The brightness hotkeys do nothing: the notification is blocked by a variable macOS never fills in

- How it was found: decompiling the DSDT. EC events `_Q0E` / `_Q0F` call `BRTN(0x87/0x86)`, but `BRTN` notifies the display device only when `(DIDX & 0x0F0F) == 0x0400`. `DIDX` is filled only when the OS calls the GPU's `_DOD`, and macOS does not call it. `ioreg` showing `DD1F@1f` (`_ADR` still at the default) corroborates this.
- Fix: OpenCore renames `_Q0E` / `_Q0F` to `XQ0E` / `XQ0F`, and a hand-written SSDT-BRTK directly does `Notify (\_SB.PC00.GFX0.DD1F, 0x87/0x86)` under macOS. BrightnessKeys already falls back to listening to `DD1F` when it cannot find an LCD-type panel.
- AsusSMC was not used: the last version is from 2020, it requires patching the DSDT yourself, and there are no compatibility reports for recent macOS versions.

### 11. Bluetooth turns itself off after it is turned on: two NVRAM keys were missing

- Symptom: all three drivers load. The system can see the controller, but `Address: NULL`, and `bluetoothd` retries every second.
- Fix: under `NVRAM → Add → 7C436110-…`, add `bluetoothExternalDongleFailed=00` and `bluetoothInternalControllerInfo=` followed by fourteen `00`s (`Delete` must list them too).

### 12. Once it sleeps it cannot wake: this firmware's S3 is itself broken

- Symptom: after macOS idle auto-sleep it cannot be woken. After reboot the log says `Failure during sleep: 0x1F : EFI/Bootrom Failure after last point of entry to sleep`.
- How it was confirmed this is not macOS's fault: back in Linux, `rtcwake -m mem` was used to test them separately. `s2idle` woke normally at 30 seconds. `deep` (S3) could not be woken by the alarm or by the power button. The firmware FADT indicates Low Power S0 Idle. This is a Modern Standby machine; S3 is declared as well, but only nominally.
- Temporary measure at the time: `pmset -a sleep 0 disablesleep 1 standby 0` (later switched to light sleep; see entry 13).

### 13. Switched to light sleep (Deep Idle): three hurdles

- Method: S0ixStandby (`SSDT-DEEPIDLE` plus the kext).
- Hurdle 1, the kext does not load: the OEM `\_SB.PEPD` (`_CID PNP0D80`) `_STA` returns 0x0F only on Windows 10 and later. Under macOS the device is hidden, and the kext has nothing to match. Rename PEPD's `_STA` to `XSTA`, and a hand-written SSDT-PEPD makes it return 0x0F under macOS.
- Hurdle 2, **do not add `-s0ixd3`**: its documentation suggests adding this argument (put PCI devices that have no driver into D3). On this laptop, once it is added, the GPU restarts about every 10 seconds starting at 48 seconds after boot (`/Library/Logs/DiagnosticReports/Kernel_…gpuRestart`). Results of testing them separately: making only PEPD visible, 0 entries; then loading the kext, 0 entries; the restarts appear only after this argument is added.
- Hurdle 3, confirm it really sleeps: `pmset -g log` should show `Entering Sleep state` and `Wake from Deep Idle`, and the kext's `s0ix-status.sh` should show `Asleep (TSC)` not 0.
- Tested (on AC power, sitting at the login screen): 5 manual sleeps plus scheduled wakes (three of 75 seconds, two of 285 seconds) and 1 idle auto-sleep. All woke on time. After waking, graphics acceleration and Bluetooth were normal, and there were no new GPU restart records.
- Not yet achieved: `S0ix (SLP_S0) 0 %`. It did not enter the deepest power-saving state (blockers listed by the kext: wired network, SATA, wireless network). Power use while asleep was not measured.
- Not yet tested: power-button wake, lid close / lid open, on battery, while someone is logged in, long sleep on the order of hours.

### 14. The boot menu does not count down by itself

- Cause (OpenCore source): when it cannot find a default boot entry, it sets `Timeout` to zero. The number of seconds in `config.plist` is not wrong.
- Fix: in the menu, press Ctrl+Enter on the item that should be the default (`AllowSetDefault` is required), and let OpenCore record it itself. Tested afterwards, it then counts down automatically.

### 15. This laptop has only one USB-C port, and it is also the charging port

- Plugging the external drive into the fastest port (10 Gbps) is the same as unplugging the charger. Plug it into USB-A (5 Gbps) instead. The speed is still far above USB 2.0.

### 16. The battery drops quickly while sitting at the login screen

- Observed: with nobody logged in, `audiomxd` is at about 75% CPU and `configd` at about 46%, and package power is around 11W (normal idle is about 3.8W). `audiomxd` keeps reporting `audioaccessoryd died` / `No user logged in`. After `audiomxd` is paused, `configd` goes quiet too.
- It does not happen on every boot: the boot that stayed on AC power the whole time and never switched power source did not have it at all. On the boot that was spinning, the first message appeared at the moment the charger was plugged in and the power source switched back and forth.
- Presumably: a power-source switch while sitting at the login screen triggers it into a retry loop. Whether it happens when someone is logged in, and which component causes it, have not been verified yet.

### 17. The processor power cap

- Package power at full load: about 15W on battery, about 12W while plugged in and charging, with no short-term spike. Under Linux the firmware limits read as 12W long-term / 25W short-term, and the cooling, as measured, can sustain about 22–25W.
- Interpretation: the cap is set by the firmware, not macOS failing to set it.
- Geekbench 6.7.0 (about 12W on AC power, single-channel memory): single-core 1689, multi-core 3744.

### 18. "Shutdown is very slow" is actually the boot menu waiting for someone

- Every shutdown leaves a `shutdown_stall_….shutdownStall`. It looks as if some program is holding shutdown up. That is a record of "if shutdown takes more than 2 seconds, automatically sample for 1 second" (spindump format; `spindump -i` can turn it into text). It does not mean the stall was long.
- Measured: from the reboot command to the next kernel boot, about 43 seconds (including 5 seconds of menu countdown). It had seemed to stall for a minute and a half. It was actually the menu not counting down, waiting for someone to press a key (entry 14).

### 19. When the screen is dark, the trackpad does not wake the screen (corrected on 2026-12-04: it is not "broken after wake")

- Observed: while the screen is dark, moving on the trackpad, the system receives no events (`HIDIdleTime` does not return to zero) and the screen does not light. After a key lights the screen, the trackpad is normal immediately. It is the same right after boot, having never slept. It is unrelated to light sleep.
- What went wrong: the several tests on 2026-12-03 were all done while the screen was dark, and it was mistaken for "after one sleep the trackpad is broken on wake, and only a reboot restores it". Interrupt mode and polling mode were also tested once each to rule that out. When testing an input device, light the screen with the keyboard first and then touch the trackpad. Only then can you tell "the device is dead" from "it cannot wake the screen".
- A separate problem: a physical press click (press until it clicks) does not work. Tap-to-click works (not on the login screen; only after login). Tested on 2026-12-06: on the login screen (it has not yet read the user's "Force Click" setting) the press also does nothing → the setting is not swallowing the click. Switching to VoodooI2C master `1b660b65` (including the VoodooI2CHID "turn on button reporting" update) still has no effect. Switching to interrupt mode also has no effect. The trackpad descriptor contains `Primary Button Element`. Unresolved; listed as a known limitation.

### 20. Opening the lid does not wake it: the lid device needs `_PRW`

- Cause: opening and closing the lid is an event from the laptop's controller chip (EC) (`EC0._Q80` → `Notify (LID, 0x80)`). The lid device `\_SB.PC00.LPCB.EC0.LID` has no `_PRW`. macOS only arms wake lines that have `_PRW`, so during light sleep only the power button can wake it.
- Did not work: S0ixStandby's `-s0ixecwake` boot argument (opening the lid still does not wake it; the reference project had the same result on an HP 840 G8).
- Did work: add `_PRW` to LID, pointing at the EC's wake line (`EC0._GPE` = 0x6E), adapted from S0ixStandby's `SSDT-LIDWAKE`. Tested: opening the lid wakes it, logged as `due to LID/HID Activity`, `GPE 0x6e (EC)`.
- Upstream warning: on AC power, every EC event may wake the machine. On one HP, the GPU locked up the next time it slept.
- **Confirmed on 2026-12-05: after this was added on this laptop, the motherboard clock gets thrown off. It is not put into the daily config** (see entry 22).

### 21. The `AE_TYPE` left by the HS10 patch: fill the space with 20 `LNot`s

- To avoid the load error of "HS10 declared inside a module-level If", the original patch changed `Scope (HS10)` to `If (HS10)`. The side effect is that every boot has to "evaluate" a device object, which reports `AE_TYPE`.
- Replace the 22-byte path with 20 `LNot`s (`92`) plus `0A 00`: the length is unchanged, the result is always false, the contents are still skipped, and the error is gone. The disassembly is `If (!!!!…!0x00)`.

### 22. The lid-wake patch throws the motherboard clock off
- Observed (the two boots with entry 20's `SSDT-LIDWAKE` added): on every wake the system time is off by about 6 minutes, one time fast and one time slow. It was also fast by a full 79 hours, and slow by 16 hours (this also happened while awake). The scheduled wake set before sleep was also often not written to the hardware, and it slept 47–63 minutes before some other event woke it. "Woken by RTC/Alarm after only 10 seconds of sleep" also appeared only on this kind of boot.
- macOS cannot correct it back by itself: timed receives the correct time but decides it is "not in the trusted range" and drops it (`does not match current clamp, discarding`). It takes a manual `sudo sntp -sS time.apple.com`. And if the clock jumps backwards on wake, the kernel counts that stretch of sleep as 0 seconds and does not set it back (`defaulting sleep time to zero`), so backwards jumps are silently swallowed, and the number of backwards jumps you observe is lower than the real number.
- How it was confirmed: ① the correct time from the sample timed dropped is still printed in the system log (Apple epoch seconds + 978307200 = Unix seconds); subtract the log timestamp from it and that is the time error on each wake. ② the CPU timer (TSC) cycle count that S0ixStandby records on every wake = the actual sleep length, which does not depend on the clock chip; compare it with the sleep length computed from the clock chip. On boots with `SSDT-LIDWAKE` removed: the difference between the two stays at 8–14 seconds (= the act of falling asleep itself). Across 138 rounds over two nights, there was not a single jump.
- What changed it was not found: drivers on the macOS side whose source can be read were all ruled out (S0ixStandby touches the clock chip only for `s0ixtrace` / `-s0ixacnortc`; VirtualSMC reads `CLKT` and only reads, it does not write). Presumably the firmware touches it while handling EC events during sleep. The conclusion only goes as far as "trouble when it is added, fine when it is removed" (two boots against two boots). The mechanism is not verified.

### 23. Keyboard wake needs a separate `DeepIdleInputWake`
- During light sleep macOS masks all ordinary interrupts. Pressing the PS/2 keyboard or the I2C trackpad cannot wake it; only the power button is left. S0ixStandby's add-on kext `DeepIdleInputWake` (a release attachment of the same project) turns the keyboard interrupt back on before sleep. Tested: pressing the space bar woke it. After it was added, stability across 88 sleep/wake rounds over a whole night was unchanged.
- Trackpad wake did not succeed: its auto-detection looks for device names such as `TPD0` / `TPAD` / `TPL0`. This laptop's trackpad is named `ETPD`, and the plugin's trackpad fields are all 0 (inferred: it was not recognized). Polling mode has no use for an interrupt either. Not tried: interrupt mode plus `diwtpdev=ETPD`.

### 24. A short press of the power button while awake does not sleep
- The system does receive it (loginwindow has a log), but "press → release" is only 0.0004–0.02 seconds apart, below its accidental-touch threshold of 0.35 seconds, and it is ignored as an accidental touch (`released in:… less than the default:0.350000, IGNORING`). Holding it longer does the same: press and release are delivered at the same time. While the screen is locked, the power button is ignored entirely.
- Tried and it did not work: writing a `com.apple.loginwindow PowerButton` dictionary in the user settings (`debounce 0`) — the system did not pick it up. Not tried: a system-level setting, finding the real key name, changing the way ACPI sends the power button.

### 25. A scheduled wake is occasionally not written to the hardware
- On about 15 % of sleeps, the kernel schedules the next wake (`PMRD: next alarm`) but the clock driver does not write it to the hardware (there is no `RTC: Alarm` line). Under the normal config, a USB (XDCI) background short wake always comes within 9 minutes, it is written when the machine goes back to sleep, and it still wakes on time. It does not affect use, but automated tests should expect it.

## Tools and methods along the way

- **Compiling SSDTs:** no toolchain is installed on the Mac. Instead, `acpica-tools` was installed in a throwaway container on another Linux machine and `iasl` was used there.
- **Getting the OEM ACPI tables:** on this version of macOS, `ioreg` cannot read `ACPI Tables`. Go back to Linux and copy them from `/sys/firmware/acpi/tables`.
- **Every config change:** edit a temporary copy with a small script → diff key by key → `ocvalidate` → back up the old file on the external drive first → swap it in → read the hash back.
- **A pitfall when sending commands remotely:** under zsh, sending an ssh command with `eval $S '…'` splits the quotes, and the rest of the command runs on the local machine. Use an array: `"${S[@]}" '…'`.
- **On this version of macOS, when the developer tools are not installed:** `strings`, `git` and `/usr/bin/python3` trigger an install dialog. Do not use them there.
- **After ssh into macOS, do not type `log` directly:** zsh has a builtin named `log` that shadows `/usr/bin/log` (it reports `too many arguments`). Use `/bin/sh` for scripts, or write the full path.
- **Telling whether the system received the input:** read `HIDIdleTime` from `ioreg -c IOHIDSystem` every second. Zero means there was input. powerd's `UserIsActive` assertion message names the device (`service:… product:…`).
- **The temporary directory gets wiped:** after the computer you work from (not this laptop) reboots, its temporary area is completely empty. Tools and config copies have to be kept somewhere that does not get wiped.
- **Reading sleep/wake tests:** each round, take the events "after this round's start" from `pmset -g log`. Two traps: ① the end of the file has a large assertion summary, and new events are inserted before it, so taking "after a line number" gets a blank (a false pass). ② after the clock has run fast and then been corrected, the log still contains events dated in the future. Add an upper bound of "now + 60 seconds", or every round is misread as an early wake.
- **Rebooting remotely:** `sudo -n shutdown` asks for a password (even if the same connection just ran `sudo -v`). Use `sudo -S`. A background job set from remote to run `pmset sleepnow` after 90 seconds never started (the cause was not investigated). This was changed to timing on the controlling computer and then sending the command.
- **Telling from remote whether it is asleep:** while asleep, Wi-Fi goes off with it. No ping reply = asleep. Network wake (magic packet) cannot wake this laptop.

## Third-party components used, and their sources

The full list of licenses and download locations is in [THIRD-PARTY.md](THIRD-PARTY.md) and `manifest/components.json`. This repository does not include any third-party driver file.

| Component | Version | Source | Notes |
|---|---|---|---|
| OpenCore | 1.0.8 | acidanthera/OpenCorePkg | |
| Lilu / VirtualSMC / AppleALC / CpuTscSync / BrightnessKeys | 1.7.2 / 1.3.8 / 1.9.8 / 1.1.2 / 1.0.3 | acidanthera | |
| WhateverXe / WhateverXe Graphics / AMFIAnchor | 0.8.7 / 0.4.6 / 0.1.2 | b00t0x | Graphics pkg is unsigned |
| VoodooI2C | master build (commit 3e30404d) | VoodooI2C/VoodooI2C CI | Release 2.9.1 does not support this generation |
| SimpleHDA | 1.0.2 | laobamac/SimpleHDA | Contains Apple proprietary binaries; do not include |
| TGLDmic | 0.5.0 | labrouss/TGLDmic | BSD-3-Clause + Intel firmware license |
| IntelBluetoothFirmware / IntelBTPatcher | 2.4.0 | OpenIntelWireless | |
| BlueToolFixup | 2.7.2 | acidanthera/BrcmPatchRAM | |
| itlwm / HeliPort | 2.3.0 / 1.5.0 | OpenIntelWireless | |
| S0ixStandby | 0.6.11 (prerelease) | labrouss/S0ixStandby | For light sleep (enabled starting 2026-12-03); SSDT-LIDWAKE was also adapted from this project |
| DeepIdleInputWake | 1.1.1 | labrouss/S0ixStandby release v0.6.19 attachment | Keyboard wake (enabled starting 2026-12-06, entry 23) |
| Two kernel patches (non-monotonic time panic) | — | taken from xiananliu/g83-11gen-hackintosh-tahoe-efi | Borrowed at the start, and disabled after CpuTscSync was added. After they were disabled, that kind of panic did not appear again across 138 sleep/wake rounds over two nights. This repository's config does not contain these two |
