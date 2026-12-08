# djmm-ig

Automatske dnevne Instagram objave za **DJ MM – Mario Marman** (@djmm.mario.marman).

## Kako radi

1. Dnevni zakazani zadatak (Claude) pripremi **sliku (JPEG)** i **opis** te ih commitne u `queue/`:
   - `queue/YYYY-MM-DD.jpg`
   - `queue/YYYY-MM-DD.json`
2. GitHub Actions (`publish.yml`) svaki dan u 16:00 UTC uzme objavu za današnji datum (Europe/Zagreb) i objavi je preko Instagram API-ja.
3. Nakon objave se datoteke premjeste u `posted/` (to je i zaštita od dvostruke objave).
4. `refresh-token.yml` dvaput mjesečno obnavlja token i sprema ga u GitHub Secrets.

Ako za današnji datum nema pripremljene objave, workflow **padne** i GitHub pošalje e-mail obavijest.

## Format `queue/YYYY-MM-DD.json`

```json
{
  "image": "2026-12-09.jpg",
  "caption": "Tekst objave 🎧 ... #djzadar #vjencanje #zadar"
}
```

Pravila: JPEG, preporuka 1080×1350 (4:5) ili 1080×1080, do 8 MB; opis do 2200 znakova; do 30 hashtagova.

## GitHub Secrets (Settings → Secrets and variables → Actions)

| Naziv | Sadržaj |
|---|---|
| `IG_ACCESS_TOKEN` | dugotrajni Instagram token |
| `IG_USER_ID` | ID Instagram računa |
| `GH_PAT` | fine-grained PAT samo za ovaj repo, dozvola *Secrets: Read and write* (za samo-obnavljanje tokena) |

**Tokene nikad ne stavljati u kod, issue ili chat.** Repo je javan.

## Testiranje

Actions → *Objavi na Instagram* → *Run workflow* (`dry_run` = true) provjeri objavu bez objavljivanja.

## Pravila sadržaja

- Hrvatski, veseo i direktan ton, emoji, hashtagovi (#djzadar #vjencanje #zadar ...).
- Samo provjereni podaci sa https://djmm-mario-marman.com/ (paketi, cijene, partneri, recenzije). Datume nastupa ne izmišljati.
