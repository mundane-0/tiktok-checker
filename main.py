import argparse
import json
import os
import queue
import random
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Optional

import requests

# Sources merged from the discord-checker project (public proxy lists, refreshed often).
PROXY_SOURCES = [
    "https://raw.githubusercontent.com/proxifly/free-proxy-list/main/proxies/protocols/http/data.txt",
    "https://raw.githubusercontent.com/proxifly/free-proxy-list/main/proxies/protocols/https/data.txt",
    "https://raw.githubusercontent.com/proxifly/free-proxy-list/main/proxies/protocols/socks5/data.txt",
    "https://raw.githubusercontent.com/FusionProxies/free-proxy-list/main/proxies/http.txt",
    "https://raw.githubusercontent.com/proxy-free/free-proxy-list/main/all.txt",
    "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-http.txt",
    "https://raw.githubusercontent.com/proxmint/free-proxy-list/main/proxies/all.txt",
    "https://raw.githubusercontent.com/hookzof/socks5_list/master/proxy.txt",
    "https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt",
    "https://raw.githubusercontent.com/proxyscrape/free-proxy-list/main/proxies/protocols/http/data.txt",
    "https://raw.githubusercontent.com/proxyscrape/free-proxy-list/main/proxies/protocols/https/data.txt",
    "https://raw.githubusercontent.com/proxyscrape/free-proxy-list/main/proxies/protocols/socks5/data.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks5.txt",
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
    "https://raw.githubusercontent.com/TheSpeedX/SOCKS-List/master/socks5.txt",
    "https://raw.githubusercontent.com/mmpx12/proxy-list/master/http.txt",
    "https://raw.githubusercontent.com/mmpx12/proxy-list/master/https.txt",
    "https://raw.githubusercontent.com/mmpx12/proxy-list/master/socks5.txt",
    "https://raw.githubusercontent.com/roosterkid/openproxylist/main/HTTPS_RAW.txt",
    "https://raw.githubusercontent.com/roosterkid/openproxylist/main/SOCKS5_RAW.txt",
    "https://raw.githubusercontent.com/vakhov/fresh-proxy-list/master/http.txt",
    "https://raw.githubusercontent.com/vakhov/fresh-proxy-list/master/https.txt",
    "https://raw.githubusercontent.com/vakhov/fresh-proxy-list/master/socks5.txt",
    "https://raw.githubusercontent.com/sunny9577/proxy-scraper/master/proxies.txt",
    "https://raw.githubusercontent.com/zloi-user/hideip.me/main/http.txt",
    "https://raw.githubusercontent.com/zloi-user/hideip.me/main/https.txt",
    "https://raw.githubusercontent.com/zloi-user/hideip.me/main/connect.txt",
    "https://raw.githubusercontent.com/zloi-user/hideip.me/main/socks5.txt",
    "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-https.txt",
    "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-socks5.txt",
]

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
)

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.]{2,24}$")

# Where the username list files are looked for by default (the user's real Downloads folder).
DEFAULT_LISTS_DIR = os.path.join(os.path.expanduser("~"), "Downloads")


def normalize_proxy(line: str) -> Optional[str]:
    line = line.strip().lstrip("\ufeff")
    if not line or line.startswith("#"):
        return None
    lower = line.lower()
    if lower.startswith(("http://", "https://", "socks5://", "socks4://")):
        # requests supports socks only with pysocks installed; keep socks5 if present.
        if lower.startswith("socks4://"):
            return None
        return line
    # ip:port:Country or ip:port
    parts = line.split(":")
    if len(parts) >= 3 and not parts[2].isdigit():
        line = parts[0] + ":" + parts[1]
        parts = line.split(":")
    if len(parts) == 2 and parts[0] and parts[1].isdigit():
        return "http://" + line
    if len(parts) == 4:
        host, port, user, pwd = parts
        if host and port:
            return f"http://{user}:{pwd}@{host}:{port}"
    return None


