# Architektura i konfiguracja crawlera — Weather Accuracy

## 1. Zakres i technologia

W jednym projekcie sbt planujemy dwa niezależnie uruchamiane programy w **Scali 3** z testami w **ScalaTest**. Crawler odpowiada za HTTP i archiwum, a konwerter za interpretację danych i zapis serii JSON. Współdzielą format metadanych i konfigurowalny katalog danych. Żaden program nie wymaga Play ani bazy danych.

[Plan rozwoju](development-plan.md) opisuje kolejność integracji, harmonogram pobierania i testy.

## 2. Proponowana struktura projektu

```text
Crawler/
├── build.sbt
├── project/build.properties
├── .env.example
├── docs/
├── fixtures/                       # Generator i serie testowe obu zakresów
├── weather-data-basic.json
├── weather-data-extended.json
├── weather-meta.json               # Kontrakt między crawlerem i konwerterem
├── weather-series.json
├── common/src/main/scala/          # Kontrakt metadanych pobrania i ścieżki
├── crawler/src/main/scala/         # Main, harmonogram, klienci HTTP, zapis archiwum
└── converter/src/main/scala/       # Main, parsery, jednostki, walidacja i zapis JSON
```

Docelowe polecenia z katalogu `Crawler/` to `sbt crawler/run` i `sbt converter/run`. Oba podprojekty zależą od `common`. Konwerter może działać na kopii archiwum na innym komputerze.

## 3. Zapis plików i przekazanie danych

Przykład dla jednej odpowiedzi po konwersji w obu zakresach. Na etapie MVP powstaje tylko seria `basic`.

```text
data/
├── raw/openmeteo/
│   ├── 20261201T000000Z-0001.json
│   └── 20261201T000000Z-0001.meta.json
└── normalized/
    ├── basic/openmeteo/20261201T000000Z-0001.json
    └── extended/openmeteo/20261201T000000Z-0001.json
```

Nazwy plików mają wspólny identyfikator `fetch_id` w formacie `YYYYMMDDTHHMMSSZ-<sufiks>`. Znacznik czasu pochodzi z `fetched_at` w UTC. Unikalny sufiks rozróżnia odpowiedzi pobrane w tej samej sekundzie. Konwerter zachowuje identyfikator pobrania także przy ponownej konwersji. Zmienia tylko katalog docelowy i, dla danych innych niż JSON, rozszerzenie pliku.

### Crawler

**Crawler korzysta wyłącznie z darmowych źródeł.** Po wyczerpaniu limitu wstrzymaj zapytania do czasu jego odnowienia. Po wygaśnięciu bezpłatnego dostępu wyłącz integrację.

