# TikTok Username Checker (improved)

Fork/adaptation of [useragents/Proxyless-TikTok-Username-Checker](https://github.com/useragents/Proxyless-TikTok-Username-Checker), upgraded for speed and reliability.

## What changed vs original
- **Correct availability detection**: parses TikTok's embedded page data (`webapp.user-detail` / `statusCode`) instead of relying on HTTP `HEAD` status (TikTok often returns 200 for missing users now).
- **Proxy support**: loads proxies from `proxy.txt` or downloads/merges fresh public proxy lists (`--download-proxies`) like the Discord checker project.
- **Concurrency**: configurable worker threads (`-t`).
- **Safer output**: writes available names to `available.txt` immediately; prints summary stats.
- **Better classification**: `available`, `taken`, `banned`, `invalid`, `error` (with retries + direct fallback).
- **No Windows-only dependency**: removed `ctypes` title updates / `colorama` requirement for core run.

## Setup
```bash
pip install -r requirements.txt
```

## Usage
By default the checker scans the `downloads/` folder, lists the `.txt` files found there (the proxy file is skipped), and asks which ones to load:

```
[i] Found 2 list file(s):
  0) downloads/list1.txt
  1) downloads/list2.txt
Enter indices (comma-separated, e.g. 0,2), 'all', or 'q' to quit:
```

Type the indices to load (e.g. `0,1`, or `all`), or `q` to quit.

Examples:
```bash
# basic: scan downloads/, prompt for the list files to load
python3 main.py

# faster with proxies (downloads + merges public lists into proxy.txt)
python3 main.py --download-proxies -t 50 --show-banned

# use an existing proxy list
python3 main.py --proxy-file downloads/proxy.txt -t 30

# direct only (no proxies)
python3 main.py --no-proxies -t 5

# load a specific file directly (no prompt)
python3 main.py -f downloads/usernames.txt

# load every .txt in a folder (prompt with the indices)
python3 main.py -f downloads
```

Options:
- `-f/--file` input file, or a folder to load (default: scans `downloads/`)
- `-o/--output` available output (default `available.txt`)
- `-t/--threads` workers (default 20)
- `--timeout` request timeout seconds
- `--download-proxies` refresh `downloads/proxy.txt` from public sources
- `--no-proxies` disable proxies
- `--show-taken/--show-banned/--show-invalid/--show-errors` verbose logging
- `--limit N` only check first N names

## Notes
- Put one username per line in the `.txt` files inside `downloads/`.
- TikTok has anti-bot/rate-limiting. Public free proxies are noisy; the checker retries, rotates bad proxies, and falls back to a direct attempt.
- "Available" means no profile was found in the page payload (`statusCode 10221` / not-found signal). Always verify important names in the app before assuming they are claimable.