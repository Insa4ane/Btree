#pragma once
#include <iostream>
#include <cstdio>
#include <string>
#include <vector>
#include "Node.h"



class Pager {
     struct Header {
        int root;           
        int pageCount;      
        int freeListHead;   
    };
    FILE*  file;
    Header header;
    long   reads;
    long   writes;

    void readHeader();
    void writeHeader();

public:
    Pager(const std::string& path, bool create);
    ~Pager();

    Pager(const Pager&) = delete;
    Pager& operator=(const Pager&) = delete;

    Node readNode(int pageNo);
    void writeNode(int pageNo, const Node& node);

    int  allocPage();
    void freePage(int pageNo);

    int  getRoot() const;
    void setRoot(int pageNo);
    int  getPageCount() const;  

    long getReads() const;
    long getWrites() const;
    void resetCounters();
    void printAll();
};