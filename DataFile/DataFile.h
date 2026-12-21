#pragma once
#include <iostream>
#include <cstdio>
#include <string>
#include <vector>
#include "Record.h"

 

class DataFile {
    struct Header {
        int slotCount;     
        int freeListHead;   
    };
    FILE*  file;
    Header header;
    long   reads;
    long   writes;

    void readHeader();
    void writeHeader();

public:
    DataFile(const std::string& path, bool create);
    ~DataFile();

    DataFile(const DataFile&) = delete;
    DataFile& operator=(const DataFile&) = delete;

    int    append(const Record& record);
    Record read(int address);
    void   write(int address, const Record& record);
    void   remove(int address);

    int  getSlotCount() const;   

    long getReads() const;
    long getWrites() const;
    void resetCounters();
    void printAll();
};