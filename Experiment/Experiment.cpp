#include "Experiment.h"

#include <cstdio>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <random>
#include <unordered_set>
#include <vector>

#include "Btree.h"
#include "Node.h"
#include "Record.h"

namespace {

const std::vector<int> SIZES = {100, 500, 1000, 5000, 10000, 50000};
const int REPEATS = 3;
const int MAX_SEARCHES = 1000;
const unsigned BASE_SEED = 12345;
const int KEY_RANGE = 10000000;

const char* INDEX_FILE = "exp_index.bin";
const char* DATA_FILE = "exp_data.bin";

std::vector<int> generateKeys(int n, unsigned seed) {
    std::mt19937 gen(seed);
    std::unordered_set<int> used;
    std::vector<int> keys;
    keys.reserve(n);
    while (static_cast<int>(keys.size()) < n) {
        int key = 1 + static_cast<int>(gen() % KEY_RANGE);
        if (used.insert(key).second) {
            keys.push_back(key);
        }
    }
    return keys;
}

void shuffle(std::vector<int>& values, unsigned seed) {
    std::mt19937 gen(seed);
    for (size_t i = values.size() - 1; i > 0; --i) {
        size_t j = gen() % (i + 1);
        std::swap(values[i], values[j]);
    }
}

struct Result {
    double insertReads = 0, insertWrites = 0;
    double searchReads = 0, searchWrites = 0;
    double deleteReads = 0, deleteWrites = 0;
    double pages = 0;
    int searches = 0;
    int deletes = 0;
};

void measureOnce(int n, unsigned seed, Result& sum) {
    std::vector<int> keys = generateKeys(n, seed);
    int searches = n < MAX_SEARCHES ? n : MAX_SEARCHES;
    int deletes = n / 2;

    {
        Btree tree(INDEX_FILE, DATA_FILE, true);

        tree.resetCounters();
        for (int key : keys) {
            tree.insert(Record(key, key % 100 * 0.5, key % 77 * 0.25));
        }
        sum.insertReads += static_cast<double>(tree.getReads()) / n;
        sum.insertWrites += static_cast<double>(tree.getWrites()) / n;
        sum.pages += tree.getPageCount();

        std::vector<int> order = keys;
        shuffle(order, seed + 1);

        tree.resetCounters();
        Record out;
        for (int i = 0; i < searches; ++i) {
            tree.search(order[i], out);
        }
        sum.searchReads += static_cast<double>(tree.getReads()) / searches;
        sum.searchWrites += static_cast<double>(tree.getWrites()) / searches;

        shuffle(order, seed + 2);

        tree.resetCounters();
        for (int i = 0; i < deletes; ++i) {
            tree.remove(order[i]);
        }
        sum.deleteReads += static_cast<double>(tree.getReads()) / deletes;
        sum.deleteWrites += static_cast<double>(tree.getWrites()) / deletes;
    }

    std::remove(INDEX_FILE);
    std::remove(DATA_FILE);

    sum.searches = searches;
    sum.deletes = deletes;
}

}  // namespace

void runExperiment(const std::string& outputCsvPath) {
    std::ofstream csv(outputCsvPath);
    if (!csv) {
        std::cout << "Nie mozna zapisac pliku: " << outputCsvPath << "\n";
        return;
    }

    csv << "D,N,insert_reads,insert_writes,search_reads,search_writes,delete_reads,delete_writes,"
           "pages,fill_percent,page_bytes,repeats,searches,deletes\n";
    csv << std::fixed << std::setprecision(4);

    std::cout << "Eksperyment dla D=" << D << " (maks. " << MAX_KEYS << " kluczy w stronie), "
              << "powtorzen: " << REPEATS << "\n";
    std::cout << std::fixed << std::setprecision(2);
    std::cout << "      N | wstaw odcz/zap | szukaj odcz | usun odcz/zap | stron | wypelnienie\n";

    for (int n : SIZES) {
        Result sum;
        for (int r = 0; r < REPEATS; ++r) {
            measureOnce(n, BASE_SEED + 100 * r, sum);
        }
        double pages = sum.pages / REPEATS;
        double fill = 100.0 * n / (pages * MAX_KEYS);

        csv << D << "," << n << ","
            << sum.insertReads / REPEATS << "," << sum.insertWrites / REPEATS << ","
            << sum.searchReads / REPEATS << "," << sum.searchWrites / REPEATS << ","
            << sum.deleteReads / REPEATS << "," << sum.deleteWrites / REPEATS << ","
            << pages << "," << fill << "," << sizeof(Node) << ","
            << REPEATS << "," << sum.searches << "," << sum.deletes << "\n";

        std::cout << std::setw(7) << n << " | "
                  << std::setw(6) << sum.insertReads / REPEATS << " " << std::setw(6) << sum.insertWrites / REPEATS << " | "
                  << std::setw(11) << sum.searchReads / REPEATS << " | "
                  << std::setw(6) << sum.deleteReads / REPEATS << " " << std::setw(6) << sum.deleteWrites / REPEATS << " | "
                  << std::setw(5) << pages << " | "
                  << std::setw(9) << fill << "%\n";
    }
    std::cout << "Wyniki zapisano do pliku: " << outputCsvPath << "\n";
}