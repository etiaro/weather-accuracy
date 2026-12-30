# Testowe szeregi pogodowe

[Gotowy plik JSON](weather-series.example.json) można wczytać bez kluczy API, bazy danych i uruchamiania crawlera. Tablica `weather-data` zawiera rekordy w [formacie 1.2](../README.md#kontrakt-12). Dane pogodowe, dostawcy i modele są fikcyjne. Kody stacji służą do testowania filtrów lokalizacji.

## Zakres danych

Generator symuluje wyniki konwertera. Domyślnie tworzy [serię podstawową](weather-series.example.json). Opcja `--extended` dodaje do tych samych rekordów przykładowe pola rozszerzone, m.in. parametry pomiaru, przyczyny braków i dodatkowe dane pogodowe. Tylko prognozy zawierają dane zespołowe i miary niepewności.

```bash
python3 Crawler/fixtures/generate.py --extended Crawler/fixtures/weather-series-extended.example.json
```

[Seria rozszerzona](weather-series-extended.example.json) zachowuje wszystkie podstawowe wartości i kolejność rekordów. Obie wersje mają takie same wyniki testu temperatury. Opcje `--extended` (zakres pól), `--full` (rozmiar zbioru) i `--no-missing-data` (wyłączenie symulowanych braków) można łączyć. Do importu wybierz jedną wersję tych samych danych.

## Archiwum z metadanymi

Opcja `--with-meta` przyjmuje ścieżkę do nowego lub pustego katalogu. Z katalogu głównego repozytorium uruchom:

```bash
python3 Crawler/fixtures/generate.py --with-meta Crawler/data/demo-basic
python3 Crawler/fixtures/generate.py --with-meta --extended Crawler/data/demo-extended
```

Nazwy plików zaczynają się od czasu pobrania w UTC (`YYYYMMDDTHHMMSSZ`) i numeru pobrania w archiwum. Konwersja zachowuje ten sam identyfikator. Mały zestaw zawiera cztery symulowane odpowiedzi, po jednej dla każdego dostawcy. Dla każdej powstają trzy pliki. Przykład pierwszego pobrania w trybie podstawowym obejmuje:

* `raw/mock-stations/20261201T000000Z-0001.json` — fikcyjna odpowiedź z tablicą `rows`. Zawiera również dane rozszerzone.
* `raw/mock-stations/20261201T000000Z-0001.meta.json` — [metadane](../weather-meta.example.json) zgodne z [kontraktem](../weather-meta.json), w tym kontekst zapytania oraz rozmiar pliku odpowiedzi w bajtach.
* `normalized/basic/mock-stations/20261201T000000Z-0001.json` — oczekiwany wynik konwersji z sekcją `fetch` uzupełnioną o wersję parsera.

Opcja `--extended` zmienia tylko zawartość i katalog wyników konwersji (`normalized/extended/`). Oba archiwa zawierają identyczne pliki w `raw/`. Generator grupuje rekordy według dostawcy, stacji, trybu, dnia ważności UTC i czasu pobrania. Opcje `--full` i `--no-missing-data` działają także z `--with-meta`. Wszystkie żądania i odpowiedzi są symulowane lokalnie.

## Test parowania i metryk

Mały plik zawiera 14 rekordów dla EPWA z 15 stycznia 2026 r. od 00:00 do 03:00 UTC, w trybie `historical`. Prognozy mają wyprzedzenie 6 godzin.

Połącz każdą prognozę z `observation_actual` według `source.station_id`, `timestamps.valid_at` i `acquisition_mode`. Pomiń `observation_interpolated` i prognozy bez pomiaru dla danej godziny. Dla każdej metryki pomiń pary, w których brakuje jej wartości po którejkolwiek stronie. Zachowaj wartości zerowe. Oblicz błąd temperatury jako prognozę minus pomiar. Wyniki w °C po zaokrągleniu do czterech miejsc powinny wyglądać tak:

| Dostawca | Błędy w kolejności godzin | Liczba par | MAE | RMSE | Bias |
| --- | --- | ---: | ---: | ---: | ---: |
| mock-north | −1, 0, 1 | 3 | 0,6667 | 0,8165 | 0 |
| mock-west | 2, 0 | 2 | 1 | 1,4142 | 1 |

## Symulacja braków danych

Domyślnie generator powtarza ten sam wzorzec dla każdej stacji i każdego dnia. Godziny dotyczą `valid_at` w UTC i wszystkich horyzontów.

| Źródło | Pola z wartością `null` | Brak całego rekordu |
| --- | --- | --- |
| mock-north | `wind.gust_ms` zawsze, `dew_point_c` o 02:00 | — |
| mock-west | `sky.visibility_m` zawsze | 01:00 |
| mock-stations | `humidity_pct` o 01:00 i 02:00 | 03:00 |

Opcja `--no-missing-data` wyłącza tę symulację w obu rozmiarach zestawu (16 lub 4608 rekordów). Nadal występują pierwotne wartości `null` w polach jakości powietrza, `raw_payload_ref` i prawdopodobieństwa opadów w obserwacjach.

```bash
python3 Crawler/fixtures/generate.py --no-missing-data weather-series.original.json
```

## Dane do rankingów i wykresów

Uruchom w katalogu głównym repozytorium z Pythonem 3.8 lub nowszym. Generator korzysta wyłącznie z biblioteki standardowej i nadpisuje wskazany plik.

```bash
python3 Crawler/fixtures/generate.py --full weather-series.full.json
```

Pełny plik zawiera 4512 rekordów, w tym 3384 prognoz. Obejmuje Warszawę (EPWA), Londyn (EGLL) i Berlin (EDDB). Dla stycznia, kwietnia, lipca i października 2026 r. zawiera po 24 godziny z dnia 15. (`historical`) i 16. (symulowany `live`). Między miesiącami są przerwy. Każdy dostawca prognozuje na 6, 24 i 72 godziny do przodu. Horyzont oblicz jako `valid_at - issued_at`.

Wykresy można filtrować według stacji, dostawcy, trybu i horyzontu. Wartości `null` oznaczają brak danych, np. dla jakości powietrza. Mały zestaw jest podzbiorem pełnego. Wczytuj je osobno lub usuń duplikaty przy imporcie.

Aby odtworzyć mały plik, pomiń opcję `--full`:

```bash
python3 Crawler/fixtures/generate.py Crawler/fixtures/weather-series.example.json
```