def load_proxies_file(path: str) -> list[str]:
    if not os.path.exists(path):
        return []
    seen = set()
    out = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            p = normalize_proxy(line)
            if p and p not in seen:
                seen.add(p)
                out.append(p)
    return out


def download_proxies(timeout: int = 15) -> list[str]:
    seen = set()
    out = []

    def fetch(url: str) -> list[str]:
        try:
            r = requests.get(url, timeout=timeout, headers={"User-Agent": USER_AGENT})
            if r.status_code != 200:
                return []
            res = []
            for line in r.text.splitlines():
                p = normalize_proxy(line)
                if p:
                    res.append(p)
            return res
        except Exception:
            return []

    # simple parallel fetch with threads (stdlib only beyond requests)
    results: list[list[str]] = []
    lock = threading.Lock()
    threads = []

    def worker(url: str):
        items = fetch(url)
        with lock:
            results.append(items)

    for url in PROXY_SOURCES:
        t = threading.Thread(target=worker, args=(url,), daemon=True)
        t.start()
        threads.append(t)
    for t in threads:
        t.join(timeout=timeout + 2)

    for items in results:
        for p in items:
            if p not in seen:
                seen.add(p)
                out.append(p)
    return out


@dataclass
class Stats:
    available: int = 0
    taken: int = 0
    banned: int = 0
    invalid: int = 0
    errors: int = 0
    checked: int = 0
    lock: threading.Lock = field(default_factory=threading.Lock)


class ProxyPool:
    def __init__(self, proxies: list[str]):
        self.proxies = list(proxies)
        random.shuffle(self.proxies)
        self.dead = set()
        self.idx = 0
        self.lock = threading.Lock()

    def next(self) -> Optional[str]:
        with self.lock:
            if not self.proxies:
                return None
            n = len(self.proxies)
            for _ in range(n):
                p = self.proxies[self.idx % n]
                self.idx = (self.idx + 1) % n
                if p not in self.dead:
                    return p
            # reset dead proxies (many are only temporarily bad)
            self.dead.clear()
            random.shuffle(self.proxies)
            self.idx = 1 % len(self.proxies)
            return self.proxies[0]

    def mark_bad(self, proxy: Optional[str]):
        if not proxy:
            return
        with self.lock:
            self.dead.add(proxy)

    def __len__(self) -> int:
        with self.lock:
            return sum(1 for p in self.proxies if p not in self.dead)


