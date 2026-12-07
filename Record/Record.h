#pragma once

// Rekord danych: klucz (liczba naturalna) oraz para liczb rzeczywistych.
// Ma staly rozmiar i brak wskaznikow, wiec mozna go zapisac do pliku jednym fwrite.
class Record {
    int    key;
    double x;
    double y;

public:
    Record();
    Record(int key, double x, double y);

    int    getKey() const;
    double getX() const;
    double getY() const;
    void setCoordinates(double newX, double newY);
    void print() const;
};