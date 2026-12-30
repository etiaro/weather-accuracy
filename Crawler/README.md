# Format zapisu odczytów pogody / prognozy

## Kontrakt 1.2

| Plik | Zakres | Przykład |
| --- | --- | --- |
| [weather-data-basic.json](weather-data-basic.json) | Wspólne pola każdego rekordu, w tym podstawowe pomiary | [Rekord podstawowy](weather-data-basic.example.json) |
| [weather-data-extended.json](weather-data-extended.json) | Dodatkowe pola dostępne u dostawcy, w tym jakość, parametry pomiaru i niepewność | [Rozszerzenie tego samego rekordu](weather-data-extended.example.json) |
| [weather-meta.json](weather-meta.json) | Metadane jednej surowej odpowiedzi dla konwertera | [Przykładowy plik metadanych](weather-meta.example.json) |
| [weather-series.json](weather-series.json) | Wersja schematu, metadane pobrania i tablica rekordów | [Seria testowa](fixtures/weather-series.example.json) |

Pliki opisują format za pomocą nazw pól i typów. Podział na `basic` i `extended` dotyczy definicji pól. Konwerter `basic` zapisuje wyłącznie pola podstawowe. W planowanym trybie `extended` każdy rekord zawiera pola podstawowe i dostępne rozszerzenia. Łącz obiekty rekurencyjnie, np. dodaj `variable_direction` do istniejącego `metrics.wind`, zachowując prędkość i kierunek. Odrzuć powtórzony klucz w obiekcie lub kolizję pełnych ścieżek przy scalaniu. Od wersji 1.2 `schema_version` występuje tylko w nagłówku serii. Metadane HTTP zapisuj raz w `fetch`. Zbiorcze serie syntetyczne pomijają `fetch`. [Generator archiwum](fixtures/README.md#archiwum-z-metadanymi) symuluje osobne pobrania wraz z metadanymi.

### Pola badawcze w `extended`

Pola badawcze należą wyłącznie do [weather-data-extended.json](weather-data-extended.json). Crawler zachowuje je w surowej odpowiedzi od pierwszego pobrania. Konwerter udostępni je w JSON po wdrożeniu trybu `extended`.

* `forecast` opisuje typ prognozy, rozdzielczość modelu, członka zespołu prognostycznego lub percentyl.
* `uncertainty.temperature_c` zawiera percentyle temperatury i odchylenie standardowe.
* `uncertainty.precipitation_exceedance` zawiera prawdopodobieństwa przekroczenia dodatkowych progów opadów w określonych przedziałach czasu.

## Kompletność pobierania

**Crawler będzie korzystał wyłącznie z darmowych źródeł danych.** Po wyczerpaniu darmowego limitu wstrzymujemy zapytania do czasu jego odnowienia.

Przy każdym użyciu API pobieraj wszystkie dane dostępne bez opłat dla wybranych lokalizacji i okresu. Uwzględnij opcjonalne zmienne, modele, poziomy, horyzonty i strony wyników. Gdy API ogranicza rozmiar zapytania, podziel je na części i respektuj limity dostawcy. Domyślna lista zmiennych API ani lista metryk rankingu nie ogranicza pobierania.

Zachowaj pełną treść każdej odpowiedzi w `raw/`. Dane bez mapowania pozostają w surowej odpowiedzi do późniejszego przetworzenia. Zgłoś niepełne pobranie, jeśli nie udało się pobrać którejś części.

* Brakującą wartość podstawową oznacz przez `null`, jeśli dopuszcza to typ. Niedostępne rozszerzenia można pominąć. Znane przyczyny braków zapisuj w `quality.missing_fields` pod pełną ścieżką pola. Zero jest prawidłowym pomiarem.
* `location.lat/lon` określają punkt odniesienia. Współrzędne zapytania i siatki podawaj, gdy różnią się od punktu odniesienia. Identyfikatora stacji z `source.station_id` nie powtarzaj w `icao_id` ani `wmo_id`.
* `metrics.precipitation.period_s` dotyczy sum deszczu i śniegu bez okresu w nazwie. Próg i okres podstawowego prawdopodobieństwa opadu podaj w `measurement`. W `uncertainty.precipitation_exceedance` zapisuj tylko dodatkowe, unikalne pary progu i okresu.

## Dwa niezależne programy

1. **Crawler** z wewnętrznym harmonogramem pobiera pełne odpowiedzi API i archiwizuje je z metadanymi w `raw/`. Działa również przy wyłączonym konwerterze.
2. **Konwerter** czyta archiwum bez sieci ani kluczy API. W pierwszej wersji zapisuje jedną [serię JSON](weather-series.json) w `normalized/basic/` na każdą poprawnie przetworzoną odpowiedź. Późniejszy tryb `extended` pozwoli przetworzyć te same pliki do `normalized/extended/` bez ponownego pobierania.

Oba programy planujemy w Scali 3 (sbt, ScalaTest). Każdy rekord wskazuje oryginał przez `raw_payload_ref` względem wspólnego katalogu danych. Import do bazy i deduplikacja należą do osobnego modułu. [Generator testowy](fixtures/README.md) już obsługuje oba zakresy.

## Dokumentacja projektu

* [Dane testowe](fixtures/README.md) — gotowy szereg JSON, generator i oczekiwane wyniki MAE, RMSE oraz bias.
* [Plan rozwoju, kolejność API, klucze i testy](docs/development-plan.md)
* [Architektura crawlera, zapis plików, sekrety i zależności](docs/architecture-and-setup.md)
* [Katalog i macierz możliwości API pogodowych](public_weather_apis.md)

## Typy rekordów i pochodzenie danych

Aby rzetelnie wyliczać błędy prognoz (**MAE**, **RMSE**) i uniknąć błędów metodologicznych (np. oceniania modelu NWP na podstawie reanalizy albo mylenia danych archiwalnych z pobranymi na żywo), każdy rekord rozróżnia dwie niezależne cechy:

| Pole | Wartości (enum) | Znaczenie |
| :--- | :--- | :--- |
| `record_type` | `forecast`, `observation_actual`, `observation_interpolated` | Prognoza, bezpośredni pomiar ze stacji lub czujnika (np. METAR, IMGW) albo wartość siatkowa, reanaliza (np. ERA5) lub dane mieszane z modeli. |
| `acquisition_mode` | `live`, `historical` | **`live`**: rekord pobrany przez crawler w czasie rzeczywistym (bieżąca prognoza lub świeży pomiar). **`historical`**: rekord pobrany wstecznie z archiwum (archiwalna obserwacja albo zarchiwizowane wcześniejsze uruchomienie modelu). |

Pole `timestamps.fetched_at` wskazuje moment pobrania danych w UTC. Pozwala ocenić opóźnienie pobrania. Tryb `acquisition_mode` określa crawler na podstawie sposobu pobrania danych.

Horyzont prognozy obliczamy jako `valid_at - issued_at`, bez zaokrąglania do pełnych godzin.

### Dozwolone kombinacje

| `record_type` | `acquisition_mode` | Przykład |
| :--- | :--- | :--- |
| `observation_actual` | `live` | Bieżący raport METAR z `aviationweather.gov` lub `/api/data/synop` z IMGW |
| `observation_actual` | `historical` | Archiwalny odczyt stacji z IEM ASOS/METAR, Meteostat (bez `model=true`), GHCNh, IMGW CSV/ZIP lub MET Norway Frost |
| `observation_interpolated` | `live` | Bieżący odczyt mieszany/siatkowy (np. OpenWeatherMap / WeatherAPI / Open-Meteo `current`) |
| `observation_interpolated` | `historical` | Reanaliza ERA5 / ERA5-Land (Open-Meteo Historical Weather, meteoblue History) lub `history.json` z WeatherAPI |
| `forecast` | `live` | Bieżąca prognoza pobrana na żywo przez crawler (np. Open-Meteo, MET Norway, OpenWeatherMap) |
| `forecast` | `historical` | Archiwalne uruchomienie prognozy z zachowanym horyzontem (np. Open-Meteo Previous Model Runs / Single Runs, `dynamical.org`, Visual Crossing `forecastBasisDate`) |

> **Wskazówka analityczna:** przy wyliczaniu metryk **MAE/RMSE** jako punkt odniesienia należy domyślnie używać wyłącznie obserwacji **`record_type = "observation_actual"`**. Porównywanie prognoz z obserwacjami `observation_interpolated` (reanaliza / dane mieszane) wprowadza błąd cykliczny, ponieważ oba źródła opierają się na modelach fizycznych.

## Sugerowany słownik dla `sky.condition_code`

Aby aplikacje klienckie nie musiały parsować dziesiątek wariantów opisów słownych, warto ograniczyć `condition_code` do stałego zbioru:

```enum
clear, partly_cloudy, cloudy, fog, drizzle, rain, freezing_rain, snow, sleet, thunderstorm, unknown
```
