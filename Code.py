
# ============================================================
# Nutzung und Deklaration von KI
# ============================================================
# Eingesetzte KI-Systeme: Claude, Modell Claude Sonnet 5.5
# ChatGPT +
#
# Ideenfindung und Konzeption:
#   Idee von uns. Claude schlug eine Programmstruktur mit Zuständen vor und
#   lieferte Ideen für die Gestaltung (Farbpaletten, Kopfleiste, Historie).
#   Vorschläge wurden geprüft und von uns ausgewählt.
# Erstellung von Programmcode:
#   Erste funktionierende Version, vereinfachte Version und Strukturzusammenfügung
#   (draw, key_pressed, mouse_pressed), Zoom, dunkle Farbpalette, Kopfleiste.
#   ChatGPT -> Profilverwaltung, Animation der Fortschrittstreppe
#   Speicherung als JSON-Datei
#   Den Code haben wir eingebaut.
# Korrekturen von Code-Bausteinen:
#   Fehlersuche bei size(), Mausposition bei Zoom, doppelter Skalierung und
#   Enter im Bestätigungsdialog.
# Interpretation von Code:
#   Claude hat den Code gelesen und Fehler erklärt.
# Erstellung von Visualisierungen:
#   Vorschaubilder der Farbpaletten, Schriften und Kopfleiste
# Text- / Code-Formulierung:
#  teilweise Code-Kommentare, Komprimierung von Codetexten
# Überarbeitung und Korrektur:
#   Vereinfachung und Umstrukturierung des Codes, Wechsel des Speicherformats
#   (auf unsere Anregung), Verbesserungsvorschläge nach Prüfung.
# Weitere Einsatzbereiche:
# Claude: Tipps zu GitHub, Vorschläge für Fenstergrösse.
# ============================================================
import json
import re
from pathlib import Path
import py5

#Einstellungen und Programmzustand
ORDNER = Path(__file__).resolve().parent
DATEI = ORDNER / "lauf_profile.json"
BREITE, HOEHE, ZOOM = 500, 320, 2.0
KOPF_HOEHE, STUFEN, PRO_SEITE = 48, 8, 5
FRAGEN = ["Aktuelle 2km-Zeit (mm:ss):", "Zielzeit (mm:ss):", "Neuer Lauf (mm:ss):"]

#Farbpalette
HINTERGRUND = (15, 23, 42)
KARTE = (30, 41, 59)
TEXT = (241, 245, 249)
AKZENT = (56, 189, 248)
ERFOLG = (52, 211, 153)
FEHLER = (248, 113, 113)
NEUTRAL = (51, 65, 85)

#Klickbereiche
BTN_HISTORIE = (250, 10, 130, 28)
BTN_NEUSTART = (395, 10, 95, 28)
BTN_PROFILE = (20, 3, 64, 17) #Wird in zeichne_kopfleiste() je nach Namenslänge neu berechnet
BTN_NEU = (20, 65, 150, 28)
BTN_ZURUECK = (20, 282, 95, 28)
BTN_WEITER = (385, 282, 95, 28)
DLG_JA = (120, 170, 100, 35)
DLG_NEIN = (280, 170, 100, 35)

profile = {}  # Name -> Startzeit, Zielzeit, weitere Laufzeiten
name, eingabe, meldung = "", "", ""
zeiten = []
ansicht, seite, figur_pos = "profile", 0, 0.0
# None = kein Dialog; "" = Neustart; sonst Name des zu löschenden Profils
dialog = None
# Fehlertext für die Anzeige; speichern_gesperrt verhindert das Überschreiben einer defekten Datei
speicherfehler, speichern_gesperrt = "", False


#Laufzeiten und Datenspeicherung
def sek(text):
    """Wandelt mm:ss in Sekunden um; None bei falschem Format."""
    #Minuten beliebig lang, Sekunden müssen 00-59 sein
    m = re.fullmatch(r"(\d+):([0-5]\d)", text.strip())
    return int(m[1]) * 60 + int(m[2]) if m else None


def txt(s):
    return f"{s // 60}:{s % 60:02d}"


def aktuelle_zeit():
    #Letzter Lauf, falls vorhanden, sonst die Startzeit
    return zeiten[-1] if len(zeiten) > 2 else zeiten[0]

#Anteil des Weges von Start zu Ziel
def fortschritt():
    start, ziel = zeiten[:2]
    return max(0, min(1, (start - aktuelle_zeit()) / (start - ziel)))


def speichern():
    global speicherfehler
    if speichern_gesperrt: #Datei war defekt, nicht überschreiben
        return False
    try:
        # Erst in eine Temp-Datei schreiben und dann ersetzen:
        # So bleibt die alte Datei intakt, falls das Schreiben abbricht.
        temp = DATEI.with_suffix(".json.tmp")
        temp.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(DATEI)
        speicherfehler = ""
        return True
    except OSError:
        speicherfehler = "Speichern fehlgeschlagen!"
        return False


