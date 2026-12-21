#include "Pager.h"

#include <stdexcept>

Pager::Pager(const std::string& path, bool create) : file(nullptr), header(), reads(0), writes(0) {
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
        header = Header{NO_PAGE, 0, NO_PAGE};
        writeHeader();
    }
}

Pager::~Pager() {
    if (file) {
        writeHeader();
        std::fclose(file);
    }
}

void Pager::readHeader() {
    std::fseek(file, 0, SEEK_SET);
    if (std::fread(&header, sizeof(Header), 1, file) != 1) {
        header = Header{NO_PAGE, 0, NO_PAGE};
    }
}

void Pager::writeHeader() {
    std::fseek(file, 0, SEEK_SET);
    std::fwrite(&header, sizeof(Header), 1, file);
    std::fflush(file);
}

Node Pager::readNode(int pageNo) {
    Node node;
    long offset = static_cast<long>(sizeof(Header)) + static_cast<long>(pageNo) * static_cast<long>(sizeof(Node));
    std::fseek(file, offset, SEEK_SET);
    if (std::fread(&node, sizeof(Node), 1, file) != 1) {
        node = Node();
    }
    ++reads;
    return node;
}

void Pager::writeNode(int pageNo, const Node& node) {
    long offset = static_cast<long>(sizeof(Header)) + static_cast<long>(pageNo) * static_cast<long>(sizeof(Node));
    std::fseek(file, offset, SEEK_SET);
    std::fwrite(&node, sizeof(Node), 1, file);
    ++writes;
}

int Pager::allocPage() {
    if (header.freeListHead != NO_PAGE) {
        int pageNo = header.freeListHead;
        Node node = readNode(pageNo);
        header.freeListHead = node.getParent();
        return pageNo;
    }
    return header.pageCount++;
}

void Pager::freePage(int pageNo) {
    Node node;
    node.setParent(header.freeListHead);
    writeNode(pageNo, node);
    header.freeListHead = pageNo;
}

int Pager::getRoot() const { return header.root; }

void Pager::printAll() {
    std::vector<Node> pages(header.pageCount);
    std::vector<bool> isFree(header.pageCount, false);
    for (int k = 0; k < header.pageCount; ++k) {
        long offset = static_cast<long>(sizeof(header)) + static_cast<long>(k) * static_cast<long>(sizeof(Node));
        std::fseek(file, offset, SEEK_SET);
        if (std::fread(&pages[k], sizeof(Node), 1, file) != 1) {
            pages[k] = Node();
        }
    }
    int current = header.freeListHead;
    for (int steps = 0; current != NO_PAGE && current >= 0 && current < header.pageCount && steps < header.pageCount; ++steps) {
        isFree[current] = true;
        current = pages[current].getParent();
    }

    std::cout << "Plik indeksu: korzen=" << header.root << ", stron=" << header.pageCount
              << ", poczatek listy wolnych=" << header.freeListHead << "\n";
    std::cout << "  (klucze w postaci klucz(adres rekordu))\n";
    for (int k = 0; k < header.pageCount; ++k) {
        const Node& node = pages[k];
        std::cout << "  [strona " << k << "] ";
        if (isFree[k]) {
            int next = node.getParent();
            std::cout << "WOLNA, nastepna wolna: ";
            if (next == NO_PAGE) {
                std::cout << "brak (koniec listy)\n";
            } else {
                std::cout << next << "\n";
            }
            continue;
        }
        std::cout << (node.isLeaf() ? "lisc    " : "wewn.   ") << "klucze:";
        for (int i = 0; i < node.keyCount(); ++i) {
            std::cout << " " << node.getKey(i) << "(" << node.getAddr(i) << ")";
        }
        if (!node.isLeaf()) {
            std::cout << "   dzieci:";
            for (int i = 0; i <= node.keyCount(); ++i) {
                std::cout << " " << node.getChild(i);
            }
        }
        std::cout << "\n";
    }
}

void Pager::setRoot(int pageNo) { header.root = pageNo; }

int Pager::getPageCount() const { return header.pageCount; }

long Pager::getReads() const { return reads; }

long Pager::getWrites() const { return writes; }

void Pager::resetCounters() {
    reads = 0;
    writes = 0;
}