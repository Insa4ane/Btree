#!/usr/bin/env python3
"""
Generuje sprawozdanie (PDF) do zadania 2: B-drzewo.

Co robi po kolei:
  1. kompiluje program dla kilku stopni drzewa D (-DBTREE_D=...),
  2. dla kazdego D uruchamia eksperyment (komenda Z) i zapisuje wyniki do CSV,
  3. rysuje wykresy,
  4. sklada sprawozdanie w pliku sprawozdanie.pdf.

Wymagania:  pip install matplotlib reportlab   oraz g++ w PATH.
Uruchomienie z glownego folderu projektu:  python3 generuj_sprawozdanie.py
Opcje:
  --tylko-raport    pomija kompilacje i pomiary, uzywa istniejacych plikow w folderze wyniki/
  --d 2 4 8         inne wartosci stopnia drzewa niz domyslne
"""

import argparse
import csv
import datetime
import glob
import math
import os
import subprocess
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph,
                                Preformatted, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

# ----------------------------------------------------------------------------
# USTAWIENIA: uzupelnij swoje dane
# ----------------------------------------------------------------------------
AUTOR = "Dawid Zdrojewski"
NUMER_ALBUMU = "000000"
PROWADZACY = ""
D_DOMYSLNE = [2, 3, 5, 10, 20]

FOLDER_WYNIKI = "wyniki"
PLIK_PDF = "sprawozdanie.pdf"
# Foldery, ktore nie zawieraja kodu programu
POMIJANE_FOLDERY = {"build", "dane", "generate_file", FOLDER_WYNIKI, "__pycache__"}

PROGRAM_POKAZOWY = [
    "I 10 1 1", "I 20 2 2", "I 30 3 3", "I 40 4 4", "I 50 5 5", "P",
    "I 60 6 6", "I 70 7 7", "I 80 8 8", "P",
    "S 50", "S 55", "D 70", "P",
]


# ----------------------------------------------------------------------------
# Kompilacja i uruchamianie
# ----------------------------------------------------------------------------
def znajdz_moduly():
    moduly = []
    for nazwa in sorted(os.listdir(".")):
        if os.path.isdir(nazwa) and nazwa not in POMIJANE_FOLDERY and not nazwa.startswith("."):
            if glob.glob(os.path.join(nazwa, "*.h")) or glob.glob(os.path.join(nazwa, "*.cpp")):
                moduly.append(nazwa)
    return moduly


def sciezka_exe(d):
    return os.path.join(FOLDER_WYNIKI, "btree_d%d%s" % (d, ".exe" if os.name == "nt" else ""))


def kompiluj(d, moduly):
    sources = ["main.cpp"] + sorted(f for m in moduly for f in glob.glob(os.path.join(m, "*.cpp")))
    cmd = ["g++", "-std=c++17", "-O2", "-DBTREE_D=%d" % d] + ["-I" + m for m in moduly] + sources + ["-o", sciezka_exe(d)]
    print("  kompilacja dla D=%d ..." % d)
    wynik = subprocess.run(cmd, capture_output=True, text=True)
    if wynik.returncode != 0:
        print(wynik.stderr)
        sys.exit("Blad kompilacji dla D=%d" % d)


def uruchom(d):
    csv_path = os.path.join(FOLDER_WYNIKI, "wyniki_d%d.csv" % d)
    print("  eksperyment dla D=%d ..." % d)
    wynik = subprocess.run([sciezka_exe(d)], input="Z %s\nQ\n" % csv_path.replace("\\", "/"),
                           capture_output=True, text=True)
    if wynik.returncode != 0 or not os.path.exists(csv_path):
        print(wynik.stdout, wynik.stderr)
        sys.exit("Eksperyment dla D=%d sie nie powiodl" % d)
    return csv_path


def przyklad_dzialania():
    exe = sciezka_exe(2)
    if not os.path.exists(exe):
        return "(brak programu dla D=2)"
    plik = os.path.join(FOLDER_WYNIKI, "pokaz.txt")
    with open(plik, "w") as f:
        f.write("\n".join(PROGRAM_POKAZOWY) + "\n")
    wynik = subprocess.run([exe], input="F %s\nQ\n" % plik.replace("\\", "/"), capture_output=True, text=True)
    linie = wynik.stdout.split("\n")
    start = 0
    for i, l in enumerate(linie):
        if l.strip().startswith("Q ") and "koniec" in l:
            start = i + 1
            break
    wyjscie = []
    for l in linie[start:]:
        while l.startswith("> "):
            l = l[2:]
        wyjscie.append(l)
    while wyjscie and wyjscie[-1].strip() in ("", ">"):
        wyjscie.pop()
    return "\n".join(wyjscie)


# ----------------------------------------------------------------------------
# Wczytywanie danych
# ----------------------------------------------------------------------------
def wczytaj(ds):
    dane = {}
    for d in ds:
        sciezka = os.path.join(FOLDER_WYNIKI, "wyniki_d%d.csv" % d)
        with open(sciezka, newline="") as f:
            wiersze = []
            for w in csv.DictReader(f):
                wiersze.append({k: float(v) for k, v in w.items()})
        wiersze.sort(key=lambda w: w["N"])
        dane[d] = wiersze
    return dane


