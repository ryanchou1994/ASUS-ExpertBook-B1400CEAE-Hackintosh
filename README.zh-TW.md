# ASUS-ExpertBook-B1400CEAE-Hackintosh

> 本文為方便閱讀的中文版，以[英文版](README.md)為準。

讓 ASUS ExpertBook B1400CEAE（Core i7-1165G7／Iris Xe，Tiger Lake）開機進 macOS 26 Tahoe（作者用 26.7.3）的 OpenCore 設定與踩坑紀錄，給手上有這台筆電的人。本倉庫不收任何第三方驅動、韌體或 Apple 的檔案，只給下載清單、SHA-256 與下載腳本。

## 重點

| 你拿到什麼 | 依據 |
|---|---|
| 由作者日常使用的 OpenCore 1.0.8 設定去識別而來：四個序號類欄位換成官方範本的佔位值，拿掉兩條本來就停用的核心修補 | `config/config.plist`、`config/SMBIOS.md`、`docs/THIRD-PARTY.md` |
| 每個功能能不能用、靠哪個元件；沒列在表上的就是沒測過 | `docs/STATUS.zh-TW.md` |
| 25 條踩坑紀錄，多數照「症狀、原因、修法、怎麼確認」寫；有幾條只有現象與未解的結論 | `docs/PITFALLS.zh-TW.md` |
| 第三方元件清單 25 項，其中 24 項釘了 SHA-256，從上游的發布頁或指定版本的原始檔下載；組裝腳本會檢查設定裡啟用的 ACPI 表、kext 與 UEFI 驅動是否都在 | `manifest/components.json`、`scripts/` |
| 自寫 SSDT 原始檔 6 份；另有 1 份實驗用，在作者這台上會把主機板時鐘改亂，不要用 | `acpi/`、`acpi/experimental/` |

## 另一條路：虛擬機

