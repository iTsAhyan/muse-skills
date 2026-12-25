#!/usr/bin/env python3
"""skillctl — fast search / install / uninstall for the Muse 300 Core Skills catalog.

Stdlib only. Install = copy skills/<id>/ into ~/workspace/custom-skills/<id>/
with a .skillctl marker + record in installed.json. Uninstall only removes
directories skillctl installed (marker present); pre-existing custom skills
are never touched.
"""
import json, os, platform, re, shutil, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CATALOG = ROOT / "skills.json"
INSTALLED_FILE = ROOT / "installed.json"
CUSTOM_SKILLS = Path.home() / "workspace" / "custom-skills"
MARKER = ".skillctl"

def load_catalog():
    return json.loads(CATALOG.read_text())["skills"]

def load_installed():
    if INSTALLED_FILE.exists():
        try:
            return json.loads(INSTALLED_FILE.read_text())
        except json.JSONDecodeError:
            return {}
    return {}

def save_installed(data):
    INSTALLED_FILE.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")

def resolve(skills, key):
    """Accept number (7, 007), full id, or unique slug/name fragment."""
    key = str(key).strip().lower()
    if key.isdigit():
        n = int(key)
        for s in skills:
            if s["number"] == n:
                return s
        return None
    for s in skills:
        if s["id"] == key:
            return s
    matches = [s for s in skills if s["id"].split("-", 1)[1] == key]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        print(f"Ambiguous '{key}' — matches: " + ", ".join(m["id"] for m in matches))
        print("Use the full id or the skill number.")
        return None
    return None

def dir_size(path):
    total = 0
    for p in Path(path).rglob("*"):
        if p.is_file() and ".git" not in p.parts:
            try:
                total += p.stat().st_size
            except OSError:
                pass
    return total

