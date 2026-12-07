import os
import re
import json
import py5

ORDNER = os.path.dirname(os.path.abspath(__file__))
DATEI = os.path.join(ORDNER, "lauf_profile.json")
FRAGEN = ["Aktuelle 2km-Zeit (mm:ss):", "Zielzeit (mm:ss):", "Neuer Lauf (mm:ss):"]
BREITE, HOEHE = (500, 320)
ZOOM = 2.0
BTN_HISTORIE = (250, 10, 130, 28)
BTN_NEUSTART = (395, 10, 95, 28)
BTN_PROFILE = (20, 3, 64, 17)
BTN_NEU = (20, 65, 150, 28)
BTN_ZURUECK = (20, 282, 95, 28)
BTN_WEITER = (385, 282, 95, 28)
DLG_JA = (120, 170, 100, 35)
DLG_NEIN = (280, 170, 100, 35)
KOPF_HOEHE = 48
STUFEN = 8
PRO_SEITE = 5

# Farbpalette dunkel
HINTERGRUND = (15, 23, 42)
KARTE       = (30, 41, 59)
TEXT        = (241, 245, 249)
AKZENT      = (56, 189, 248)
ERFOLG      = (52, 211, 153)
FEHLER      = (248, 113, 113)
NEUTRAL     = (51, 65, 85)

profile = {}           # Name -> Liste der Zeiten
name = ""
zeiten = []
eingabe = ""
meldung = ""
ansicht = "profile"
bestaetigung = False
loeschprofil = None     # Name des zu löschenden Profils
figur_pos = 0.0
seite = 0
speicherfehler = ""
speichern_gesperrt = False


def sek(text):
    """'10:30' -> 630 (None bei falschem Format)."""
    m = re.fullmatch(r"(\d+):([0-5]\d)", text.strip())
    return int(m[1]) * 60 + int(m[2]) if m else None


def txt(s):
    return f"{s // 60}:{s % 60:02d}"


def aktuelle_zeit():
    return zeiten[-1] if len(zeiten) > 2 else zeiten[0]


def fortschritt():
    start, ziel = zeiten[0], zeiten[1]
    return max(0, min(1, (start - aktuelle_zeit()) / (start - ziel)))


def speichern():
    global speicherfehler
    if speichern_gesperrt:
        return
    try:
        with open(DATEI + ".tmp", "w", encoding="utf-8") as f:
            json.dump(profile, f, ensure_ascii=False, indent=2)
        os.replace(DATEI + ".tmp", DATEI)
        speicherfehler = ""
    except OSError:
        speicherfehler = "Speichern fehlgeschlagen!"


def gueltige_zeiten(werte):
    return (isinstance(werte, list)
            and all(type(t) is int and t >= 0 for t in werte)
            and (len(werte) < 2 or werte[1] < werte[0]))


def laden():
    global speicherfehler, speichern_gesperrt
    if os.path.exists(DATEI):
        try:
            with open(DATEI, encoding="utf-8") as f:
                daten = json.load(f)
            if not isinstance(daten, dict) or not all(
                n.strip() and gueltige_zeiten(w) for n, w in daten.items()
            ):
                raise ValueError("Ungültige Profildaten")
            profile.update(daten)
        except (OSError, ValueError):
            speicherfehler = "Profildatei nicht lesbar. Speichern gesperrt."
            speichern_gesperrt = True
        return

    # Alte Daten einmalig übernehmen, ohne die alten Dateien zu löschen.
    alte_datei = os.path.join(ORDNER, "lauf_daten.txt")
    alte_namen = os.path.join(ORDNER, "name.txt")
    try:
        alter_name = ""
        if os.path.exists(alte_namen):
            with open(alte_namen, encoding="utf-8") as f:
                alter_name = f.read().strip()
        werte = []
        if os.path.exists(alte_datei):
            with open(alte_datei, encoding="utf-8") as f:
                werte = [sek(zeile) for zeile in f.read().splitlines()]
        if gueltige_zeiten(werte) and (alter_name or werte):
            profile[alter_name or "Bisheriges Profil"] = werte
            speichern()
    except OSError:
        speicherfehler = "Alte Laufdaten nicht lesbar."


def profil_waehlen(person):
    global name, zeiten, eingabe, meldung, ansicht, figur_pos
    name = person
    zeiten = profile[name]
    eingabe, meldung, ansicht = "", "", "eingabe"
    figur_pos = fortschritt() * (STUFEN - 1) if len(zeiten) >= 2 else 0.0