def oembed_exists(username: str, timeout: int = 10) -> Optional[bool]:
    """Secondary check: TikTok oembed returns 200 for existing public profiles, 400 otherwise.
    Returns True/False, or None if the check itself failed."""
    url = f"https://www.tiktok.com/oembed?url=https://www.tiktok.com/@{username}"
    try:
        r = requests.get(url, timeout=timeout, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        if r.status_code == 200 and '"author_url"' in r.text:
            return True
        if r.status_code == 400:
            return False
        # 403/429/5xx etc - inconclusive
        return None
    except requests.RequestException:
        return None


def classify_page(username: str, html: str) -> tuple[str, str]:
    """Return (state, reason).

    States: available, taken, banned, invalid, unknown
    """
    lower = html.lower()
    # embedded user-detail JSON is the most reliable signal in the page
    # taken / existing user
    if f'"uniqueid":"{username.lower()}"' in lower:
        return "taken", "profile exists"

    m = re.search(r'"webapp\.user-detail"\s*:\s*\{(.*?)\}\s*,\s*"webapp\.a-b"', html, re.S)
    if m:
        block = m.group(1)
        if '"uniqueId"' in block and '"userInfo"' in block:
            return "taken", "profile exists"
        code_m = re.search(r'"statusCode"\s*:\s*(\d+)', block)
        msg_m = re.search(r'"statusMsg"\s*:\s*"([^"]*)"', block)
        code = code_m.group(1) if code_m else None
        msg = (msg_m.group(1) if msg_m else "").lower()
        if code == "10221":
            if "banned" in msg:
                return "banned", msg or "user banned"
            # no userInfo + 10221 = no profile found. Could be available, but could also be
            # reserved/banned/hidden. We only trust this when the structured block is present.
            return "not_found", "no profile (statusCode 10221)"
        if code == "10202":
            return "invalid", msg or "invalid username"
        if code == "10203":
            return "banned", msg or "banned"
        if code and code != "0":
            return "unknown", f"statusCode {code} {msg}".strip()

    # No structured signal. Do NOT guess from generic strings like "couldn't find this account"
    # because that text appears in page bundles even for existing users / broken proxy pages.
    return "unknown", "unrecognized response"


def check_username(username: str, proxy_pool: ProxyPool, timeout: int = 12) -> tuple[str, str, Optional[str]]:
    """Return (state, reason, proxy_used). state may be error."""
    url = f"https://www.tiktok.com/@{username}"
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "close",
    }
    last_reason = "no attempt"
    for _ in range(4):
        proxy = proxy_pool.next()
        proxies = {"http": proxy, "https": proxy} if proxy else None
        try:
            r = requests.get(url, headers=headers, proxies=proxies, timeout=timeout, allow_redirects=True)
            if r.status_code == 429:
                proxy_pool.mark_bad(proxy)
                last_reason = "rate limited (429)"
                time.sleep(0.5)
                continue
            if r.status_code in (403, 407):
                proxy_pool.mark_bad(proxy)
                last_reason = f"http {r.status_code}"
                continue
            if r.status_code >= 500:
                last_reason = f"http {r.status_code}"
                continue
            if r.status_code == 404:
                # older behavior; rare now but keep
                return "available", "http 404", proxy
            if r.status_code != 200:
                last_reason = f"http {r.status_code}"
                continue
            state, reason = classify_page(username, r.text)
            if state == "unknown":
                # could be blocked page / captcha / incomplete response
                last_reason = reason
                proxy_pool.mark_bad(proxy)
                continue

            # Secondary confirmation via oembed to catch false positives from bad/partial pages.
            # oembed returns 200+author_url for existing public profiles, 400 for missing ones.
            if state in ("not_found", "invalid", "banned"):
                oe = oembed_exists(username, timeout=min(timeout, 10))
                if oe is True:
                    # Profile exists publicly -> definitely taken (page was misleading/blocked)
                    return "taken", "profile exists (oembed)", proxy
                if oe is False:
                    if state == "not_found":
                        return "available", "no profile found", proxy
                    # invalid/banned but oembed says no profile: keep original classification
                    return state, reason, proxy
                # oembed inconclusive (rate-limited/blocked) -> don't guess
                last_reason = f"{reason} (oembed inconclusive)"
                proxy_pool.mark_bad(proxy)
                continue

            return state, reason, proxy
        except requests.RequestException as e:
            proxy_pool.mark_bad(proxy)
            last_reason = str(e.__class__.__name__)
            continue
    return "error", last_reason, None


def save_line(path: str, text: str, lock: threading.Lock):
    with lock:
        with open(path, "a", encoding="utf-8") as f:
            f.write(text + "\n")


def worker(name_q: "queue.Queue[str]", proxy_pool: ProxyPool, stats: Stats, args, file_lock: threading.Lock):
    while True:
        try:
            username = name_q.get_nowait()
        except queue.Empty:
            return
        try:
            username = username.strip().lstrip("@").lower()
            if not username:
                continue
            if not USERNAME_RE.match(username):
                with stats.lock:
                    stats.invalid += 1
                    stats.checked += 1
                if args.show_invalid:
                    print(f"[!] INVALID   {username}")
                continue

            state, reason, _proxy = check_username(username, proxy_pool, timeout=args.timeout)

            if state == "error":
                # one direct retry as fallback
                direct_pool = ProxyPool([])
                state2, reason2, _ = check_username(username, direct_pool, timeout=args.timeout)
                if state2 != "error":
                    state, reason = state2, reason2

            with stats.lock:
                stats.checked += 1
                if state == "available":
                    stats.available += 1
                    print(f"[?] NO PROFILE  {username}  (no public profile found - may still be reserved/unclaimable)")
                    save_line(args.output, username, file_lock)
                elif state == "taken":
                    stats.taken += 1
                    if args.show_taken:
                        print(f"[-] TAKEN      {username}")
                elif state == "banned":
                    stats.banned += 1
                    if args.show_banned:
                        print(f"[x] BANNED     {username} ({reason})")
                elif state == "invalid":
                    stats.invalid += 1
                    if args.show_invalid:
                        print(f"[!] INVALID    {username} ({reason})")
                else:
                    stats.errors += 1
                    if args.show_errors:
                        print(f"[?] ERROR      {username} ({reason})")
        finally:
            name_q.task_done()


