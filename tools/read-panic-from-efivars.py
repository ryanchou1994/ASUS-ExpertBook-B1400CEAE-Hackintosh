#!/usr/bin/env python3
# 在這台筆電的 Linux 上用 sudo 跑：讀出 macOS 當機時寫進主機板 NVRAM 的紀錄並解碼。
# macOS 把 panic 文字以「每字元 7 bit、小端位元流」打包，分段存在 AAPL,PanicInfo0000…（Apple GUID 7C436110-…）。
# efivarfs 每個檔開頭 4 bytes 是屬性，要跳過。讀完若要清掉（好分辨下次的新紀錄）：
#   for f in /sys/firmware/efi/efivars/AAPL,PanicInfo00*; do sudo chattr -i "$f" && sudo rm "$f"; done
import glob, sys
d = b""
for f in sorted(glob.glob("/sys/firmware/efi/efivars/AAPL,PanicInfo00*")):
    d += open(f, "rb").read()[4:]
if not d:
    sys.exit("沒有 AAPL,PanicInfo 變數（上次不是 panic，或已清掉）")
bits = nb = 0; out = []
for b in d:
    bits |= b << nb; nb += 8
    while nb >= 7:
        out.append(bits & 0x7F); bits >>= 7; nb -= 7
print("".join(chr(c) for c in out if 32 <= c < 127 or c in (9, 10)))
