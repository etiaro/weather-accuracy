# Plan rozwoju crawlera — Weather Accuracy

Dokument opisuje harmonogram prac nad crawlerem, kolejność integracji API pogodowych, sposób uzyskania kluczy i dostępów oraz strategię testowania. Szczegóły architektury kodu, zarządzania sekretami i zależności znajdują się w osobnym dokumencie: [architecture-and-setup.md](architecture-and-setup.md).

Kontekst biznesowy, moduły i podział ról pochodzą z [../../README.md](../../README.md), a katalog API i schemat danych z [../public_weather_apis.md](../public_weather_apis.md) oraz [kontraktu rekordu](../README.md#kontrakt-12) (wersja `1.2`).

---

## 1. Strategia realizacji

**Wykorzystamy wyłącznie darmowe źródła danych pogodowych.** Wykluczamy płatne plany, dodatki i opłaty za przekroczenie limitów.

Największym ryzykiem projektu weryfikacji prognoz jest konieczność czekania tygodniami lub miesiącami na zebranie wystarczającej próbki danych `live`. Dlatego plan dzieli prace na dwie równoległe ścieżki:

1. **Szybkie uruchomienie zbierania `live`** (żeby od pierwszego sprintu gromadzić rzeczywiste prognozy i pomiary z `timestamps.fetched_at`).
2. **Natychmiastowy backtesting na danych `historical`** (Open-Meteo Previous/Single Runs i archiwum IMGW, później także IEM i Meteostat), aby móc budować i walidować silnik metryk MAE/RMSE oraz UI bez czekania na dane z przyszłości.

---

## 2. Fazy rozwoju crawlera

Kuba odpowiada za pobieranie danych oraz zapis surowych odpowiedzi i ujednoliconych plików JSON. Po stronie odbiorców plików pozostają import do bazy (Mikołaj), parowanie i metryki (Mikołaj i Denis) oraz REST i dashboard (Denis).

| Faza | Zakres | Kryterium ukończenia |
| :--- | :--- | :--- |
| **0. Szkielet** | Dwa programy w Scali 3, sbt, ScalaTest, konfiguracja katalogu danych, `.gitignore`, `.env.example` i CI. | W katalogu `Crawler/` działają niezależnie `sbt crawler/run` i `sbt converter/run` oraz wspólne `sbt test`. |
| **1. Crawler** | Open-Meteo i IMGW, pobrania bieżące i archiwalne oraz wewnętrzny harmonogram. | Przy wyłączonym konwerterze każda odpowiedź trafia w całości do `raw/` wraz z [metadanymi pobrania](../weather-meta.json). |
| **2. Konwerter podstawowy (MVP)** | Odczyt archiwum i mapowanie pól `basic` bez dostępu do sieci. | Dla każdej prawidłowej odpowiedzi powstaje jedna seria 1.2 w `normalized/basic/`. Każdy rekord wskazuje oryginał. Importer może wczytać serię bez uruchamiania crawlera. |
| **2a. Rozszerzenie konwertera po MVP** | Dodanie trybu `extended` obejmującego dostępne rozszerzenia i pola badawcze. | Ponowne przetworzenie archiwum bez wywołań API tworzy serie w `normalized/extended/`. Wspólne pola zachowują wartości z `basic`. |
| **3. Kolejne źródła** | Najpierw Aviation Weather Center i IEM dla stacji zagranicznych, następnie pozostałe integracje z sekcji 3. | Każdy nowy parser ma próbki testowe, a klient przestrzega limitów dostawcy. |
| **4. Eksploatacja** | Monitoring błędów HTTP, zapisu i zajętości dysku. | Można wskazać nieudane pobrania i powiązać zapisane serie z surowymi odpowiedziami. |

---

## 3. Kolejność integracji API

Etapy określają kolejność włączania źródeł. Każde włączone API podlega [zasadzie pobierania wszystkich dostępnych danych](../README.md#kompletność-pobierania), także poza listą parametrów i horyzontów rankingu.

Jakość powietrza, prognozy lotnicze TAF oraz pomocniczy proces w Pythonie do obsługi dużych archiwów pozostają opcjami na przyszłość.

Kolejność wynika z trzech kryteriów: **brak barier rejestracyjnych**, **wartość dla weryfikacji (`observation_actual` lub prawdziwy `forecast` + `historical`)** oraz **łatwość parsowania**.

### Etap 1 — Pierwsze wydanie (Open-Meteo i IMGW)
1. **Open-Meteo (`api.open-meteo.com`)** — priorytet #1 dla prognoz:
   * `forecast` + `live` (do 16 dni, wiele modeli: ECMWF, ICON, GFS).
   * `forecast` + `historical` (**Previous Model Runs / Single Runs API**, od sty 2024) — kluczowe do natychmiastowego backtestu!
   * *Uwaga:* Historical Weather API (ERA5) oznaczać wyłącznie jako `observation_interpolated` / `historical` — **nie** używać jako wzorca prawdy w głównych metrykach.
2. **IMGW (`danepubliczne.imgw.pl`)** — priorytet #1 dla obserwacji w Polsce:
   * `observation_actual` / `live` (`/api/data/synop`, `/api/data/meteo/`).
   * `observation_actual` / `historical` (pliki CSV/ZIP z `/data/dane_pomiarowo_obserwacyjne/`).

### Etap 2a — Obserwacje międzynarodowe po pierwszym wydaniu

3. **Aviation Weather Center (`aviationweather.gov/api/data`)** — priorytet #1 dla globalnych obserwacji `live`:
   * `observation_actual` / `live` (raporty **METAR**, okno do ~30 dni).
   * Opcja na przyszłość: tekstowe prognozy **TAF** jako oddzielne źródło lotnicze.
4. **Iowa Environmental Mesonet – IEM (`mesonet.agron.iastate.edu/cgi-bin/request/asos.py`)** — priorytet #1 dla globalnych obserwacji `historical`:
   * `observation_actual` / `historical` (CSV, wieloletnie archiwum METAR/ASOS dla tych samych kodów ICAO co AWC, np. `EPWA`).

### Etap 2b — Otwarte API i silne źródła regionalne
5. **MET Norway (`api.met.no` + `frost.met.no`)** — świetne źródło europejskie (`Locationforecast 2.0` do 9–10 dni + stacje historyczne w `frost.met.no`; później opcjonalnie `thredds.met.no`).
6. **Bright Sky / DWD (`api.brightsky.dev`)** — bezkluczowe, czyste JSON API dla stacji DWD (`observation_actual` od 2010 r.) oraz prognoz MOSMIX.
7. **Meteostat (`dev.meteostat.net` / pliki bulk)** — preferować darmowe pliki CSV/Parquet (bez limitu 500 req/mies. z RapidAPI) do uzupełniania `observation_actual` + `historical`. **Nie włączać** `model=true` dla rekordów oznaczonych jako `observation_actual`.
8. **OpenAQ v3 (`api.openaq.org`)** — opcjonalnie, gdy priorytetem staną się `metrics.air_quality` (`pm2_5_ug_m3`, `pm10_ug_m3`) oraz towarzyszące pomiary temp./wilgotności.

### Etap 3 — Darmowe konta i okresy próbne

Dopuszczamy darmowe konta i bezpłatne okresy próbne bez automatycznego naliczania opłat. Po wygaśnięciu darmowego dostępu wyłączamy integrację.

9. **WeatherAPI (`weatherapi.com`)** — proste REST API (`forecast` `live`, 3 dni). Jego `history.json` zapisywać wyłącznie jako `observation_interpolated` / `historical`.
10. **Visual Crossing (`visualcrossing.com`)** — `forecast` `live` (15 dni). Pomijamy płatny dodatek `forecastBasisDate`.
11. **OpenWeatherMap (`openweathermap.org`)** — wyłącznie darmowy endpoint 5d/3h.
12. **Tomorrow.io (`tomorrow.io`)** — opcjonalny dodatkowy dostawca prognoz `live` (500 req/dzień).
13. **meteoblue** — próbny dostęp do `Model-Run Archive API`.

### Etap 4 — Źródła badawcze i masowe (wg potrzeb)
14. **dynamical.org (`api.dynamical.org`)** — darmowe chmurowe archiwum surowych prognoz historycznych (ECMWF IFS/AIFS, GFS).
15. **NOAA NCEI – GHCNh** *(zastępca wycofanego ISD)* — wsadowe pliki PSV/Parquet z AWS Open Data (1x dziennie).
16. **Herbie** (osobny lekki worker w Pythonie, jeśli zespół zdecyduje się na GRIB2 z AWS/GCP/Azure/NOMADS).
17. **Synoptic Data** — tylko jeśli zespół uzyska akademicki dostęp `.edu` (Open Access Program).
18. **Sensor.Community** — wyłącznie jako uzupełnienie dla jakości powietrza / mikroklimatu (czujniki niekalibrowane).
19. **Weatherbit** — niski priorytet (50 req/dzień, brak archiwalnych prognoz).

---

## 4. Uzyskanie kluczy API, nagłówków i wymogów prawnych

> **Zasada bezpieczeństwa:** żaden klucz nie trafia do repozytorium Git. Wszystkie wartości zapisuj lokalnie w `.env` (wzór w `.env.example`) oraz w zmiennych środowiskowych CI/produkcji — szczegóły w [architecture-and-setup.md](architecture-and-setup.md#4-zarządzanie-sekretami-i-konfiguracją).

| Dostawca | Etap | Co jest potrzebne | Gdzie założyć / jak skonfigurować | Sposób przekazywania | Wymogi licencyjne / limity |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **Open-Meteo** | 1 | Brak klucza (niekom.) | Rejestracja zbędna (do celów komercyjnych płatny klucz na `open-meteo.com`) | Brak | ~10 000 req/d (~600/min); **wymagana atrybucja** (CC BY 4.0) w UI |
| **IMGW** | 1 | Brak klucza | Brak | Brak | Otwarte dane publiczne; zachować atrybucję IMGW-PIB |
| **Aviation Weather Center** | 2a | Własny `User-Agent` | Brak rejestracji | Nagłówek `User-Agent: weather-accuracy/<ver> (<kontakt>)` | ≤100 req/min; respektować `429` |
| **IEM (ASOS/METAR)** | 2a | Brak klucza | Brak | Brak (uprzejmy `User-Agent`) | Throttling ~1 req/s; nie pobierać całych dekad naraz w pętli |
| **MET Norway** (`api.met.no`) | 2b | Unikalny `User-Agent` | Brak rejestracji (wymagany email/URL w nagłówku) | Nagłówek `User-Agent: weather-accuracy/1.0 github.com/etiaro/weather-accuracy` | Fair-use (maks. co ~3h poza Skandynawią); obsługa `If-Modified-Since` / `Expires` |
| **MET Norway Frost** (`frost.met.no`) | 2b | `Client ID` (darmowe) | `frost.met.no/auth/requestCredentials.html` (rejestracja emailem) | HTTP Basic Auth (`username = Client ID`, puste hasło) | Env: `MET_FROST_CLIENT_ID` |
| **Bright Sky (DWD)** | 2b | Brak klucza | Brak | Brak | Otwarte; obowiązują warunki DWD (atrybucja) |
| **Meteostat** | 2b | Brak (bulk CSV/Parquet) lub klucz RapidAPI | RapidAPI tylko jeśli potrzebujesz JSON API | Bulk bez klucza; RapidAPI: `X-RapidAPI-Key` | CC BY 4.0 (atrybucja); RapidAPI free: 500 req/mies. |
| **OpenAQ v3** | 2b | API Key (darmowy) | `explore.openaq.org/register` | Nagłówek `X-API-Key` | Env: `OPENAQ_API_KEY` |
| **WeatherAPI** | 3 | API Key (darmowy) | `weatherapi.com/signup.aspx` | Query param `key=` *(maskować w logach!)* | 100k req/mies.; wymagana atrybucja w UI |
| **Visual Crossing** | 3 | API Key (darmowy) | `visualcrossing.com/sign-up` | Query param `key=` *(maskować w logach!)* | 1 000 rekordów/dzień; `forecastBasisDate` wymaga planu płatnego |
| **OpenWeatherMap** | 3 | API Key (darmowy) | `home.openweathermap.org/users/sign_up` | Query param `appid=` *(maskować w logach!)* | 60 req/min (5d/3h) |
| **Tomorrow.io** | 3 | API Key (darmowy) | `app.tomorrow.io/signup` | Nagłówek `apikey` lub query param | 500 req/dzień, 25/godz. |
| **dynamical.org** / **NOAA GHCNh** | 4 | Brak klucza | Brak | Brak | Publiczne / open data |
| **Synoptic Data** | 4 | Token (trial / `.edu`) | `synopticdata.com` (Open Access Program dla `.edu`) | Parametr `token=` / nagłówek | Wymaga akceptacji akademickiej dla darmowego dostępu |
| **meteoblue** | 3 | API Key (1-yr trial) | `meteoblue.com` (konto deweloperskie) | Query param `apikey=` | Wyłączyć po wyczerpaniu darmowych kredytów lub upływie okresu próbnego |

### Checklista włączenia nowego klucza
1. Założyć dedykowane konto projektowe (nie prywatne maile pojedynczej osoby) lub udostępnić w menedżerze haseł zespołu.
2. Sprawdzić warunki bezpłatnego dostępu i skonfigurować zatrzymanie pobierania przed pierwszym płatnym zapytaniem.
3. Dodać nazwę zmiennej do `.env.example` (bez wartości!) oraz opis do tabeli konfiguracji.
4. Przekazać wartość lokalnie przez `.env` i dodać do **GitHub Actions Secrets** tylko jeśli potrzebna jest w ręcznych smoke-testach.

---

## 5. Harmonogram zbierania danych (`live` vs `historical`)

Harmonogram pobrań działa wewnątrz crawlera. Poniższe interwały dotyczą tylko włączonych źródeł z wdrożonych etapów.

* **Prognozy `live`:**
  * Open-Meteo: co **3–6 godz.** (np. po publikacji runów `00Z`, `06Z`, `12Z`, `18Z`).
  * MET Norway: co **3 godz.** (z poszanowaniem nagłówków `Expires` / `If-Modified-Since`).
  * API z limitami (WeatherAPI, OWM, Visual Crossing): co **3–6 godz.** dla wybranej listy miast.
* **Obserwacje `observation_actual` `live`:**
  * Aviation Weather Center (METAR): co **30–60 min**.
  * IMGW (`/api/data/synop`): co **1 godz.** (dane synoptyczne aktualizowane co godzinę).
  * Bright Sky: co **1 godz.** dla stacji DWD.
* **Backfill `historical`:**
  * Każde uruchomienie wymaga jawnej daty początkowej i końcowej w UTC. Przy braku którejkolwiek daty lub odwróconym przedziale przerwać zadanie przed wysłaniem zapytań. Nie stosować domyślnego okresu.
  * Dla Open-Meteo Previous/Single Runs pobierać prognozy dla Warszawy (`EPWA`), Londynu (`EGLL`) i Berlina (`EDDB`) z horyzontami **6, 12, 24, 48 i 72 godziny**.
  * W pierwszym wydaniu pobierać obserwacje z archiwum IMGW dla Warszawy po ustaleniu mapowania stacji IMGW na punkt `EPWA`. Dla Londynu i Berlina uzupełnić obserwacje historyczne z IEM w etapie 2a za ten sam jawnie wskazany okres. Bieżące raporty METAR dostarczy wtedy Aviation Weather Center.
* **Spójność czasu:** wszystkie znaczniki (`issued_at`, `valid_at`, `fetched_at`) konwertować natychmiast do **UTC**. Horyzont prognozy obliczać jako `valid_at - issued_at` bez zaokrąglania.

---

## 6. Strategia testowania

Żaden test w CI nie może polegać na żywym zewnętrznym API (flakiness, limity, brak dostępu do sekretów).

### A. Testy jednostkowe (ScalaTest, `sbt test`)
* **Parsery i normalizatory API** (dla każdego dostawcy):
  * Zapisane próbki odpowiedzi (`fixture` JSON/CSV/METAR) w `converter/src/test/resources/fixtures/<provider>/`.
  * Weryfikacja mapowania na [kontrakt rekordu](../README.md#kontrakt-12) v1.2: poprawne `record_type`, `acquisition_mode`, `timestamps.issued_at`, `timestamps.valid_at`, `timestamps.fetched_at`, jednostki (np. `kt` → `m/s`, `°F` → `°C`, `inHg` → `hPa`), `sky.condition_code` ze słownika.
  * Przypadki brzegowe: brakujące pola (`null`), wartości `M` / `NaN` w CSV (IEM/IMGW), czas letni/zimowy (DST), północe UTC, raporty `METAR` ze zmiennym wiatrem (`VRB`), `CAVOK`, `NOSIG`, brak opadów, kody błędów/nieznany stan nieba (`unknown`).
* **Testy kontraktu schematu**:
  * Automatyczna walidacja, że każdy wygenerowany rekord spełnia reguły spójności:
    * `record_type` przyjmuje wyłącznie wartości `forecast`, `observation_actual` lub `observation_interpolated`;
    * dla prognozy z wyprzedzeniem 30 minut różnica `valid_at - issued_at` wynosi dokładnie 30 minut;
    * jeśli `acquisition_mode == "live"`, to `fetched_at` jest blisko `valid_at` (dla obserwacji) lub `issued_at` (dla prognoz) w rozsądnej tolerancji.

* **Backfill:** sprawdzić odrzucanie brakujących i odwróconych dat oraz planowanie wszystkich pięciu horyzontów dla trzech stacji. [Dane testowe](../fixtures/README.md) obejmują 6, 24 i 72 godziny, więc dla 12 i 48 godzin przygotować osobne przypadki.

### B. Testy integracyjne (lokalnie i w CI)
* **Symulacja HTTP:** testy klientów sprawdzające nagłówki (`User-Agent`, `X-API-Key`), obsługę `429 Too Many Requests` (backoff/retry), `500`/`503`, timeoutów oraz uszkodzonego JSON-a.
* **Kompletność API:** na serwerze testowym udostępnić zmienne spoza domyślnej odpowiedzi, dodatkową stronę i pole bez mapowania. Sprawdzić żądania wszystkich dostępnych zmiennych i stron, obecność pól podstawowych, rozszerzonych i nieznanego pola w surowym pliku. Zasymulować błąd drugiej strony i sprawdzić zgłoszenie niepełnego pobrania.
* **Zapis plików:** w katalogu tymczasowym sprawdzić zgodność surowej odpowiedzi z próbką bajt po bajcie oraz poprawność JSON i powiązania z odpowiedzią. Przy błędzie parsera zachować surową odpowiedź i nie publikować niepełnego JSON.
* **Pełny przebieg:** uruchomić pobieranie z lokalnego serwera testowego bez bazy danych. Zatrzymać serwer i crawler, a następnie uruchomić konwerter bez kluczy API. Sprawdzić pola podstawowe, oryginalny czas i tryb pobrania. Po wdrożeniu rozszerzeń porównać oba wyniki dla tej samej odpowiedzi.
* **Powtórne pobranie:** zasymulować dwie identyczne odpowiedzi z jednym rekordem każda. Sprawdzić obecność dwóch plików surowych i dwóch serii z jednoelementowymi tablicami `weather-data`. Każde `raw_payload_ref` musi wskazywać plik z odpowiedniego pobrania.

### C. Opcjonalne smoke-testy live (poza domyślnym CI)
* Tagowane osobno (np. `IntegrationLive`), uruchamiane ręcznie z flagą środowiskową `RUN_LIVE_API_TESTS=true` przed wydaniem lub po zmianie formatu u dostawcy (sprawdzają, czy realne API nadal odpowiada w oczekiwanym schemacie).

### D. Bezpieczeństwo i jakość
* Test weryfikujący, że logger **maskuje** parametry `key=`, `appid=`, `apikey=`, `token=` w URL-ach przy błędach HTTP.
* Kontrola formatowania kodu w CI po wyborze narzędzia.
