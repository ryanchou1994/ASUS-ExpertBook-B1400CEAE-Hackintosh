# Installing from scratch

A write-up of the steps the author used to install macOS 26 onto an external USB SSD on the ASUS ExpertBook B1400CEAE. Every command is taken from the usage notes at the top of the scripts in this repository. Where the author left no verbatim command, only the method is written. If you get stuck, check [PITFALLS.md](PITFALLS.md) first.

## 1. Preparation

- Model: ASUS ExpertBook B1400CEAE (Core i7-1165G7). The BIOS version when the author tested was `B1400CEAEY.328` (2025-09-11).
- One external USB SSD. The same drive is both the installer disk and the disk macOS is installed on. This config hides the internal NVMe and SATA drives with `class-code`, and leaves the original system untouched.
- This laptop has only one USB-C port, and it is the charging port: plug the external drive into USB-A, otherwise that is the same as unplugging the charger.
- A Mac: the author used it to make the installer disk (step 2).
- A computer that can run Python 3 and that has `unzip`: to run the download and assembly scripts.
- iasl (acpica-tools): for compiling the SSDTs. The author keeps the Mac free of toolchains and ran iasl in a throwaway container on a separate Linux machine instead.

## 2. Making the installer disk

- On the Mac, the author used Apple's `createinstallmedia` to make a full offline installer disk (macOS 26.7.3).
- A recovery image was tried first, but installing from a recovery image needs a network connection. The author could not connect a network cable at the time, and only then switched to an offline disk.
- The external SSD is split into four partitions: EFI (holds OpenCore), a 2 GB partition for files needed after the system is installed, a 24 GB partition for the installer, and the rest for macOS. Pitfall 4 suggests keeping two OpenCore setups on the external drive (main / minimal). The author put the minimal one on that 2 GB partition.

> The author's verbatim commands from then were not kept (how the installer was downloaded, the full `createinstallmedia` command line, and the tool used to partition). They are not filled in from memory here. For downloading the installer and for how to use `createinstallmedia`, see Apple's official article "Create a bootable installer for macOS": <https://support.apple.com/101578>.

## 3. BIOS and boot order

- Secure Boot on the author's laptop was already off. No other BIOS options were changed during installation.
- To boot from the external drive: press Esc at boot to open the boot menu, and select the external drive.
- Installation reboots automatically several times. The boot order has to put the external drive first; otherwise, with nobody pressing a key, it boots back into the original system. The author changed the boot order from the original Linux system, without entering the BIOS (the method is in pitfall 3).

## 4. Downloading third-party components

```
python3 scripts/fetch_components.py --out <download-dir> --include-post-install
```

- Each file is downloaded from an upstream release page, or from the raw file at the specified version, and checked against the SHA-256 in `manifest/components.json`. A file that does not match is renamed to `.mismatch` and counts as a failure.
- `--include-post-install` also fetches the three installers that are used only after the system is installed (used in step 10).
- The trackpad driver VoodooI2C is listed as manual and has to be downloaded by hand: release 2.9.1 does not recognize this generation of I2C controller. From the Actions page of VoodooI2C/VoodooI2C, download the build artifact of commit `3e30404d` (or newer) and unzip it. The folder has to contain `VoodooI2C.kext` and `VoodooI2CHID.kext`. A GitHub login is required, and build artifacts expire after a while.
- The hashes of the executables from the build on the author's machine are recorded in `known_good_sha256` of `components.json` (the files themselves do not show which commit they came from). Another build might also work; the assembly script only warns and does not block. A newer master build, `1b660b65`, was tried, and the physical trackpad press still does not work.

## 5. Compiling the SSDTs

- Use iasl to compile the 6 `.dsl` files under `acpi/` (SSDT-AWAC, SSDT-BRTK, SSDT-EC-USBX, SSDT-PEPD, SSDT-PLUG, SSDT-PNLF) to `.aml`, and put them in one folder.
- Do not put `acpi/experimental/SSDT-LIDWAKE.dsl` in: on this laptop it throws the motherboard clock off (status table, known issue 4).
- The config also contains an `SSDT-DEEPIDLE.aml`, from S0ixStandby. The download script fetches it and the assembly script puts it in. You do not compile it yourself.

## 6. Generating your own SMBIOS

- Follow [config/SMBIOS.md](../config/SMBIOS.md): choose the model `MacBookPro16,2`, and use `macserial` from the OpenCore release archive, or GenSMBIOS, to generate the serial number, the board serial and the UUID. For the ROM, generally use the MAC address of your own network card.
- Do not commit a `config.plist` with the real values filled in back to the repository, and do not post it online.

## 7. Assembling the EFI

```
python3 scripts/assemble_efi.py \
    --downloads <dir used with fetch_components.py --out> \
    --acpi <dir with your compiled SSDT-*.aml> \
    --voodooi2c <dir containing VoodooI2C.kext and VoodooI2CHID.kext> \
    --out <empty output dir> \
    [--serial S --mlb M --uuid U --rom 112233445566]
```

