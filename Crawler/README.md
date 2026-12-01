# Format zapisu odczytów pogody / prognozy

Patrz: [weather-data.json](weather-data.json)

## Sugerowany słownik dla sky.condition_code
Aby aplikacje klienckie nie musiały parsować dziesiątek wariantów opisów słownych, warto ograniczyć condition_code do stałego zbioru:
```enum
clear, partly_cloudy, cloudy, fog, drizzle, rain, freezing_rain, snow, sleet, thunderstorm, unknown
```
