/*
 * ASUS ExpertBook B1400CEAE 亮度快捷鍵。
 *
 * 原廠 DSDT 的 EC 事件 _Q0E（亮度減）／_Q0F（亮度增）會呼叫 BRTN(0x87／0x86)，
 * 但 BRTN 只在 (DIDX & 0x0F0F) == 0x0400 時才通知螢幕裝置；DIDX 要等作業系統
 * 呼叫顯示卡的 _DOD 才會被填，macOS 不呼叫，所以一直是 0、通知發不出去。
 *
 * 做法：OpenCore 把原本的 _Q0E／_Q0F 改名成 XQ0E／XQ0F，這裡補上新的：
 * macOS 下直接通知 \_SB.PC00.GFX0.DD1F（BrightnessKeys.kext 在這台上聽的就是 DD1F），
 * 其他系統照舊呼叫原本的方法。
 */
DefinitionBlock ("", "SSDT", 2, "HACK", "BRTK", 0x00000000)
{
    External (_SB_.PC00.LPCB.EC0_, DeviceObj)
    External (_SB_.PC00.LPCB.EC0_.XQ0E, MethodObj)
    External (_SB_.PC00.LPCB.EC0_.XQ0F, MethodObj)
    External (_SB_.PC00.GFX0.DD1F, DeviceObj)

    Scope (\_SB.PC00.LPCB.EC0)
    {
        Method (_Q0E, 0, NotSerialized)  // 亮度減
        {
            If (_OSI ("Darwin"))
            {
                Notify (\_SB.PC00.GFX0.DD1F, 0x87)
            }
            Else
            {
                XQ0E ()
            }
        }

        Method (_Q0F, 0, NotSerialized)  // 亮度增
        {
            If (_OSI ("Darwin"))
            {
                Notify (\_SB.PC00.GFX0.DD1F, 0x86)
            }
            Else
            {
                XQ0F ()
            }
        }
    }
}
