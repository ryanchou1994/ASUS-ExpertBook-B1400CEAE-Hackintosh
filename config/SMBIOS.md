# SMBIOS：四個欄位要自己產生

`config.plist` 的 `PlatformInfo → Generic` 有四個欄位在這裡是 OpenCore 官方範本的佔位值，**不能直接拿來用**：

| 欄位 | 這裡的佔位值 | 你要填的 |
|---|---|---|
| `SystemSerialNumber` | `W00000000001` | 自己產生的序號 |
| `MLB` | `M0000000000000001` | 與序號成對產生的主機板序號 |
| `SystemUUID` | `00000000-0000-0000-0000-000000000000` | 自己產生的 UUID |
| `ROM` | `112233445566` | 6 個位元組，一般用自己網卡的 MAC 位址 |

`SystemProductName` 是 `MacBookPro16,2`，產生序號時要選這個機型。

做法（擇一）：

- OpenCore 發布檔裡的 `Utilities/macserial/macserial`
- [corpnewt/GenSMBIOS](https://github.com/corpnewt/GenSMBIOS)

產生後用 `scripts/assemble_efi.py --serial … --mlb … --uuid … --rom …` 寫進組裝出來的那份設定，或直接編輯組裝後的 `EFI/OC/config.plist`。

**不要把填好真值的 `config.plist` 提交回倉庫或貼到網路上**：這四個值是你這台機器的識別資料。

---

# SMBIOS: generate your own four values

Four fields under `PlatformInfo → Generic` in `config.plist` ship as the placeholder values from OpenCore's `Sample.plist` and **must not be used as they are**:

| Field | Placeholder here | What you fill in |
|---|---|---|
| `SystemSerialNumber` | `W00000000001` | A serial number you generate |
| `MLB` | `M0000000000000001` | The board serial generated as a pair with the serial number |
| `SystemUUID` | `00000000-0000-0000-0000-000000000000` | A UUID you generate |
| `ROM` | `112233445566` | 6 bytes, generally the MAC address of your own network card |

`SystemProductName` is `MacBookPro16,2`; choose this model when generating the serial.

How (either one):

- `Utilities/macserial/macserial` from the OpenCore release archive
- [corpnewt/GenSMBIOS](https://github.com/corpnewt/GenSMBIOS)

Then write the values into the assembled config with `scripts/assemble_efi.py --serial … --mlb … --uuid … --rom …`, or edit the assembled `EFI/OC/config.plist` directly.

**Never commit or post a `config.plist` that contains your real values**: these four values identify your machine.
