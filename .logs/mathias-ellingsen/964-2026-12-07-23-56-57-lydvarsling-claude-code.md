# Lydvarsling i Claude Code

## 2026-12-07 kl. 23:56 — Mathias Ellingsen

### Oppgave
Sette opp lydvarsling i brukerkonfigurasjonen (`C:\Users\mathi\.claude\settings.json`), ikke i prosjektfilene. Én lyd når Claude er ferdig med et svar (Stop-hook), og en annen, tydeligere lyd når Claude venter på godkjenning (Notification-hook med matcher `permission_prompt`). Bare innebygde PowerShell-systemlyder, ingenting installert.

### Plan
- Lese den eksisterende brukerkonfigurasjonen og sjekke i registeret hvilke wav-filer systemlydene peker til.
- Vise endringen for Mathias og få godkjenning før lagring.
- Lagre, validere JSON-en og spille begge lydene.

### Resultat
- Registeret viste at Asterisk og Exclamation begge peker til `Windows Background.wav` og derfor låter likt. Mathias godkjente å bruke `Hand` (`Windows Foreground.wav`) som godkjenningslyd.
- La til `hooks` i `C:\Users\mathi\.claude\settings.json`:
  - `Stop`: `[System.Media.SystemSounds]::Asterisk.Play()`
  - `Notification` (matcher `permission_prompt`): `[System.Media.SystemSounds]::Hand.Play()`
- JSON-en er gyldig. Begge kommandoene kjørte med exit 0. Prosjektmappa er uendret.

### Åpne punkter
Ingen.
