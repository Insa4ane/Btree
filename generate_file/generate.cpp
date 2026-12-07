#include <algorithm>
#include <fstream>
#include <iostream>
#include <numeric>
#include <random>
#include <string>
#include <vector>
#include <filesystem>
///file is need to create a new file, that have random counts of records

// ===== Ustawienia (zahardkodowane) =====
const int         LICZBA_REKORDOW = 1000;                 // ile rekordow wygenerowac
const int         MAX_KLUCZ       = 1000000;              // klucze losowane z zakresu 1..MAX_KLUCZ
const double      MIN_WSPOLRZEDNA = -100.0;               // zakres losowania x i y
const double      MAX_WSPOLRZEDNA = 100.0;
const std::string NAZWA_PLIKU     = "dane/dane.txt";

bool generujPlik(const std::string& nazwa, int n) {
    if (n > MAX_KLUCZ) {
        std::cerr << "Za malo mozliwych kluczy dla " << n << " rekordow\n";
        return false;
    }

    std::mt19937 gen(std::random_device{}());

    std::vector<int> klucze(MAX_KLUCZ);
    std::iota(klucze.begin(), klucze.end(), 1);
    std::shuffle(klucze.begin(), klucze.end(), gen);

    std::uniform_real_distribution<double> rozklad(MIN_WSPOLRZEDNA, MAX_WSPOLRZEDNA);
    std::filesystem::create_directories("dane");
    std::ofstream plik(nazwa);
    if (!plik) {
        std::cerr << "Nie mozna otworzyc pliku: " << nazwa << "\n";
        return false;
    }

    plik.precision(6);
    plik << std::fixed;
    for (int i = 0; i < n; ++i) {
        plik << klucze[i] << " " << rozklad(gen) << " " << rozklad(gen) << "\n";
    }
    return true;
}

int main() {
    if (generujPlik(NAZWA_PLIKU, LICZBA_REKORDOW)) {
        std::cout << "Zapisano " << LICZBA_REKORDOW << " rekordow do pliku " << NAZWA_PLIKU << "\n";
    }
    return 0;
}