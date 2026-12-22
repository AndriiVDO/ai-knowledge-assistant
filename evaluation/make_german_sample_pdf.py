"""Create the fictional German manual used to compare the search modes."""

from pathlib import Path

import pymupdf

PAGES = [
    (
        "Sicherheitshinweise",
        "Lesen Sie diese Anleitung vor der ersten Benutzung der Waschmaschine Nordwind W7. "
        "Das Gerät wiegt 74 Kilogramm und darf nur von zwei Personen getragen werden. "
        "Kinder unter acht Jahren dürfen sich dem Gerät nur unter Aufsicht nähern. "
        "Ziehen Sie vor jeder Reinigung den Netzstecker. Verwenden Sie keine Verlängerungskabel "
        "und keine Mehrfachsteckdosen. Berühren Sie das Türglas während des Kochprogramms nicht, "
        "da es sehr heiß wird.",
    ),
    (
        "Aufstellung und Anschluss",
        "Entfernen Sie vor der Inbetriebnahme die vier Transportsicherungen an der Rückseite. "
        "Wird das Gerät mit eingesetzten Sicherungen gestartet, kann die Trommel beschädigt werden. "
        "Richten Sie das Gerät mit den Stellfüßen waagerecht aus. Der Wasserdruck muss zwischen "
        "1 und 10 bar liegen. Der Ablaufschlauch muss in einer Höhe zwischen 60 und 90 Zentimetern "
        "befestigt werden. Der Zulaufschlauch besitzt ein Aquastop-Ventil.",
    ),
    (
        "Waschprogramme",
        "Das Programm Eco 40-60 dauert 3 Stunden und 20 Minuten und verbraucht am wenigsten Strom. "
        "Das Programm Express dauert 15 Minuten und eignet sich für höchstens 2 Kilogramm leicht "
        "verschmutzte Kleidung. Das Wollprogramm wäscht bei 30 Grad und schleudert mit 600 "
        "Umdrehungen. Im Programm Baumwolle beträgt die maximale Beladung 8 Kilogramm. "
        "Mit der Startzeitvorwahl lässt sich der Beginn um bis zu 24 Stunden verschieben.",
    ),
    (
        "Waschmittel und Dosierung",
        "Die Einspülschublade hat drei Kammern. Pulver für die Hauptwäsche gehört in Kammer II, "
        "Weichspüler in die Kammer mit dem Blumensymbol. Flüssigwaschmittel darf nicht zusammen mit "
        "der Startzeitvorwahl verwendet werden, weil es vorzeitig in die Trommel läuft. "
        "Bei hartem Wasser ab 14 Grad deutscher Härte erhöhen Sie die Menge um ein Drittel. "
        "Zu viel Waschmittel führt zu Schaumbildung und verlängert den Spülgang.",
    ),
    (
        "Reinigung und Pflege",
        "Reinigen Sie das Flusensieb alle zwei Monate. Es befindet sich hinter der Klappe unten "
        "rechts. Stellen Sie vorher eine flache Schale unter, da Restwasser austritt. Wischen Sie "
        "die Türdichtung nach jedem Waschgang trocken und lassen Sie die Tür offen, damit kein "
        "unangenehmer Geruch entsteht. Entkalken Sie das Gerät zweimal pro Jahr mit Zitronensäure. "
        "Starten Sie einmal im Monat ein leeres Programm mit 90 Grad.",
    ),
    (
        "Fehlercodes",
        "E07: Die Tür ist nicht richtig geschlossen. Drücken Sie die Tür fest zu. "
        "E12: Es läuft kein Wasser ein. Öffnen Sie den Wasserhahn und prüfen Sie den Zulaufschlauch. "
        "E18: Das Wasser wird nicht abgepumpt. Reinigen Sie das Flusensieb. "
        "E23: Die Bodenwanne enthält Wasser. Schließen Sie den Hahn und rufen Sie den Kundendienst. "
        "E31: Der Motor ist überhitzt. Lassen Sie das Gerät 30 Minuten abkühlen.",
    ),
    (
        "Energie und technische Daten",
        "Der Verbrauch im Programm Eco 40-60 beträgt 49 Kilowattstunden für 100 Waschzyklen. "
        "Die Nennspannung ist 230 Volt, die Absicherung 10 Ampere. Beim Waschen erzeugt das Gerät "
        "48 Dezibel, beim Schleudern 72 Dezibel. Die höchste Schleuderdrehzahl beträgt 1400 "
        "Umdrehungen pro Minute. Das Gerät ist 85 Zentimeter hoch, 60 Zentimeter breit und "
        "58 Zentimeter tief. Die Modellnummer lautet NW7-1408.",
    ),
    (
        "Garantie und Kundendienst",
        "Die Garantie gilt 36 Monate ab Kaufdatum. Der Motor hat eine verlängerte Garantie von zehn "
        "Jahren. Bewahren Sie die Rechnung auf, denn ohne Kaufbeleg wird keine kostenlose Reparatur "
        "durchgeführt. Schäden durch Kalk oder falsche Aufstellung sind ausgeschlossen. "
        "Ersatzteile sind mindestens zwölf Jahre lieferbar. Der Kundendienst ist werktags von 8 bis "
        "17 Uhr erreichbar. Altgeräte werden bei der Lieferung kostenlos mitgenommen.",
    ),
]


def build(path: Path) -> None:
    with pymupdf.open() as document:
        for title, body in PAGES:
            page = document.new_page()
            page.insert_text((60, 80), title, fontsize=20)
            space_left = page.insert_textbox(
                pymupdf.Rect(60, 110, 535, 780), body, fontsize=12
            )
            if space_left < 0:
                raise ValueError(f"Text does not fit on page: {title}")
        document.save(path)


if __name__ == "__main__":
    target = Path(__file__).with_name("sample_german_manual.pdf")
    build(target)
    print(f"Created {target}")