def fmt(x, n=2):
    return ("%.*f" % (n, x)).replace(".", ",")


def kolumna(dane, d, nazwa):
    return [w[nazwa] for w in dane[d]]


def wiersz_dla_n(dane, d, n):
    for w in dane[d]:
        if int(w["N"]) == int(n):
            return w
    raise KeyError(n)


# ----------------------------------------------------------------------------
# Teoria
# ----------------------------------------------------------------------------
def wysokosc_min(n, d):
    h = 1
    while (2 * d + 1) ** h - 1 < n:
        h += 1
    return h


def wysokosc_max(n, d):
    h = 1
    while 2 * (d + 1) ** h - 1 <= n:
        h += 1
    return h


# ----------------------------------------------------------------------------
# Wykresy
# ----------------------------------------------------------------------------
def style_osi(ax, tytul, ylabel, xlabel="liczba rekordów N", logx=True):
    ax.set_title(tytul, fontsize=10)
    ax.set_xlabel(xlabel, fontsize=9)
    ax.set_ylabel(ylabel, fontsize=9)
    if logx:
        ax.set_xscale("log")
    ax.grid(True, alpha=0.3, which="both")
    ax.tick_params(labelsize=8)


def linie_po_d(ax, dane, nazwa):
    for d in sorted(dane):
        ax.plot(kolumna(dane, d, "N"), kolumna(dane, d, nazwa), marker="o", markersize=4, label="d = %d" % d)


def rysuj_wykresy(dane):
    sciezki = {}
    ds = sorted(dane)
    n_max = max(kolumna(dane, ds[0], "N"))

    def zapisz(fig, nazwa, rozmiar):
        sciezka = os.path.join(FOLDER_WYNIKI, nazwa)
        fig.tight_layout()
        fig.savefig(sciezka, dpi=180)
        plt.close(fig)
        sciezki[nazwa] = (sciezka, rozmiar)

    for (nazwa, tytul_a, kol_a, tytul_b, kol_b) in [
        ("wykres_wstawianie.png", "Wstawianie: odczyty stron", "insert_reads", "Wstawianie: zapisy stron", "insert_writes"),
        ("wykres_usuwanie.png", "Usuwanie: odczyty stron", "delete_reads", "Usuwanie: zapisy stron", "delete_writes"),
    ]:
        fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.8))
        linie_po_d(a, dane, kol_a)
        style_osi(a, tytul_a, "średnio na jedną operację")
        linie_po_d(b, dane, kol_b)
        style_osi(b, tytul_b, "średnio na jedną operację")
        a.legend(fontsize=8)
        zapisz(fig, nazwa, (10, 3.8))

    fig, ax = plt.subplots(figsize=(6, 3.8))
    linie_po_d(ax, dane, "search_reads")
    style_osi(ax, "Wyszukiwanie: odczyty (strony drzewa + 1 rekord)", "średnio na jedno wyszukanie")
    ax.legend(fontsize=8)
    zapisz(fig, "wykres_wyszukiwanie.png", (6, 3.8))

    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.8))
    linie_po_d(a, dane, "fill_percent")
    style_osi(a, "Średnie wypełnienie stron indeksu", "wypełnienie [%]")
    a.set_ylim(0, 100)
    linie_po_d(b, dane, "pages")
    style_osi(b, "Liczba stron indeksu po wstawieniu N rekordów", "liczba stron")
    b.set_yscale("log")
    a.legend(fontsize=8)
    zapisz(fig, "wykres_zajetosc.png", (10, 3.8))

    ops, kb = [], []
    for d in ds:
        w = wiersz_dla_n(dane, d, n_max)
        o = w["insert_reads"] + w["insert_writes"] - 1
        ops.append(o)
        kb.append(o * w["page_bytes"] / 1024.0)
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.8))
    a.plot(ds, ops, marker="o")
    style_osi(a, "Operacje na stronach indeksu przy wstawieniu (N = %d)" % n_max, "odczyty + zapisy stron", "stopień drzewa d", logx=False)
    a.set_xscale("log")
    b.plot(ds, kb, marker="o", color="tab:red")
    style_osi(b, "Dane przesłane przy wstawieniu (N = %d)" % n_max, "KB na jedno wstawienie", "stopień drzewa d", logx=False)
    b.set_xscale("log")
    for ax in (a, b):
        ax.set_xticks(ds)
        ax.set_xticklabels([str(d) for d in ds])
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    zapisz(fig, "wykres_wybor_d.png", (10, 3.8))
    return sciezki, ops, kb


