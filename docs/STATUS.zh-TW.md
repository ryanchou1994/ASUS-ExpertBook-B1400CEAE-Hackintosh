# 狀態表（草稿）

每一格都來自實機測試紀錄；沒列在表上的項目＝沒測過。

## 測試環境

| 項目 | 內容 |
|---|---|
| 機型 | ASUS ExpertBook B1400CEAE |
| 處理器／內顯 | Intel Core i7-1165G7（Tiger Lake）／Iris Xe |
| 記憶體 | 板載 16GB DDR4-3200（單通道） |
| 系統 | macOS 26.7.3（Tahoe） |
| 開機程式 | OpenCore 1.0.8，SMBIOS MacBookPro16,2 |
| 安裝位置 | 外接 USB SSD（內建 NVMe 與 SATA 用 `class-code` 藏起來，原本的系統不動） |
| 設定版本 | `config/config.plist`（對應實機日常使用的版本） |

## 各功能

| 功能 | 狀態 | 靠什麼 | 備註 |
|---|---|---|---|
| 顯示加速（Metal） | 可用 | WhateverXe 0.8.7＋WhateverXe Graphics 0.4.6＋AMFIAnchor | DVMT 預留只有 64MB，要加 `-igfxdvmt` 與兩個 framebuffer 屬性 |
| 內建螢幕亮度（滑桿） | 可用 | 自寫 SSDT-PNLF（`_UID 19`） | |
| 亮度快捷鍵 | 可用 | BrightnessKeys＋自寫 SSDT-BRTK | 要按 Fn；提示橫幅慢半拍 |
| 觸控板：滑動、輕觸點按、兩指右鍵 | 可用（輪詢模式） | VoodooI2C master 建置＋VoodooI2CHID | 正式版 2.9.1 不認這一代晶片 |
| 觸控板：實體按壓（壓到「喀」） | 不能用 | — | 見已知問題 1 |
| 鍵盤 | 可用 | VoodooPS2Controller | |
| 喇叭 | 可用 | AppleALC 1.9.8＋SimpleHDA 1.0.2，`alcid=48` | macOS 26 已經沒有 AppleHDA，要靠 SimpleHDA 帶回來 |
| 內建麥克風 | 可用 | TGLDmic 0.5.0（kext＋HAL 外掛） | 要到「聲音 → 輸入」手動選 |
| 耳機孔 | 未測 | — | 手邊沒有耳機 |
| Wi-Fi | 可用（實測上行 303／下行 275 Mbps） | itlwm 2.3.0＋HeliPort 1.5.0 | |
| 藍牙 | 可用 | IntelBluetoothFirmware 2.4.0＋IntelBTPatcher＋BlueToolFixup 2.7.2＋兩個 NVRAM 鍵 | |
| 有線網路 | 未測 | IntelMausi 1.0.8（已放進設定） | 沒有接線測過 |
| 電池顯示 | 可用 | VirtualSMC＋SMCBatteryManager | |
| USB 高速孔 | 可用（5 與 10 Gbps 都實測過） | USBToolBox＋自己的埠對應表；CpuTscSync | 修好時脈問題前會反覆讀碟失敗 |
| 鏡頭 | 可用（Photo Booth 有畫面） | 原生 UVC | |
| 串流影片 | 部分驗證 | — | Safari 播 tv.apple.com 預告片有聲有畫；預告片是否帶版權保護沒有查證 |
| 開機選單 | 可用，5 秒後自動進 macOS | OpenCore | 要先在選單按一次 Ctrl+Enter 設預設項 |

## 睡眠

這台韌體的 S3 本身是壞的（在 Linux 下也醒不來），所以改走淺睡眠（Deep Idle）。

| 項目 | 狀態 | 備註 |
|---|---|---|
| 入睡（選單、`pmset sleepnow`、闔蓋） | 可用 | S0ixStandby 0.6.11＋SSDT-DEEPIDLE＋自寫 SSDT-PEPD |
| 定時喚醒 | 可用 | 整晚 88 輪、每輪睡 10 分鐘：88／88 準時醒、0 當機、時鐘沒有跳動 |
| 電源鍵叫醒 | 可用 | |
| 鍵盤叫醒 | 可用 | 要加 DeepIdleInputWake 1.1.1 |
| 開蓋叫醒 | 不能用 | 見已知問題 4 |
| 觸控板叫醒 | 不能用 | 見已知問題 2 |
| 最深省電狀態（S0ix） | 沒進到（0 %） | |
| 拔電睡一晚的耗電 | 待測 | |

## 已知問題

1. **觸控板實體按壓沒反應**。輕觸點按可用（登入後）。換過較新的 VoodooI2C master 建置、換過中斷模式，都一樣。不修。
2. **螢幕暗著或睡著時，摸觸控板叫不醒**，要按鍵盤。DeepIdleInputWake 沒認到這顆觸控板（推測是裝置名 `ETPD` 不在它的自動偵測清單，沒有驗證）。不修。
3. **醒著時短按電源鍵不會睡**。系統有收到，但按下與放開幾乎同時送進來，被當成誤觸忽略。不修；要睡請用選單或闔蓋。
4. **開蓋不會醒**，要按電源鍵或鍵盤。`acpi/experimental/SSDT-LIDWAKE.dsl` 可以讓開蓋叫醒，但在這台上會讓主機板時鐘被改亂（每次睡醒差幾分鐘，出現過差幾十小時），所以不放進設定。
5. **耳機孔沒測過**。
6. **定時喚醒約 15 % 沒寫進硬體**，都在 9 分鐘內被背景短醒補上、照樣準時醒。不影響使用，做自動化測試要預期它。
7. **不要加 `-s0ixd3` 開機參數**。在這台上一加，顯示卡每約 10 秒重啟一次。

## 效能

Geekbench 6.7.0：單核 1689／多核 3744（插電、封裝功率約 12W、單通道記憶體）。功率上限是韌體在調：用電池約 15W、插電充電中約 12W。

## 其他

- 這台只有一個 USB-C 孔，而且它是充電孔。外接碟要插 USB-A，不然等於拔掉充電器。
