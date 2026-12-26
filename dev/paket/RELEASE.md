Erste veröffentlichte Fassung von Mote, einer eigenständigen Programmiersprache mit drei Zielen: wenig Token, wenig Hardware, hohe Geschwindigkeit.

## Installieren

Benötigt Linux auf x86-64 (unter Windows zum Beispiel über WSL), Python 3.12 oder neuer sowie clang und lld in Version 18.

```
sudo apt install clang lld python3
wget https://github.com/program3939/mote/releases/download/v2.0/mote-2.0.tar.gz
tar xzf mote-2.0.tar.gz && cd mote-2.0
./mote -e 'sum x<10: x*x'
```

## Inhalt

- Compiler mit vollständiger Typinferenz, erzeugt eigenständige Programme ohne libc
- Speicherverwaltung über Regionen mit einem Sammler in zwei Generationen
- SIMD-Erzeugung für Zahlenschleifen
- Module `big`, `json` und `md5`
- Anleitung mit geprüften Beispielen, 30 Beispielprogramme, Tests

## Stand gegenüber Rust

Gemessen an 35 fremden Aufgaben mit jeweils vorher eingefrorenem Compiler:

- **Token:** 3,1-mal weniger im Mittel, weniger bei 34 von 35 Aufgaben
- **RAM:** weniger bei 23 von 35 Aufgaben, bei großen Datenmengen oft mehr
- **Geschwindigkeit:** im Mittel etwa gleichauf, je nach Aufgabe deutlich schneller oder langsamer

Alle Einzelwerte stehen im [Bericht](https://github.com/program3939/mote/blob/v2.0/BERICHT.md).

## Bekannte Grenzen

- keine Threads, kein Netzwerk, keine regulären Ausdrücke
- Zugriff über `nil` stürzt ab, ohne Meldung mit Zeilennummer
- ausgereift nur auf Linux mit x86-64
- junger Compiler, nicht für den produktiven Einsatz gedacht

## Lizenz

Kostenlos für private und andere nichtkommerzielle Zwecke. Unternehmen und Selbstständige brauchen eine [kostenpflichtige Lizenz](https://github.com/program3939/mote/blob/v2.0/KOMMERZIELL.md).
