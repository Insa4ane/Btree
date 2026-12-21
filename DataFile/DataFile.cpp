#include "DataFile.h"

#include <stdexcept>

namespace {
const int NO_SLOT = -1;
}

DataFile::DataFile(const std::string& path, bool create) : file(nullptr), header(), reads(0), writes(0) {
    if (!create) {
        file = std::fopen(path.c_str(), "r+b");
    }
    if (file) {
        readHeader();
    } else {
        file = std::fopen(path.c_str(), "w+b");
        if (!file) {
            throw std::runtime_error("Nie mozna otworzyc pliku: " + path);
        }
        header = Header{0, NO_SLOT};
        writeHeader();
    }
}

DataFile::~DataFile() {
    if (file) {
        writeHeader();
        std::fclose(file);
    }
}

void DataFile::readHeader() {
    std::fseek(file, 0, SEEK_SET);
    if (std::fread(&header, sizeof(Header), 1, file) != 1) {
        header = Header{0, NO_SLOT};
    }
}

void DataFile::writeHeader() {
    std::fseek(file, 0, SEEK_SET);
    std::fwrite(&header, sizeof(Header), 1, file);
    std::fflush(file);
}

int DataFile::append(const Record& record) {
    int address;
    if (header.freeListHead != NO_SLOT) {
        address = header.freeListHead;
        Record slot = read(address);
        header.freeListHead = slot.getKey();
    } else {
        address = header.slotCount++;
    }
    write(address, record);
    return address;
}

Record DataFile::read(int address) {
    Record record;
    long offset = static_cast<long>(sizeof(Header)) + static_cast<long>(address) * static_cast<long>(sizeof(Record));
    std::fseek(file, offset, SEEK_SET);
    if (std::fread(&record, sizeof(Record), 1, file) != 1) {
        record = Record();
    }
    ++reads;
    return record;
}

void DataFile::write(int address, const Record& record) {
    long offset = static_cast<long>(sizeof(Header)) + static_cast<long>(address) * static_cast<long>(sizeof(Record));
    std::fseek(file, offset, SEEK_SET);
    std::fwrite(&record, sizeof(Record), 1, file);
    ++writes;
}

void DataFile::remove(int address) {
    write(address, Record(header.freeListHead, 0.0, 0.0));
    header.freeListHead = address;
}

int DataFile::getSlotCount() const { return header.slotCount; }

void DataFile::printAll() {
    std::vector<Record> slots(header.slotCount);
    std::vector<bool> isFree(header.slotCount, false);
    for (int a = 0; a < header.slotCount; ++a) {
        long offset = static_cast<long>(sizeof(header)) + static_cast<long>(a) * static_cast<long>(sizeof(Record));
        std::fseek(file, offset, SEEK_SET);
        if (std::fread(&slots[a], sizeof(Record), 1, file) != 1) {
            slots[a] = Record();
        }
    }
    int current = header.freeListHead;
    for (int steps = 0; current != NO_SLOT && current >= 0 && current < header.slotCount && steps < header.slotCount; ++steps) {
        isFree[current] = true;
        current = slots[current].getKey();
    }

    std::cout << "Plik danych: slotow=" << header.slotCount << ", poczatek listy wolnych=" << header.freeListHead << "\n";
    for (int a = 0; a < header.slotCount; ++a) {
        std::cout << "  [adres " << a << "] ";
        if (isFree[a]) {
            int next = slots[a].getKey();
            std::cout << "WOLNY, nastepny wolny: ";
            if (next == NO_SLOT) {
                std::cout << "brak (koniec listy)\n";
            } else {
                std::cout << next << "\n";
            }
        } else {
            std::cout << "klucz=" << slots[a].getKey() << "  x=" << slots[a].getX() << "  y=" << slots[a].getY() << "\n";
        }
    }
}

long DataFile::getReads() const { return reads; }

long DataFile::getWrites() const { return writes; }

void DataFile::resetCounters() {
    reads = 0;
    writes = 0;
}