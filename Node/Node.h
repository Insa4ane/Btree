#pragma once
#ifndef BTREE_D
#define BTREE_D 2
#endif

const int D = BTREE_D;             
const int MAX_KEYS = 2 * D;    
const int NO_PAGE = -1;         

class Node {
    int m;                     
    int parent;                 
    int child[MAX_KEYS + 1];    
    int key[MAX_KEYS];          
    int addr[MAX_KEYS];         

public:
    Node();

    int  keyCount() const;
    bool isLeaf() const;
    bool isFull() const;

    int getKey(int i) const;
    int getAddr(int i) const;
    int getChild(int i) const;
    int getParent() const;

    void setKeyCount(int count);
    void setParent(int pageNo);
    void setChild(int i, int pageNo);
    void setEntry(int i, int k, int a);

    int findPosition(int k) const;
    void insertAt(int pos, int k, int a, int rightChild = NO_PAGE);
    void removeAt(int pos);
};