#Prüft die Zeiten auf ganze Zahlen, sobald ein Ziel existiert muss es kleiner als der Start sein
def gueltige_zeiten(werte):
    return (isinstance(werte, list)
            and all(type(t) is int and t >= 0 for t in werte)
            and (len(werte) < 2 or werte[1] < werte[0]))


#Lädt Profile beim Start, notfalls werden Daten aus dem alten format Übernommen
def laden():
    global speicherfehler, speichern_gesperrt
    if DATEI.exists():
        try:
            daten = json.loads(DATEI.read_text(encoding="utf-8"))
            #Struktur wird geprüft, dass kaputte Daten das Programm nicht zum Absturz bringen
            if not isinstance(daten, dict) or not all(
                n.strip() and gueltige_zeiten(w) for n, w in daten.items()
            ):
                raise ValueError("Ungültige Profildaten")
            profile.update(daten)
        except (OSError, ValueError):
            speicherfehler = "Profildatei nicht lesbar. Speichern gesperrt."
            speichern_gesperrt = True
        return

    # Alte Einzelprofile übernehmen, ohne ihre Dateien zu löschen.
    alte_namen, alte_datei = ORDNER / "name.txt", ORDNER / "lauf_daten.txt"
    try:
        person = alte_namen.read_text(encoding="utf-8").strip() if alte_namen.exists() else ""
        werte = [sek(z) for z in alte_datei.read_text(encoding="utf-8").splitlines()] if alte_datei.exists() else []
        if gueltige_zeiten(werte) and (person or werte):
            profile[person or "Bisheriges Profil"] = werte
            speichern()
    except OSError:
        speicherfehler = "Alte Laufdaten nicht lesbar."


#Profile, Eingaben und Dialoge
def profil_waehlen(person=""):
    global name, zeiten, eingabe, meldung, ansicht, figur_pos
    name, zeiten = person, profile[person] if person else []
    eingabe, meldung, ansicht = "", "", "eingabe"
    figur_pos = fortschritt() * (STUFEN - 1) if len(zeiten) >= 2 else 0.0


