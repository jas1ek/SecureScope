# Raport z kontroli bezpieczeństwa - Etap 5 

## 1. Zakres kontroli

Przeprowadzono kontrolę bezpieczeństwa aplikacji Secure Scope z wykorzystaniem:

- **Bandit 1.9.4** - statyczna analiza kodu Python (SAST), katalog `backend/app/`.
- **pip-audit 2.10.1** - analiza znanych podatności zależności Python (SCA), plik `backend/requirements.txt`.
- **npm audit (npm 12.2.3)** - analiza znanych podatności zależności frontendu (SCA), katalog frontend/.

## Analiza zależności backendu

Pierwsza analiza Bandit wykryła jedno ostrzeżenie o niskim poziomie zagrożenia. Pierwszy audyt zależności wyświetlił 12 pozycji wynikowych dotyczących sześciu unikalnych identyfikatorów podatności w bibliotece `python-multipart`. Zależność `python-multipart==0.0.20` występowała w pliku `backend/requirements.txt` tylko raz.

## 2. Wyniki Bandit

**Polecenie:** `bandit -r backend/app`  
**Wynik:** 1 ostrzeżenie Low, 0 Medium, 0 High.

| Narzędzie | Identyfikator | Miejsce występowania | Opis ryzyka | Podjęta decyzja | Sposób weryfikacji |
|---|---|---|---|---|---|
| Bandit 1.9.4 | B106 (CWE-259) | `backend/app/routers/auth.py:98` | Potencjalnie zahardkodowane hasło - zgłoszenie dotyczące argumentu `token_type="bearer"`. | Uzasadniony fałszywy alarm. `bearer` jest oznaczeniem typu tokenu uwierzytelniającego, a nie hasłem ani sekretem. Pozostawiono kod bez zmian, bez wyciszenia ostrzeżenia. | Ręczna analiza wskazanej instrukcji potwierdziła zastosowanie standardowej wartości bearer w odpowiedzi uwierzytelniającej. Zmiana kodu nie jest wymagana. |

**Wniosek:** Nie stwierdzono w analizowanym zakresie ostrzeżeń Bandit wymagających poprawki. 

## 3. Wyniki pip-audit

**Polecenie:** `pip-audit -r backend/requirements.txt`  
**Wynik przed poprawką:** `Found 12 known vulnerabilities in 1 package`.

Wynik skanowania narzędziem pip-audit zawierał 12 zgłoszeń dotyczących biblioteki python-multipart==0.0.20, z czego zidentyfikowano 6 unikalnych identyfikatorów podatności. Każdy identyfikator wystąpił dwukrotnie. Przyczyna powtórzeń w wyniku skanera nie została ustalona.

| Narzędzie | Identyfikator | Miejsce występowania | Opis ryzyka | Podjęta decyzja | Sposób weryfikacji |
|---|---|---|---|---|---|
| pip-audit 2.10.1 | PYSEC-2026-1852 | `python-multipart==0.0.20` | Path Traversal - możliwość zapisu przesłanego pliku poza dozwolonym katalogiem przy włączonych niestandardowych opcjach zapisywania plików. | Aktualizacja do `0.0.31`. | Ponowny audyt pip-audit: brak znanych podatności. |
| pip-audit 2.10.1 | PYSEC-2026-3036 | `python-multipart==0.0.20` | Odmowa usługi (DoS) - nieefektywne przetwarzanie formularzy zawierających separatory ; może powodować nadmierne zużycie CPU i blokować obsługę żądań. | Aktualizacja do `0.0.31`. | Ponowny audyt pip-audit i testy backendu. |
| pip-audit 2.10.1 | PYSEC-2026-3037 | `python-multipart==0.0.20` | Parameter Smuggling - nieprawidłowa interpretacja separatora ; może umożliwiać przesyłanie dodatkowych parametrów formularza z pominięciem kontroli wykonywanej przez system pośredniczący. | Aktualizacja do `0.0.31`. | Ponowny audyt pip-audit i testy backendu. |
| pip-audit 2.10.1 | PYSEC-2026-3038 | `python-multipart==0.0.20` | Odmowa usługi (DoS) - specjalnie przygotowane żądania multipart z dużą ilością danych przed lub po właściwej zawartości mogą powodować nadmierne zużycie CPU. | Aktualizacja do `0.0.31`. | Ponowny audyt pip-audit i testy backendu. |
| pip-audit 2.10.1 | PYSEC-2026-3039 | `python-multipart==0.0.20` | Odmowa usługi (DoS) - brak ograniczeń liczby i rozmiaru nagłówków poszczególnych części formularza multipart może prowadzić do przeciążenia CPU. | Aktualizacja do `0.0.31`. | Ponowny audyt pip-audit i testy backendu. |
| pip-audit 2.10.1 | PYSEC-2026-3040 | `python-multipart==0.0.20` | Nadmierne zużycie pamięci - ujemna wartość Content-Length przekazana do parse_form() może spowodować jednorazowe wczytanie całego żądania do pamięci. | Aktualizacja do `0.0.31`. | Ponowny audyt pip-audit i testy backendu. |


