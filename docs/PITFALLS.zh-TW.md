# ASUS ExpertBook B1400CEAE（Tiger Lake）裝 macOS 26 Tahoe：踩坑與修法

> 2026-12 實作紀錄整理而成，逐條附「怎麼發現的」與「怎麼確認修好」。
> 條目按發生順序累積：前面條目裡寫「還沒測」的項目，後來的結果以 [狀態表](STATUS.zh-TW.md) 與後面的條目為準。

## 機器與結果一覽

| 項目 | 內容 |
|---|---|
| 機型 | ASUS ExpertBook B1400CEAE |
| 處理器／內顯 | Intel Core i7-1165G7（Tiger Lake-LP）／Iris Xe（8086:9A49） |
| 記憶體 | 板載 16GB DDR4-3200（單通道，另有一個空的 SO-DIMM 槽） |
| 音效 | Intel Smart Sound（8086:A0C8）＋Realtek ALC256；內建麥克風是數位麥克風（DMIC） |
| 無線 | Intel AX201（Wi-Fi 8086:A0F0／藍牙 8087:0026） |
| 觸控板 | ELAN，I2C-HID（ACPI `\_SB.PC00.I2C1.ETPD`，控制器 8086:A0E9，GPIO `INT34C5`） |
| 系統 | macOS 26.7.3（Tahoe，最後一版支援 Intel 的 macOS），OpenCore 1.0.8，SMBIOS MacBookPro16,2 |
| 安裝位置 | 外接 USB SSD（內建 NVMe 與 SATA 用 `class-code` 藏起來，原本的 Linux 不動） |

各功能能不能用、靠什麼：見 [狀態表](STATUS.zh-TW.md)。

## 踩坑清單

每條格式：**症狀 → 原因 → 修法 → 怎麼確認**。

### 1. 第一次開機就卡住：DSDT 整份載入失敗

- 症狀：verbose 出現 `[\_SB_.PC00.XHCI.RHUB.HS10] Namespace lookup failure`、`[DSDT] table load failed`，之後一堆裝置找不到。
- 原因：原廠 DSDT 把 USB 埠 `HS10` 宣告在條件區塊裡，後面卻無條件引用。Linux／Windows 容忍，macOS 不容忍。
- 修法：OpenCore `ACPI → Patch` 當時把那個 `Scope` 改成 `If`（一個位元組）。現在設定裡放的是後來改良的版本，見第 21 條。
- 已知後遺症：開機紀錄每次有一筆 `ACPI Error: Method parse/execution failed [\] … AE_TYPE`，不影響使用。當時還沒清掉，後來在第 21 條清掉了。

### 2. 開機幾分鐘後停住、或找不到安裝碟（畫面出現禁止符號）：其實是時脈倒退

- 症狀：有時停在使用者層、有時 USB 讀碟錯誤無限重試、有時進到蘋果標誌後幾分鐘凍住。圖形畫面下當機不會顯示錯誤。
- 怎麼發現：回 Linux 從 `/sys/firmware/efi/efivars/AAPL,PanicInfo*` 解出 macOS 的當機紀錄（7 bit 一個字元的位元流），內容是 `assertion failed: now >= *pkt_enq_time`。
- 原因：韌體把 CPU0 的 TSC 偏移留著、其他核心是 0。Linux 開機時會記 `[Firmware Bug]: TSC ADJUST: CPU0: … force to 0` 並自己修，macOS 不修。
- 修法：加 acidanthera 的 CpuTscSync。
- 連帶：先前以為「這顆外接盒插高速孔就是不行」，修好時脈後高速孔正常（5 Gbps 與 10 Gbps 都實測過）。

### 3. 安裝過程會自動重開好幾次，不看著就會開回原本的系統

- 安裝分階段，每階段結束自動重開。開機順序若是內建碟優先，沒人按鍵就回到 Linux，安裝停在那裡等。
- 判斷方法（Linux 下）：韌體變數 `IASCurrentInstallPhase`、`efi-boot-device` 指向 `com.apple.installer\boot.efi` ＝還在安裝中途。
- 修法：Linux 下 `efibootmgr -o` 把外接碟排第一，不必進 BIOS。

### 4. 設定助理卡在「自動更新」那一頁