def seitenzahl():
    return max(1, (len(profile) + PRO_SEITE - 1) // PRO_SEITE)


def sichtbare_profile():
    # Alphabetisch (ohne Gross-/Kleinschreibung) sortiert, dann die aktuelle Seite ausschneiden
    start = seite * PRO_SEITE
    return sorted(profile, key=str.casefold)[start:start + PRO_SEITE]


#Ja/Nein Bestätigungsdialog für z.B. Neustart
def dialog_antwort(ja):
    global dialog, name, zeiten, seite, figur_pos, eingabe, meldung
    if ja and dialog == "":
        zeiten.clear()
        profil_waehlen(name)
        speichern()
    elif ja and dialog in profile:
        alte_zeiten = profile.pop(dialog)
        if not speichern():
            profile[dialog] = alte_zeiten
        elif name == dialog:
            name, zeiten = "", []
            eingabe, meldung, figur_pos = "", "", 0.0
        seite = min(seite, seitenzahl() - 1)
    dialog = None


#Feedback je nachdem, ob man schneller war oder nicht
def lauf_feedback(zeit):
    vorher = zeiten[-2] if len(zeiten) > 3 else zeiten[0]
    if zeit <= zeiten[1]:
        return "Ziel erreicht! Super!"
    if zeit < vorher:
        return f"Schneller! {vorher - zeit} s besser."
    if zeit == vorher:
        return "Gleiche Zeit. Dranbleiben!"
    return f"{zeit - vorher} s langsamer. Kopf hoch!"


#Bestätigung der Einstiegsfragen mit Enter
def bestaetigen():
    global eingabe, meldung
    if not name:
        person = eingabe.strip()
        if not person:
            meldung = "Bitte einen Namen eingeben."
            return
        if any(n.casefold() == person.casefold() for n in profile):
            meldung = "Name existiert bereits. Bitte unterscheiden."
            return
        profile[person] = []
        profil_waehlen(person)
    else:
        zeit = sek(eingabe)
        if zeit is None:
            meldung = "Format: mm:ss, z.B. 10:30"
            return
        if len(zeiten) == 1 and zeit >= zeiten[0]:
            meldung = "Ziel muss schneller als der Start sein."
            return
        zeiten.append(zeit)
        meldung = lauf_feedback(zeit) if len(zeiten) > 2 else ""
        eingabe = ""
    speichern()


#Gemeinsame Zeichen- und Klickfunktionen
def schrift(inhalt, x, y, farbe=TEXT, groesse=18):
    py5.fill(*farbe)
    py5.text_size(groesse)
    py5.text(inhalt, x, y)


def flaeche(feld, farbe):
    py5.fill(*farbe)
    py5.rect(*feld)


def button(feld, beschriftung, farbe):
    x, y, w, h = feld
    flaeche(feld, farbe)
    schrift(beschriftung, x + 12, y + h - 9, HINTERGRUND, 14)


#Liegt die Maus im Feld?
def im_feld(feld):
    x, y, w, h = feld
    mx, my = py5.mouse_x / ZOOM, py5.mouse_y / ZOOM
    return x <= mx <= x + w and y <= my <= y + h


def profil_felder(i):
    return (20, 102 + i * 34, 460, 30), (405, 104 + i * 34, 73, 26)


def strichmaennchen(x, y):
    py5.stroke(*TEXT)
    py5.stroke_weight(2)
    py5.no_fill()
    py5.circle(x, y - 30, 10)
    py5.line(x, y - 25, x, y - 12)
    for richtung in (-1, 1):
        py5.line(x, y - 20, x + richtung * 7, y - 14)
        py5.line(x, y - 12, x + richtung * 5, y)
    py5.no_stroke()
    py5.stroke_weight(1)


def zeichne_treppe():
    global figur_pos
    x0, basis, b, h = 100, 310, 40, 15
    for i in range(STUFEN):
        flaeche((x0 + i * b, basis - (i + 1) * h, b, (i + 1) * h),
                ERFOLG if i == STUFEN - 1 else NEUTRAL)
    figur_pos += (fortschritt() * (STUFEN - 1) - figur_pos) * 0.1
    fx, fy = x0 + figur_pos * b + b / 2, basis - (figur_pos + 1) * h
    strichmaennchen(fx, fy)
    schrift(f"Ziel {txt(zeiten[1])}", x0 + STUFEN * b + 5, basis - STUFEN * h + 12, ERFOLG, 12)
    schrift(txt(aktuelle_zeit()), fx - 14, fy - 40, TEXT, 12)


#Ansichten
def zeichne_eingabe():
    schrift(FRAGEN[min(len(zeiten), 2)] if name else "Name der Person:", 20, 80)
    schrift(eingabe + "|", 20, 112)
    schrift(meldung, 20, 150, AKZENT)
    if name and len(zeiten) >= 2:
        schrift(f"{txt(zeiten[0])} -> {txt(zeiten[1])}   Läufe: {len(zeiten) - 2}", 20, 180, TEXT, 14)
        zeichne_treppe()


#Zeichnen des Running-History Diagramms
def zeichne_historie():
    if len(zeiten) < 2:
        schrift("Noch keine Daten.", 20, 80)
        return
    werte, ziel = zeiten[:1] + zeiten[2:], zeiten[1]
    tief, hoch = min(werte + [ziel]) - 10, max(werte) + 10
    x0, x1, y0, y1 = 60, 470, 70, 250

    def y_pos(t):
        return py5.remap(t, tief, hoch, y0, y1)

    punkte = [(x0 + (x1 - x0) * i / max(1, len(werte) - 1), y_pos(t))
              for i, t in enumerate(werte)]
    py5.stroke(*NEUTRAL)
    py5.line(x0, y0, x0, y1)
    py5.line(x0, y1, x1, y1)
    py5.stroke(*ERFOLG)
    py5.line(x0, y_pos(ziel), x1, y_pos(ziel))
    py5.stroke(*AKZENT)
    py5.stroke_weight(2)
    py5.no_fill()
    py5.begin_shape()
    for x, y in punkte:
        py5.vertex(x, y)
    py5.end_shape()
    py5.stroke_weight(1)
    py5.stroke(*TEXT)
    for i, (x, y) in enumerate(punkte):
        py5.fill(*ERFOLG)
        py5.circle(x, y, 8)
        schrift(txt(werte[i]), x - 12, y - 10, TEXT, 12)
        schrift("S" if i == 0 else str(i), x - 3, y1 + 16, TEXT, 12)
    schrift(f"Ziel {txt(ziel)}", x0 + 5, y_pos(ziel) - 5, ERFOLG, 12)


def zeichne_profile():
    button(BTN_NEU, "+ Neue Person", ERFOLG)
    schrift(f"{len(profile)} Personen | Profil auswählen", 190, 84, TEXT, 14)
    for i, person in enumerate(sichtbare_profile()):
        feld, loeschfeld = profil_felder(i)
        flaeche(feld, KARTE)
        schrift(person, 32, feld[1] + 20, TEXT, 14)
        schrift(f"{max(0, len(profile[person]) - 2)} Läufe", 330, feld[1] + 20, AKZENT, 14)
        button(loeschfeld, "Löschen", FEHLER)
    if not profile:
        schrift("Noch keine Personen erfasst.", 20, 140, TEXT, 14)
    if seite > 0:
        button(BTN_ZURUECK, "Zurück", AKZENT)
    if seite + 1 < seitenzahl():
        button(BTN_WEITER, "Weiter", AKZENT)
    schrift(f"Seite {seite + 1} / {seitenzahl()}", 220, 302, TEXT, 12)


def zeichne_dialog():
    py5.fill(0, 150)
    py5.rect(0, 0, BREITE, HOEHE)
    flaeche((100, 100, 300, 130), KARTE)
    frage = "Profil und alle Laufzeiten löschen?" if dialog else "Laufzeiten dieser Person löschen?"
    schrift(frage, 120, 132, TEXT, 14)
    schrift(dialog or name, 120, 153, TEXT, 14)
    button(DLG_JA, "Ja", ERFOLG)
    button(DLG_NEIN, "Nein", FEHLER)


def zeichne_kopfleiste():
    global BTN_PROFILE
    flaeche((0, 0, BREITE, KOPF_HOEHE), KARTE)
    flaeche((0, KOPF_HOEHE, BREITE, 2), AKZENT)
    if ansicht == "profile":
        schrift("2km Lauf-Tracker | Personen", 20, 30)
        return

    beschriftung = name or "Neue Person"
    py5.text_size(11)
    groesse = 8 if py5.text_width(beschriftung) > 155 else 11
    schrift(beschriftung, 20, 15, AKZENT, groesse)
    link_x = min(180, 20 + py5.text_width(beschriftung) + 10)
    schrift("Wechseln", link_x, 15, AKZENT, 10)
    breite = py5.text_width("Wechseln")
    BTN_PROFILE = (link_x - 3, 3, breite + 6, 17)
    py5.stroke(*AKZENT)
    py5.line(link_x, 17, link_x + breite, 17)
    py5.no_stroke()
    schrift("2km Lauf-Tracker" if ansicht == "eingabe" else "Running-History", 20, 37)
    if name:
        button(BTN_HISTORIE, "Zurück" if ansicht == "historie" else "Running-History", AKZENT)
        button(BTN_NEUSTART, "Neustart", FEHLER)


#py5-Hauptfunktionen und Bedienung
def setup():
    py5.size(int(BREITE * ZOOM), int(HOEHE * ZOOM))
    py5.text_size(18)
    laden()


def draw():
    py5.background(*HINTERGRUND)
    py5.scale(ZOOM)
    py5.no_stroke()
    if ansicht == "profile":
        zeichne_profile()
    elif ansicht == "eingabe":
        zeichne_eingabe()
    else:
        zeichne_historie()
    py5.no_stroke()
    zeichne_kopfleiste()
    if speicherfehler:
        schrift(speicherfehler, 20, 280, FEHLER, 12)
    if dialog is not None:
        zeichne_dialog()
    py5.text_size(18)


def key_pressed():
    global eingabe, dialog
    k = py5.key
    if dialog is not None:
        if k.lower() in ("j", "n"):
            dialog_antwort(k.lower() == "j")
        return
    if ansicht != "eingabe":
        return
    if k in ("\n", "\r"):
        bestaetigen()
    elif k in ("\b", chr(127)):
        eingabe = eingabe[:-1]
    elif len(k) == 1:
        erlaubt = k in "0123456789:" if name else k.isalnum() or k in " -'."
        if erlaubt and len(eingabe) < (5 if name else 30):
            eingabe += k


def mouse_pressed():
    global ansicht, dialog, seite
    if dialog is not None:
        if im_feld(DLG_JA) or im_feld(DLG_NEIN):
            dialog_antwort(im_feld(DLG_JA))
    elif ansicht == "profile":
        if im_feld(BTN_NEU):
            profil_waehlen()
        elif im_feld(BTN_ZURUECK) and seite > 0:
            seite -= 1
        elif im_feld(BTN_WEITER) and seite + 1 < seitenzahl():
            seite += 1
        else:
            for i, person in enumerate(sichtbare_profile()):
                feld, loeschfeld = profil_felder(i)
                if im_feld(loeschfeld):
                    dialog = person
                    break
                if im_feld(feld):
                    profil_waehlen(person)
                    break
    elif im_feld(BTN_PROFILE):
        ansicht = "profile"
    elif name and im_feld(BTN_NEUSTART):
        dialog = ""
    elif name and im_feld(BTN_HISTORIE):
        ansicht = "historie" if ansicht == "eingabe" else "eingabe"


py5.run_sketch()
