/*
 * ASUS ExpertBook B1400CEAE（Tiger Lake）內建螢幕亮度控制用的 PNLF 裝置。
 *
 * - 顯示卡 ACPI 路徑是 \_SB.PC00.GFX0（OpenCore 內附範本寫的是 PCI0，不能直接用）。
 * - _UID 19：WhateverXe 的 kern_backlight_profile.hpp 以 uid==19 選用它的亮度設定。
 * - 只在 macOS 下啟用（_OSI "Darwin"），其他系統看不到這個裝置。
 */
DefinitionBlock ("", "SSDT", 2, "HACK", "PNLF", 0x00000000)
{
    External (_SB_.PC00.GFX0, DeviceObj)

    Scope (\_SB.PC00.GFX0)
    {
        Device (PNLF)
        {
            Name (_HID, EisaId ("APP0002"))
            Name (_CID, "backlight")
            Name (_UID, 0x13)

            Method (_STA, 0, NotSerialized)
            {
                If (_OSI ("Darwin"))
                {
                    Return (0x0B)
                }

                Return (Zero)
            }
        }
    }
}