- 症狀：按「繼續」後轉圈超過 15 分鐘，系統其實活著（ping 有回）。
- 解法：強制關機，改用一套**不載入 Wi-Fi 驅動**的 OpenCore 設定開機，離線走完設定助理，再開回有網路的那套。原因沒查明。
- 建議：外接碟上留兩套 OpenCore（主要／最小），最小那套在安裝當晚救了兩次。
- 進桌面後第一件事關自動更新：`softwareupdate --schedule off`，再把 `/Library/Preferences/com.apple.SoftwareUpdate` 的 `AutomaticCheckEnabled`、`AutomaticDownload`、`AutomaticallyInstallMacOSUpdates`、`CriticalUpdateInstall` 四個鍵設成 false（作者把 `ConfigDataInstall` 留著 true）。

### 5. 顯示加速：照 WhateverXe 說明的順序做

- 順序是：先改 OpenCore（啟用 WhateverXe／AMFIAnchor／AMFIAnchorInjector、`csr-active-config=03080000`、boot-args `-allow3d -disablegfxfirmware`）→ 開機 → 裝 Graphics pkg → 再重開。
- 這台 DVMT 預留只有 64MB：另加 `-igfxdvmt` 與 `framebuffer-patch-enable`／`framebuffer-stolenmem` 兩個屬性。
- 安裝環境本身沒有 Intel 顯示驅動也畫得出畫面，所以安裝階段不要開它。
- 這台沒遇到「驅動接手時內建螢幕變黑」，不需要 `-wex-tgl-edp-keep`。
- 確認：`system_profiler SPDisplaysDataType` 從「No Kext Loaded／VRAM 7 MB」變成「Intel Iris Xe Graphics／1536 MB／Metal」。

### 6. 觸控板完全沒反應：正式版 VoodooI2C 不認這一代晶片

- 怎麼發現：`kextstat` 只有 `VoodooI2CServices`，主驅動根本沒載入。比對 Info.plist：2.9.1 正式版（2024-11）的 PCI 比對表沒有 `0xA0E8` 系列，VoodooGPIO 也不認 `INT34C5`。
- 原因：Tiger Lake／Alder Lake／Raptor Lake 支援是 2026-10 才合進 master（#586），之後沒有出新的正式版。
- 修法：用上游 master 的 CI 建置檔。OpenCore 設定不必改（外掛佈局相同）。
- 輕觸點按是 macOS 設定（`com.apple.AppleMultitouchTrackpad Clicking`），預設關；右鍵是兩指點，不是按右下角。

### 7. 喇叭沒聲音：macOS 26 已經沒有 AppleHDA

- 症狀：AppleALC 有載入、`alc-layout-id` 也設了，系統卻沒有任何音效裝置。
- 原因：Tahoe 的 `/System/Library/Extensions/` 沒有 `AppleHDA.kext`，AppleALC 沒東西可修補。
- 修法：加 SimpleHDA（把舊版 AppleHDA 帶回來），順序 Lilu → AppleALC → SimpleHDA，需要 `DisableLinkeditJettison`。
- 授權注意：SimpleHDA 內含 Apple 的專有二進位，**不能收進倉庫**，只能寫下載位置。
- ALC256 有 33 個配置；這台喇叭用 `alcid=48` 可出聲，耳機孔尚未驗。

### 8. 內建麥克風：數位麥克風不經過音效晶片

- 修法：TGLDmic（kext 放在 AppleALC 之後、boot-args `-tgldmic`、再裝它的 HAL 外掛 pkg）。
- 確認三步：`ioreg -l -w0 -c TGLDmic` 看到 `BootResult = "OK FW_READY"`；用它附的 `tgldmic-probe` 錄 2 秒看音量數值；裝完 pkg 後多出「Internal Microphone (TGLDmic)」，要到「聲音 → 輸入」手動選它。

### 9. 亮度滑桿：OpenCore 內附的 SSDT-PNLF 不能直接用

- 原因：範本寫死顯示卡路徑 `\_SB.PCI0.GFX0`，這台是 `\_SB.PC00.GFX0`。
- 修法：自寫一個只有 `PNLF` 裝置的 SSDT，`_UID` 用 19（WhateverXe 原始碼 `kern_backlight_profile.hpp` 以 `uid==19` 選用它的亮度設定）。

### 10. 亮度快捷鍵沒反應：通知被一個 macOS 不會填的變數擋住

