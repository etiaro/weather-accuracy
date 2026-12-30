# Weather Accuracy — System oceny dokładności prognoz pogody

Aplikacja webowa służąca do automatycznego gromadzenia prognoz pogody z zewnętrznych dostawców, zestawiania ich z rzeczywistymi odczytami ze stacji meteorologicznych oraz statystycznej oceny trafności przewidywań.

**W projekcie wykorzystamy wyłącznie darmowe źródła danych pogodowych.**

Repozytorium projektu: [github.com/etiaro/weather-accuracy](https://github.com/etiaro/weather-accuracy)

---

## Cel projektu

Prognozy pogody różnią się skutecznością w zależności od dostawcy, horyzontu czasowego, lokalizacji czy pory roku. Celem systemu jest obiektywna weryfikacja jakości danych pogodowych poprzez:
* cykliczne pobieranie i archiwizowanie prognoz z jednego lub wielu API pogodowych,
* rejestrowanie rzeczywistych pomiarów ze stacji meteorologicznych dla tych samych punktów w czasie i przestrzeni,
* obliczanie standardowych metryk błędu predykcji (**MAE** — *Mean Absolute Error* oraz **RMSE** — *Root Mean Square Error*),
* generowanie wielowymiarowych rankingów dokładności prognoz (według miasta, wyprzedzenia czasowego, badanego parametru oraz pory roku).

---

## Stos technologiczny

* **Backend / Web Framework:** [Play Framework](https://www.playframework.com/) (architektura reaktywna, wbudowana obsługa zadań cyklicznych oraz warstwa REST/MVC)
* **Baza danych:** Relacyjna baza danych (np. PostgreSQL / H2 dla środowiska deweloperskiego) do przechowywania szeregów czasowych prognoz, odczytów oraz zagregowanych wyników
* **Testy i jakość kodu:** Testy jednostkowe i integracyjne (JUnit / ScalaTest) oraz dokumentacja w kodzie skupiona na intencji biznesowej (*dlaczego* dany komponent istnieje, a nie wyłącznie *co* wykonuje)

---

## Architektura i podział na moduły

Projekt został podzielony na pięć głównych modułów odpowiedzialnych za kolejne etapy przetwarzania danych — od akwizycji, przez składowanie i analizę, aż po prezentację wyników.

| Moduł | Opis i odpowiedzialność | Osoba odpowiedzialna |
| :--- | :--- | :--- |
| **Crawler prognoz i obserwacji** | Pobieranie wszystkich dostępnych danych z API i archiwizacja surowych odpowiedzi wraz z metadanymi. | **Kuba** |
| **Konwerter danych pogodowych** | Odczyt archiwum bez dostępu do sieci i zapis ujednoliconych serii JSON. Najpierw zakres `basic`, docelowo także `extended`. | **Kuba** |
| **Obsługa bazy danych i model danych** | Projekt schematu bazy danych, migracje, warstwa dostępu do danych (DAO/Repository) oraz zapewnienie spójności parowania prognoz z odczytami rzeczywistymi. | **Mikołaj** |
| **Analiza danych i silnik metryk** | Implementacja algorytmów obliczających błędy **MAE** i **RMSE** oraz agregacja wyników do rankingów (miasto, czas, parametr, pora roku). | **Mikołaj / Denis** |
| **Wizualizacja i frontend** | Interfejs użytkownika w oparciu o Play Framework, prezentacja rankingów, tabel porównawczych oraz wykresów trafności prognoz. | **Denis** |

*(Uwaga: podział zadań odzwierciedla wstępny plan prac i może ewoluować w trakcie rozwoju projektu).*

---

## Kluczowe funkcjonalności

1. **Akwizycja danych:**
   * Obsługa wielu źródeł prognoz (np. Open-Meteo, MET Norway, WeatherAPI, OpenWeatherMap) oraz stacji pomiarowych (np. IMGW, Aviation Weather Center, IEM).
   * Zbieranie kluczowych parametrów: temperatura, opady, prędkość wiatru, ciśnienie atmosferyczne, zachmurzenie.
2. **Weryfikacja i metryki błędów:**
   * **MAE (Średni błąd bezwzględny):** $\text{MAE} = \frac{1}{n} \sum_{i=1}^{n} |y_i - \hat{y}_i|$ — mierzy przeciętną wielkość błędu w jednostkach danego parametru.
   * **RMSE (Pierwiastek błędu średniokwadratowego):** $\text{RMSE} = \sqrt{\frac{1}{n} \sum_{i=1}^{n} (y_i - \hat{y}_i)^2}$ — silniej karze duże odchylenia (wartości odstające).
3. **Wielowymiarowe rankingi:**
   * **Według miasta:** porównanie sprawdzalności prognoz w różnych warunkach geograficznych i mikroklimatycznych.
   * **Według czasu (horyzontu):** analiza spadku dokładności wraz z wydłużaniem czasu wyprzedzenia (np. 6h, 24h, 72h).
   * **Według parametru:** ocena, które zjawiska są prognozowane najtrafniej.
   * **Według pory roku:** sezonowa analiza stabilności modeli pogodowych.

---

## Standardy wytwarzania oprogramowania

* **Testy:** Każdy moduł logiki biznesowej (w szczególności parsery danych z API oraz obliczenia MAE/RMSE) powinien być pokryty testami jednostkowymi weryfikującymi przypadki brzegowe i poprawność obliczeń.
* **Komentarze w kodzie:** Komentarze dokumentujące klasy i metody powinny wyjaśniać **cel architektoniczny i kontekst biznesowy** (np. dlaczego wybrano dany sposób parowania znaczników czasu lub obsługi brakujących odczytów), unikając powielania informacji oczywistych z samej sygnatury kodu.

---

## Struktura projektu

* [Dane testowe](Crawler/fixtures/README.md) — gotowy szereg JSON, generator i oczekiwane wyniki MAE, RMSE oraz bias.
* [`Crawler/`](Crawler/README.md) — specyfikacja formatu danych, katalog i macierz API pogodowych oraz dokumentacja planowania crawlera.

---

## Uruchomienie lokalne (szablon)

```bash
# Klonowanie repozytorium
git clone https://github.com/etiaro/weather-accuracy.git
cd weather-accuracy

# Uruchomienie aplikacji (Play Framework / sbt)
sbt run

# Uruchomienie zestawu testów
sbt test
```