#!/usr/bin/env python3
"""WhatsApp account-information export parser v2 (stdlib only, Termux OK)
Handles both export layouts (label_values / wa_* keys).
Usage: python wa_export_forensics.py <export.zip | dir> [-o OUTDIR]
Outputs: hashes.txt, timeline.csv, devices.csv, report.txt
Third-party data (contacts/groups) is counted only, never written out.
"""
import argparse, csv, datetime as dt, hashlib, json, os, re, sys, tempfile, zipfile


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def fix(s):
    try:
        return s.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s


def walk_fix(o):
    if isinstance(o, dict):
        return {fix(k): walk_fix(v) for k, v in o.items()}
    if isinstance(o, list):
        return [walk_fix(x) for x in o]
    return fix(o) if isinstance(o, str) else o


def utc(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def is_ts(v):
    return isinstance(v, int) and not isinstance(v, bool) and 1_000_000_000 < v < 3_000_000_000


def collect_ts(o, src, path="", out=None):
    out = [] if out is None else out
    if isinstance(o, dict):
        label = o.get("label")
        for k, v in o.items():
            if k == "timestamp_value" and is_ts(v):
                out.append((v, src, label or path))
            elif k != "label":
                collect_ts(v, src, f"{path}/{k}", out)
    elif isinstance(o, list):
        for x in o:
            collect_ts(x, src, path, out)
    elif is_ts(o):
        out.append((o, src, path))
    return out


def flat(d):
    r = {}
    for x in d:
        if isinstance(x, dict) and "label" in x:
            r[x["label"]] = x.get("value", x.get("timestamp_value", ""))
    return r


def load(root, rel):
    p = os.path.join(root, rel)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return walk_fix(json.load(f))


def entries(obj):
    """Every list item (string, or dict with 'value') found under any key, any layout."""
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "media":
                continue
            if isinstance(v, list):
                for x in v:
                    if isinstance(x, str):
                        out.append(x)
                    elif isinstance(x, dict) and isinstance(x.get("value"), str) and x["value"]:
                        out.append(x["value"])
            elif isinstance(v, dict):
                out += entries(v)
    return out


def classify(items):
    """Counts only: number+username, number only, username only."""
    both = sum(1 for s in items if re.match(r"^\(\d+,\s*.+\)$", s))
    num = sum(1 for s in items if re.fullmatch(r"\d{6,}", s))
    return len(items), both, num, len(items) - both - num


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("-o", "--out", default="wa_forensics_out")
    a = ap.parse_args()

    tmp, root = None, a.source
    if os.path.isfile(a.source) and zipfile.is_zipfile(a.source):
        tmp = tempfile.TemporaryDirectory()
        with zipfile.ZipFile(a.source) as z:
            z.extractall(tmp.name)
        root = tmp.name
    elif not os.path.isdir(a.source):
        sys.exit("source must be a .zip or a directory")
    # tolerate one extra wrapper folder
    if not os.path.isdir(os.path.join(root, "whatsapp_account_information")):
        for d in os.listdir(root):
            if os.path.isdir(os.path.join(root, d, "whatsapp_account_information")):
                root = os.path.join(root, d)
                break
    os.makedirs(a.out, exist_ok=True)

    with open(os.path.join(a.out, "hashes.txt"), "w", encoding="utf-8") as h:
        if os.path.isfile(a.source):
            h.write(f"{sha256(a.source)}  {os.path.basename(a.source)}  (original archive)\n")
        for d, _, fs in sorted(os.walk(root)):
            for fn in sorted(fs):
                p = os.path.join(d, fn)
                h.write(f"{sha256(p)}  {os.path.relpath(p, root)}\n")

    events = []
    for d, _, fs in os.walk(root):
        for fn in fs:
            if fn.endswith(".json"):
                rel = os.path.relpath(os.path.join(d, fn), root)
                try:
                    events += collect_ts(load(root, rel), rel)
                except Exception as e:
                    print(f"[!] {rel}: {e}", file=sys.stderr)
    events.sort()
    with open(os.path.join(a.out, "timeline.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["utc", "epoch", "source_file", "label_or_path"])
        for ts, src, lab in events:
            w.writerow([utc(ts), ts, src, lab])

    devs = {}
    st = load(root, "whatsapp_settings/account_settings.json")
    ws = (st or {}).get("wa_settings", {})
    for x in ws.get("device_info", []):
        devs.setdefault(str(x.get("device_id")), {}).update(
            app_version=x.get("app_version"), os=x.get("operating_system_version"),
            manufacturer=x.get("device_manufacturer"), model=x.get("device_model"))
    ui = load(root, "whatsapp_account_information/user_information.json")
    for item in (ui or {}).get("label_values", []):
        for v in item.get("vec", []) if isinstance(item, dict) else []:
            r = flat(v.get("dict", []))
            if not r:
                continue
            did = str(list(r.values())[0])
            last_ip = next((val for k, val in r.items() if "IP" in k and val and "السابق" in k), "")
            last_seen = next((val for k, val in r.items() if "آخر نشاط" in k), "")
            devs.setdefault(did, {}).update(
                last_ip=last_ip, last_activity_utc=utc(last_seen) if is_ts(last_seen) else "")
    cols = ["device_id", "manufacturer", "model", "os", "app_version", "last_ip", "last_activity_utc"]
    with open(os.path.join(a.out, "devices.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for did, d in sorted(devs.items()):
            w.writerow([did] + [d.get(c, "") for c in cols[1:]])

    reg = flat((load(root, "whatsapp_account_information/registration_information.json") or {}).get("label_values", []))
    usr = flat((ui or {}).get("label_values", []))
    nc, c_both, c_num, c_usr = classify(entries(load(root, "whatsapp_connections/contacts.json") or {}))
    ng = len(entries(load(root, "whatsapp_connections/groups.json") or {}))

    L = ["== WhatsApp export summary =="]
    L += [f"{k}: {v}" for k, v in list(usr.items())[:1]]
    L += [f"{k}: {v}" for k, v in reg.items() if not isinstance(v, int) and v not in ("", None)]
    L += [f"linked devices: {len(devs)}",
          f"contacts: {nc} (number+username {c_both}, number only {c_num}, username only {c_usr})",
          f"groups: {ng}", f"timestamps: {len(events)}"]
    for did, d in sorted(devs.items()):
        L.append(f"  device {did}: {d.get('manufacturer') or '-'} {d.get('model') or '-'} | {d.get('app_version')} | {d.get('last_ip', '')} | {d.get('last_activity_utc', '')}")
    plat, name = reg.get("المنصة", ""), str(reg.get("اسم الجهاز", ""))
    if "android" in plat.lower() and ("iphone" in name.lower() or "ipad" in name.lower()):
        L.append(f"[!] platform/device-name mismatch: {plat} vs {name}")
    reg_ts = next((v for k, v in reg.items() if "التسجيل" in k and is_ts(v)), None)
    early = [t for t, s, l in events if reg_ts and t < reg_ts and ("terms" in s or "accounts_center" in s)]
    if early:
        L.append(f"[!] {len(early)} event(s) predate registration time {utc(reg_ts)} (possible re-registration)")
    if any(not d.get("manufacturer") and "web" in str(d.get("app_version", "")).lower() for d in devs.values()):
        L.append("[!] WhatsApp Web session present - confirm you recognise it")
    txt = "\n".join(L)
    open(os.path.join(a.out, "report.txt"), "w", encoding="utf-8").write(txt + "\n")
    print(txt)
    print(f"\nWritten to: {os.path.abspath(a.out)}")
    if tmp:
        tmp.cleanup()


if __name__ == "__main__":
    main()