- 怎麼發現：反編譯 DSDT。EC 事件 `_Q0E`／`_Q0F` 會呼叫 `BRTN(0x87／0x86)`，但 `BRTN` 只在 `(DIDX & 0x0F0F) == 0x0400` 時才通知螢幕裝置；`DIDX` 要作業系統呼叫顯示卡的 `_DOD` 才會被填，macOS 不呼叫。`ioreg` 看到 `DD1F@1f`（`_ADR` 還是預設值）可印證。
- 修法：OpenCore 把 `_Q0E`／`_Q0F` 改名 `XQ0E`／`XQ0F`，自寫 SSDT-BRTK 在 macOS 下直接 `Notify (\_SB.PC00.GFX0.DD1F, 0x87／0x86)`。BrightnessKeys 在找不到 LCD 類型面板時本來就退回聽 `DD1F`。
- 沒有採用 AsusSMC：最後一版是 2020 年，要自己修補 DSDT，也沒有近幾版 macOS 的相容回報。

### 11. 藍牙開了會自己關：少了兩個 NVRAM 鍵

- 症狀：三個驅動都載入，系統看得到控制器但 `Address: NULL`，`bluetoothd` 每秒重試。
- 修法：`NVRAM → Add → 7C436110-…` 加 `bluetoothExternalDongleFailed=00`、`bluetoothInternalControllerInfo=`14 個 `00`（`Delete` 也要列）。

### 12. 睡下去就醒不來：這台韌體的 S3 本身就是壞的

- 症狀：macOS 閒置自動睡眠後叫不醒，重開後紀錄 `Failure during sleep: 0x1F : EFI/Bootrom Failure after last point of entry to sleep`。
- 怎麼確認不是 macOS 的錯：回 Linux 用 `rtcwake -m mem` 分別測。`s2idle` 30 秒正常醒來；`deep`（S3）用鬧鐘和電源鍵都叫不醒。韌體 FADT 標示 Low Power S0 Idle，是現代待機機型，S3 只是另外宣告。
- 當時的暫時做法：`pmset -a sleep 0 disablesleep 1 standby 0`（後來改走淺睡眠，見第 13 條）。

### 13. 改走淺睡眠（Deep Idle）：三個關卡

- 做法：S0ixStandby（`SSDT-DEEPIDLE`＋kext）。
- 關卡一，kext 不載入：原廠 `\_SB.PEPD`（`_CID PNP0D80`）的 `_STA` 只在 Windows 10 以上才回 0x0F，macOS 下裝置被藏起來，kext 沒東西配對。把 PEPD 的 `_STA` 改名 `XSTA`，自寫 SSDT-PEPD 讓它在 macOS 下回 0x0F。
- 關卡二，**不要加 `-s0ixd3`**：它的說明建議加這個參數（把沒有驅動的 PCI 裝置放進 D3）。在這台上一加，顯示卡從開機第 48 秒起每約 10 秒重啟一次（`/Library/Logs/DiagnosticReports/Kernel_…gpuRestart`）。分開測的結果：只讓 PEPD 現身 0 筆、再載 kext 0 筆、再加這個參數才出現。
- 關卡三，確認真的有睡：`pmset -g log` 要看到 `Entering Sleep state` 與 `Wake from Deep Idle`，kext 的 `s0ix-status.sh` 要看到 `Asleep (TSC)` 不是 0。
- 實測（插電、停在登入畫面）：手動睡眠＋定時喚醒 5 次（75 秒三次、285 秒兩次）與閒置自動睡眠 1 次，全部照時間醒來，醒來後顯示加速與藍牙正常，沒有新的顯示卡重啟紀錄。
- 還沒做到：`S0ix (SLP_S0) 0 %`，沒有進到最深的省電狀態（kext 列的阻擋項：有線網路、SATA、無線網路）；睡著時的耗電沒量。
- 還沒測：電源鍵喚醒、合蓋／開蓋、用電池、有人登入時、小時級的長睡。

### 14. 開機選單不會自動倒數

- 原因（OpenCore 原始碼）：找不到預設開機項時，會把 `Timeout` 歸零。`config.plist` 裡的秒數沒有錯。
- 修法：在選單對要預設的項目按 Ctrl+Enter（需 `AllowSetDefault`），讓 OpenCore 自己記。實測之後就會自動倒數。

### 15. 這台只有一個 USB-C 孔，而且它同時是充電孔