- Replace the bracketed part with the values from step 6. If you leave them out, you later have to edit the assembled `EFI/OC/config.plist` yourself.
- The script unpacks the downloaded files and places them in `EFI/` according to the list, copies the config, your SSDTs and the USB port map, and at the end checks that the ACPI tables, kexts and UEFI drivers enabled in the config are all present.
- Seeing `all tables, kexts and drivers referenced by config.plist are present` means the ACPI tables, kexts and UEFI drivers enabled in the config are all present (it does not mean this bundle can already boot). If any are missing, it lists which ones. It also warns when the SMBIOS values are still placeholders.
- Then check the assembled `EFI/OC/config.plist` with `Utilities/ocvalidate/ocvalidate` from the OpenCore archive.

## 8. Settings for the install stage

- This repository's `config/config.plist` comes from de-identifying the config the author uses daily (it has not been booted; it was compared byte by byte with the author's daily copy; see Known limitations in the README). Graphics acceleration is already turned on in it: the three kexts WhateverXe, AMFIAnchor and AMFIAnchorInjector are enabled, the boot-args include `-allow3d -disablegfxfirmware -igfxdvmt`, `csr-active-config` is `03080000`, and the iGPU has two further properties, `framebuffer-patch-enable` and `framebuffer-stolenmem`.
- Pitfall 5: the install environment can draw a picture even with no Intel graphics driver, so do not turn graphics acceleration on during installation.
- What the author used when installing was an earlier config with fewer components. The items above were all off at the time, and were turned on only after reaching the desktop. Taking this repository's config and installing with only those items turned off has not actually been tested.
- In the config the author installed with, those items had these values: under `Kernel → Add`, `Enabled` was `false` for the three kexts WhateverXe, AMFIAnchor and AMFIAnchorInjector; the boot-args did not contain `-allow3d -disablegfxfirmware -igfxdvmt`; `csr-active-config` was `00000000`; and the iGPU (`PciRoot(0x0)/Pci(0x2,0x0)` under `DeviceProperties → Add`) did not have the two properties `framebuffer-patch-enable` and `framebuffer-stolenmem`. To follow what the author did, set these items this way in the assembled `EFI/OC/config.plist` before installing, and change them back as in section 10 once you reach the desktop.
- If the install stage needs a network connection, you can fill your own Wi-Fi into `WiFiConfig` in `itlwm.kext/Contents/Info.plist`, or connect with HeliPort after installation. Do not commit the file once it has the account and password filled in.
- Three more things about this config file, all the same in the author's daily copy: the four `#WARNING` lines at the top are left over from the OpenCore sample and do not affect loading; `Cpuid1Data` / `Cpuid1Mask` under `Kernel → Emulate` spoof the CPU ID as Ice Lake (`0x0706E5`); and `BlacklistAppleUpdate` under `Misc → Security` is `true`.

## 9. Booting and installing

- Note: the assembled config already has graphics acceleration on. The config the author used when installing did not. Booting the installer directly with this one has not been tested on the machine (see section 8).
- Put the assembled `EFI` folder on the EFI partition of the external SSD, and boot from the external drive as in step 3.
- For the install destination, choose the part of the external SSD that macOS is to be installed on. The internal drives are hidden and do not appear in the list.
- If you want to install to the internal drive: what hides the internal drives is the two `class-code` entries under `DeviceProperties → Add`. `PciRoot(0x0)/Pci(0x6,0x0)/Pci(0x0,0x0)` corresponds to the internal NVMe drive and `PciRoot(0x0)/Pci(0x17,0x0)` to SATA (judged from the PCI addresses). Remove the matching entry and the internal drive appears in the list. The author has not installed this way and it is untested; it touches the drive your original system is on, so back up first.
- Installation reboots automatically several times. The boot order has to put the external drive first (pitfall 3).
- If Setup Assistant gets stuck on the "Automatic Updates" page: see pitfall 4.
- The first time, at the boot menu, press Ctrl+Enter on the item you want as the default. Only after that does it enter macOS automatically after 5 seconds (pitfall 14).

## 10. After the system is installed

- Once at the desktop, turn automatic updates off first (pitfall 4).
- Graphics acceleration: if the items in section 8 were turned off for installation, turn them on in the order in pitfall 5 — change OpenCore first, boot, install `WhateverXe-Graphics-0.4.6.pkg` (unsigned), then reboot.
- Built-in microphone: install `TGLDmic-0.5.0.pkg`, then under Sound → Input manually select "Internal Microphone (TGLDmic)".
- Wi-Fi: connect with HeliPort (itlwm's Wi-Fi menu program).
- Trackpad tap-to-click is a macOS setting. It is off by default and you have to turn it on yourself. Right-click is a two-finger tap, not a press at the bottom-right corner (pitfall 6).

## 11. Known issues

See [STATUS.md](STATUS.md), "Known issues".
