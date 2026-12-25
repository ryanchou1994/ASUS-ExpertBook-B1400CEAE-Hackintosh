# ASUS-ExpertBook-B1400CEAE-Hackintosh

[繁體中文](README.zh-TW.md)

OpenCore configuration and troubleshooting notes for running macOS 26 Tahoe (the author uses 26.7.3) on the ASUS ExpertBook B1400CEAE (Core i7-1165G7 / Iris Xe, Tiger Lake), for people who own this laptop. This repository contains no third-party driver, firmware or Apple file; it provides a download list, SHA-256 hashes and a download script instead.

## Highlights

| What you get | Where |
|---|---|
| A de-identified copy of the author's daily OpenCore 1.0.8 configuration: the four SMBIOS identity fields are reset to the placeholders from OpenCore's sample, and two kernel patches that were already disabled are removed | `config/config.plist`, `config/SMBIOS.md`, `docs/THIRD-PARTY.md` |
| A status table of what works and which component it relies on; anything not listed was not tested | `docs/STATUS.md` |
| 25 troubleshooting entries, most written as symptom, cause, fix and how it was confirmed; a few only record the symptom and an unresolved conclusion | `docs/PITFALLS.md` |
| A list of 25 third-party components, 24 of them pinned by SHA-256 and downloaded from upstream release pages or from files at a fixed tag or commit; the assembly script checks that every ACPI table, kext and UEFI driver enabled in the config is present | `manifest/components.json`, `scripts/` |
| Six hand-written SSDT sources, plus one experimental SSDT that throws the motherboard clock off on the author's laptop and should not be used | `acpi/`, `acpi/experimental/` |

## An alternative: a virtual machine