- 把外接碟插到最快的孔（10 Gbps）等於拔掉充電器。改插 USB-A（5 Gbps）即可，速度仍遠高於 USB 2.0。

### 16. 停在登入畫面時電池掉很快

- 現象：沒人登入時 `audiomxd` 約 75% CPU、`configd` 約 46%，封裝功率 11W 左右（正常閒置約 3.8W）。`audiomxd` 一直報 `audioaccessoryd died`／`No user logged in`。暫停 `audiomxd` 後 `configd` 也跟著安靜。
- 不是每次開機都有：全程插電、沒切換過電源的那次開機完全沒有。有空轉的那次，第一筆訊息出現的時刻正好是插上充電器、電源來回切換的時候。
- 推測：停在登入畫面時發生電源切換會觸發它進入重試迴圈。有人登入時會不會發生、是哪個元件引起，尚未驗證。

### 17. 處理器功率上限

- 滿載時封裝功率：用電池約 15W、插電充電中約 12W，沒有短時間衝高。Linux 下讀到韌體的上限是長時間 12W／短時間 25W，散熱實測約撐得住 22〜25W。
- 判讀：上限是韌體在調，不是 macOS 沒設好。
- Geekbench 6.7.0（插電約 12W、單通道記憶體）：單核 1689、多核 3744。

### 18. 「關機很慢」其實是開機選單在等人

- 每次關機系統都會留一份 `shutdown_stall_….shutdownStall`，看起來像有程式拖住關機。那是「關機超過 2 秒就自動取樣 1 秒」的紀錄（spindump 格式，`spindump -i` 可轉文字），不代表拖很久。
- 實測：下重開指令到下一次核心開機約 43 秒（含選單倒數 5 秒）。先前以為拖了一分半，其實是選單不會自動倒數、在等人按（第 14 條）。

### 19. 螢幕暗著時觸控板叫不醒螢幕（12/04 更正：不是「睡醒就壞」）

- 現象：螢幕暗著時滑觸控板，系統收不到任何事件（`HIDIdleTime` 不會歸零），螢幕不亮；按鍵盤點亮螢幕後，觸控板立刻正常。剛開機、從沒睡過也一樣，與淺睡眠無關。
- 踩坑：12/03 幾次都在螢幕暗著時測，誤以為「睡一次醒來觸控板就壞、要重開才恢復」，還拿中斷／輪詢兩種模式各測一次排除。測輸入裝置時先用鍵盤點亮螢幕，再摸觸控板，才分得出是「裝置死了」還是「叫不醒螢幕」。
- 另一個問題：實體按壓點擊（壓到「喀」）不作用，輕觸點按可用（登入畫面不行，登入後才行）。12/06 實測：登入畫面（還沒讀使用者的「用力點按」設定）也按不動 → 不是設定吃掉按鍵；換 VoodooI2C master `1b660b65`（含 VoodooI2CHID「打開按鍵回報」更新）仍無效；改中斷模式也無效。觸控板描述檔裡有 `Primary Button Element`。未解，列已知限制。

### 20. 開蓋叫不醒：蓋子裝置要有 `_PRW`

- 原因：開合蓋是筆電控制晶片（EC）的事件（`EC0._Q80` → `Notify (LID, 0x80)`），蓋子裝置 `\_SB.PC00.LPCB.EC0.LID` 沒有 `_PRW`。macOS 只替有 `_PRW` 的喚醒線布防，所以淺睡眠時只有電源鍵叫得醒。
- 沒用：S0ixStandby 的 `-s0ixecwake` 開機參數（開蓋仍不醒；參考專案在 HP 840 G8 上也是同樣結果）。
- 有用：給 LID 加 `_PRW`，指向 EC 的喚醒線（`EC0._GPE` = 0x6E），改寫自 S0ixStandby 的 `SSDT-LIDWAKE`。實測開蓋叫醒，紀錄為 `due to LID/HID Activity`、`GPE 0x6e (EC)`。
- 上游警告：插電時每個 EC 事件都可能叫醒機器，某台 HP 之後再睡時顯示卡卡死。
- **12/05 實證：這台加了它之後主機板時鐘會被改亂，不放進日常設定**（見第 22 條）。

### 21. HS10 修補留下的 `AE_TYPE`：用 20 個 `LNot` 填位

