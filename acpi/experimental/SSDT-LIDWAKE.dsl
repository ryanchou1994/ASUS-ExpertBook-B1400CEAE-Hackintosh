/*
 * SSDT-LIDWAKE（ASUS ExpertBook B1400CEAE）——實驗用，不要放進日常設定。
 * 改寫自 labrouss/S0ixStandby acpi/SSDT-LIDWAKE.dsl（2026-12-03 抓取）：
 * 蓋子是 EC 事件（EC0._Q80 -> Notify(LID, 0x80)），LID 沒有 _PRW，macOS 不替 EC GPE 布防 → 開蓋叫不醒。
 * 這裡給 \_SB.PC00.LPCB.EC0.LID 加 _PRW，指向 EC0._GPE = 0x6E。
 * 上游警告：插電時每個 EC 事件都可能叫醒（背景短醒），HP 840 G8 上之後再睡時顯示卡卡死。
 * 這台實測：開蓋叫得醒，但主機板時鐘會被改亂（見 docs/PITFALLS.zh-TW.md 第 20、22 條）。
 * 上游 labrouss/S0ixStandby 為 BSD-3-Clause 授權。
 */
DefinitionBlock ("", "SSDT", 2, "HACK", "LIDWAKE", 0x00000000)
{
    External (_SB_.PC00.LPCB.EC0_.LID_, DeviceObj)

    Scope (\_SB.PC00.LPCB.EC0.LID)
    {
        Method (_PRW, 0, NotSerialized)
        {
            If (_OSI ("Darwin"))
            {
                Return (Package (0x02) { 0x6E, 0x03 })
            }

            Return (Package (0x02) { 0x6E, Zero })
        }
    }
}