If your computer runs Windows and has an NVIDIA RTX discrete GPU, you may want to look at [Reims-Go](https://github.com/Nwflower/Reims-Go) first: it runs macOS in a virtual machine inside Windows, so the boot setup stays as it is. The author has not tried it; the following is what its README said on 2026-12-25. It describes itself as in early development, with testing focused on NVIDIA RTX GPUs and macOS 26. AMD GPUs and integrated graphics are "not yet verified", and this laptop has only Intel integrated graphics, so it falls into that group. Its FAQ states that the macOS license permits virtualization only on Apple hardware. The supported range may have changed since; check its README.

## Installation

The configuration hides the internal NVMe and SATA drives with `class-code`; the author installed macOS on an external USB SSD and left the original system untouched. Step-by-step instructions are in [docs/INSTALL.md](docs/INSTALL.md). The order is: create the installer → BIOS and boot order → download third-party components → compile the SSDTs → generate your own SMBIOS → assemble the EFI → boot and install → packages to install after macOS is up.

## Quick Start

Steps to assemble an EFI folder. Run them from the repository root; you need Python 3, `unzip`, iasl and a network connection to download the components.

1. Download the third-party components and verify their SHA-256 (`--include-post-install` also fetches the installers used after macOS is installed):

   ```
   python3 scripts/fetch_components.py --out <download-dir> --include-post-install
   ```

2. Download the VoodooI2C trackpad driver by hand: release 2.9.1 does not match the I2C controllers of this generation, so get the build artifact of commit `3e30404d` (or newer) from the Actions tab of VoodooI2C/VoodooI2C and unzip it. This requires a GitHub login, and artifacts expire. The SHA-256 of the executables in the build on the author's laptop is recorded under `known_good_sha256` in `manifest/components.json` (the files themselves do not show which commit they came from); with a different build the assembly script only warns.
3. Compile the six `.dsl` files in `acpi/` to `.aml` with iasl and put them in one folder (leave out the one in `acpi/experimental/`).
4. Generate your own serial number, board serial, UUID and ROM as described in [config/SMBIOS.md](config/SMBIOS.md).
5. Assemble (replace the bracketed part with the values from step 4):

   ```
   python3 scripts/assemble_efi.py \
       --downloads <dir used with fetch_components.py --out> \
       --acpi <dir with your compiled SSDT-*.aml> \
       --voodooi2c <dir containing VoodooI2C.kext and VoodooI2CHID.kext> \
       --out <empty output dir> \
       [--serial S --mlb M --uuid U --rom 112233445566]
   ```

   `all tables, kexts and drivers referenced by config.plist are present` means every ACPI table, kext and UEFI driver enabled in the config is in place; it does not mean the folder will boot.
6. Check the assembled `EFI/OC/config.plist` with `Utilities/ocvalidate/ocvalidate` from the OpenCore archive. Do not boot from this folder until your own SMBIOS values are filled in and ocvalidate passes. If you are going to install macOS with it, there is one more step: graphics acceleration is on in this config and was off when the author installed; read section 8 of [docs/INSTALL.md](docs/INSTALL.md) first.

## Documentation

| If you want to | Read |
|---|---|
| Install from scratch | [docs/INSTALL.md](docs/INSTALL.md) |
| Check whether a feature works | [docs/STATUS.md](docs/STATUS.md) |
| Look up a problem the author already ran into | [docs/PITFALLS.md](docs/PITFALLS.md) |
| Generate your own SMBIOS identity fields | [config/SMBIOS.md](config/SMBIOS.md) |
| Check versions, sources and licenses of third-party components | [docs/THIRD-PARTY.md](docs/THIRD-PARTY.md) (English), [manifest/components.json](manifest/components.json) |
| Print the key settings of a config (run it on two configs and diff the output), decode macOS panic logs from Linux, run sleep/wake test loops | [tools/](tools/) (usage at the top of each file, in Chinese) |

## Known limitations

- **Pressing the trackpad down until it clicks does nothing.** Tap-to-click works (after login). A newer VoodooI2C master build and interrupt mode behave the same; the cause is unresolved.
- **Touching the trackpad does not wake the laptop when the screen is dark or the laptop is asleep**; press a key instead. With the screen dark, this happens even right after boot with no sleep in between, so it is unrelated to light sleep; the cause is unresolved (pitfall 19). While asleep, the inference is that DeepIdleInputWake does not recognize this trackpad (its device name `ETPD` is not in the auto-detection list, and the plugin's trackpad fields are all 0); not verified (pitfall 23).
- **A short press of the power button while awake does not put the laptop to sleep.** The system receives it, but press and release arrive almost at the same moment and are ignored as an accidental touch. Use the menu or close the lid.
- **Opening the lid does not wake the laptop**; press the power button or a key. `acpi/experimental/SSDT-LIDWAKE.dsl` enables lid wake, but on this laptop it throws the motherboard clock off, so it is not in the config.
- **Sleeping on battery with the lid closed does not last long.** Measured once: from a full charge it lost about 14–18 % per hour and was empty after roughly 5.5 to a little over 6 hours. Probably related to never reaching the deepest power state (S0ix 0 %); not verified. Shut it down before carrying it around, or let it sleep on AC power.
- **About 15 % of scheduled wake alarms are not written to the hardware.** In the author's tests a background short wake made up for it within 9 minutes every time, so the laptop still woke on time. No effect in normal use; expect it in automated sleep/wake tests.
- **Do not add the `-s0ixd3` boot argument.** The light-sleep driver's documentation suggests it, but on this laptop the GPU then restarts about every 10 seconds.
- **The trackpad driver has to be a CI build.** VoodooI2C release 2.9.1 does not support this generation; as of 2026-12, support exists only on master and there has been no release after 2.9.1. CI builds require a GitHub login and expire. The assembly script only warns about a different build.
- **Not tested:** headphone jack, wired Ethernet; anything not listed in the status table.
- **The public build itself has not been booted; it was compared byte by byte instead.** A folder assembled from this repository (with the author's own SMBIOS values filled in) was compared file by file with the one the author boots every day: the config differs only by two kernel patches that were already disabled, three SSDTs differ only in the header OEM ID and checksum, and the Wi-Fi driver differs only by the author's own Wi-Fi credentials; all other files are identical.

## Issues

Issues are welcome. The author has only this one laptop, and this configuration was tested on it alone; questions about other models are beyond what the author can help with.

## License

This repository's own content (configuration, SSDT sources, scripts, documents) is licensed under BSD-3-Clause; see [LICENSE](LICENSE). Third-party components are not included in this repository; see [docs/THIRD-PARTY.md](docs/THIRD-PARTY.md) for their licenses.
