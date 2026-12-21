#pragma once

#include <string>
#include <vector>

#include "DataFile.h"
#include "Node.h"
#include "Pager.h"
#include "Record.h"

class Btree {
    struct Step {
        int  pageNo;
        Node node;
        int  pos;
        bool dirty;
    };

    Pager    pager;
    DataFile data;

    bool descend(int key, std::vector<Step>& path);

    void insertAtLevel(std::vector<Step>& path, int level, int key, int addr, int rightChild);
    bool compensateOverflow(std::vector<Step>& path, int level,
                            const std::vector<int>& keys, const std::vector<int>& addrs,
                            const std::vector<int>& children);

    void fixUnderflow(std::vector<Step>& path, int level);

    static void gather(const Node& node, std::vector<int>& keys, std::vector<int>& addrs,
                       std::vector<int>& children);
    static void fillNode(Node& node, const std::vector<int>& keys, const std::vector<int>& addrs,
                         const std::vector<int>& children, int from, int count);
    static void redistribute(Node& left, Node& right, Node& parent, int sepPos,
                             const std::vector<int>& keys, const std::vector<int>& addrs,
                             const std::vector<int>& children);

    void printSubtree(int pageNo, int level);
    void inorderSubtree(int pageNo);

public:
    Btree(const std::string& indexPath, const std::string& dataPath, bool create);

    bool insert(const Record& record);
    bool search(int key, Record& out);
    bool update(const Record& record);
    bool remove(int key);
    void printTree();
    void printInOrder();
    long getReads() const;
    long getWrites() const;
    void resetCounters();

    int getPageCount() const;
    int getSlotCount() const;
    void printFiles();
};