# Third-party components

This repository contains only our own configuration, ACPI sources, scripts and notes
(BSD-3-Clause, see `LICENSE`).
**No third-party driver, firmware or Apple file is redistributed here.**
`scripts/fetch_components.py` downloads each item below from its upstream release page, or from a file at a fixed tag or
commit (`HfsPlus.efi` and `AMFIAnchorInjector`), and verifies the SHA-256 recorded in `manifest/components.json`.

VoodooI2C is the exception: it is listed as a manual download and is not fetched or hash-checked by the script
(see `manifest/components.json`).

Licenses were read from each upstream repository on 2026-12-08. Check upstream for the current terms.

| Component | Version used | Upstream (GitHub) | License |
|---|---|---|---|
| OpenCore | 1.0.8 | acidanthera/OpenCorePkg | BSD-3-Clause |
| HfsPlus.efi | OcBinaryData `c2a98980d30e` | acidanthera/OcBinaryData | no license file; Apple proprietary driver |
| Lilu | 1.7.2 | acidanthera/Lilu | BSD-3-Clause |
| CpuTscSync | 1.1.2 | acidanthera/CpuTscSync | BSD-3-Clause |
| VirtualSMC, SMCProcessor, SMCBatteryManager | 1.3.8 | acidanthera/VirtualSMC | BSD-3-Clause |
| AMFIAnchor, AMFIAnchorInjector | 0.1.2 | b00t0x/AMFIAnchor | BSD-3-Clause |
| WhateverXe | 0.8.7 | b00t0x/WhateverXe | BSD-3-Clause |
| WhateverXe Graphics (installer) | 0.4.6 | b00t0x/WhateverXe-Graphics | not detected by GitHub; see upstream |
| AppleALC | 1.9.8 | acidanthera/AppleALC | BSD-3-Clause |
| SimpleHDA | 1.0.2 | laobamac/SimpleHDA | no LICENSE file at the repository root (see its `NOTICE.md` and `Licenses/`); bundles Apple binaries |
| TGLDmic (kext and HAL plug-in) | 0.5.0 | labrouss/TGLDmic | BSD-3-Clause; the Intel firmware it bundles has its own license (`firmware/LICENCE.Intel` upstream) |
| BrightnessKeys | 1.0.3 | acidanthera/BrightnessKeys | BSD-3-Clause |
| IntelBluetoothFirmware, IntelBTPatcher | 2.4.0 | OpenIntelWireless/IntelBluetoothFirmware | GPL-3.0 |
| BlueToolFixup | 2.7.2 | acidanthera/BrcmPatchRAM | GPL-2.0 |
| IntelMausi | 1.0.8 | acidanthera/IntelMausi | GPL-2.0 |
| itlwm | 2.3.0 | OpenIntelWireless/itlwm | GPL-2.0 |
| HeliPort | 1.5.0 | OpenIntelWireless/HeliPort | BSD-3-Clause |
| USBToolBox | 1.2.0 | USBToolBox/kext | no LICENSE file at the repository root |
| VoodooPS2Controller | 2.3.7 | acidanthera/VoodooPS2 | Apple Public Source License 2.0 |
| VoodooI2C, VoodooI2CHID | master CI build of commit `3e30404d` | VoodooI2C/VoodooI2C | GPL-3.0 |
| S0ixStandby, SSDT-DEEPIDLE.aml | 0.6.11 | labrouss/S0ixStandby | BSD-3-Clause |
| DeepIdleInputWake | 1.1.1 (asset of S0ixStandby v0.6.19) | labrouss/S0ixStandby | BSD-3-Clause |

## Material adapted from other projects

- `config/config.plist` started from `Docs/Sample.plist` of OpenCore 1.0.8 (acidanthera/OpenCorePkg, BSD-3-Clause).
- `acpi/experimental/SSDT-LIDWAKE.dsl` is adapted from `acpi/SSDT-LIDWAKE.dsl` of labrouss/S0ixStandby (BSD-3-Clause).
- `usb/UTBMap.kext/Contents/Info.plist` is a port map in the format used by USBToolBox; it contains no code.

## Not included on purpose

- Two "Remove non-monotonic time panic" kernel patches from xiananliu/g83-11gen-hackintosh-tahoe-efi were used
  during early bring-up and later disabled once CpuTscSync was added. They are not part of `config/config.plist`.
- The vendor ACPI tables (DSDT and others) of this laptop are not published. Dump your own from Linux
  (`/sys/firmware/acpi/tables`) if you want to follow the ACPI notes.