# ----------------------------------------------------------------------------
# PDF
# ----------------------------------------------------------------------------
def rejestruj_czcionki():
    katalog = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
    pdfmetrics.registerFont(TTFont("DejaVu", os.path.join(katalog, "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", os.path.join(katalog, "DejaVuSans-Bold.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVu-Oblique", os.path.join(katalog, "DejaVuSans-Oblique.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVu-Mono", os.path.join(katalog, "DejaVuSansMono.ttf")))
    pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold", italic="DejaVu-Oblique", boldItalic="DejaVu-Bold")


def style():
    return {
        "tekst": ParagraphStyle("tekst", fontName="DejaVu", fontSize=9.5, leading=13.5, alignment=TA_JUSTIFY, spaceAfter=5),
        "punkt": ParagraphStyle("punkt", fontName="DejaVu", fontSize=9.5, leading=13.5, leftIndent=14, bulletIndent=3, spaceAfter=2),
        "h1": ParagraphStyle("h1", fontName="DejaVu-Bold", fontSize=13, leading=17, spaceBefore=12, spaceAfter=6),
        "h2": ParagraphStyle("h2", fontName="DejaVu-Bold", fontSize=10.5, leading=14, spaceBefore=8, spaceAfter=4),
        "podpis": ParagraphStyle("podpis", fontName="DejaVu-Oblique", fontSize=8.5, leading=11, spaceAfter=8),
        "tytul": ParagraphStyle("tytul", fontName="DejaVu-Bold", fontSize=18, leading=23, spaceAfter=4),
        "podtytul": ParagraphStyle("podtytul", fontName="DejaVu", fontSize=11, leading=15, spaceAfter=3),
        "mono": ParagraphStyle("mono", fontName="DejaVu-Mono", fontSize=7.5, leading=9.5),
    }


def punkty(lista, st):
    return [Paragraph(t, st["punkt"], bulletText="•") for t in lista]


def tabela(naglowek, wiersze, szerokosci=None):
    styl_naglowka = ParagraphStyle("nagl", fontName="DejaVu-Bold", fontSize=7.5, leading=9, alignment=1)
    naglowek = [Paragraph(h, styl_naglowka) for h in naglowek]
    t = Table([naglowek] + wiersze, colWidths=szerokosci, repeatRows=1)
    t.setStyle(TableStyle([
        ("FONTNAME", (0, 1), (-1, -1), "DejaVu"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8e8e8")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#999999")),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]))
    return t


def obraz(sciezki, nazwa, szerokosc_cm=17):
    sciezka, (w, h) = sciezki[nazwa]
    return Image(sciezka, width=szerokosc_cm * cm, height=szerokosc_cm * cm * h / w)


def stopka(canvas, doc):
    canvas.saveState()
    canvas.setFont("DejaVu", 8)
    canvas.drawCentredString(A4[0] / 2, 1.1 * cm, "%s  –  strona %d" % (AUTOR, doc.page))
    canvas.restoreState()


def maleje(wartosci):
    return all(a >= b - 1e-9 for a, b in zip(wartosci, wartosci[1:]))


def tresc_komentarza(dane, ds, n_max, kb, ops):
    d_min, d_max = ds[0], ds[-1]
    w_min = wiersz_dla_n(dane, d_min, n_max)
    w_max = wiersz_dla_n(dane, d_max, n_max)
    n_prev = sorted(kolumna(dane, d_min, "N"))[-2]
    w_prev = wiersz_dla_n(dane, d_min, n_prev)

    odczyty_ins = [wiersz_dla_n(dane, d, n_max)["insert_reads"] for d in ds]
    zapisy_wszystkie = [w["insert_writes"] for d in ds for w in dane[d] if w["N"] >= 1000]
    wyp_wszystkie = [w["fill_percent"] for d in ds for w in dane[d] if w["N"] >= 1000]
    d_4k = (4096 // 4 - 3) // 6

    akapity = []
    rozgalezienie = 1 + w_min["fill_percent"] / 100.0 * 2 * d_min
    przyrost_teor = math.log(n_max / n_prev) / math.log(rozgalezienie)
    akapity.append(
        "<b>Wpływ liczby rekordów N.</b> Koszt wstawiania, wyszukiwania i usuwania rośnie z N logarytmicznie. "
        "Na wykresach, gdzie oś N jest w skali logarytmicznej, krzywe kosztu wstawiania są prawie prostymi, a krzywe wyszukiwania i usuwania mają kształt schodków: "
        "wysokość drzewa zmienia się skokowo o całe poziomy, a średni koszt wyszukania w przybliżeniu równa się wysokości. Dla d = %d zwiększenie "
        "N z %d do %d rekordów podnosi średnią liczbę odczytów przy wstawianiu z %s do %s, czyli o %s. "
        "Teoria daje podobny wynik: przy średnim rozgałęzieniu drzewa około %s (strony wypełnione w %s%%) wzrost N %s-krotny "
        "dodaje do wysokości około ln(%s)/ln(%s) = %s poziomu." % (
            d_min, n_prev, n_max, fmt(w_prev["insert_reads"]), fmt(w_min["insert_reads"]),
            fmt(w_min["insert_reads"] - w_prev["insert_reads"]),
            fmt(rozgalezienie, 1), fmt(w_min["fill_percent"], 0), fmt(n_max / float(n_prev), 0),
            fmt(n_max / float(n_prev), 0), fmt(rozgalezienie, 1), fmt(przyrost_teor)))
    akapity.append(
        "<b>Zapisy przy wstawianiu</b> prawie nie zależą od N: dla N ≥ 1000 średnia liczba zapisów mieści się "
        "w przedziale od %s do %s na jedno wstawienie (wszystkie testowane d). Składają się na nią: zapis rekordu "
        "do pliku danych, zapis liścia oraz dodatkowe zapisy, gdy wstawienie wywoła kompensację (zmieniają się 3 strony) "
        "albo podział (nowa strona, podzielona strona i rodzic), co zdarza się rzadko i jest rozłożone na wiele "
        "wstawień." % (fmt(min(zapisy_wszystkie)), fmt(max(zapisy_wszystkie))))
    if maleje(odczyty_ins):
        efekt = "Im większe d, tym mniej odczytów"
    else:
        efekt = "Zależność odczytów od d nie jest monotoniczna"
    akapity.append(
        "<b>Wpływ stopnia drzewa d.</b> %s: dla N = %d przy wstawianiu średnio %s odczytów dla d = %d, a %s dla d = %d "
        "(spadek o %s%%). Większe d oznacza więcej kluczy w stronie, a więc niższe drzewo i mniej stron na ścieżce od korzenia "
        "do liścia." % (
            efekt, n_max, fmt(w_min["insert_reads"]), d_min, fmt(w_max["insert_reads"]), d_max,
            fmt(100 * (1 - w_max["insert_reads"] / w_min["insert_reads"]), 0)))
    akapity.append(
        "<b>Zajętość pamięci.</b> Średnie wypełnienie stron indeksu mieści się w przedziale %s%%–%s%% (N ≥ 1000). "
        "Dla samego dzielenia przepełnionych stron literatura podaje wartość około 69%% (ln 2). Wyższy wynik "
        "wynika z kompensacji, która przekłada klucze do sąsiedniej strony zamiast ją dzielić, więc strony są "
        "gęściej wypełnione. Przy bardzo małym N wypełnienie jest większe, bo duży wpływ ma korzeń i niewielka liczba stron." % (
            fmt(min(wyp_wszystkie), 0), fmt(max(wyp_wszystkie), 0)))
    akapity.append(
        "<b>Czy istnieje optymalne d?</b> Odpowiedź zależy od przyjętego modelu kosztu. Jeśli liczy się wyłącznie liczba operacji na stronach, "
        "to większe d jest zawsze korzystniejsze: w badanym zakresie najmniej operacji przy wstawianiu wykonuje drzewo o d = %d (%s operacji dla N = %d, "
        "wobec %s dla d = %d). Ale strona o większym d jest większa (%d B dla d = %d, %d B dla d = %d), więc każda operacja przesyła więcej danych. "
        "Gdyby koszt był proporcjonalny tylko do liczby przesłanych bajtów, najkorzystniejsze byłoby najmniejsze d (%s KB na wstawienie dla d = %d wobec %s KB dla d = %d). "
        "Rzeczywisty dysk leży pomiędzy tymi skrajnościami: dostęp do strony kosztuje stałą opłatę (pozycjonowanie) plus czas transferu, więc opłaca się "
        "zwiększać stronę, dopóki transfer nie zacznie dominować. W praktyce rozmiar strony dobiera się do rozmiaru bloku dyskowego (np. 4 KB), "
        "a dla 4-bajtowych liczb całkowitych użytych w tej implementacji odpowiadałoby to d ≈ %d. W badanym zakresie nie ma więc jednej wartości optymalnej "
        "niezależnej od środowiska; wybór d jest kompromisem między wysokością drzewa a rozmiarem strony." % (
            ds[ops.index(min(ops))], fmt(min(ops)), n_max, fmt(max(ops)), ds[ops.index(max(ops))],
            int(w_min["page_bytes"]), d_min, int(w_max["page_bytes"]), d_max,
            fmt(min(kb)), ds[kb.index(min(kb))], fmt(max(kb)), ds[kb.index(max(kb))], d_4k))
    return akapity


def zbuduj_pdf(dane, ds, sciezki, ops, kb):
    rejestruj_czcionki()
    st = style()
    n_wartosci = sorted(kolumna(dane, ds[0], "N"))
    n_max = int(n_wartosci[-1])
    w0 = dane[ds[0]][0]
    powtorzenia = int(w0["repeats"])
    wyszukiwan_max = int(wiersz_dla_n(dane, ds[0], n_max)["searches"])

    el = []
    el.append(Paragraph("Struktury baz danych – projekt", st["podtytul"]))
    el.append(Paragraph("Zadanie 2: B-drzewo", st["tytul"]))
    el.append(Paragraph("Sprawozdanie", st["podtytul"]))
    el.append(Spacer(1, 6))
    autor = "Autor: <b>%s</b> (nr albumu: %s)" % (AUTOR, NUMER_ALBUMU)
    el.append(Paragraph(autor, st["tekst"]))
    if PROWADZACY:
        el.append(Paragraph("Prowadzący: %s" % PROWADZACY, st["tekst"]))
    el.append(Paragraph("Data: %s" % datetime.date.today().strftime("%d.%m.%Y"), st["tekst"]))

    el.append(Paragraph("1. Treść zadania", st["h1"]))
    el.append(Paragraph(
        "Zaprojektować i zaimplementować indeksową organizację pliku (B-drzewo). Zrealizować wstawianie rekordu, "
        "odczyt rekordu, przeglądanie całej zawartości pliku i indeksu zgodnie z kolejnością wartości klucza, "
        "a także usuwanie i aktualizację rekordu oraz ponowne wykorzystanie miejsca zwalnianego przy usuwaniu. "
        "Rekord jest rekordem z zadania 1 (para liczb rzeczywistych) rozszerzonym o klucz będący liczbą naturalną; "
        "rekordy są porządkowane wyłącznie według klucza. Po każdej operacji program podaje liczbę faktycznie wykonanych "
        "odczytów i zapisów stron dyskowych, umożliwia wyświetlenie zawartości drzewa oraz wczytywanie danych "
        "testowych z pliku. Na zaimplementowanej strukturze należy przeprowadzić eksperymenty badające wpływ stopnia "
        "drzewa i liczby rekordów na koszt operacji.", st["tekst"]))

    el.append(Paragraph("2. Zastosowana metoda", st["h1"]))
    el.append(Paragraph(
        "Zaimplementowano <b>B-drzewo stopnia d</b> (w wersji z wykładu). Każda strona zawiera co najwyżej 2d kluczy; "
        "każda strona poza korzeniem zawiera co najmniej d kluczy, a korzeń co najmniej jeden. Strona z m kluczami ma "
        "m + 1 wskaźników do dzieci. Wszystkie liście leżą na tym samym poziomie, a każdy klucz występuje w drzewie "
        "dokładnie raz. Przy kluczu przechowywany jest adres rekordu w pliku danych.", st["tekst"]))
    el.append(Paragraph(
        "Dane są w dwóch plikach. <b>Plik indeksu</b> zawiera nagłówek (numer korzenia, liczbę utworzonych stron, początek listy "
        "wolnych stron) oraz strony drzewa o stałym rozmiarze. <b>Plik danych</b> zawiera nagłówek (liczbę slotów, początek "
        "listy wolnych miejsc) oraz rekordy: klucz (liczba całkowita) i dwie liczby rzeczywiste x, y (typ double). "
        "Adres rekordu to jego numer w pliku danych. Strona o numerze k leży w pliku pod offsetem równym rozmiarowi "
        "nagłówka plus k razy rozmiar strony.", st["tekst"]))

    el.append(Paragraph("3. Opis implementacji", st["h1"]))
    el.append(Paragraph("Program jest podzielony na warstwy, z których każda korzysta wyłącznie z warstwy niższej:", st["tekst"]))
    el += punkty([
        "<b>Pager</b> – czyta i zapisuje całe strony indeksu, przydziela numery stron (najpierw ze listy wolnych, potem na końcu pliku), "
        "liczy odczyty i zapisy stron.",
        "<b>DataFile</b> – czyta i zapisuje rekordy, zarządza listą wolnych miejsc po usuniętych rekordach, ma własne liczniki odczytów i zapisów.",
        "<b>Btree</b> – logika drzewa (wyszukiwanie, wstawianie, usuwanie, aktualizacja, wypisywanie). Nie wykonuje żadnych bezpośrednich operacji na plikach.",
        "<b>Node</b> i <b>Record</b> – struktury o stałym rozmiarze, bez wskaźników, zapisywane do pliku w całości.",
    ], st)
    el.append(Spacer(1, 3))
    el.append(Paragraph("<b>Buforowanie i ograniczenia.</b>", st["h2"]))
    el += punkty([
        "W pamięci operacyjnej trzymana jest tylko ścieżka od korzenia do bieżącej strony (po jednej stronie na poziom). "
        "Strona jest czytana z dysku najwyżej raz w trakcie operacji, a zmieniona strona jest zapisywana raz. "
        "Między operacjami żadne strony nie są buforowane, więc każda operacja zaczyna od odczytu korzenia.",
        "Strony nie przechowują wskaźnika do rodzica. Rodzica zna się ze ścieżki zapamiętanej przy schodzeniu w dół, dzięki czemu przesunięcie dzieci "
        "przy kompensacji lub podziale nie wymaga dodatkowych zapisów stron potomnych.",
        "Nagłówki obu plików są trzymane w pamięci i zapisywane przy zamknięciu programu, dlatego nie są wliczane do liczników operacji.",
        "Stopień drzewa d jest stałą ustawianą przy kompilacji (opcja -DBTREE_D). Klucze to dodatnie liczby całkowite; nie ma obsługi transakcji ani odtwarzania po awarii.",
    ], st)
    el.append(Paragraph("<b>Algorytmy.</b>", st["h2"]))
    el += punkty([
        "<b>Wstawianie:</b> klucz trafia zawsze do liścia. Jeśli liść jest pełny, najpierw próbowana jest kompensacja z lewym, a potem z prawym "
        "bratem (jeśli ma wolne miejsce, klucze są rozdzielane po równo przez klucz rozdzielający w rodzicu). Gdy obaj bracia są pełni, strona "
        "jest dzielona, a środkowy klucz idzie do rodzica; przepełnienie rodzica obsługiwane jest tak samo, aż do korzenia, "
        "którego podział zwiększa wysokość drzewa.",
        "<b>Usuwanie:</b> klucz z węzła wewnętrznego jest zastępowany swoim następnikiem (najmniejszym kluczem prawego poddrzewa), "
        "a właściwe usunięcie następuje w liściu. Przy niedomiarze (mniej niż d kluczy) próbowana jest kompensacja z lewym, a potem z prawym bratem, "
        "a gdy żaden nie ma nadmiaru, strony są scalane, z rodzica znika klucz rozdzielający, a niedomiar sprawdzany jest wyżej. "
        "Gdy korzeń zostanie bez kluczy, wysokość drzewa maleje.",
        "<b>Ponowne użycie miejsca:</b> strona zwolniona przy scalaniu trafia na listę wolnych stron i jest przydzielana przy najbliższym podziale. "
        "Usunięty rekord trafia na listę wolnych miejsc w pliku danych i jest użyty przy kolejnym wstawieniu.",
        "<b>Aktualizacja:</b> zmiana współrzędnych x i y nadpisuje rekord w pliku danych (1 zapis) i nie zmienia indeksu. Zmiana klucza to usunięcie i wstawienie.",
    ], st)

    el.append(Paragraph("4. Format plików testowych", st["h1"]))
    el.append(Paragraph("Program przyjmuje dwa rodzaje plików tekstowych.", st["tekst"]))
    el.append(Paragraph("<b>Plik z rekordami</b> (komenda <b>L plik</b>): jeden rekord w linii, trzy liczby rozdzielone spacją: "
                        "klucz, x, y. Rekordy o już istniejącym kluczu są pomijane. Plik takiego formatu tworzy generator losowy dołączony do projektu.", st["tekst"]))
    el.append(Preformatted("396753 90.551723 -63.129342\n702808 43.456402 -39.484070\n50936 -66.463529 -96.492515", st["mono"]))
    el.append(Spacer(1, 4))
    el.append(Paragraph("<b>Plik z komendami</b> (komenda <b>F plik</b>): jedna komenda w linii, wykonywana tak samo jak wpisana ręcznie "
                        "(przed każdą komendą program wypisuje jej treść). Dostępne komendy:", st["tekst"]))
    el.append(tabela(["Komenda", "Znaczenie"], [
        ["I klucz x y", "wstaw rekord"], ["S klucz", "wyszukaj rekord"], ["U klucz x y", "zmień x i y rekordu"],
        ["D klucz", "usuń rekord"], ["P", "wypisz strukturę drzewa"], ["T", "wypisz rekordy w kolejności kluczy"],
        ["L plik", "wczytaj rekordy z pliku"], ["F plik", "wykonaj komendy z pliku"],
        ["Z [plik.csv]", "wykonaj eksperyment"], ["Q", "zakończ program"]], [4 * cm, 8 * cm]))

    el.append(Paragraph("5. Sposób prezentacji wyników", st["h1"]))
    el.append(Paragraph(
        "Program działa interaktywnie: pobiera komendę, wykonuje ją, wypisuje wynik i czeka na następną. Po każdej operacji "
        "zmieniającej plik lub wyszukującej rekord podaje liczbę odczytów i zapisów stron, które faktycznie zostały wykonane "
        "(razem dla pliku indeksu i pliku danych). Komenda <b>P</b> wypisuje drzewo strona po stronie, z wcięciem proporcjonalnym do "
        "poziomu: numer strony i jej klucze, a pod nią strony potomne. Pozwala to odtworzyć budowę drzewa i rozmieszczenie kluczy. "
        "Komenda <b>T</b> wypisuje rekordy w kolejności rosnących kluczy. Przykład (d = 2):", st["tekst"]))
    el.append(Preformatted(przyklad_dzialania(), st["mono"]))

    el.append(Paragraph("6. Eksperyment", st["h1"]))
    el.append(Paragraph("6.1. Opis eksperymentu", st["h2"]))
    el.append(Paragraph(
        "Celem było zbadanie, jak koszt operacji, liczony jako średnia liczba odczytów i zapisów stron dyskowych na jedną operację, "
        "oraz zajętość pamięci zależą od liczby rekordów N i od stopnia drzewa d. Dla każdej z wartości d (%s) program został skompilowany osobno, "
        "po czym dla każdej z liczb rekordów N (%s) wykonano kolejno:" % (
            ", ".join(str(d) for d in ds), ", ".join(str(int(n)) for n in n_wartosci)), st["tekst"]))
    el += punkty([
        "<b>wstawienie</b> N rekordów o losowych, różnych kluczach (generator o ustalonym ziarnie, więc pomiary można powtórzyć). Mierzono łączną liczbę odczytów i zapisów oraz liczbę stron indeksu po zakończeniu;",
        "<b>wyszukanie</b> %d losowo wybranych istniejących kluczy (dla N &lt; %d wszystkich kluczy);" % (wyszukiwan_max, wyszukiwan_max),
        "<b>usunięcie</b> losowo wybranej połowy rekordów (N/2).",
    ], st)
    el.append(Paragraph(
        "Każdy pomiar powtórzono %d razy, dla różnych zestawów kluczy, i uśredniono. Wynik podawany jest jako średnia liczba odczytów lub zapisów "
        "stron przypadająca na jedną operację. Do licznika wlicza się zarówno plik indeksu, jak i plik danych (np. wyszukanie kosztuje liczbę stron drzewa na ścieżce plus jeden odczyt rekordu, "
        "a wstawienie obejmuje jeden zapis rekordu). Wypełnienie stron obliczono jako N / (liczba stron × 2d). Eksperyment uruchamia się komendą "
        "<b>Z</b> programu, a skrypt generujący to sprawozdanie sam kompiluje wersje dla kolejnych d, uruchamia pomiary i rysuje wykresy." % powtorzenia, st["tekst"]))

    el.append(Paragraph("6.2. Wyniki", st["h2"]))
    el.append(Paragraph("Poniższe wykresy mają oś N w skali logarytmicznej (zakres N obejmuje ponad dwa rzędy wielkości), a oś pionową w skali liniowej, "
                        "gdyż liczby operacji są niewielkie.", st["tekst"]))
    for nazwa, podpis in [
        ("wykres_wstawianie.png", "Rys. 1. Średnia liczba odczytów i zapisów stron na jedno wstawienie w funkcji N."),
        ("wykres_wyszukiwanie.png", "Rys. 2. Średnia liczba odczytów stron na jedno wyszukanie w funkcji N (zapisów brak)."),
        ("wykres_usuwanie.png", "Rys. 3. Średnia liczba odczytów i zapisów stron na jedno usunięcie w funkcji N."),
        ("wykres_zajetosc.png", "Rys. 4. Wypełnienie stron i liczba stron indeksu w funkcji N."),
    ]:
        el.append(KeepTogether([obraz(sciezki, nazwa, 10.5 if "wyszukiwanie" in nazwa else 15.5), Paragraph(podpis, st["podpis"])]))

    el.append(Paragraph("Tabele wyników (średnie na jedną operację):", st["tekst"]))
    for d in ds:
        wiersze = []
        for w in dane[d]:
            wiersze.append([str(int(w["N"])), fmt(w["insert_reads"]), fmt(w["insert_writes"]), fmt(w["search_reads"]),
                            fmt(w["delete_reads"]), fmt(w["delete_writes"]), str(int(round(w["pages"]))), fmt(w["fill_percent"], 1) + "%"])
        blok = [Paragraph("d = %d (strona: %d B, maks. %d kluczy)" % (d, int(dane[d][0]["page_bytes"]), 2 * d), st["h2"]),
                tabela(["N", "wstaw. odcz.", "wstaw. zap.", "szuk. odcz.", "usun. odcz.", "usun. zap.", "stron", "wypełn."], wiersze,
                       [1.7 * cm, 2.1 * cm, 2.0 * cm, 2.0 * cm, 2.0 * cm, 2.0 * cm, 1.7 * cm, 1.9 * cm])]
        el.append(KeepTogether(blok))

    el.append(Paragraph("6.3. Porównanie z wartościami teoretycznymi", st["h2"]))
    el.append(Paragraph(
        "Dla B-drzewa stopnia d przechowującego N kluczy wysokość h (liczba poziomów) spełnia h ≥ log<sub>2d+1</sub>(N+1) "
        "(drzewo możliwie szerokie, wszystkie strony pełne) oraz h ≤ 1 + log<sub>d+1</sub>((N+1)/2) (drzewo możliwie wąskie, strony wypełnione "
        "minimalnie). Wyszukanie istniejącego klucza odczytuje co najwyżej h stron drzewa i jeden rekord, więc teoretyczny koszt to "
        "co najwyżej h + 1 odczytów. W tabeli porównano te granice z wynikami pomiarów dla N = %d." % n_max, st["tekst"]))
    wiersze = []
    wszystkie_ok = True
    for d in ds:
        w = wiersz_dla_n(dane, d, n_max)
        hmin, hmax = wysokosc_min(n_max, d), wysokosc_max(n_max, d)
        drzewo = w["search_reads"] - 1
        ok = hmin - 1 <= drzewo <= hmax
        wszystkie_ok = wszystkie_ok and ok
        wiersze.append([str(d), "%d – %d" % (hmin, hmax), "%d – %d" % (hmin + 1, hmax + 1), fmt(drzewo), fmt(w["search_reads"]),
                        fmt(w["insert_reads"]), "tak" if ok else "NIE"])
    el.append(tabela(["d", "wysokość h (teoria)", "odczyty przy wyszukaniu (teoria)", "strony drzewa na ścieżce (pomiar)",
                      "odczyty przy wyszukaniu (pomiar)", "odczyty przy wstawianiu (pomiar)", "pomiar w przedziale"],
                     wiersze, [1.0 * cm, 2.4 * cm, 2.9 * cm, 2.9 * cm, 2.9 * cm, 2.9 * cm, 2.0 * cm]))
    el.append(Spacer(1, 4))
    if wszystkie_ok:
        el.append(Paragraph(
            "Pomiary mieszczą się w przedziale teoretycznym (z tolerancją jednego poziomu w dół, bo klucz znaleziony w węźle wewnętrznym kosztuje mniej niż pełna "
            "ścieżka do liścia, a duża część kluczy leży właśnie w górnych poziomach).", st["tekst"]))
    else:
        el.append(Paragraph("Część pomiarów wykracza poza przedział teoretyczny, co wymaga sprawdzenia implementacji.", st["tekst"]))
    el.append(Paragraph("Rozbieżności między teorią a pomiarami wynikają z następujących przyczyn:", st["tekst"]))
    el += punkty([
        "wyszukanie zawsze dodaje jeden odczyt rekordu z pliku danych, którego teoria wysokości drzewa nie uwzględnia;",
        "klucz może zostać znaleziony w węźle wewnętrznym, wtedy ścieżka jest krótsza niż wysokość drzewa, więc średnia leży poniżej h;",
        "przy wstawianiu do pełnego liścia dodatkowo odczytywani są bracia (próba kompensacji), a przy podziale zapisywane są trzy strony zamiast jednej;",
        "przy usuwaniu zwalniana strona i usuwany rekord są zapisywane (po jednym zapisie), stąd więcej zapisów niż w samej teorii wysokości;",
        "dla małych N na wynik silnie wpływa korzeń i niewielka liczba stron (wysokość zmienia się skokowo).",
    ], st)

    el.append(Paragraph("6.4. Wybór stopnia drzewa", st["h2"]))
    el.append(KeepTogether([obraz(sciezki, "wykres_wybor_d.png", 15.5),
                            Paragraph("Rys. 5. Koszt wstawienia w zależności od stopnia drzewa d: liczba operacji na stronach indeksu (po lewej) "
                                      "i ilość przesłanych danych (po prawej). Liczba bajtów = (odczyty + zapisy stron indeksu) × rozmiar strony.", st["podpis"])]))

    el.append(Paragraph("6.5. Komentarz i wnioski", st["h2"]))
    for akapit in tresc_komentarza(dane, ds, n_max, kb, ops):
        el.append(Paragraph(akapit, st["tekst"]))
    el.append(Paragraph(
        "<b>Ograniczenia eksperymentu.</b> Pomiary dotyczą losowych kluczy (kolejność rosnąca lub malejąca dałaby inne wypełnienie stron), a koszt "
        "mierzono liczbą operacji na stronach, nie czasem, więc nie uwzględnia on pamięci podręcznej systemu operacyjnego ani czasu pozycjonowania dysku.", st["tekst"]))

    doc = SimpleDocTemplate(PLIK_PDF, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=2 * cm,
                            title="Sprawozdanie – B-drzewo", author=AUTOR)
    doc.build(el, onFirstPage=stopka, onLaterPages=stopka)


# ----------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Generuje sprawozdanie PDF dla B-drzewa")
    parser.add_argument("--tylko-raport", action="store_true", help="nie kompiluj i nie mierz, uzyj istniejacych wynikow")
    parser.add_argument("--d", type=int, nargs="+", default=D_DOMYSLNE, help="stopnie drzewa do zbadania")
    args = parser.parse_args()

    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(FOLDER_WYNIKI, exist_ok=True)
    ds = sorted(set(args.d))

    if AUTOR == "Imię Nazwisko":
        print("UWAGA: uzupelnij AUTOR i NUMER_ALBUMU na poczatku pliku generuj_sprawozdanie.py")

    if not args.tylko_raport:
        moduly = znajdz_moduly()
        print("Moduly:", ", ".join(moduly))
        print("Kompilacja i pomiary:")
        for d in ds:
            kompiluj(d, moduly)
            uruchom(d)

    print("Wykresy i PDF ...")
    dane = wczytaj(ds)
    sciezki, ops, kb = rysuj_wykresy(dane)
    zbuduj_pdf(dane, ds, sciezki, ops, kb)
    print("Gotowe: %s" % PLIK_PDF)


if __name__ == "__main__":
    main()
