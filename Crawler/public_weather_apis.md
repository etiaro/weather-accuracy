# Publiczne darmowe API pogodowe (cały świat)

## 1. Publiczne prognozy pogody z darmowym API (cały świat)

Usługi poniżej udostępniają dane z modeli numerycznych (NWP) dla dowolnych współrzędnych geograficznych na Ziemi bez opłat w planie podstawowym lub otwartym.

| Dostawca | Wymagany klucz API | Darmowy limit i warunki | Horyzont prognozy i modele |
| :--- | :--- | :--- | :--- |
| **Open-Meteo** (`api.open-meteo.com`) | Nie (dla użytku niekomercyjnego) | Do ~10 000 zapytań dziennie; licencja CC BY 4.0 (wymagane podanie źródła). | Do 16 dni; ponad 30 modeli (ECMWF, DWD ICON, NOAA GFS, Météo-France itp.). |
| **MET Norway Locationforecast 2.0** (`api.met.no`) | Nie (wymagany unikalny nagłówek `User-Agent` z kontaktem) | Brak sztywnego licznika (fair-use, zalecane odświeżanie maks. co 3 godz. poza Skandynawią); dozwolony użytek komercyjny (CC). | Do 9–10 dni; dane Norweskiego Instytutu Meteorologicznego oparte m.in. na ECMWF. |
| **WeatherAPI** (`weatherapi.com`) | Tak (darmowa rejestracja) | 1 000 000 lub 100 000 zapytań/miesiąc (zależnie od aktualnego progu darmowego planu); również do celów komercyjnych. | 3 dni (godzinowo i dobowo) w planie darmowym. |
| **OpenWeatherMap** (`openweathermap.org`) | Tak (darmowa rejestracja) | 1 000 zapytań dziennie (One Call API 3.0 po podpięciu karty z limitem 0 USD) lub 60 zapytań/min dla podstawowego endpointu 5-dniowego. | 5 dni (krok 3-godzinny w darmowym planie klasycznym) lub 8 dni (One Call 3.0). |
| **Visual Crossing** (`visualcrossing.com`) | Nie (dla podstawowych zapytań) lub Tak (konto darmowe) | 1 000 rekordów dziennie za darmo; dozwolone użycie niekomercyjne i komercyjne w ramach limitu. | Do 15 dni (godzinowo i dobowo) oraz dane historyczne w jednym endpointcie. |

---

## 2. Publiczne odczyty pogody ze stacji pogodowych z darmowym API (cały świat)

Usługi poniżej agregują rzeczywiste pomiary z naziemnych stacji meteorologicznych, lotniskowych i obywatelskich, a nie wyłącznie wyliczenia z modeli siatkowych.

| Dostawca | Wymagany klucz API | Darmowy limit i warunki | Zakres stacji i typ danych |
| :--- | :--- | :--- | :--- |
| **Aviation Weather Center** (`aviationweather.gov/api/data`) | Nie (zalecany własny nagłówek `User-Agent`) | Do 100 zapytań/minutę (dla dużych wolumenów darmowe pliki cache co 1 min); domena publiczna rządu USA. | Tysiące stacji lotniskowych na całym świecie; surowe i zdekodowane raporty **METAR** (temperatura, wiatr, ciśnienie QNH, widzialność, zachmurzenie). |
| **NOAA NCEI – Global Hourly (ISD)** (`ncei.noaa.gov`) | Nie (lub darmowy token dla CDO Web Services) | Bezpłatny, otwarty dostęp bez subskrypcji (pliki CSV/JSON przez API Data Service). | Ponad 14 000 aktywnych stacji synoptycznych i lotniskowych na świecie (archiwum od 1901 r. z codzienną aktualizacją). |
| **Meteostat** (`dev.meteostat.net`) | Tak (przez RapidAPI) lub Nie (biblioteka Python / zrzuty danych) | 500 zapytań/miesiąc w darmowym JSON API; nielimitowane pobieranie bezpośrednich plików CSV/Parquet (licencja CC BY 4.0). | Tysiące oficjalnych stacji państwowych (m.in. NOAA, DWD, IMGW); obserwacje godzinowe, dobowe i normy klimatyczne. |
| **Sensor.Community** (`data.sensor.community`) | Nie | Brak sztywnego limitu klucza (odpytywanie co 5–10 min zgodnie z cyklem czujników); otwarte dane (ODbL). | Ponad 15 000 obywatelskich stacji pomiarowych na świecie; temperatura, wilgotność, ciśnienie oraz pyły zawieszone PM2.5/PM10. |
| **OpenAQ v3** (`api.openaq.org`) | Tak (darmowa rejestracja) | Darmowy dostęp w czasie zbliżonym do rzeczywistego oraz historycznym. | Tysiące rządowych i referencyjnych stacji monitoringu środowiska na świecie (głównie jakość powietrza oraz powiązane parametry meteorologiczne). |