如果你的電腦是 Windows、而且有 NVIDIA RTX 獨立顯卡，可以先看看在 Windows 裡開 macOS 虛擬機的 [Reims-Go](https://github.com/Nwflower/Reims-Go)，不必動開機方式。作者沒有實測過它，以下是 2026-12-25 讀它說明頁看到的：它自述仍在早期開發，測試集中在 NVIDIA RTX 顯卡與 macOS 26；AMD 顯卡與內建顯示卡「尚未驗證」，本機型只有 Intel 內建顯示卡，屬於這一類；它的常見問題寫明 macOS 授權只允許在 Apple 硬體上做虛擬化。支援範圍可能已經變了，以它的說明頁為準。

## 安裝

這份設定用 class-code 把內建 NVMe 與 SATA 藏起來，作者把 macOS 裝在外接 USB SSD，原本的系統不動。從零安裝的步驟見 [docs/INSTALL.zh-TW.md](docs/INSTALL.zh-TW.md)，順序是：做安裝碟 → BIOS 與開機順序 → 下載第三方元件 → 編譯 SSDT → 產生自己的 SMBIOS → 組裝 EFI → 開機安裝 → 裝好系統後再裝的幾個套件。

## 快速開始

組出一包 EFI 的步驟。在本倉庫根目錄執行，需要 Python 3、`unzip`、iasl，以及網路連線（下載元件）。

1. 下載第三方元件並比對 SHA-256（`--include-post-install` 會連裝好系統後才用的安裝檔一起抓）：

   ```
   python3 scripts/fetch_components.py --out <download-dir> --include-post-install
   ```

2. 觸控板驅動 VoodooI2C 要手動下載：正式版 2.9.1 不認這一代的 I2C 控制器，要到 VoodooI2C/VoodooI2C 的 Actions 頁下載 commit `3e30404d`（或更新）的建置檔並解壓。要登入 GitHub，建置檔過一段時間會失效。作者實機上那份建置的執行檔雜湊記在 `manifest/components.json` 的 `known_good_sha256`（從檔案本身看不出它是哪個 commit）；用別的建置，組裝腳本只提醒、不擋。
3. 用 iasl 把 `acpi/` 下的 6 份 `.dsl` 編成 `.aml`，放進同一個資料夾（`acpi/experimental/` 那份不要）。
4. 照 [config/SMBIOS.md](config/SMBIOS.md) 產生自己的序號、主機板序號、UUID 與 ROM。
5. 組裝（方括號那段換成第 4 步產生的值）：

   ```
   python3 scripts/assemble_efi.py \
       --downloads <dir used with fetch_components.py --out> \
       --acpi <dir with your compiled SSDT-*.aml> \
       --voodooi2c <dir containing VoodooI2C.kext and VoodooI2CHID.kext> \
       --out <empty output dir> \
       [--serial S --mlb M --uuid U --rom 112233445566]
   ```

   看到 `all tables, kexts and drivers referenced by config.plist are present`，表示設定裡啟用的 ACPI 表、kext 與 UEFI 驅動都在；不代表這包已經能開機。
6. 用 OpenCore 壓縮檔裡的 `Utilities/ocvalidate/ocvalidate` 檢查組出來的 `EFI/OC/config.plist`。填好自己的 SMBIOS、ocvalidate 也過了之前，這包不能拿去開機。要拿它裝系統的話還有一步：這份設定的顯示加速是開著的，作者安裝時是關的，先看 [docs/INSTALL.zh-TW.md](docs/INSTALL.zh-TW.md) 第 8 節。

## 文件導覽

| 想做什麼 | 看哪裡 |
|---|---|
| 從零裝起來 | [docs/INSTALL.zh-TW.md](docs/INSTALL.zh-TW.md) |
| 查某個功能能不能用 | [docs/STATUS.zh-TW.md](docs/STATUS.zh-TW.md) |
| 卡住了，查作者踩過的坑 | [docs/PITFALLS.zh-TW.md](docs/PITFALLS.zh-TW.md) |
| 產生自己的序號類欄位 | [config/SMBIOS.md](config/SMBIOS.md) |
| 查第三方元件的版本、來源與授權 | [docs/THIRD-PARTY.md](docs/THIRD-PARTY.md)（英文）、[manifest/components.json](manifest/components.json) |
| 印出一份設定的重點（兩份各印一次再比對）、在 Linux 讀 macOS 的當機紀錄、跑睡醒循環測試 | [tools/](tools/)（各檔開頭寫了用法） |

## 已知限制

- **觸控板壓到「喀」的實體按壓沒反應**：輕觸點按可用（要登入後）。換過較新的 VoodooI2C master 建置、也試過中斷模式，都一樣；原因未解。
- **螢幕暗著或睡著時，摸觸控板叫不醒**：要按鍵盤。螢幕暗著那種情況，剛開機、沒睡過也一樣，跟淺睡眠無關，原因未解（避坑第 19 條）。睡著時叫不醒，推論是 DeepIdleInputWake 沒認到這顆觸控板（裝置名 `ETPD` 不在它的自動偵測清單、外掛的觸控板欄位全是 0），沒有驗證（避坑第 23 條）。
- **醒著短按電源鍵不會睡**：系統有收到，但按下與放開幾乎同時送進來，被當成誤觸忽略。要睡請用選單或闔蓋。
- **開蓋不會醒**：要按電源鍵或鍵盤。`acpi/experimental/SSDT-LIDWAKE.dsl` 能讓開蓋叫醒，但在這台上會把主機板時鐘改亂，所以沒放進設定。
- **拔電闔蓋睡不久**：實測一次，滿電闔蓋入睡，每小時約掉 14〜18 %，約 5 個半到 6 個多小時就沒電。推測和沒進到最深的省電狀態（S0ix 0 %）有關，沒有驗證。要帶出門請關機，或插電睡。
- **定時喚醒約 15 % 沒寫進硬體**：都在 9 分鐘內被背景短醒補上、照樣準時醒。平常用不影響，做自動化睡醒測試要預期它。
- **不要加 `-s0ixd3` 開機參數**：淺睡眠驅動的說明建議加它，但在這台上一加，顯示卡每約 10 秒重啟一次。
- **觸控板驅動要用 CI 建置**：正式版 VoodooI2C 2.9.1 不認這一代晶片，截至 2026-12，支援只合進了 master、2.9.1 之後沒有新的正式版；CI 建置要登入 GitHub 才下載得到，過一段時間會失效。組裝腳本遇到不同的建置只提醒、不擋。
- **沒測過的項目**：耳機孔、有線網路；狀態表沒列的項目都沒測過。
- **公開版本身沒有拿去開機過，改做逐位元比對**：照本倉庫組出的整包（填入作者自己的序號），跟作者日常開機用的那包逐檔比過——設定只差兩條本來就停用的核心修補，3 份 SSDT 只差檔頭的 OEM ID 欄與校驗碼，Wi-Fi 驅動只差作者自己的 Wi-Fi 帳密，其餘檔案相同。

## 回報問題

歡迎開 issue。作者只有這一台機器，這份設定只在它上面測過；其他機型的問題幫不上忙。

## 授權

本倉庫自己的內容（設定、SSDT 原始檔、腳本、文件）採 BSD-3-Clause，見 [LICENSE](LICENSE)。第三方元件不收錄在本倉庫，各自的授權見 [docs/THIRD-PARTY.md](docs/THIRD-PARTY.md)。