def collect_txt_files(directory: str, exclude: Optional[str] = None) -> list[str]:
    """Return every .txt file inside a directory (sorted), optionally skipping one path."""
    if not os.path.isdir(directory):
        return []
    out = []
    for f in sorted(os.listdir(directory)):
        fp = os.path.join(directory, f)
        if not f.endswith(".txt") or not os.path.isfile(fp):
            continue
        if exclude is not None and os.path.abspath(fp) == os.path.abspath(exclude):
            continue
        out.append(fp)
    return out


def load_usernames(paths: list[str]) -> list[str]:
    """Load usernames from a list of files (dedup, order preserved)."""
    seen = set()
    out = []
    for path in paths:
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    name = line.strip().lstrip("@").lower()
                    if not name or name in seen:
                        continue
                    seen.add(name)
                    out.append(name)
        except OSError:
            continue
    return out


def _count_lines(path: str) -> int:
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return sum(1 for line in f if line.strip())
    except OSError:
        return 0


def select_input_files(files: list[str]) -> Optional[list[str]]:
    """Interactively choose which of the candidate files to load.
    Indices are 0-based: '0', '1', ... or 'all', or 'q' to quit."""
    if not files:
        return None

    # Discord-style menu
    G = "\033[92m"  # green
    W = "\033[97m"  # white/bright
    GRAY = "\033[90m"
    X = "\033[0m"

    print()
    print(f"  {G}◆ LOAD{X}  Choose a list file:")
    print()
    for i, f in enumerate(files):
        name = os.path.basename(f)
        lines = _count_lines(f)
        print(f"  {G}[{i}]{X}   {name:<45} {GRAY}{lines} lines{X}")
    print()
    print(f"  {G}choice (index, 0,1,... 'all', q to cancel) > {X}", end="", flush=True)

    while True:
        try:
            choice = input().strip()
        except EOFError:
            return files
        if not choice or choice.lower() == "all":
            return files
        if choice.lower() == "q":
            return None
        selected = []
        seen = set()
        valid = True
        for token in choice.replace(" ", "").split(","):
            if token.isdigit() and 0 <= int(token) < len(files):
                f = files[int(token)]
                if f not in seen:
                    seen.add(f)
                    selected.append(f)
            else:
                valid = False
        if not valid:
            print(f"  {G}Invalid choice. Try again > {X}", end="", flush=True)
            continue
        if not selected:
            print(f"  {G}Nothing selected. Try again > {X}", end="", flush=True)
            continue
        return selected


def ensure_downloads_dir(directory: str = "downloads") -> str:
    if not os.path.isdir(directory):
        os.makedirs(directory, exist_ok=True)
    return directory


