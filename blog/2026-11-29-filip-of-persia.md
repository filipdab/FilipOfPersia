---
title: "Filip of Persia: jak powstała platformówka w lochach w jednym pliku Pythona"
date: 2026-11-29
author: Filip
tags: [gamedev, python, pygame, retro, platformówka]
cover: ../screenshots/04_swordfight.png
---

# Filip of Persia: jak powstała platformówka w lochach w jednym pliku Pythona

![Pojedynek na miecze w lochu](../screenshots/04_swordfight.png)

Są gry, do których wraca się po latach z sentymentu. Dla mnie to „kinowe” platformówki z przełomu lat 80. i 90., czyli gry, w których bohater nie skacze jak piłka, tylko biegnie, łapie się krawędzi, podciąga i ostrożnie stawia krok przed przepaścią. Postanowiłem zrobić własną grę w tym gatunku. Tak powstał **Filip of Persia**.

To pełnoprawna gra na komputer, a nie na przeglądarkę. Działa na **Windows, macOS i Linuxie**, a cały kod mieści się w jednym pliku Pythona.

## O co chodzi w grze

Filip trafił do lochów wezyra Zahhaka. Ma 30 minut, żeby się wydostać. Po drodze czekają go:

- **przepaście**: jeden poziom w dół przeżyjesz, dwa bolą, trzy zabijają,
- **kolce**, które wysuwają się z podłogi, gdy ktoś podejdzie,
- **kruszące się płyty**, które chwilę drżą i spadają piętro niżej,
- **kraty i płyty naciskowe**: nadepniesz płytę i masz kilka sekund, żeby dobiec do krat, zanim opadną,
- **strażnicy z szablami**, z każdym poziomem szybsi i lepiej blokujący,
- **mikstury**: czerwona leczy, złota dodaje trójkąt życia na stałe.

![Ostrożne kroki obok kolców i płyty naciskowej](../screenshots/03_spikes.png)

Jest dziesięć poziomów, od *The Cells* przez *The Old Aqueduct*, *The Collapsing Bridge* i ośmiopiętrową *The Tower* aż po *The Vizier's Throne*, gdzie drogę do wolności zagradza czempion wezyra. Wszystkie zaprojektowałem od zera, na siatce pokoi 10 × 3 płytki, przełączanych ekran po ekranie jak w klasykach.

## Sterowanie jak dawniej

Najważniejsze było dla mnie to, żeby gra *czuła się* jak tamte. Dlatego sterowanie jest klasyczne:

| Klawisz | Co robi |
|---|---|
| ← / → | bieg i obrót |
| Shift + ← / → | ostrożny krok (bezpieczny na kolcach, zatrzymuje się na krawędzi) |
| ↑ | skok w górę, chwyt krawędzi, wspinaczka, wejście do drzwi |
| ↑ + ← / → | skok z miejsca |
| bieg + ↑ | skok z rozbiegu przez dwie płytki przepaści |
| ↓ | kucnięcie, zejście z krawędzi, puszczenie się |
| Shift | chwyt w locie, picie mikstury, cios mieczem |
| ↑ w walce | blok; po udanym bloku Shift daje kontrę |

![Filip wisi na krawędzi](../screenshots/05_hanging.png)

Jest też mała pomoc, której w oryginałach nie było. Gdy naciśniesz skok w biegu tuż przed przepaścią, gra odczeka, aż Filip dobiegnie do krawędzi. Nie trzeba więc trafiać w pojedynczą klatkę. Mimo to każdy skok wymaga wyczucia.

## Jak to jest zrobione

### Jeden plik, zero obrazków

Gra nie ma ani jednego pliku graficznego czy dźwiękowego. Wszystko powstaje w kodzie podczas uruchamiania:

- **Ściany i podłogi** rysuje się z prostokątów. Każda cegła dostaje losowy, lekko inny odcień z ziarnem zależnym od poziomu, więc lochy wyglądają „ręcznie murowane”, ale zawsze tak samo.
- **Pochodnie** to dwa migoczące wielokąty i okrągła poświata nakładana trybem addytywnym (`BLEND_ADD`). Daje to ciepłe plamy światła na zimnym, niebieskim kamieniu.
- **Dźwięki** to krótkie syntezy próbka po próbce: szum z obwiednią daje kroki i upadki, kilka sinusoid o „nieharmonicznych” częstotliwościach daje szczęk szabli. Melodyjka na start poziomu jest zagrana w skali hidżaz, która od razu brzmi „orientalnie”.

### Szkielet zamiast sprite'ów

Filip i strażnicy to nie bitmapy, tylko **szkielety**: biodro, tułów, uda, łydki, ramiona, przedramiona i głowa. Każda poza to zestaw kątów, na przykład bieg, kucnięcie, zwis, wypad szablą czy blok. W każdej klatce bieżące kąty płynnie „doganiają” kąty docelowe. Dzięki temu przejścia między ruchami (lądowanie, podciąganie się, padanie po ciosie) wychodzą miękko, bez rysowania setek klatek.

Pozycja biodra liczy się sama: postać stoi tak, żeby najniższy punkt ciała dotykał podłogi. To samo równanie sprawia, że pokonany strażnik naturalnie osuwa się na ziemię.

### Fizyka „kinowa”, ale oparta na siatce

Ruch jest płynny w poziomie, ale wszystkie decyzje zapadają na siatce płytek:

- skok z rozbiegu jest dobrany tak, żeby przelecieć **dokładnie dwie** puste płytki,
- skok z miejsca pokonuje jedną,
- chwyt krawędzi działa, gdy dłonie mijają linię podłogi w pobliżu jej brzegu,
- obrażenia od upadku zależą od różnicy wysokości między najwyższym punktem lotu a lądowaniem.

Dzięki temu poziomy da się projektować na kartce w kratkę, jak dawniej.

### Walka na miecze

Strażnik podchodzi na dystans szabli i co jakiś czas wyprowadza cios z wyraźnym zamachem. Jeśli w tym momencie zablokujesz (↑), strażnik się zachwieje i przez chwilę nie umie się bronić. To moment na kontrę. Na wyższych poziomach strażnicy częściej blokują i szybciej tną, więc trzeba czekać na swoją okazję, a nie tylko wciskać Shift.

## Testy, które grają w grę

W repozytorium jest test, który uruchamia grę bez okna i **przechodzi pierwszy poziom** sterowany skryptem. Sprawdza skok z rozbiegu, przebiegnięcie po kruszącej się płycie, ostrożne kroki przez kolce, otwarcie kraty, pojedynek, wspinaczkę i wejście do drzwi. Przy okazji robi zrzuty ekranu, czyli te, które widzisz w tym artykule.

![Drugi poziom: The Cisterns](../screenshots/06_level2.png)

## Pobierz i zagraj

Kod jest na GitHubie: **[github.com/filipdab/FilipOfPersia](https://github.com/filipdab/FilipOfPersia)**.

Gotowe wersje na Windows (`.exe`), macOS (`.app`) i Linuxa buduje automatycznie GitHub Actions. Znajdziesz je w zakładce *Actions → Build → Artifacts*, a przy wydaniach także w *Releases*. Możesz też uruchomić grę ze źródeł:

```bash
pip install -r requirements.txt
python3 filip_of_persia.py
```

## Co dalej

Na liście mam pułapkę z ostrzami, obsługę pada i edytor poziomów, w którym mapę rysuje się znakami w pliku tekstowym. Jeśli zagrasz i utkniesz na którymś skoku albo masz pomysł na pułapkę, daj znać w *Issues* na GitHubie.

A teraz do lochów. Klepsydra już się sypie.