- 為了避開「HS10 宣告在模組層 If 裡」的載入錯誤，原修補把 `Scope (HS10)` 改成 `If (HS10)`，副作用是每次開機都要「求值」一個裝置物件，報 `AE_TYPE`。
- 把 22 bytes 的路徑換成 20 個 `LNot`（`92`）加 `0A 00`：長度不變、結果恆為假，內容照樣跳過、錯誤消失。反組譯是 `If (!!!!…!0x00)`。

### 22. 開蓋叫醒的修補會讓主機板時鐘亂掉
- 現象（加了第 20 條 `SSDT-LIDWAKE` 的兩次開機）：每次睡醒，系統時間差約 6 分鐘、一次快一次慢；還出現過整個快 79 小時、慢 16 小時（醒著時也發生過）。睡前排的定時喚醒也常沒寫進硬體，要睡到 47〜63 分鐘才被其他事件叫醒；「睡 10 秒就被 RTC/Alarm 叫醒」也只在這種開機出現。
- macOS 自己修不回來：timed 收到正確時間但判定「不在可信範圍」丟掉（`does not match current clamp, discarding`）；要手動 `sudo sntp -sS time.apple.com`。而且醒來時若時鐘往回跳，核心會把那段睡眠算成 0 秒、不往回撥（`defaulting sleep time to zero`），所以往回跳的事件會被默默吞掉，看到的次數會偏少。
- 怎麼確認：① timed 被丟棄的那筆正確時間仍會印在系統紀錄（Apple 紀元秒＋978307200＝Unix 秒），拿來和紀錄時間戳相減就是每次醒來的時間誤差；② S0ixStandby 每次醒來記下的 CPU 計時器（TSC）週期數＝不依賴時鐘晶片的實際睡眠長度，跟時鐘晶片算的睡眠長度比。拿掉 `SSDT-LIDWAKE` 的開機：兩者差固定在 8〜14 秒（＝入睡動作本身），兩晚共 138 輪沒有一次跳動。
- 誰改的沒查到：macOS 端能讀原始碼的驅動都排除了（S0ixStandby 只在 `s0ixtrace`／`-s0ixacnortc` 時碰時鐘晶片；VirtualSMC 讀 `CLKT` 只讀不寫），推測是韌體在處理睡眠中的 EC 事件時動到。結論只到「加了就出事、拿掉就沒事」（兩次開機對兩次開機），機制未驗證。

### 23. 鍵盤叫醒要另裝 `DeepIdleInputWake`
- 淺睡眠時 macOS 會把一般中斷全部遮掉，PS/2 鍵盤、I2C 觸控板按了都叫不醒，只剩電源鍵。S0ixStandby 的附加 kext `DeepIdleInputWake`（同專案 release 附件）會在睡前把鍵盤中斷重新打開。實測按空白鍵叫醒成功，加上後整晚 88 輪睡醒穩定性不變。
- 觸控板叫醒沒成功：它的自動偵測找 `TPD0`／`TPAD`／`TPL0` 等裝置名，這台觸控板叫 `ETPD`，外掛的觸控板欄位全是 0（推論是沒認到）；輪詢模式也用不上中斷。未試：中斷模式＋`diwtpdev=ETPD`。

### 24. 醒著短按電源鍵不會睡
- 系統有收到（loginwindow 有紀錄），但「按下→放開」只隔 0.0004〜0.02 秒，低於它的防誤觸門檻 0.35 秒，被當成不小心碰到而忽略（`released in:… less than the default:0.350000, IGNORING`）。按住久一點也一樣：按下與放開是同時送進來的。螢幕鎖定時則整個忽略電源鍵。
- 試過沒用：在使用者設定寫 `com.apple.loginwindow PowerButton` 字典（`debounce 0`）——系統沒吃到。未試：系統層設定、找出真正的鍵名、改電源鍵的 ACPI 送法。

### 25. 定時喚醒偶爾沒寫進硬體
- 約 15 % 的入睡，核心排了下一次喚醒（`PMRD: next alarm`）但時鐘驅動沒寫進硬體（沒有 `RTC: Alarm` 那行）。正常設定下都會在 9 分鐘內被 USB（XDCI）背景短醒，回睡時寫進去，照樣準時醒；不影響使用，但做自動化測試要預期它。

## 過程中的工具與手法

