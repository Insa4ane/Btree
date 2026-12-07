#include "Node.h"

Node::Node() : m(0), parent(NO_PAGE) {
    for (int i = 0; i <= MAX_KEYS; ++i) child[i] = NO_PAGE;
    for (int i = 0; i < MAX_KEYS; ++i) {
        key[i] = 0;
        addr[i] = 0;
    }
}

int Node::keyCount() const {
     return m;
     }
     
bool Node::isLeaf() const { 
    return child[0] == NO_PAGE;
 }

bool Node::isFull() const { 
    return m == MAX_KEYS;
 }

int Node::getKey(int i) const { 
    return key[i]; 
}

int Node::getAddr(int i) const { 
    return addr[i]; 
}

int Node::getChild(int i) const { 
    return child[i]; 
}

int Node::getParent() const { 
    return parent;
 }

void Node::setKeyCount(int count) { 
    m = count;
 }

void Node::setParent(int pageNo) { 
    parent = pageNo;
 }

void Node::setChild(int i, int pageNo) {
     child[i] = pageNo;
     }

void Node::setEntry(int i, int k, int a) {
    key[i] = k;
    addr[i] = a;
}

int Node::findPosition(int k) const {
    int i = 0;
    while (i < m && key[i] < k) ++i;
    return i;
}

void Node::insertAt(int pos, int k, int a, int rightChild) {
    for (int i = m; i > pos; --i) {
        key[i] = key[i - 1];
        addr[i] = addr[i - 1];
    }
    for (int i = m + 1; i > pos + 1; --i) {
        child[i] = child[i - 1];
    }
    key[pos] = k;
    addr[pos] = a;
    child[pos + 1] = rightChild;
    ++m;
}

void Node::removeAt(int pos) {
    for (int i = pos; i < m - 1; ++i) {
        key[i] = key[i + 1];
        addr[i] = addr[i + 1];
    }
    for (int i = pos + 1; i < m; ++i) {
        child[i] = child[i + 1];
    }
    child[m] = NO_PAGE;
    --m;
}