#!/usr/bin/env python3
"""Make the offline copy of the V15 Subcontractor Trackers workbook.

Input : the Google Sheet exported as .xlsx (Drive connector export).
Output: same workbook, every ref link (=HYPERLINK("https://drive.google.com/...","REF"))
        repointed to the ref's local folder in the Google Drive for desktop mirror,
        e.g. D:\\mirrored drive\\MAS\\GPD-V15-QTGC-MAS-ARC-037. Refs with no local
        folder keep their Drive link (listed in the JSON summary).

Usage (PC shell, folders under $HOME/mnt):
  python3 offline_trackers.py --src in.xlsx --mirror "$M" --win-root "D:/mirrored drive" --out out.xlsx
No data lives in this script (safe for the public repo).
"""
import argparse, datetime, json, os, re, sys
import openpyxl

LOG_DIRS = ["MAS", "PQN", "RFI", "CAL", "DS", "MST", "Drawing 09 10 2026"]
HL = re.compile(r'^=HYPERLINK\("([^"]*)"\s*,\s*"([^"]*)"\)\s*$', re.I)
REF = re.compile(r'((?:GPD-V1\d?-QTGC-)?(?:MAS|PQN|SD|RFI|CAL|DS|MST)-[A-Z]+-\d+)', re.I)


def folder_map(mirror):
    m = {}
    for d in LOG_DIRS:
        p = os.path.join(mirror, d)
        if not os.path.isdir(p):
            continue
        for n in os.listdir(p):
            if os.path.isdir(os.path.join(p, n)):
                k = n.strip().upper()
                m.setdefault(k, (d, n))
                short = re.sub(r'^GPD-V1\d?-QTGC-', '', k)
                m.setdefault(short, (d, n))
    return m


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--src", required=True)
    a.add_argument("--mirror", required=True)
    a.add_argument("--win-root", default="D:/mirrored drive")
    a.add_argument("--out", required=True)
    o = a.parse_args()

    fm = folder_map(o.mirror)
    win = o.win_root.replace("/", "\\").rstrip("\\")
    wb = openpyxl.load_workbook(o.src)
    done, missing = 0, set()
    for ws in wb:
        for row in ws.iter_rows():
            for c in row:
                v = c.value
                if not (isinstance(v, str) and v.startswith("=")):
                    continue
                h = HL.match(v)
                if not h or "drive.google.com" not in h.group(1):
                    continue
                label = h.group(2)
                r = REF.search(label)
                hit = None
                if r:
                    key = r.group(1).upper()
                    hit = fm.get(key) or fm.get(re.sub(r'^GPD-V1\d?-QTGC-', '', key))
                if not hit:
                    missing.add(label)
                    continue
                path = f"{win}\\{hit[0]}\\{hit[1]}"
                c.value = f'=HYPERLINK("{path}","{label}")'
                done += 1
    # stamp on the Registry tab
    reg = wb["Registry"] if "Registry" in wb.sheetnames else wb.worksheets[0]
    r = reg.max_row + 2
    reg.cell(r, 1).value = ("OFFLINE COPY – refreshed " + datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=4))).strftime("%d %b %Y %H:%M")
                            + ". Ref links open the local folders in " + win
                            + ". Live version: Google Sheet 'V15 Subcontractor Trackers (All)'.")
    reg.cell(r, 1).font = openpyxl.styles.Font(italic=True, color="7F7F7F", size=9)
    wb.active = wb.sheetnames.index(reg.title)
    wb.save(o.out)
    print(json.dumps({"out": o.out, "links_local": done, "kept_online": sorted(missing)}))


if __name__ == "__main__":
    sys.exit(main())