1. Stosuj [zasady kompletnego pobierania](../README.md#kompletność-pobierania) niezależnie od wersji konwertera. Wewnętrzny harmonogram obsługuje pobrania na żywo. Dla historycznych pobrań podaj zakres dat.
2. Każdej odpowiedzi nadaj nowy `fetch_id`. Zapisz jej pełną treść bez zmian w formacie dostawcy (np. JSON, CSV, ZIP, METAR). Dwa identyczne pobrania mają odrębne identyfikatory.
3. Po zapisaniu odpowiedzi opublikuj atomowo plik `<fetch_id>.meta.json` zgodny z [weather-meta.json](../weather-meta.json) jako sygnał gotowości dla konwertera. [Przykład metadanych](../weather-meta.example.json) odpowiada pierwszemu pobraniu z generatora.
   * W `fetch` zapisz parametry odpowiedzi HTTP i wersję crawlera. `response_size_bytes` mierzy rozmiar pliku wskazanego przez `raw_payload_ref`. Endpoint zapisz bez danych logowania, parametrów zapytania i fragmentu. Usuń również sekrety ze ścieżki.
   * W `request` zachowaj lokalizacje, zakres czasu zapytania w UTC i uporządkowaną listę zmiennych z jednostkami dostawcy. Nieznane granice czasu i jednostki oznacz przez `null`. Dla zapytań bez jawnej listy zmiennych dopuszczalna jest pusta tablica.
   * W `request.parameters` zapisuj tylko dodatkowe parametry dopuszczone jawnie dla danego dostawcy, np. model lub numer strony. Pomiń klucze, tokeny, nagłówki autoryzacji i wartości już opisane w innych polach.
4. Zachowaj także odpowiedzi HTTP z błędem i oznacz je kodem statusu. Przy braku odpowiedzi odnotuj błąd bez tworzenia pary plików.

### Konwerter

1. Czytaj wyłącznie gotowe pary plików. Pomiń odpowiedzi HTTP z błędem. Zgłoś brak lub uszkodzenie pliku i kontynuuj pracę z kolejnymi pobraniami. Konwerter nie modyfikuje archiwum i nie wywołuje API.
2. W MVP parser dostawcy mapuje [pola podstawowe](../weather-data-basic.json). Zachowaj oryginalne `fetched_at`, `acquisition_mode` i `raw_payload_ref` w każdym rekordzie, również przy ponownej konwersji. Do sekcji `fetch` serii dodaj wersję użytego parsera.
3. Po walidacji opublikuj atomowo jedną serię 1.2 na odpowiedź w `normalized/basic/`, także dla jednego rekordu. Przy błędzie parsera nie publikuj częściowego wyniku. Ponowna konwersja tego samego pobrania trafia pod tę samą ścieżkę.
4. W kolejnym etapie tryb `extended` użyje tego samego mapowania podstawowego i dołączy dostępne [pola rozszerzone](../weather-data-extended.json) zgodnie z [kontraktem](../README.md#kontrakt-12). Wynik trafi do `normalized/extended/`. Importer wybiera jeden zakres dla danego pobrania i odpowiada za deduplikację w bazie.

[Serie testowe](../fixtures/README.md) łączą syntetyczne rekordy wielu dostawców do testowania metryk. W rzeczywistym eksporcie granicę serii wyznacza pojedyncza odpowiedź.

## 4. Zarządzanie sekretami i konfiguracją

### Konfiguracja środowiska

Katalog wyjściowy, lista stacji, interwały i aktywne źródła są konfigurowalne. Poniżej przykładowe zmienne środowiskowe do lokalnego uruchomienia z katalogu `Crawler/`.

```dotenv
WEATHER_OUTPUT_DIR=./data
WEATHER_USER_AGENT="weather-accuracy/1.0 (https://github.com/etiaro/weather-accuracy)"
```

* Każde źródło ma własną flagę `enabled`. Sprawdzaj wymagane klucze przy uruchomieniu tylko dla włączonych źródeł. [Tabela dostawców](development-plan.md#4-uzyskanie-kluczy-api-nagłówków-i-wymogów-prawnych) opisuje sposób dostępu.
* Lokalnie wczytaj zmienne z ignorowanego przez Git pliku `.env` przed `sbt crawler/run`. W `.env.example` pozostaw wartości sekretów puste. W środowisku produkcyjnym przekaż je przez zmienne środowiskowe.
* Domyślne testy CI działają bez kluczy. Do ręcznych testów z rzeczywistymi API używaj GitHub Actions Secrets.
* Ogranicz dostęp do katalogu wynikowego. Surowe odpowiedzi mogą zawierać dane poufne. Nie zapisuj nagłówków autoryzacji żądania ani adresów URL z kluczami w nazwach plików.

### Ochrona przed wyciekiem w logach i błędach
* Wielu dostawców (OpenWeatherMap `appid=`, WeatherAPI `key=`, Visual Crossing `key=`, Synoptic `token=`) wymaga klucza w **query stringu URL**.
* `HttpClientHelper` **musi** maskować query paramy (`appid=***`, `key=***`, `apikey=***`, `token=***`) przed każdym logowaniem błędu, retry lub zapisem do wyjątku.
* Zalecane dodanie lekkiego skanera sekretów (np. **Gitleaks** jako GitHub Action / pre-commit hook).

---

## 5. Zależności

Ustalono Scalę 3, sbt i ScalaTest. Wybór pozostałych bibliotek pozostaje otwarty. Przy tworzeniu `build.sbt` trzeba dobrać klienta HTTP, obsługę JSON i CSV, implementację wewnętrznego harmonogramu, konfigurację, logowanie, narzędzie do symulacji HTTP i formatter. Crawler nie wymaga zależności Play, sterowników bazy ani narzędzi do migracji.

## 6. Odporność, limity i obserwowalność

* **Rate limiting & backoff:** osobna konfiguracja interwałów i limitów req/min dla każdego providera; exponential backoff z jitterem dla `429` i `5xx`; respektowanie `Retry-After` oraz `Expires` (MET Norway).
* **Timeouty:** Jawne timeouty połączenia i odczytu (np. 10s / 30s), aby jedno powolne API nie blokowało pozostałych schedulerów.
* **Przechowywanie błędów:** rejestrowanie statusu pobrania i konwersji osobno (wspólny `fetch_id`, ścieżki, błąd, czas trwania, liczba rekordów po konwersji) — ułatwia wykrywanie luk w danych `live`.
* **Stan zapisu:** monitorować wolne miejsce i błędy zapisu w katalogu wyjściowym.