### Zmiana zależności

W `backend/requirements.txt` wprowadzono aktualizację:

```diff
-python-multipart==0.0.20
+python-multipart==0.0.31
```

## 4. Weryfikacja po poprawce

| Kontrola | Rezultat |
|---|---|
| Bandit - początkowy skan | 1 zgłoszenie Low (uzasadniony fałszywy alarm), 0 Medium, 0 High |
| pip-audit - przed aktualizacją | 12 pozycji w wyniku, 6 unikalnych identyfikatorów podatności |
| pip-audit - po aktualizacji | `No known vulnerabilities found`|
| Pytest - po aktualizacji | `29 passed in 4.95s` |

Po aktualizacji zależności narzędzie pip-audit nie wykrywało znanych podatności w analizowanym pliku. Zestaw 29 uruchomionych testów backendu zakończył się pomyślnie.

## Analiza zależności frontendu 

### Wykorzystane narzędzia

- Node.js 26.13.1 (środowisko lokalne).
- npm 12.2.3 (środowisko lokalne).
- npm audit - analiza zależności SCA.

### Wyniki kontroli bezpieczeństwa

Pierwszy audyt wykazał 10 podatnych pakietów (9 Moderate oraz 1 Critical). Zidentyfikowano 5 unikalnych identyfikatorów podatności dotyczących bibliotek `cross-spawn` i `minimatch`. Pozostałe zgłoszenia wynikały z zależności innych pakietów od podatnej biblioteki.

| Narzędzie | Identyfikator | Miejsce występowania | Opis ryzyka | Podjęta decyzja | Sposób weryfikacji |
|---|---|---|---|---|---|
| npm audit | [GHSA-ghv9-86vm-4v8m](https://github.com/advisories/GHSA-ghv9-86vm-4v8m) | `cross-spawn@7.0.6` | Command Injection podczas uruchamiania plików wsadowych w systemie Windows. | Aktualizacja do `7.1.2`. | Ponowny audyt w CI - brak podatności. |
| npm audit | [GHSA-m6qr-m48x-3xhh](https://github.com/advisories/GHSA-m6qr-m48x-3xhh) | `cross-spawn@7.0.6` | Argument Injection wynikający z nieprawidłowej interpretacji znaków podczas przekazywania argumentów procesu w Windows. | Aktualizacja do `7.1.2`. | Ponowny audyt w CI - brak podatności. |
| npm audit | [GHSA-w3gc-668g-rf8f](https://github.com/advisories/GHSA-w3gc-668g-rf8f) | `cross-spawn@7.0.6` | Command Injection w przypadku nieprawidłowej interpretacji polecenia lub ścieżki programu w Windows. | Aktualizacja do `7.1.2`. | Ponowny audyt w CI - brak podatności. |
| npm audit | [GHSA-g3hv-75wg-m249](https://github.com/advisories/GHSA-g3hv-75wg-m249) | `minimatch@10.2.6` | Możliwość odmowy usługi (DoS) poprzez nadmierne zużycie zasobów podczas przetwarzania wzorców. | Aktualizacja do `11.0.13`. | Ponowny audyt w CI - brak podatności. |
| npm audit | [GHSA-c859-jr93-m5j4](https://github.com/advisories/GHSA-c859-jr93-m5j4) | `minimatch@10.2.6` | Nieprawidłowe działanie funkcji `minimatch.escape()`, mogące powodować dopasowywanie nieoczekiwanych wartości. | Aktualizacja do `11.0.13`. | Ponowny audyt w CI - brak podatności. |

### Zależności pośrednie

Audyt zgłosił również następujące pakiety ze względu na ich bezpośrednią lub pośrednią zależność od podatnej biblioteki `minimatch`:

- `@eslint/config-array`
- `@typescript-eslint/eslint-plugin`
- `@typescript-eslint/parser`
- `@typescript-eslint/type-utils`
- `@typescript-eslint/typescript-estree`
- `@typescript-eslint/utils`
- `eslint`
- `typescript-eslint`

Zgłoszenia te zostały rozwiązane poprzez aktualizację drzewa zależności za pomocą `npm audit fix`. Nie stanowiły dodatkowych, niezależnych identyfikatorów GHSA.

