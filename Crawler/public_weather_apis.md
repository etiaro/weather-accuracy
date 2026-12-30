# Publiczne i komercyjne API pogodowe (prognozy, obserwacje i archiwa)

**W projekcie wykorzystamy wyłącznie darmowe źródła danych.** Katalog opisuje również płatne funkcje dostawców dla porównania. Są one poza zakresem projektu.

Zestawienie źródeł pogody dopasowane do modelu danych z [kontraktu rekordu](README.md#kontrakt-12) (wersja 1.2), z rozróżnieniem na:
* **prognozy:** `live` (bieżące) oraz `historical` (archiwalne uruchomienia modeli z wyprzedzeniem obliczanym jako `valid_at - issued_at`),
* **obserwacje:** `observation_actual` (bezpośrednie pomiary ze stacji) vs `observation_interpolated` (reanalizy / siatki / dane syntetyzowane) oraz `live` vs `historical`.

---

## 1. API prognoz pogody (modele NWP i serwisy wielousługowe)

| Dostawca | Wymagany klucz API | Darmowy limit i warunki | Horyzont prognozy i modele | Obserwacje i dane historyczne |
| :--- | :--- | :--- | :--- | :--- |
| **Open-Meteo** (`api.open-meteo.com`) | Nie (dla użytku niekomercyjnego) | Do ~10 000 zapytań dziennie (~600/min); licencja CC BY 4.0 (wymagane podanie źródła). | Do 16 dni; ponad 30 modeli (ECMWF, DWD ICON, NOAA GFS, Météo-France itp.). | **Historical Weather API** = reanaliza ERA5/ERA5-Land (od 1940, opóźnienie ~5 dni, `observation_interpolated`). **Historical Forecast API** (~2021+) skleja pierwsze godziny kolejnych uruchomień. **Previous Model Runs API** (offsety 1–7 dni) i **Single Runs API** (`&run=...`, od sty 2024) dają prawdziwe **archiwalne prognozy** (`historical`) za darmo dla celów niekomercyjnych. |
| **MET Norway** (`api.met.no`, `frost.met.no`, `thredds.met.no`) | Nie dla `api.met.no` (wymagany unikalny `User-Agent` z kontaktem); darmowy `Client ID` dla `frost.met.no` | Fair-use (zalecane odświeżanie maks. co 3 godz. poza Skandynawią); dozwolony użytek komercyjny (CC). | `Locationforecast 2.0`: do 9–10 dni (ECMWF/MEPS); `Nowcast` (Skandynawia). | Samo `api.met.no` nie udostępnia archiwum stacji — bezpośrednie obserwacje historyczne i bieżące są w **`frost.met.no`**, a archiwalne pliki modeli NWP (NetCDF/OPeNDAP, np. MEPS/AROME) w **`thredds.met.no`**. |
| **WeatherAPI** (`weatherapi.com`) | Tak (darmowa rejestracja) | 100 000 zapytań/miesiąc (wymagana atrybucja); dozwolone również cele komercyjne. | 3 dni (godzinowo i dobowo) w planie darmowym. | `history.json` dostępne za darmo od 2010 r. — dane są jednak **syntetyzowane/mieszane (`observation_interpolated`)**, nie są surowymi odczytami ze stacji ani archiwalnymi prognozami. |
| **OpenWeatherMap** (`openweathermap.org`) | Tak (darmowa rejestracja) | 1 000 zapytań dziennie w One Call API 3.0 (wymagane podpięcie karty) lub 60 req/min w planie klasycznym 5-dniowym. | 5 dni (krok 3h, plan klasyczny) lub 8 dni (One Call 3.0). | Obserwacje bieżące i `timemachine` (od 1979 r.) mają charakter mieszany (`observation_interpolated`). **History API** wymaga płatnych planów (Professional/Expert); jednorazowe **History Bulk** kosztuje 10 USD/lokalizację. Prawdziwe archiwalne prognozy (**History Forecast Bulk**, od paź 2017, 4 runy/dobę, 16d) to płatny zakup jednorazowy (45 USD/lokalizację). |
| **Visual Crossing** (`visualcrossing.com`) | Tak (darmowe konto) / ograniczony dostęp bez klucza | 1 000 rekordów dziennie za darmo; dozwolone użycie niekomercyjne i komercyjne w ramach limitu. | Do 15 dni (godzinowo i dobowo). | Historia obserwacji łączy dane stacyjne z reanalizą. Prawdziwe **archiwalne prognozy** (`forecastBasisDate` / `forecastBasisDay`) **nie są dostępne** w planie darmowym — wymagają płatnego dodatku Historical Forecast. |
| **Bright Sky (DWD Open Data)** (`api.brightsky.dev`) | Nie | Całkowicie darmowe i open-source (instancja publiczna lub self-hosting); obowiązują warunki DWD. | Prognozy DWD MOSMIX (globalnie, najwyższa gęstość w Niemczech). | W jednym REST API (`/current_weather`, `/weather`) łączy **rzeczywiste pomiary stacji DWD** (`observation_actual`, od **2010 r.**) oraz aktualne prognozy. Brak archiwum historycznych uruchomień prognoz. |
| **dynamical.org** (`api.dynamical.org`) | Nie | Darmowe publiczne API oraz katalogi Zarr/Icechunk / STAC. | Prognozy globalne (ECMWF IFS/AIFS, NOAA GFS, GEFS itp.). | Nowoczesne, chmurowe archiwum **historycznych uruchomień modeli NWP** (`forecast` + `historical`) bez konieczności parsowania plików GRIB2. |
| **Herbie** (`herbie-data`, biblioteka Python) | Nie | Darmowy dostęp do publicznych bucketów chmurowych (AWS, GCP, Azure, NOAA NOMADS). | Surowe prognozy NWP (GFS, GEFS, HRRR, ECMWF IFS/AIFS). | Narzędzie do pobierania i wycinania (`xarray`/GRIB2) bieżących i archiwalnych uruchomień modeli. Głębokość archiwum zależy od dostawcy chmurowego (okno kroczące lub wieloletnie dla GFS). |
| **meteoblue** (`meteoblue.com`) | Tak | Darmowy **1-roczny trial** (10 mln kredytów); następnie plany komercyjne (model kredytowy). | Wieloletnia oferta modeli globalnych i regionalnych (w tym `history_days` do 4 dni wstecz). | **History API** = reanaliza ERA5T (od 1940 r., ~8 dni opóźnienia, `observation_interpolated`). Unikalny **Model-Run Archive API** udostępnia niezmodyfikowane **historyczne uruchomienia prognoz**. |
| **Tomorrow.io** (`tomorrow.io`) | Tak | Plan darmowy: 500 zapytań/dzień (25/godz., 3/s). | Prognozy minutowe, godzinowe i dobowe. | `Recent History` (7 dni) i `Historical Archive` (do 20 lat, reanaliza mieszająca krótkie prognozy z obserwacjami, opóźnienie finalizacji 7–90 dni — `observation_interpolated`, ograniczenia dla długich zakresów). Brak archiwum surowych prognoz długoterminowych. |
| **Weatherbit** (`weatherbit.io`) | Tak | Plan darmowy: 50 zapytań/dzień (tylko niekomercyjnie). | Prognozy godzinowe i dobowe. | Historia mieszana (`observation_interpolated`, 5–30 lat) wyłącznie w płatnych planach. Brak API do archiwalnych uruchomień prognoz. |

---

## 2. API rzeczywistych odczytów ze stacji pomiarowych (`record_type = "observation_actual"`)

Usługi poniżej udostępniają rzeczywiste pomiary z naziemnych stacji synoptycznych, lotniskowych, środowiskowych lub obywatelskich.

| Dostawca | Wymagany klucz API | Darmowy limit i warunki | Zakres stacji i typ danych | Dane bieżące vs archiwalne |
| :--- | :--- | :--- | :--- | :--- |
| **IMGW** (`danepubliczne.imgw.pl`) | Nie | Bezpłatny, otwarty dostęp do danych publicznych (JSON/XML/CSV). | Polska: stacje synoptyczne (`/api/data/synop`), ogólne meteorologiczne (`/api/data/meteo/`), hydrologiczne i ostrzeżenia. | Bieżące odczyty **`live`** przez REST API; wieloletnie archiwum **`historical`** w plikach CSV/ZIP (`/data/dane_pomiarowo_obserwacyjne/`). Brak publicznego API prognoz na `danepubliczne.imgw.pl`. |
| **Aviation Weather Center** (`aviationweather.gov/api/data`) | Nie (zalecany własny nagłówek `User-Agent`) | Do 100 zapytań/min (dla większego ruchu pliki cache); domena publiczna rządu USA. | Tysiące stacji lotniskowych na całym świecie; surowe i zdekodowane raporty **METAR** (oraz tekstowe prognozy lotniskowe **TAF**). | Świetne źródło bieżących pomiarów **`live`**, ale historia API jest ograniczona do **~30 dni wstecz** (limit ~400 wpisów/zapytanie). |
| **Iowa Environmental Mesonet (IEM)** (`mesonet.agron.iastate.edu/cgi-bin/request/asos.py`) | Nie | Bezpłatny, otwarty dostęp CSV; uprzejmy limit ~1 zapytanie/s oraz maks. 1 000 station-years na zapytanie. | Globalne stacje lotniskowe ASOS/AWOS/METAR (w tym polskie lotniska, np. `EPWA`). | Uzupełnia 30-dniowy limit AWC: wieloletnie archiwum **`historical`** (od połowy XX w.) aktualizowane niemal na bieżąco (`live`/near-live). |
| **NOAA NCEI – GHCNh** *(następca ISD)* (`ncei.noaa.gov` / AWS Open Data) | Nie | Bezpłatny, otwarty dostęp (pliki PSV i Apache Parquet przez NODD / AWS). | Globalne stacje synoptyczne i lotniskowe (GHCNh integruje źródła ISD oraz >100 dodatkowych baz). | **Uwaga:** Starszy produkt **ISD ("Global Hourly")** przestał być aktualizowany po **24 sierpnia 2025 r.** (wyłączenie bezpośrednich pobrań zaplanowano na **31 lipca 2026 r.**). GHCNh jest archiwum **`historical`** aktualizowanym wsadowo raz dziennie (nie jest strumieniem `live`). |
| **Meteostat** (`dev.meteostat.net`) | Tak (RapidAPI) lub Nie (biblioteka Python / pliki bulk) | 500 req/miesiąc w darmowym JSON API; nielimitowane pliki CSV/Parquet (CC BY 4.0). | Tysiące oficjalnych stacji państwowych (NOAA, DWD, IMGW itp.); dane godzinowe, dobowe i normy. | Świeże obserwacje mają ~2–3h opóźnienia w JSON API (surowe `observations.parquet` odświeżane co kilka minut, podlegają korekcie QC w ciągu 24h). Flaga `model=true` to **uzupełnianie braków (`observation_interpolated`)**, a nie prognoza na przyszłość. |
| **Synoptic Data** (dawniej MesoWest, `synopticdata.com`) | Tak | 14-dniowy trial komercyjny; darmowy **Open Access Program** dla studentów/naukowców (`.edu`). | Bardzo gęsta sieć publicznych i prywatnych stacji naziemnych (National Mesonet Program i inne). | Obserwacje **`live`** i **`historical`** (`observation_actual`); głębokie archiwa dla użytkowników komercyjnych są płatne. |
| **Sensor.Community** (`data.sensor.community` / `archive.sensor.community`) | Nie | Brak sztywnego limitu (cykl 5–10 min); otwarte dane (ODbL). | Ponad 15 000 obywatelskich czujników (PM2.5/PM10, temp., wilgotność, ciśnienie). | Live API ma retencję tylko **24–48 godz.**; historia znajduje się w plikach CSV/Parquet na **`archive.sensor.community`**. Ze względu na brak kalibracji czujników obywatelskich słabo nadaje się jako główny wzorzec meteorologiczny. |
| **OpenAQ v3** (`api.openaq.org`) | Tak (darmowa rejestracja) | Darmowy dostęp (`X-API-Key`). | Tysiące rządowych i referencyjnych stacji jakości powietrza (część raportuje parametry meteorologiczne: temp., RH; wiatr/ciśnienie zależnie od źródła). | Obserwacje bieżące i historyczne (`/measurements`, `/hours`, `/days`). |

---

## 3. Macierz możliwości według kontraktu rekordu

Legenda: **✅** dostępne (w darmowym planie / otwarcie) · **💰** płatne / trial / add-on · **⚠️** ograniczone / z zastrzeżeniem (patrz szczegóły wyżej) · **❌** brak.

| Dostawca | Forecast `live` | Forecast `historical` | `observation_actual` `live` | `observation_actual` `historical` | `observation_interpolated` `live` | `observation_interpolated` `historical` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Open-Meteo** | ✅ | ✅ *(Previous/Single Runs, niekom.)* | ❌ | ❌ | ✅ *(model)* | ✅ *(ERA5 / ERA5-Land)* |
| **MET Norway** (`api`/`frost`/`thredds`) | ✅ | ⚠️ *(thredds NetCDF)* | ✅ *(frost)* | ✅ *(frost)* | ❌ | ❌ |
| **WeatherAPI** | ✅ | ❌ | ❌ | ❌ | ✅ *(syntet.)* | ✅ *(`history.json`, od 2010)* |
| **OpenWeatherMap** | ✅ | 💰 *(History Forecast Bulk)* | ❌ | ❌ | ✅ *(mieszane)* | 💰 *(timemachine / Bulk)* |
| **Visual Crossing** | ✅ | 💰 *(`forecastBasisDate`)* | ⚠️ *(stacje + interp.)* | ⚠️ *(stacje + reanaliza)* | ✅ | ✅ |
| **Bright Sky (DWD)** | ✅ | ❌ | ✅ *(gł. DE)* | ✅ *(od 2010)* | ❌ | ❌ |
| **dynamical.org** | ✅ | ✅ *(Zarr/API)* | ❌ | ❌ | ❌ | ❌ |
| **Herbie** *(Python/GRIB2)* | ✅ | ⚠️ *(zależne od chmury)* | ❌ | ❌ | ❌ | ❌ |
| **meteoblue** | ✅ | 💰 *(Model-Run Archive)* | ❌ | ❌ | ⚠️ *(symul.)* | 💰 *(ERA5T, 1-yr trial)* |
| **Tomorrow.io** | ✅ | ❌ | ❌ | ❌ | ✅ *(nowcast)* | ⚠️ *(7d / płatne 20l.)* |
| **Weatherbit** | ✅ | ❌ | ❌ | ❌ | ✅ | 💰 |
| **IMGW** | ❌ | ❌ | ✅ *(PL)* | ✅ *(CSV/ZIP, PL)* | ❌ | ❌ |
| **Aviation Weather Center** | ⚠️ *(TAF)* | ⚠️ *(TAF ~30 dni)* | ✅ *(METAR)* | ⚠️ *(~30 dni)* | ❌ | ❌ |
| **IEM (ASOS/METAR)** | ❌ | ❌ | ⚠️ *(near-live)* | ✅ *(dekady)* | ❌ | ❌ |
| **NOAA NCEI – GHCNh** *(zast. ISD)* | ❌ | ❌ | ❌ *(wsadowo 1x/d)* | ✅ *(Parquet/PSV)* | ❌ | ❌ |
| **Meteostat** | ❌ | ❌ | ⚠️ *(opóźn. ~2–3h)* | ✅ *(CSV/Parquet)* | ⚠️ *(`model=true`)* | ⚠️ *(`model=true`)* |
| **Synoptic Data** | ❌ | ❌ | 💰 *(trial / .edu)* | 💰 *(trial / .edu)* | ❌ | ❌ |
| **Sensor.Community** | ❌ | ❌ | ⚠️ *(obywat., 24–48h)* | ⚠️ *(archive CSV/Parquet)* | ❌ | ❌ |
| **OpenAQ v3** | ❌ | ❌ | ⚠️ *(gł. AQ + temp/RH)* | ⚠️ *(gł. AQ + temp/RH)* | ❌ | ❌ |

> **Rekomendacja startowa dla `weather-accuracy`:**
> * **Prognozy do natychmiastowego backtestingu (`forecast` + `historical`):** Open-Meteo (Previous/Single Runs API) oraz `dynamical.org` / Herbie.
> * **Wzorzec prawdy (`observation_actual`):** IMGW (Polska), Aviation Weather Center (świat, `live`), IEM ASOS/METAR (świat, `historical`), Meteostat (oficjalne stacje, `historical`), Bright Sky (DWD/DE) oraz NOAA GHCNh (zamiast wycofanego ISD).
