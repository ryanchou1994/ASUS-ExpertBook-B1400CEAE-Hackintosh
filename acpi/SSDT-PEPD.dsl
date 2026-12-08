/*
 * ASUS ExpertBook B1400CEAE：讓 macOS 看得到 \_SB.PEPD（PNP0D80，低功耗閒置的電源管理裝置）。
 *
 * 原廠 DSDT 的 PEPD._STA 只在 OSYS >= 0x07DF（Windows 2015）或
 * (OSYS >= 0x07DC 且 S0ID == 1) 時回 0x0F；macOS 下 OSYS 停在 0x03E8，裝置被藏起來，
 * S0ixStandby.kext（配對 PNP0D80）就沒有東西可掛。
 *
 * 做法：OpenCore 把 PEPD 原本的 _STA 改名 XSTA，這裡補新的：macOS 下回 0x0F，其他系統照舊。
 */
DefinitionBlock ("", "SSDT", 2, "HACK", "PEPD", 0x00000000)
{
    External (_SB_.PEPD, DeviceObj)
    External (_SB_.PEPD.XSTA, MethodObj)

    Scope (\_SB.PEPD)
    {
        Method (_STA, 0, NotSerialized)
        {
            If (_OSI ("Darwin"))
            {
                Return (0x0F)
            }

            Return (XSTA ())
        }
    }
}
