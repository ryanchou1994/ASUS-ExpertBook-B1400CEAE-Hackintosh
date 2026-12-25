# 從零安裝

作者把 macOS 26 裝到 ASUS ExpertBook B1400CEAE 外接 USB SSD 的步驟整理。命令都取自本倉庫腳本開頭的用法說明；作者沒留下逐字指令的地方只寫做法。卡住時先查 [PITFALLS.zh-TW.md](PITFALLS.zh-TW.md)。

## 1. 準備

- 機型：ASUS ExpertBook B1400CEAE（Core i7-1165G7）。作者測試時的 BIOS 版本是 `B1400CEAEY.328`（2025-09-11）。
- 一顆外接 USB SSD：同一顆既當安裝碟、也裝 macOS。這份設定用 class-code 把內建 NVMe 與 SATA 藏起來，原本的系統不動。
- 這台只有一個 USB-C 孔，而且它是充電孔：外接碟請插 USB-A，不然等於拔掉充電器。
- 一台 Mac：作者用它做安裝碟（第 2 步）。
- 一台能跑 Python 3、有 `unzip` 的電腦：跑下載與組裝腳本。
- iasl（acpica-tools）：編譯 SSDT 用。作者的 Mac 不裝工具鏈，是在另一台 Linux 機的拋棄式容器裡裝來用。

## 2. 做安裝碟

- 作者在 Mac 上用蘋果的 `createinstallmedia` 做完整的離線安裝碟（macOS 26.7.3）。
- 一開始試的是復原映像，但復原映像安裝時要連網；作者當時接不了網路線，才改做離線碟。
- 外接 SSD 切成四塊：EFI（放 OpenCore）、一塊 2G 放裝好系統後要用的檔案、一塊 24G 放安裝程式、剩下的裝 macOS。避坑第 4 條建議外接碟上留兩套 OpenCore（主要／最小），作者把最小那套放在那塊 2G 的分割區。

> 作者當時的逐字指令沒有留下來（安裝程式怎麼下載、`createinstallmedia` 的完整命令列、切分割區用的工具），這裡不憑印象補。下載安裝程式與 `createinstallmedia` 的用法請看 Apple 官方說明〈Create a bootable installer for macOS〉：<https://support.apple.com/101578>。

## 3. BIOS 與開機順序

- 作者這台的安全開機（Secure Boot）原本就是關的；安裝過程沒有改其他 BIOS 選項。
- 要從外接碟開機：開機時按 Esc 叫出開機選單，選外接碟。
- 安裝過程會自動重開好幾次，開機順序要讓外接碟排第一，不然沒人按鍵就會開回原本的系統。作者是在原本的 Linux 下改開機順序，沒進 BIOS（做法見避坑第 3 條）。

## 4. 下載第三方元件

```
python3 scripts/fetch_components.py --out <download-dir> --include-post-install
```

- 每個檔從上游的發布頁或指定版本的原始檔下載，並比對 `manifest/components.json` 裡的 SHA-256；對不上的檔會改名成 `.mismatch`、算失敗。
- `--include-post-install` 會連裝好系統後才用的三個安裝檔一起抓（第 10 步用）。
- 觸控板驅動 VoodooI2C 列為 manual，要手動下載：正式版 2.9.1 不認這一代的 I2C 控制器，要到 VoodooI2C/VoodooI2C 的 Actions 頁下載 commit `3e30404d`（或更新）的建置檔並解壓，資料夾裡要有 `VoodooI2C.kext` 與 `VoodooI2CHID.kext`。要登入 GitHub，建置檔過一段時間會失效。
- 作者實機上那份建置的執行檔雜湊記在 `components.json` 的 `known_good_sha256`（從檔案本身看不出它是哪個 commit）；換成別的建置也可能能用，組裝腳本只提醒、不擋。較新的 master 建置 `1b660b65` 試過，觸控板實體按壓一樣不行。

## 5. 編譯 SSDT

- 用 iasl 把 `acpi/` 下的 6 份 `.dsl`（SSDT-AWAC、SSDT-BRTK、SSDT-EC-USBX、SSDT-PEPD、SSDT-PLUG、SSDT-PNLF）編成 `.aml`，放進同一個資料夾。
- `acpi/experimental/SSDT-LIDWAKE.dsl` 不要放進去：在這台上會把主機板時鐘改亂（狀態表已知問題 4）。
- 設定裡還有一份 `SSDT-DEEPIDLE.aml`，來自 S0ixStandby：下載腳本會抓、組裝腳本會放進去，不用自己編。

## 6. 產生自己的 SMBIOS

- 照 [config/SMBIOS.md](../config/SMBIOS.md)：機型選 `MacBookPro16,2`，用 OpenCore 發布檔裡的 `macserial` 或 GenSMBIOS 產生序號、主機板序號、UUID；ROM 一般用自己網卡的 MAC 位址。
- 填好真值的 `config.plist` 不要提交回倉庫或貼到網路上。

## 7. 組裝 EFI

```
python3 scripts/assemble_efi.py \
    --downloads <dir used with fetch_components.py --out> \
    --acpi <dir with your compiled SSDT-*.aml> \
    --voodooi2c <dir containing VoodooI2C.kext and VoodooI2CHID.kext> \
    --out <empty output dir> \
    [--serial S --mlb M --uuid U --rom 112233445566]
```

