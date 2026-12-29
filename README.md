# TikTok Username Checker

Fork/amélioration de [useragents/Proxyless-TikTok-Username-Checker](https://github.com/useragents/Proxyless-TikTok-Username-Checker).

Vérifie si un pseudonyme TikTok est déjà pris ou s'il n'a aucun profil public.

## Prérequis
- Python 3
- `pip`

## Utilisation — Linux / macOS

```bash
mkdir tiktok-checker
cd tiktok-checker
git clone https://github.com/mundane-0/tiktok-checker.git

# Créer l'environnement virtuel et installer les dépendances
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Créer ou éditer le fichier de listes (1 pseudonyme par ligne)
nano downloads/usernames.txt

# Lancer (télécharge des proxies publics, 50 threads) :
./run.sh

# Ou manuellement :
.venv/bin/python main.py --download-proxies -t 50 --show-banned
```

## Utilisation — Windows

```cmd
mkdir tiktok-checker
cd tiktok-checker
git clone https://github.com/mundane-0/tiktok-checker.git

# Créer l'environnement virtuel et installer les dépendances
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

REM Créer ou éditer le fichier de listes (1 pseudonyme par ligne)
notepad downloads\usernames.txt

# Lancer :
run.bat

# Ou manuellement :
.venv\Scripts\python main.py --download-proxies -t 50 --show-banned
```

Les fichiers `.bat` sont réservés à Windows. Sur Linux/macOS, utilisez `run.sh` ou lancez `main.py` directement.

## Choisir les listes à vérifier
Lancez le checker sans l'option `-f` : il scanne votre dossier `Downloads` (ou `Téléchargements`), liste tous les fichiers `.txt` trouvés et vous demande d'en choisir un par son indice (ex. `0`, `1`, ou `all`).

## Options principales
- `-f/--file` : fichier ou dossier de listes (par défaut : scanne `~/Downloads`)
- `-o/--output` : fichier de sortie (par défaut `available.txt`)
- `-t/--threads` : nombre de threads (par défaut 20)
- `--timeout` : timeout en secondes (par défaut 12)
- `--download-proxies` : télécharge/rafraîchit `downloads/proxy.txt`
- `--proxy-file` : fichier de proxies (par défaut `downloads/proxy.txt`)
- `--no-proxies` : désactive les proxies
- `--show-taken / --show-banned / --show-invalid / --show-errors` : affiche les catégories détaillées
- `--limit N` : ne vérifie que les N premiers pseudonymes

## Résultat
Les pseudonymes sans profil public sont écrits dans `available.txt`.

> Note : TikTok ne fournit pas d'endpoint public fiable pour confirmer qu'un pseudonyme est "disponible à l'enregistrement". `NO PROFILE` signifie simplement qu'aucun profil public n'a été trouvé. Vérifiez toujours dans l'application avant de conclure.