def human(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{n} B"
        n /= 1024

def cmd_search(query):
    t0 = time.perf_counter()
    skills = load_catalog()
    q = query.lower().strip()
    words = re.findall(r"[a-z0-9]+", q)
    synonyms = {"seo": "search engine optimization", "bgm": "background music",
                "ai": "agent", "app": "application", "web": "website",
                "yt": "video", "thumb": "thumbnail"}
    scored = []
    for s in skills:
        name, cat = s["name"].lower(), s["category"].lower()
        score = 0
        for w in words:
            if w in synonyms and synonyms[w] in name:
                score += 30
        if q == name: score += 100
        if q in name: score += 50
        if name.startswith(q): score += 20
        for w in words:
            if w in name.split() or any(tok.startswith(w) for tok in re.findall(r"[a-z0-9]+", name)):
                score += 10
            elif w in name:
                score += 5
            if w in cat:
                score += 2
            if w in s["keywords"]:
                score += 1
        if score:
            scored.append((score, s))
    scored.sort(key=lambda x: (-x[0], x[1]["number"]))
    ms = (time.perf_counter() - t0) * 1000
    installed = load_installed()
    for score, s in scored[:30]:
        badge = " [installed]" if s["id"] in installed else ""
        print(f"{s['number']:3d}. {s['name']}  ({s['id']})  — Cat {s['category_number']:02d} {s['category']}{badge}")
    print(f"-- {len(scored)} match(es) in {ms:.2f} ms")

def cmd_list(cat=None):
    skills = load_catalog()
    installed = load_installed()
    for s in skills:
        if cat and s["category_number"] != cat:
            continue
        badge = " [installed]" if s["id"] in installed else ""
        print(f"{s['number']:3d}. {s['name']}  ({s['id']}){badge}")

def cmd_install(key):
    skills = load_catalog()
    s = resolve(skills, key)
    if not s:
        print(f"Not found: {key}"); return 1
    src = ROOT / "skills" / s["id"]
    dst = CUSTOM_SKILLS / s["id"]
    installed = load_installed()
    if dst.exists():
        if (dst / MARKER).exists():
            print(f"Already installed: {s['id']}"); return 0
        print(f"Refusing: {dst} exists and was not installed by skillctl."); return 1
    CUSTOM_SKILLS.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    shutil.copytree(src, dst)
    (dst / MARKER).write_text(json.dumps(
        {"id": s["id"], "number": s["number"],
         "installed_at": datetime.now(timezone.utc).isoformat()}, indent=1) + "\n")
    installed[s["id"]] = {"number": s["number"], "name": s["name"],
                          "installed_at": datetime.now(timezone.utc).isoformat(),
                          "path": str(dst)}
    save_installed(installed)
    ms = (time.perf_counter() - t0) * 1000
    print(f"Installed #{s['number']} {s['name']} -> {dst}  ({ms:.2f} ms)")
    return 0

def cmd_uninstall(key):
    skills = load_catalog()
    s = resolve(skills, key)
    if not s:
        print(f"Not found: {key}"); return 1
    dst = CUSTOM_SKILLS / s["id"]
    installed = load_installed()
    if not dst.exists():
        installed.pop(s["id"], None); save_installed(installed)
        print(f"Not installed: {s['id']}"); return 0
    if not (dst / MARKER).exists():
        print(f"Refusing to remove {dst}: no skillctl marker (pre-existing skill, not ours).")
        return 1
    shutil.rmtree(dst)
    installed.pop(s["id"], None); save_installed(installed)
    print(f"Uninstalled #{s['number']} {s['name']} (removed {dst})")
    return 0

def cmd_installed():
    installed = load_installed()
    if not installed:
        print("No skills installed by skillctl."); return
    for sid, info in sorted(installed.items(), key=lambda kv: kv[1]["number"]):
        print(f"{info['number']:3d}. {info['name']}  ({sid})  since {info['installed_at']}")
    print(f"-- {len(installed)} installed")

def cmd_status():
    skills = load_catalog()
    installed = load_installed()
    usage = shutil.disk_usage(Path.home())
    print(f"Catalog: {len(skills)} skills, 10 categories x 30")
    print(f"Installed by skillctl: {len(installed)}")
    print(f"Repo size (excl .git): {human(dir_size(ROOT))}")
    print(f"custom-skills size: {human(dir_size(CUSTOM_SKILLS)) if CUSTOM_SKILLS.exists() else '0 B'}")
    print(f"Disk: {human(usage.used)} used / {human(usage.total)} total, {human(usage.free)} free")

def write_stats():
    skills = load_catalog()
    installed = load_installed()
    usage = shutil.disk_usage(Path.home())
    def sh(cmd):
        try: return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5).stdout.strip()
        except Exception: return ""
    cpu_model = sh("grep -m1 'model name' /proc/cpuinfo | cut -d: -f2").strip()
    mem_total = int(sh("grep MemTotal /proc/meminfo | awk '{print $2}'") or 0) * 1024
    mem_avail = int(sh("grep MemAvailable /proc/meminfo | awk '{print $2}'") or 0) * 1024
    system = {
        "cpu_model": cpu_model,
        "cpu_cores": os.cpu_count(),
        "ram_total_bytes": mem_total,
        "ram_available_bytes": mem_avail,
        "gpu": sh("nvidia-smi -L 2>/dev/null") or "No dedicated GPU (CPU only)",
        "os": platform.platform(),
        "python": platform.python_version(),
        "hostname": platform.node(),
    }
    stats = {
        "system": system,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_skills": len(skills), "categories": 10,
        "installed_count": len(installed),
        "installed_ids": sorted(installed.keys()),
        "repo_bytes": dir_size(ROOT),
        "custom_skills_bytes": dir_size(CUSTOM_SKILLS) if CUSTOM_SKILLS.exists() else 0,
        "disk_total_bytes": usage.total, "disk_used_bytes": usage.used,
        "disk_free_bytes": usage.free,
    }
    (ROOT / "stats.json").write_text(json.dumps(stats, indent=1) + "\n")
    print(json.dumps(stats, indent=1))

def main(argv):
    if len(argv) < 2:
        print(__doc__); print("Commands: search <query> | list [cat] | install <id|number> | "
              "uninstall <id|number> | installed | status | stats"); return 0
    cmd, args = argv[1], argv[2:]
    if cmd == "search" and args: cmd_search(" ".join(args))
    elif cmd == "list": cmd_list(int(args[0]) if args else None)
    elif cmd == "install" and args: return cmd_install(args[0])
    elif cmd == "uninstall" and args: return cmd_uninstall(args[0])
    elif cmd == "installed": cmd_installed()
    elif cmd == "status": cmd_status()
    elif cmd == "stats": write_stats()
    else:
        print(f"Unknown/incomplete command: {' '.join(argv[1:])}"); return 2
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv))