- 方括號那段換成第 6 步產生的值；不給的話之後要自己改組出來的 `EFI/OC/config.plist`。
- 腳本會把下載的檔解開、照清單放進 `EFI/`，複製設定、你的 SSDT 與 USB 埠對應表，最後檢查設定裡啟用的 ACPI 表、kext、UEFI 驅動是不是都在。
- 看到 `all tables, kexts and drivers referenced by config.plist are present`，表示設定裡啟用的 ACPI 表、kext 與 UEFI 驅動都在（不代表這包已經能開機）；有缺會列出缺哪幾項。SMBIOS 還是佔位值時也會提醒。
- 接著用 OpenCore 壓縮檔裡的 `Utilities/ocvalidate/ocvalidate` 檢查組出來的 `EFI/OC/config.plist`。

## 8. 安裝階段的設定

- 本倉庫的 `config/config.plist` 由作者日常使用的設定去識別而來（沒有拿去開機過；跟作者日常版逐位元比對過，見首頁已知限制），裡面已經開了顯示加速：WhateverXe、AMFIAnchor、AMFIAnchorInjector 三個 kext 啟用，boot-args 有 `-allow3d -disablegfxfirmware -igfxdvmt`，`csr-active-config` 是 `03080000`，內顯另加 `framebuffer-patch-enable` 與 `framebuffer-stolenmem` 兩個屬性。
- 避坑第 5 條：安裝環境沒有 Intel 顯示驅動也畫得出畫面，安裝階段不要開顯示加速。
- 作者安裝時用的是更早、元件較少的設定，上面這幾項當時都是關的，進桌面後才打開。拿本倉庫這份設定、只把這幾項關掉去安裝，沒有實際測過。
- 作者安裝當時那份設定裡，這幾項的值是：`Kernel → Add` 裡 WhateverXe、AMFIAnchor、AMFIAnchorInjector 三個 kext 的 `Enabled` 是 `false`；boot-args 沒有 `-allow3d -disablegfxfirmware -igfxdvmt`；`csr-active-config` 是 `00000000`；內顯（`DeviceProperties → Add` 的 `PciRoot(0x0)/Pci(0x2,0x0)`）沒有 `framebuffer-patch-enable`、`framebuffer-stolenmem` 這兩個屬性。要照作者的做法，就把組出來的 `EFI/OC/config.plist` 這幾項改成這樣再去安裝，進桌面後照第 10 節改回來。
- 安裝階段要上網的話，可以在 `itlwm.kext/Contents/Info.plist` 的 `WiFiConfig` 填自己的 Wi-Fi，或裝好後再用 HeliPort 連；填了帳密的那個檔不要提交。
- 這份設定檔另外三點，作者日常那份也是這樣：檔案開頭四行 `#WARNING` 是 OpenCore 範本留下的字樣，不影響載入；`Kernel → Emulate` 的 `Cpuid1Data`／`Cpuid1Mask` 把 CPU 識別碼偽裝成 Ice Lake（`0x0706E5`）；`Misc → Security` 的 `BlacklistAppleUpdate` 是 `true`。

## 9. 開機安裝

- 注意：組出來的設定已經開了顯示加速，作者安裝時用的是沒開的設定；直接用這份開安裝程式沒有實測過（見第 8 節）。
- 把組好的 `EFI` 資料夾放進外接 SSD 的 EFI 分割區，照第 3 步從外接碟開機。
- 安裝目的地選外接 SSD 上要裝 macOS 的那塊；內建碟被藏起來，清單上看不到。
- 想裝到內建碟的話：把內建碟藏起來的是 `DeviceProperties → Add` 裡的兩段 `class-code`，`PciRoot(0x0)/Pci(0x6,0x0)/Pci(0x0,0x0)` 對應內建 NVMe、`PciRoot(0x0)/Pci(0x17,0x0)` 對應 SATA（依 PCI 位址判斷）；拿掉對應的那段，內建碟才會出現在清單上。作者沒有這樣裝過，沒有測試；這會動到原本系統所在的碟，先備份。
- 安裝會自動重開好幾次，開機順序要讓外接碟排第一（避坑第 3 條）。
- 設定助理卡在「自動更新」那一頁：見避坑第 4 條。
- 開機選單第一次要在想預設的項目上按 Ctrl+Enter，之後才會 5 秒自動進 macOS（避坑第 14 條）。

## 10. 裝好系統之後

- 進桌面後先關自動更新（避坑第 4 條）。
- 顯示加速：安裝時若關掉了第 8 節那幾項，照避坑第 5 條的順序打開——先改 OpenCore、開機、裝 `WhateverXe-Graphics-0.4.6.pkg`（無簽章）、再重開。
- 內建麥克風：裝 `TGLDmic-0.5.0.pkg`，再到「聲音 → 輸入」手動選「Internal Microphone (TGLDmic)」。
- Wi-Fi：用 HeliPort（itlwm 的 Wi-Fi 選單程式）連線。
- 觸控板輕觸點按是 macOS 的設定項，預設關，要自己打開；右鍵是兩指點，不是按右下角（避坑第 6 條）。

## 11. 已知問題

見 [STATUS.zh-TW.md](STATUS.zh-TW.md)「已知問題」。
