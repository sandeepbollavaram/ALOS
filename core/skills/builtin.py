"""
ALOS — Built-in Skills
Register all default skills. Add new skill classes here.
"""

from core.skills.base_skill import BaseSkill, tool
from core.skills.registry import SkillRegistry
import os
import subprocess


# ── Filesystem Skill ──────────────────────────────────────────────────────────

class FilesystemSkill(BaseSkill):
    name        = "filesystem"
    description = "Read files, list directories, and search for files on the local PC"
    version     = "1.0.0"
    enabled     = False   # Off by default — user enables in Skills panel

    @tool("Read a text file and return its contents (max 8 KB)")
    def read_file(self, path: str) -> str:
        path = os.path.expanduser(path)
        if not os.path.isfile(path):
            return f"File not found: {path}"
        size = os.path.getsize(path)
        if size > 8192:
            return f"File too large ({size} bytes). Max 8 KB."
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()

    @tool("List the contents of a directory")
    def list_dir(self, path: str) -> str:
        path = os.path.expanduser(path)
        if not os.path.isdir(path):
            return f"Directory not found: {path}"
        entries = sorted(os.listdir(path))
        lines = []
        for e in entries[:60]:
            full = os.path.join(path, e)
            tag  = "[DIR] " if os.path.isdir(full) else "      "
            lines.append(f"{tag}{e}")
        if len(entries) > 60:
            lines.append(f"... and {len(entries) - 60} more")
        return "\n".join(lines) or "(empty)"

    @tool("Search for files matching a pattern (e.g. '*.py')")
    def find_files(self, directory: str, pattern: str) -> str:
        import fnmatch
        directory = os.path.expanduser(directory)
        matches = []
        for root, dirs, files in os.walk(directory):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            for f in files:
                if fnmatch.fnmatch(f, pattern):
                    matches.append(os.path.join(root, f))
                if len(matches) >= 50:
                    break
            if len(matches) >= 50:
                break
        return "\n".join(matches) or f"No files matching '{pattern}' in {directory}"


# ── PC Control Skill ──────────────────────────────────────────────────────────

class PCControlSkill(BaseSkill):
    name        = "pc_control"
    description = "Control Windows system: volume, open apps, lock screen, media"
    version     = "1.0.0"
    enabled     = False

    @tool("Set system volume (0-100)")
    def set_volume(self, level: int) -> str:
        level = max(0, min(100, int(level)))
        # PowerShell nircmd-free volume via Windows Audio API
        script = (
            f"$obj = New-Object -ComObject WScript.Shell; "
            f"$vol = [Math]::Round({level} * 65535 / 100); "
            f"(New-Object -ComObject Shell.Application).Windows() | Out-Null; "
            f"Add-Type -TypeDefinition '"
            f"using System.Runtime.InteropServices; "
            f"[Guid(\"1CB9AD4C-DBFA-4c32-B178-C2F568A703B2\")] "
            f"[InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] "
            f"public interface IAudioEndpointVolume {{ void stub(); void stub2(); void stub3(); void stub4(); void stub5(); void stub6(); void stub7(); void stub8(); void SetMasterVolumeLevelScalar(float fLevel, ref System.Guid EventContext); }} "
            f"'; [Console]::Beep()"
        )
        # Simpler: use PowerShell's built-in
        try:
            cmd = (
                f"powershell -Command \"$vol = {level}/100; "
                f"[audio]::Volume = $vol 2>$null; "
                f"(New-Object -ComObject Shell.Application) | Out-Null\""
            )
            subprocess.run(
                ["powershell", "-Command",
                 f"$wsh = New-Object -ComObject WScript.Shell; "
                 f"for($i=0;$i -lt 50;$i++){{$wsh.SendKeys([char]174)}}; "
                 f"for($i=0;$i -lt {level//2};$i++){{$wsh.SendKeys([char]175)}}"],
                timeout=5, capture_output=True
            )
            return f"Volume set to {level}%"
        except Exception as e:
            return f"Volume error: {e}"

    @tool("Open an application by name (e.g. 'notepad', 'chrome', 'code')")
    def open_app(self, app_name: str) -> str:
        try:
            subprocess.Popen(app_name, shell=True)
            return f"Launched: {app_name}"
        except Exception as e:
            return f"Could not launch {app_name}: {e}"

    @tool("Lock the Windows screen immediately")
    def lock_screen(self) -> str:
        try:
            subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"])
            return "Screen locked."
        except Exception as e:
            return f"Lock error: {e}"

    @tool("Control media playback: play, pause, next, previous")
    def media_control(self, action: str) -> str:
        keys = {
            "play"    : chr(0xB3), "pause": chr(0xB3),
            "next"    : chr(0xB0), "previous": chr(0xB1),
            "stop"    : chr(0xB2),
        }
        key = keys.get(action.lower())
        if not key:
            return f"Unknown action: {action}. Use play/pause/next/previous/stop."
        try:
            import ctypes
            ctypes.windll.user32.keybd_event(ord(key), 0, 0, 0)
            ctypes.windll.user32.keybd_event(ord(key), 0, 2, 0)
            return f"Media: {action}"
        except Exception as e:
            return f"Media error: {e}"


# ── Web Search Skill ──────────────────────────────────────────────────────────

class WebSearchSkill(BaseSkill):
    name        = "web_search"
    description = "Search the web using a local browser (DuckDuckGo, no API key)"
    version     = "1.0.0"
    enabled     = False

    @tool("Search the web for a query and return top results")
    def search(self, query: str) -> str:
        try:
            import urllib.request, urllib.parse, re, html
            q   = urllib.parse.quote_plus(query)
            url = f"https://html.duckduckgo.com/html/?q={q}"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                body = resp.read().decode("utf-8", errors="replace")
            snippets = re.findall(r'<a class="result__snippet"[^>]*>(.*?)</a>', body)
            titles   = re.findall(r'<a class="result__a"[^>]*>(.*?)</a>', body)
            results  = []
            for t, s in zip(titles[:5], snippets[:5]):
                t = html.unescape(re.sub(r"<[^>]+>", "", t)).strip()
                s = html.unescape(re.sub(r"<[^>]+>", "", s)).strip()
                results.append(f"• {t}\n  {s}")
            return "\n\n".join(results) or "No results found."
        except Exception as e:
            return f"Search failed: {e}. Check internet connection."

    @tool("Open a URL in the default browser")
    def open_url(self, url: str) -> str:
        import webbrowser
        webbrowser.open(url)
        return f"Opened: {url}"


# ── Registration ──────────────────────────────────────────────────────────────

def register_all(engine=None, memory=None):
    """Called at startup to register all built-in skills."""
    for cls in [FilesystemSkill, PCControlSkill, WebSearchSkill]:
        SkillRegistry.register(cls, engine=engine, memory=memory)
