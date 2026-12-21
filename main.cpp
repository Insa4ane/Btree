#include <fstream>
#include <iostream>
#include <sstream>
#include <string>

#include "Btree.h"
#include "Experiment.h"
#include "Record.h"

void printCost(Btree& tree) {
    std::cout << "  odczyty stron: " << tree.getReads() << ", zapisy stron: " << tree.getWrites() << "\n";
}

void printHelp() {
    std::cout << "Komendy:\n"
              << "  I klucz x y   wstaw rekord\n"
              << "  S klucz       szukaj rekordu\n"
              << "  U klucz x y   zmien x i y rekordu\n"
              << "  D klucz       usun rekord\n"
              << "  P             wypisz strukture drzewa\n"
              << "  T             wypisz rekordy rosnaco po kluczu\n"
              << "  W             wypisz zawartosc plikow indeksu i danych\n"
              << "  L plik        wczytaj rekordy z pliku (linie: klucz x y)\n"
              << "  F plik        wykonaj komendy z pliku\n"
              << "  Z [plik.csv]  wykonaj eksperyment (wyniki do pliku CSV)\n"
              << "  H             pomoc\n"
              << "  Q             koniec\n";
}

bool executeCommand(Btree& tree, const std::string& line, bool& quit);

void runCommandsFromFile(Btree& tree, const std::string& path, bool& quit) {
    std::ifstream file(path);
    if (!file) {
        std::cout << "Nie mozna otworzyc pliku: " << path << "\n";
        return;
    }
    std::string line;
    while (!quit && std::getline(file, line)) {
        if (line.empty()) continue;
        std::cout << "> " << line << "\n";
        executeCommand(tree, line, quit);
    }
}

void loadRecordsFromFile(Btree& tree, const std::string& path) {
    std::ifstream file(path);
    if (!file) {
        std::cout << "Nie mozna otworzyc pliku: " << path << "\n";
        return;
    }
    int key;
    double x, y;
    int inserted = 0, duplicates = 0;
    tree.resetCounters();
    while (file >> key >> x >> y) {
        if (tree.insert(Record(key, x, y))) {
            ++inserted;
        } else {
            ++duplicates;
        }
    }
    std::cout << "Wczytano " << inserted << " rekordow, pominieto duplikatow: " << duplicates << "\n";
    printCost(tree);
}

bool executeCommand(Btree& tree, const std::string& line, bool& quit) {
    std::istringstream in(line);
    std::string cmd;
    in >> cmd;
    if (cmd.empty()) return true;
    char c = static_cast<char>(std::toupper(static_cast<unsigned char>(cmd[0])));

    int key;
    double x, y;

    if (c == 'I') {
        if (!(in >> key >> x >> y)) {
            std::cout << "Uzycie: I klucz x y\n";
            return false;
        }
        tree.resetCounters();
        bool ok = tree.insert(Record(key, x, y));
        std::cout << (ok ? "Wstawiono rekord " : "Klucz juz istnieje: ") << key << "\n";
        printCost(tree);
    } else if (c == 'S') {
        if (!(in >> key)) {
            std::cout << "Uzycie: S klucz\n";
            return false;
        }
        tree.resetCounters();
        Record r;
        bool ok = tree.search(key, r);
        if (ok) {
            std::cout << "Znaleziono: ";
            r.print();
        } else {
            std::cout << "Nie ma klucza " << key << "\n";
        }
        printCost(tree);
    } else if (c == 'U') {
        if (!(in >> key >> x >> y)) {
            std::cout << "Uzycie: U klucz x y\n";
            return false;
        }
        tree.resetCounters();
        bool ok = tree.update(Record(key, x, y));
        std::cout << (ok ? "Zaktualizowano rekord " : "Nie ma klucza ") << key << "\n";
        printCost(tree);
    } else if (c == 'D') {
        if (!(in >> key)) {
            std::cout << "Uzycie: D klucz\n";
            return false;
        }
        tree.resetCounters();
        bool ok = tree.remove(key);
        std::cout << (ok ? "Usunieto rekord " : "Nie ma klucza ") << key << "\n";
        printCost(tree);
    } else if (c == 'P') {
        tree.printTree();
    } else if (c == 'T') {
        tree.printInOrder();
    } else if (c == 'W') {
        tree.printFiles();
    }  else if (c == 'L') {
        std::string path;
        if (!(in >> path)) {
            std::cout << "Uzycie: L plik\n";
            return false;
        }
        loadRecordsFromFile(tree, path);
    } else if (c == 'F') {
        std::string path;
        if (!(in >> path)) {
            std::cout << "Uzycie: F plik\n";
            return false;
        }
        runCommandsFromFile(tree, path, quit);
    } else if (c == 'Z') {
        std::string path;
        if (!(in >> path)) {
            path = "wyniki_eksperymentu.csv";
        }
        runExperiment(path);
    } else if (c == 'H') {
        printHelp();
    } else if (c == 'Q') {
        quit = true;
    } else {
        std::cout << "Nieznana komenda. Wpisz H, zeby zobaczyc liste.\n";
        return false;
    }
    return true;
}

int main() {
    Btree tree("index.bin", "data.bin", true);
    std::cout << "B-drzewo stopnia " << D << " (maks. " << MAX_KEYS << " kluczy w stronie)\n";
    printHelp();

    bool quit = false;
    std::string line;
    while (!quit) {
        std::cout << "> ";
        if (!std::getline(std::cin, line)) break;
        executeCommand(tree, line, quit);
    }
    return 0;
}