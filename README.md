# Lunveil

Modułowy bot Discord napisany w Pythonie. Przy starcie wyszukuje rozszerzenia w `cogs/`, ładuje moduły z funkcją `setup` i synchronizuje komendy aplikacji.

## Co pokazuje projekt

- Ładowanie rozszerzeń z podkatalogów `cogs/`.
- Synchronizację komend globalnie lub dla serwera testowego.
- Rotacyjne logowanie do konsoli i `logs/bot.log`.
- Podział funkcji na osobne moduły, m.in. komendy, tickety, listę graczy i obecność na kanałach głosowych.

## Wymagania

- Python
- Pakiety z `requirements.txt` (`discord.py[voice]`, `python-dotenv`, `PyYAML`)
- Aplikacja bota utworzona w Discord Developer Portal

## Konfiguracja

Utwórz lokalny plik `.env` w katalogu projektu:

```dotenv
TOKEN=wstaw_token_bota
GUILD_ID=123456789012345678
LOG_LEVEL=INFO
```

`TOKEN` jest wymagany. `GUILD_ID` jest opcjonalny: gdy jest ustawiony, komendy są synchronizowane dla wskazanego serwera testowego; bez niego synchronizacja jest globalna. Nie publikuj prawdziwego tokenu.

Bot używa `discord.Intents.all()`. Włącz w Discord Developer Portal te uprzywilejowane intents, których wymagają używane funkcje.

## Uruchomienie

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Logi trafiają do konsoli oraz do `logs/bot.log`; plik jest rotowany po osiągnięciu 5 MB, z maksymalnie trzema kopiami zapasowymi.