- **SSDT 編譯**：Mac 上不裝工具鏈，改在另一台 Linux 機的拋棄式容器裡裝 `acpica-tools` 用 `iasl`。
- **取得原廠 ACPI 表**：這版 macOS 的 `ioreg` 讀不到 `ACPI Tables`，要回 Linux 從 `/sys/firmware/acpi/tables` 複製。
- **每次改設定**：在暫存副本上用小腳本改 → 逐鍵比對差異 → `ocvalidate` → 外接碟上先備份舊檔 → 換上 → 讀回雜湊。
- **遠端下指令的坑**：zsh 下用 `eval $S '…'` 送 ssh 指令，引號會被拆掉，後半段指令跑在本機；要用陣列 `"${S[@]}" '…'`。
- **這版 macOS 沒裝開發者工具時**：`strings`、`git`、`/usr/bin/python3` 會觸發安裝視窗，別在上面用。
- **ssh 進 macOS 後 `log` 不能直接打**：zsh 有內建指令叫 `log`，會蓋掉 `/usr/bin/log`（報 `too many arguments`）；腳本用 `/bin/sh` 或寫全路徑。
- **判斷「系統有沒有收到操作」**：每秒讀 `ioreg -c IOHIDSystem` 的 `HIDIdleTime`，歸零就是有輸入；powerd 的 `UserIsActive` 斷言訊息會寫是哪個裝置（`service:… product:…`）。
- **暫存目錄會被清**：用來遙控的那台電腦（不是這台筆電）重開後暫存區全空，工具與設定副本要放在不會被清的地方。
- **睡醒測試的判讀**：每輪從 `pmset -g log` 取「本輪起點之後」的事件。兩個坑：① 檔尾有一大段斷言摘要，新事件插在它前面，用「行數之後」會取到空白（假綠燈）；② 時鐘曾快過再校正回來後，紀錄裡留著未來日期的事件，要加上限「現在＋60 秒」，否則每輪都誤判提早醒。
- **遠端重開**：`sudo -n shutdown` 會要密碼（即使同一連線剛 `sudo -v` 過），要用 `sudo -S`；從遠端排「90 秒後 `pmset sleepnow`」的背景工作沒跑起來（原因未查），改成在遙控端計時後再送指令。
- **遠端看「睡著沒」**：睡著時 Wi-Fi 跟著關，ping 不到＝睡著；網路喚醒（magic packet）在這台叫不醒。

## 用到的第三方元件與來源

授權與下載位置的完整清單見 [THIRD-PARTY.md](THIRD-PARTY.md) 與 `manifest/components.json`。本倉庫不收錄任何第三方驅動檔。

| 元件 | 版本 | 來源 | 備註 |
|---|---|---|---|
| OpenCore | 1.0.8 | acidanthera/OpenCorePkg | |
| Lilu／VirtualSMC／AppleALC／CpuTscSync／BrightnessKeys | 1.7.2／1.3.8／1.9.8／1.1.2／1.0.3 | acidanthera | |
| WhateverXe／WhateverXe Graphics／AMFIAnchor | 0.8.7／0.4.6／0.1.2 | b00t0x | Graphics pkg 無簽章 |
| VoodooI2C | master 建置（commit 3e30404d） | VoodooI2C/VoodooI2C CI | 正式版 2.9.1 不支援這一代 |
| SimpleHDA | 1.0.2 | laobamac/SimpleHDA | 內含 Apple 專有二進位，不可收錄 |
| TGLDmic | 0.5.0 | labrouss/TGLDmic | BSD-3-Clause＋Intel 韌體授權 |
| IntelBluetoothFirmware／IntelBTPatcher | 2.4.0 | OpenIntelWireless | |
| BlueToolFixup | 2.7.2 | acidanthera/BrcmPatchRAM | |
| itlwm／HeliPort | 2.3.0／1.5.0 | OpenIntelWireless | |
| S0ixStandby | 0.6.11（預發布） | labrouss/S0ixStandby | 淺睡眠用（12/03 起啟用）；SSDT-LIDWAKE 也改寫自此專案 |
| DeepIdleInputWake | 1.1.1 | labrouss/S0ixStandby release v0.6.19 附件 | 鍵盤叫醒（12/06 起啟用，第 23 條） |
| 兩條核心修補（non-monotonic time panic） | — | 取自 xiananliu/g83-11gen-hackintosh-tahoe-efi | 一開始借用，加了 CpuTscSync 之後停用；停用後兩晚共 138 輪睡醒沒有再出現那類當機。本倉庫的設定檔不含這兩條 |
