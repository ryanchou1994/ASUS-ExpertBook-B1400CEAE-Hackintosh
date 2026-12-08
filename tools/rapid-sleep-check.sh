#!/bin/sh
# 用法（在這台筆電的 macOS 上以 root 跑）：rapid-sleep-check.sh <輪數> <每輪睡幾秒> <紀錄檔>
# 每輪：排定時喚醒 → pmset sleepnow → 等到喚醒時刻過 20 秒 → 從 pmset -g log「本輪新增的行」
# 記下每次睡眠的類型與實睡秒數、每次喚醒的種類與原因 → 鎖回 SleepDisabled、醒著 30 秒。
# 完整喚醒發生在定時喚醒前 10 秒以上＝該輪標「提早醒」（不用實睡秒數判：進入睡眠本身要 20〜30 秒，
# 睡滿的輪實睡也只有 62〜77 秒）。早期版本每輪只寫「醒著」，看不出其實只睡了 10 秒，
# 這支就是為了把實睡秒數與喚醒時刻記進紀錄。只在同一天內用（時刻用字串比）。跑完 SleepDisabled=1。
# 踩過的坑一：原本用「睡前行數之後的行」取本輪事件，但 pmset -g log 尾端有一大段斷言摘要、新事件插在它前面，
# 20 輪全取到空白（睡[] 醒[]、提早醒 0 輪＝假綠燈）；改成按時間戳取本輪起點之後的行。
N="$1"; SECS="$2"; LOG="$3"
if [ -z "$N" ] || [ -z "$SECS" ] || [ -z "$LOG" ]; then
  echo "用法：$0 <輪數> <每輪睡幾秒> <紀錄檔>"; exit 2
fi
echo "$(date '+%F %T') 快速睡醒檢查開始：${N} 輪、每輪定時 ${SECS} 秒" >> "$LOG"
i=0; early_n=0
while [ "$i" -lt "$N" ]; do
  i=$((i + 1))
  start=$(date '+%F %T')
  pmset -a disablesleep 0
  W=$(date -v+${SECS}S '+%m/%d/%Y %H:%M:%S')
  target=$(( $(date +%s) + SECS ))
  early=$(date -r $((target - 10)) '+%H:%M:%S')
  pmset schedule wake "$W"
  echo "$(date '+%F %T') 第 $i 輪 睡，定時喚醒 ${W}" >> "$LOG"
  pmset sleepnow >/dev/null 2>&1
  while [ "$(date +%s)" -lt "$target" ]; do sleep 5; done
  sleep 20
  # 踩過的坑二：時鐘校正前留下的未來時間戳事件也會 ≥ start，導致每輪假「提早醒」；加上限＝現在＋60 秒
  upto=$(date -v+60S '+%F %T')
  summary=$(pmset -g log | awk -v start="$start" -v upto="$upto" -v early="$early" '
    ($1 " " $2) < start || ($1 " " $2) > upto { next }
    $4 == "Sleep" && $5 == "Entering" {
      d = ""; if (match($0, /[0-9]+ secs/)) d = substr($0, RSTART, RLENGTH - 5)
      t = "其他"; if (index($0, "Software Sleep")) t = "軟體"; else if (index($0, "Maintenance Sleep")) t = "維護"
      s = s (s == "" ? "" : ",") t d
    }
    ($4 == "Wake" && $5 != "Requests") || $4 == "DarkWake" {
      r = "?"; if (match($0, /due to [^ ]+/)) r = substr($0, RSTART + 7, RLENGTH - 7)
      k = ($4 == "DarkWake") ? "背景" : "完整"
      w = w (w == "" ? "" : ",") k ":" r "@" $2
      if (k == "完整" && $2 < early) bad = 1
    }
    END { printf "睡[%s] 醒[%s]%s", s, w, (bad ? " ←提早醒" : "") }')
  case "$summary" in *提早醒*) early_n=$((early_n + 1)) ;; esac
  # S0ixStandby 自報的幾個欄位：出事那一輪前後有沒有變，是找原因的線索
  # Last TSC ticks：CPU 計時器量的實睡長度（÷ 這顆 CPU 的 TSC 頻率 2803200000＝秒），跟時鐘晶片算的「睡[]」比對，抓時鐘跳動
  kx=$(ioreg -rd1 -c S0ixStandby -w0 2>/dev/null | awk -F' = ' '/"(Last wake source|HPET comparator fix|EC wakes|Sleep count|PM1_EN during halt|Last TSC ticks)"/ {
      k = $1; sub(/^[ ]*"/, "", k); sub(/"$/, "", k); v = $2; gsub(/"/, "", v)
      if (k ~ /HPET/) { if (match(v, /cleared [0-9]+/)) v = substr(v, RSTART, RLENGTH); else v = substr(v, 1, 20) }
      if (k ~ /PM1_EN/) v = substr(v, 1, 6)
      printf "%s=%s; ", k, v }')
  echo "$(date '+%F %T') 第 $i 輪 醒著；${summary}｜kext: ${kx}" >> "$LOG"
  pmset -a disablesleep 1
  sleep 30
done
echo "$(date '+%F %T') 結束，共 $i 輪、提早醒 ${early_n} 輪；SleepDisabled=$(pmset -g | awk '/SleepDisabled/{print $2}')" >> "$LOG"
