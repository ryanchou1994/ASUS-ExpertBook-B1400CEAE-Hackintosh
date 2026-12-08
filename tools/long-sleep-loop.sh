#!/bin/sh
# 用法（在這台筆電的 macOS 上以 root 跑）：long-sleep-loop.sh "YYYY-MM-DD HH:MM" [紀錄檔]
# 反覆「排定時喚醒 → pmset sleepnow → 等到喚醒時刻過了 → 醒著 2 分鐘」直到截止時刻，最後把睡眠鎖回。
# 用牆上時鐘（date +%s）判斷，背景短暫醒來（DarkWake）時不會提早進下一輪。
# 某次叫不醒＝整台停在那裡，下一輪不會開始；結果從紀錄檔（預設 ./long-sleep-loop.log）與 pmset -g log 讀。
END_AT="$1"
LOG="${2:-./long-sleep-loop.log}"
END=$(date -j -f "%Y-%m-%d %H:%M" "$END_AT" +%s) || exit 1
DURS="600 1800 3600 900 5400 1200 7200 2400 3600 1800 5400 900"
i=0
echo "$(date '+%F %T') 開始，截止 $END_AT" >> "$LOG"
while :; do
  for d in $DURS; do
    now=$(date +%s)
    left=$((END - now))
    [ "$left" -lt 420 ] && break 2
    [ "$d" -gt $((left - 180)) ] && d=$((left - 180))
    i=$((i + 1))
    pmset -a disablesleep 0
    W=$(date -v+${d}S '+%m/%d/%Y %H:%M:%S')
    target=$(( $(date +%s) + d ))
    pmset schedule wake "$W"
    echo "$(date '+%F %T') 第 $i 輪 睡 ${d} 秒，定時喚醒 ${W}；$(pmset -g batt | head -1 | cut -d"'" -f2)" >> "$LOG"
    pmset sleepnow >/dev/null 2>&1
    while [ "$(date +%s)" -lt "$target" ]; do sleep 20; done
    sleep 30
    echo "$(date '+%F %T') 第 $i 輪 醒著；最近紀錄：$(pmset -g log | grep -E ' (Wake|DarkWake) ' | tail -1 | cut -c1-120)" >> "$LOG"
    pmset -a disablesleep 1
    sleep 120
  done
done
pmset -a disablesleep 1
echo "$(date '+%F %T') 結束，共 $i 輪；SleepDisabled=$(pmset -g | grep -c 'SleepDisabled.*1')" >> "$LOG"
