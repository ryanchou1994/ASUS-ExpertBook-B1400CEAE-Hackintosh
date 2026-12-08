#!/usr/bin/env python3
"""Assemble an EFI folder from this repository plus the downloaded third-party components.

Nothing is hard-coded: every location is a command-line argument.

Usage:
    python3 scripts/assemble_efi.py \
        --downloads <dir used with fetch_components.py --out> \
        --acpi <dir with your compiled SSDT-*.aml> \
        --voodooi2c <dir containing VoodooI2C.kext and VoodooI2CHID.kext> \
        --out <empty output dir> \
        [--serial S --mlb M --uuid U --rom 112233445566]

What it does:
  1. unpacks each downloaded archive into a scratch folder inside --out and copies the
     files listed under "install" in manifest/components.json into <out>/EFI/...
  2. copies config/config.plist, your compiled SSDTs and usb/UTBMap.kext
  3. optionally writes your own SMBIOS values into the copied config.plist
  4. checks that every ACPI table, kext and UEFI driver enabled in config.plist is present

The four SMBIOS fields in config/config.plist are placeholders. Generate your own
(see config/SMBIOS.md) and pass them here, or edit the copied config.plist afterwards.
The result is NOT ready to boot until you have done that and run ocvalidate.

Requires the `unzip` command (present on macOS and most Linux systems).
"""
import argparse
import hashlib
import json
import os
import plistlib
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, ".."))
PLACEHOLDERS = {
    "SystemSerialNumber": "W00000000001",
    "MLB": "M0000000000000001",
    "SystemUUID": "00000000-0000-0000-0000-000000000000",
    "ROM": bytes.fromhex("112233445566"),
}


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_any(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.isdir(src):
        if os.path.exists(dst):
            shutil.rmtree(dst)
        shutil.copytree(src, dst, symlinks=True)
    else:
        shutil.copy2(src, dst)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", default=os.path.join(REPO, "manifest", "components.json"))
    ap.add_argument("--config", default=os.path.join(REPO, "config", "config.plist"))
    ap.add_argument("--usbmap", default=os.path.join(REPO, "usb", "UTBMap.kext"))
    ap.add_argument("--downloads", required=True)
    ap.add_argument("--acpi", required=True, help="directory with compiled SSDT-*.aml (compile acpi/*.dsl with iasl)")
    ap.add_argument("--voodooi2c", required=True, help="directory containing VoodooI2C.kext and VoodooI2CHID.kext")
    ap.add_argument("--out", required=True)
    ap.add_argument("--serial")
    ap.add_argument("--mlb")
    ap.add_argument("--uuid")
    ap.add_argument("--rom", help="12 hex digits")
    args = ap.parse_args()

    out = os.path.abspath(args.out)
    if os.path.exists(out) and os.listdir(out):
        sys.exit(f"--out must be an empty or new directory: {out}")
    os.makedirs(out, exist_ok=True)
    scratch = os.path.join(out, ".unpacked")

    with open(args.manifest, "r", encoding="utf-8") as fh:
        manifest = json.load(fh)

    problems = []
    notes = []
    for comp in manifest["components"]:
        if comp.get("stage") != "efi" or not comp.get("install"):
            continue
        if comp["source"] == "manual":
            base = args.voodooi2c if comp["id"] == "voodooi2c" else None
            if base is None:
                problems.append(f"{comp['id']}: manual component with no matching argument")
                continue
        else:
            archive = os.path.join(args.downloads, comp["file"])
            if not os.path.exists(archive):
                problems.append(f"{comp['id']}: {comp['file']} not found in --downloads (run fetch_components.py first)")
                continue
            if archive.lower().endswith(".zip"):
                base = os.path.join(scratch, comp["id"])
                os.makedirs(base, exist_ok=True)
                subprocess.run(["unzip", "-q", "-o", archive, "-d", base], check=True)
            else:
                base = None  # single file
        for item in comp["install"]:
            src = archive if item["from"] == "." else os.path.join(base, item["from"])
            if not os.path.exists(src):
                problems.append(f"{comp['id']}: {item['from']} not found")
                continue
            copy_any(src, os.path.join(out, item["to"]))
        for rel, want in comp.get("known_good_sha256", {}).items():
            path = os.path.join(base, rel) if base else None
            if not path or not os.path.exists(path):
                notes.append(f"{comp['id']}: {rel} not found, cannot compare with the tested build")
            elif sha256_of(path) != want:
                notes.append(f"{comp['id']}: {rel} differs from the build tested on this laptop (may still work)")

    oc = os.path.join(out, "EFI", "OC")
    os.makedirs(os.path.join(oc, "ACPI"), exist_ok=True)
    os.makedirs(os.path.join(oc, "Tools"), exist_ok=True)
    copy_any(args.usbmap, os.path.join(oc, "Kexts", "UTBMap.kext"))
    for name in sorted(os.listdir(args.acpi)):
        if name.lower().endswith(".aml"):
            shutil.copy2(os.path.join(args.acpi, name), os.path.join(oc, "ACPI", name))

    with open(args.config, "rb") as fh:
        cfg = plistlib.load(fh)
    generic = cfg["PlatformInfo"]["Generic"]
    if args.serial:
        generic["SystemSerialNumber"] = args.serial
    if args.mlb:
        generic["MLB"] = args.mlb
    if args.uuid:
        generic["SystemUUID"] = args.uuid
    if args.rom:
        rom = bytes.fromhex(args.rom)
        if len(rom) != 6:
            sys.exit("--rom must be exactly 12 hex digits")
        generic["ROM"] = rom
    with open(os.path.join(oc, "config.plist"), "wb") as fh:
        plistlib.dump(cfg, fh)

    for entry in cfg["ACPI"]["Add"]:
        if entry.get("Enabled") and not os.path.exists(os.path.join(oc, "ACPI", entry["Path"])):
            problems.append(f"ACPI table missing: {entry['Path']}")
    for entry in cfg["Kernel"]["Add"]:
        if not entry.get("Enabled"):
            continue
        bundle = os.path.join(oc, "Kexts", entry["BundlePath"])
        if not os.path.isdir(bundle):
            problems.append(f"kext missing: {entry['BundlePath']}")
            continue
        exe = entry.get("ExecutablePath") or ""
        if exe and not os.path.exists(os.path.join(bundle, exe)):
            problems.append(f"kext executable missing: {entry['BundlePath']}/{exe}")
    for entry in cfg["UEFI"]["Drivers"]:
        if entry.get("Enabled") and not os.path.exists(os.path.join(oc, "Drivers", entry["Path"])):
            problems.append(f"UEFI driver missing: {entry['Path']}")

    shutil.rmtree(scratch, ignore_errors=True)

    still_placeholder = [k for k, v in PLACEHOLDERS.items() if generic.get(k) == v]
    print(f"EFI assembled in {out}")
    print(f"kexts enabled in config: {sum(1 for e in cfg['Kernel']['Add'] if e.get('Enabled'))}")
    if still_placeholder:
        print("SMBIOS fields still at placeholder values: " + ", ".join(still_placeholder))
        print("  -> generate your own before booting (config/SMBIOS.md)")
    for n in notes:
        print("note: " + n)
    if problems:
        print(f"{len(problems)} problem(s):")
        for p in problems:
            print("  - " + p)
        return 1
    print("all tables, kexts and drivers referenced by config.plist are present")
    print("next: run ocvalidate on EFI/OC/config.plist")
    return 0


if __name__ == "__main__":
    sys.exit(main())
