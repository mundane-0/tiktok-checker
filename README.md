# TikTok Username Checker

Fork/adaptation of [useragents/Proxyless-TikTok-Username-Checker](https://github.com/useragents/Proxyless-TikTok-Username-Checker).

Checks whether a TikTok username is already taken or has no public profile.

## Prerequisites
- Python 3
- `pip`

## Usage — Linux / macOS

```bash
mkdir tiktok-checker
cd tiktok-checker
git clone https://github.com/mundane-0/tiktok-checker.git

# Create the virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Create or edit the username list file (one username per line)
nano downloads/usernames.txt

# Launch (downloads public proxies, 50 threads):
./run.sh

# Or manually:
.venv/bin/python main.py --download-proxies -t 50 --show-banned
```

## Usage — Windows

```cmd
mkdir tiktok-checker
cd tiktok-checker
git clone https://github.com/mundane-0/tiktok-checker.git

# Create the virtual environment and install dependencies
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

REM Create or edit the username list file (one username per line)
notepad downloads\usernames.txt

# Launch:
run.bat

# Or manually:
.venv\Scripts\python main.py --download-proxies -t 50 --show-banned
```

The `.bat` files are Windows-only. On Linux/macOS, use `run.sh` or run `main.py` directly.

## Choosing which lists to check
Run the checker without the `-f` option: it scans your `Downloads` folder, lists all `.txt` files found, and asks you to pick one by index (e.g. `0`, `1`, or `all`).

## Main options
- `-f/--file` : username list file or folder (default: scans `~/Downloads`)
- `-o/--output` : output file (default `available.txt`)
- `-t/--threads` : number of threads (default 20)
- `--timeout` : timeout in seconds (default 12)
- `--download-proxies` : download/refresh `downloads/proxy.txt`
- `--proxy-file` : proxy file (default `downloads/proxy.txt`)
- `--no-proxies` : disable proxies
- `--show-taken / --show-banned / --show-invalid / --show-errors` : show detailed categories
- `--limit N` : only check the first N usernames


## Proxy sources
Proxies are downloaded automatically when you pass `--download-proxies` (merged from public lists by: proxifly, FusionProxies, proxy-free, jetkai, proxmint, hookzof, clarketm, proxyscrape, monosans, TheSpeedX, mmpx12, roosterkid, vakhov, sunny9577, zloi-user). You get working proxies out of the box — no manual setup needed.

## Result
Usernames with no public profile are written to `available.txt`.

> Note: TikTok provides no reliable public endpoint to confirm a username is "available to register". `NO PROFILE` simply means no public profile was found. Always verify in-app before concluding.
