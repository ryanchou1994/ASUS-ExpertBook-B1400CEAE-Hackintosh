#!/usr/bin/env python3
"""印出 OpenCore config.plist 的重點（比對兩份設定時用）。不印 PlatformInfo 的序號類欄位。
用法：python3 dump_config.py <config.plist>"""
import plistlib,sys,binascii
p=plistlib.load(open(sys.argv[1],'rb'))
def h(v): return binascii.hexlify(v).decode().upper() if isinstance(v,bytes) else v
print("ACPI.Add:", [(a.get('Path'),a.get('Enabled')) for a in p['ACPI']['Add']])
print("ACPI.Patch:", [(a.get('Comment'),a.get('Enabled')) for a in p['ACPI']['Patch']])
print("ACPI.Quirks:", p['ACPI']['Quirks'])
print("Booter.Quirks:", {k:v for k,v in p['Booter']['Quirks'].items()})
print("Booter.Patch:", [(a.get('Comment'),a.get('Enabled')) for a in p['Booter'].get('Patch',[])])
print("DeviceProperties:", {k:{kk:h(vv) for kk,vv in v.items()} for k,v in p['DeviceProperties']['Add'].items()})
print("Kernel.Add:", [(a.get('BundlePath'),a.get('Enabled'),a.get('MinKernel'),a.get('MaxKernel')) for a in p['Kernel']['Add']])
print("Kernel.Block:", [(a.get('Identifier'),a.get('Enabled')) for a in p['Kernel']['Block']])
print("Kernel.Emulate:", {k:h(v) for k,v in p['Kernel']['Emulate'].items()})
print("Kernel.Patch:", [(a.get('Comment'),a.get('Enabled'),a.get('Identifier'),a.get('MinKernel')) for a in p['Kernel']['Patch']])
print("Kernel.Quirks:", p['Kernel']['Quirks'])
print("Kernel.Scheme:", p['Kernel']['Scheme'])
print("Misc.Boot:", {k:p['Misc']['Boot'][k] for k in ['PickerMode','PickerAttributes','ShowPicker','Timeout','HideAuxiliary','LauncherOption','PollAppleHotKeys'] if k in p['Misc']['Boot']})
print("Misc.Security:", p['Misc']['Security'])
print("Misc.Debug:", {k:p['Misc']['Debug'][k] for k in ['AppleDebug','Target','ApplePanic','DisableWatchDog']})
nv=p['NVRAM']['Add']
for g,v in nv.items(): print("NVRAM",g,{k:h(x) for k,x in v.items()})
print("NVRAM.Delete:",p['NVRAM']['Delete'])
pi=p['PlatformInfo']; print("PlatformInfo.Generic.SystemProductName:",pi['Generic'].get('SystemProductName'), "UpdateSMBIOSMode",pi.get('UpdateSMBIOSMode'))
print("UEFI.Drivers:", [(d.get('Path'),d.get('Enabled'),d.get('Arguments')) for d in p['UEFI']['Drivers']])
print("UEFI.Quirks:", p['UEFI']['Quirks'])
print("UEFI.Output:", p['UEFI']['Output'])
print("UEFI.APFS:", p['UEFI']['APFS'])