def neues_profil():
    global name, zeiten, eingabe, meldung, ansicht, figur_pos
    name = ""
    zeiten = []
    eingabe, meldung, ansicht = "", "", "eingabe"
    figur_pos = 0.0


def neustart():
    global eingabe, meldung, ansicht, bestaetigung, figur_pos
    figur_pos = 0.0
    zeiten.clear()
    eingabe, meldung, ansicht, bestaetigung = "", "", "eingabe", False
    speichern()


def profil_loeschen():
    global loeschprofil, bestaetigung, seite, name, zeiten, eingabe, meldung, figur_pos
    if loeschprofil not in profile:
        loeschprofil, bestaetigung = None, False
        return

    person = loeschprofil
    alte_zeiten = profile.pop(person)
    speichern()
    if speicherfehler:
        profile[person] = alte_zeiten
    elif name == person:
        name, zeiten = "", []
        eingabe, meldung, figur_pos = "", "", 0.0

    seite = min(seite, max(0, (len(profile) - 1) // PRO_SEITE))
    loeschprofil, bestaetigung = None, False


def dialog_ja():
    if loeschprofil is not None:
        profil_loeschen()
    else:
        neustart()


def dialog_nein():
    global bestaetigung, loeschprofil
    bestaetigung, loeschprofil = False, None


def bestaetigen():
    global eingabe, meldung
    if not name:
        person = eingabe.strip()
        if not person:
            meldung = "Bitte einen Namen eingeben."
            return
        # Gleiche Namen nicht versehentlich überschreiben.
        if any(n.casefold() == person.casefold() for n in profile):
            meldung = "Name existiert bereits. Bitte unterscheiden."
            return
        profile[person] = []
        profil_waehlen(person)
        speichern()
        return

    zeit = sek(eingabe)
    if zeit is None:
        meldung = "Format: mm:ss, z.B. 10:30"
        return
    if len(zeiten) == 1 and zeit >= zeiten[0]:
        meldung = "Ziel muss schneller als der Start sein."
        return

    zeiten.append(zeit)
    meldung = ""
    if len(zeiten) > 2:
        vorher = zeiten[-2] if len(zeiten) > 3 else zeiten[0]
        if zeit <= zeiten[1]:
            meldung = "Ziel erreicht! Super!"
        elif zeit < vorher:
            meldung = f"Schneller! {vorher - zeit} s besser."
        elif zeit == vorher:
            meldung = "Gleiche Zeit. Dranbleiben!"
        else:
            meldung = f"{zeit - vorher} s langsamer. Kopf hoch!"
    eingabe = ""
    speichern()


def im_feld(feld):
    x, y, w, h = feld
    mx, my = py5.mouse_x / ZOOM, py5.mouse_y / ZOOM
    return x <= mx <= x + w and y <= my <= y + h


def button(feld, beschriftung, farbe):
    py5.fill(*farbe)
    py5.rect(*feld)
    py5.fill(*HINTERGRUND)
    py5.text_size(14)
    py5.text(beschriftung, feld[0] + 12, feld[1] + feld[3] - 9)
    py5.text_size(18)


def strichmaennchen(x, y):
    py5.stroke(*TEXT)
    py5.stroke_weight(2)
    py5.no_fill()
    py5.circle(x, y - 30, 10)
    py5.line(x, y - 25, x, y - 12)
    py5.line(x, y - 20, x - 7, y - 14)
    py5.line(x, y - 20, x + 7, y - 14)
    py5.line(x, y - 12, x - 5, y)
    py5.line(x, y - 12, x + 5, y)
    py5.no_stroke()
    py5.stroke_weight(1)


def zeichne_treppe():
    global figur_pos
    x0, basis, b, h = 100, 310, 40, 15
    for i in range(STUFEN):
        py5.fill(*(ERFOLG if i == STUFEN - 1 else NEUTRAL))
        py5.rect(x0 + i * b, basis - (i + 1) * h, b, (i + 1) * h)

    ziel_pos = fortschritt() * (STUFEN - 1)
    figur_pos += (ziel_pos - figur_pos) * 0.1
    fx = x0 + figur_pos * b + b / 2
    fy = basis - (figur_pos + 1) * h
    strichmaennchen(fx, fy)

    py5.text_size(12)
    py5.fill(*ERFOLG)
    py5.text(f"Ziel {txt(zeiten[1])}", x0 + STUFEN * b + 5, basis - STUFEN * h + 12)
    py5.fill(*TEXT)
    py5.text(txt(aktuelle_zeit()), fx - 14, fy - 40)
    py5.text_size(18)


def zeichne_eingabe():
    py5.fill(*TEXT)
    py5.text(FRAGEN[min(len(zeiten), 2)] if name else "Name der Person:", 20, 80)
    py5.text(eingabe + "|", 20, 112)
    py5.fill(*AKZENT)
    py5.text(meldung, 20, 150)
    if name and len(zeiten) >= 2:
        py5.fill(*TEXT)
        py5.text_size(14)
        py5.text(f"{txt(zeiten[0])} -> {txt(zeiten[1])}   Läufe: {len(zeiten) - 2}", 20, 180)
        py5.text_size(18)
        zeichne_treppe()


def zeichne_historie():
    py5.fill(*TEXT)
    if len(zeiten) < 2:
        py5.text("Noch keine Daten.", 20, 80)
        return

    werte = zeiten[:1] + zeiten[2:]
    ziel = zeiten[1]
    tief, hoch = min(werte + [ziel]) - 10, max(werte) + 10
    x0, x1, y0, y1 = 60, 470, 70, 250

    def x_pos(i):
        return x0 + (x1 - x0) * i / max(1, len(werte) - 1)

    def y_pos(t):
        return py5.remap(t, tief, hoch, y0, y1)

    py5.stroke(*NEUTRAL)
    py5.line(x0, y0, x0, y1)
    py5.line(x0, y1, x1, y1)
    py5.stroke(*ERFOLG)
    py5.line(x0, y_pos(ziel), x1, y_pos(ziel))

    py5.stroke(*AKZENT)
    py5.stroke_weight(2)
    py5.no_fill()
    py5.begin_shape()
    for i, t in enumerate(werte):
        py5.vertex(x_pos(i), y_pos(t))
    py5.end_shape()

    py5.stroke_weight(1)
    py5.stroke(*TEXT)
    py5.text_size(12)
    for i, t in enumerate(werte):
        py5.fill(*ERFOLG)
        py5.circle(x_pos(i), y_pos(t), 8)
        py5.fill(*TEXT)
        py5.text(txt(t), x_pos(i) - 12, y_pos(t) - 10)
        py5.text("S" if i == 0 else str(i), x_pos(i) - 3, y1 + 16)
    py5.fill(*ERFOLG)
    py5.text(f"Ziel {txt(ziel)}", x0 + 5, y_pos(ziel) - 5)
    py5.text_size(18)


def sichtbare_profile():
    namen = sorted(profile, key=str.casefold)
    return namen[seite * PRO_SEITE:(seite + 1) * PRO_SEITE]


def profil_feld(i):
    return (20, 102 + i * 34, 460, 30)


def loesch_feld(i):
    return (405, 104 + i * 34, 73, 26)


def zeichne_profile():
    button(BTN_NEU, "+ Neue Person", ERFOLG)
    py5.fill(*TEXT)
    py5.text_size(14)
    py5.text(f"{len(profile)} Personen | Profil auswählen", 190, 84)
    for i, person in enumerate(sichtbare_profile()):
        feld = profil_feld(i)
        py5.fill(*KARTE)
        py5.rect(*feld)
        py5.fill(*TEXT)
        py5.text_size(14)
        py5.text(person, 32, feld[1] + 20)
        py5.fill(*AKZENT)
        py5.text(f"{max(0, len(profile[person]) - 2)} Läufe", 330, feld[1] + 20)
        button(loesch_feld(i), "Löschen", FEHLER)
    if not profile:
        py5.fill(*TEXT)
        py5.text("Noch keine Personen erfasst.", 20, 140)
    if seite > 0:
        button(BTN_ZURUECK, "Zurück", AKZENT)
    if (seite + 1) * PRO_SEITE < len(profile):
        button(BTN_WEITER, "Weiter", AKZENT)
    py5.fill(*TEXT)
    py5.text_size(12)
    py5.text(f"Seite {seite + 1} / {max(1, (len(profile) + PRO_SEITE - 1) // PRO_SEITE)}", 220, 302)
    py5.text_size(18)


def zeichne_dialog():
    py5.fill(0, 150)
    py5.rect(0, 0, BREITE, HOEHE)
    py5.fill(*KARTE)
    py5.rect(100, 100, 300, 130)
    py5.fill(*TEXT)
    py5.text_size(14)
    if loeschprofil is not None:
        py5.text("Profil und alle Laufzeiten löschen?", 120, 132)
        py5.text(loeschprofil, 120, 153)
    else:
        py5.text("Laufzeiten dieser Person löschen?", 120, 132)
        py5.text(name, 120, 153)
    button(DLG_JA, "Ja", ERFOLG)
    button(DLG_NEIN, "Nein", FEHLER)


def zeichne_kopfleiste():
    global BTN_PROFILE
    py5.fill(*KARTE)
    py5.rect(0, 0, BREITE, KOPF_HOEHE)
    py5.fill(*AKZENT)
    py5.rect(0, KOPF_HOEHE, BREITE, 2)
    py5.fill(*TEXT)
    if ansicht == "profile":
        py5.text("2km Lauf-Tracker | Personen", 20, 30)
        return

    # Name als kleiner Übertitel
    py5.text_size(11)
    py5.fill(*AKZENT)
    beschriftung = name if name else "Neue Person"
    if py5.text_width(beschriftung) > 155:
        py5.text_size(8)
    py5.text(beschriftung, 20, 15)

    # Link direkt neben dem Namen, mit eigener Klickfläche
    link_x = min(180, 20 + py5.text_width(beschriftung) + 10)
    py5.text_size(10)
    link_breite = py5.text_width("Wechseln")
    BTN_PROFILE = (link_x - 3, 3, link_breite + 6, 17)
    py5.fill(*AKZENT)
    py5.text("Wechseln", link_x, 15)
    py5.stroke(*AKZENT)
    py5.line(link_x, 17, link_x + link_breite, 17)
    py5.no_stroke()

    # Haupttitel
    py5.text_size(18)
    py5.fill(*TEXT)
    py5.text("2km Lauf-Tracker" if ansicht == "eingabe" else "Running-History", 20, 37)

    if name:
        button(BTN_HISTORIE, "Zurück" if ansicht == "historie" else "Running-History", AKZENT)
        button(BTN_NEUSTART, "Neustart", FEHLER)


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
        py5.fill(*FEHLER)
        py5.text_size(12)
        py5.text(speicherfehler, 20, 280)
        py5.text_size(18)
    if bestaetigung:
        zeichne_dialog()


def key_pressed():
    global eingabe, bestaetigung, ansicht
    k = py5.key
    if bestaetigung:
        if k in ("j", "J"):
            dialog_ja()
        elif k in ("n", "N"):
            dialog_nein()
    elif ansicht == "eingabe" and not name:
        if k in ("\n", "\r"):
            bestaetigen()
        elif k in ("\b", chr(127)):
            eingabe = eingabe[:-1]
        elif len(k) == 1 and (k.isalnum() or k in " -'.") and len(eingabe) < 30:
            eingabe += k
    elif ansicht != "profile" and name and k in ("n", "N"):
        bestaetigung = True
    elif ansicht == "eingabe":
        if k in ("\n", "\r"):
            bestaetigen()
        elif k in ("\b", chr(127)):
            eingabe = eingabe[:-1]
        elif len(k) == 1 and k in "0123456789:" and len(eingabe) < 5:
            eingabe += k


def mouse_pressed():
    global ansicht, bestaetigung, seite, loeschprofil
    if bestaetigung:
        if im_feld(DLG_JA):
            dialog_ja()
        elif im_feld(DLG_NEIN):
            dialog_nein()
    elif ansicht == "profile":
        if im_feld(BTN_NEU):
            neues_profil()
        elif im_feld(BTN_ZURUECK) and seite > 0:
            seite -= 1
        elif im_feld(BTN_WEITER) and (seite + 1) * PRO_SEITE < len(profile):
            seite += 1
        else:
            for i, person in enumerate(sichtbare_profile()):
                if im_feld(loesch_feld(i)):
                    loeschprofil = person
                    bestaetigung = True
                    break
                if im_feld(profil_feld(i)):
                    profil_waehlen(person)
                    break
    elif im_feld(BTN_PROFILE):
        ansicht = "profile"
    elif name and im_feld(BTN_NEUSTART):
        bestaetigung = True
    elif name and im_feld(BTN_HISTORIE):
        ansicht = "historie" if ansicht == "eingabe" else "eingabe"


py5.run_sketch()