def main():
    parser = argparse.ArgumentParser(description="TikTok username checker (improved)")
    parser.add_argument("-f", "--file", default=None, help="Input usernames file, or a folder to load (default: scans ~/Downloads and lets you pick)")
    parser.add_argument("-o", "--output", default="available.txt", help="Output file for available usernames")
    parser.add_argument("-t", "--threads", type=int, default=20, help="Number of worker threads (default: 20)")
    parser.add_argument("--timeout", type=int, default=12, help="Request timeout seconds (default: 12)")
    parser.add_argument("--no-proxies", action="store_true", help="Do not use proxies")
    parser.add_argument("--download-proxies", action="store_true", help="Download/refresh proxy list into downloads/proxy.txt before run")
    parser.add_argument("--proxy-file", default="downloads/proxy.txt", help="Proxy list file (default: downloads/proxy.txt)")
    parser.add_argument("--show-taken", action="store_true", help="Print taken usernames")
    parser.add_argument("--show-banned", action="store_true", help="Print banned usernames")
    parser.add_argument("--show-invalid", action="store_true", help="Print invalid usernames")
    parser.add_argument("--show-errors", action="store_true", help="Print errors")
    parser.add_argument("--limit", type=int, default=0, help="Only check first N usernames (0 = all)")
    args = parser.parse_args()

    ensure_downloads_dir()  # make sure the downloads/ folder exists

    input_path = args.file if args.file is not None else DEFAULT_LISTS_DIR
    if os.path.isdir(input_path):
        # Scan the folder for .txt lists (skipping the proxy file) and let the user pick
        candidates = collect_txt_files(input_path, exclude=args.proxy_file)
        if not candidates:
            print(f"[!] No .txt list files found in {input_path}")
            print("[i] Put one username per line in a .txt file inside your Downloads folder.")
            return
        selected = select_input_files(candidates)
        if selected is None:
            return
        input_files = selected
    elif os.path.isfile(input_path):
        input_files = [input_path]
    else:
        print(f"[!] Input not found: {input_path}")
        print("[i] Put one username per line in a .txt file inside downloads/.")
        return

    usernames = load_usernames(input_files)
    if not usernames:
        print("[!] No usernames found in the selected list(s).")
        print("[i] Put one username per line in a .txt file inside downloads/.")
        return
    if args.limit and args.limit > 0:
        usernames = usernames[: args.limit]

    proxies: list[str] = []
    if not args.no_proxies:
        if args.download_proxies or not os.path.exists(args.proxy_file):
            print("[i] Downloading proxy lists...")
            proxies = download_proxies()
            if proxies:
                with open(args.proxy_file, "w", encoding="utf-8") as f:
                    f.write("\n".join(proxies) + "\n")
                print(f"[i] Saved {len(proxies)} proxies to {args.proxy_file}")
            else:
                print("[!] Proxy download failed, falling back to local proxy.txt if present")
                proxies = load_proxies_file(args.proxy_file)
        else:
            proxies = load_proxies_file(args.proxy_file)

    proxy_pool = ProxyPool(proxies)
    if proxies:
        print(f"[i] Loaded {len(proxy_pool)} proxies")
    else:
        print("[i] Running without proxies (slower / easier to rate-limit)")

    # reset output
    open(args.output, "w", encoding="utf-8").close()

    q: "queue.Queue[str]" = queue.Queue()
    for u in usernames:
        q.put(u)

    stats = Stats()
    file_lock = threading.Lock()
    threads = []
    thread_count = max(1, min(args.threads, 200))
    start = time.time()

    print(f"[i] Checking {len(usernames)} usernames with {thread_count} threads...")

    for _ in range(thread_count):
        t = threading.Thread(target=worker, args=(q, proxy_pool, stats, args, file_lock), daemon=True)
        t.start()
        threads.append(t)

    try:
        while any(t.is_alive() for t in threads):
            time.sleep(0.2)
    except KeyboardInterrupt:
        print("\n[!] Stopping...")

    elapsed = time.time() - start
    rate = (stats.checked / elapsed) if elapsed > 0 else 0
    print()
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print(f"[i] Done. Checked: {stats.checked} | NoProfile: {stats.available} | Taken: {stats.taken} | Banned: {stats.banned} | Invalid: {stats.invalid} | Errors: {stats.errors} | Time: {elapsed:.1f}s | {rate:.1f}/s")
    print(f"[i] Results saved to {args.output}")
    print("[i] Note: 'NoProfile' = no public profile found. TikTok may still refuse the name (reserved/banned/short/locked). Verify in the app.")


if __name__ == "__main__":
    main()
