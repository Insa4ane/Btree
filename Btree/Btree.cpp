#include "Btree.h"

#include <iostream>

Btree::Btree(const std::string& indexPath, const std::string& dataPath, bool create)
    : pager(indexPath, create), data(dataPath, create) {}

long Btree::getReads() const { return pager.getReads() + data.getReads(); }

long Btree::getWrites() const { return pager.getWrites() + data.getWrites(); }

void Btree::resetCounters() {
    pager.resetCounters();
    data.resetCounters();
}

int Btree::getPageCount() const { return pager.getPageCount(); }

int Btree::getSlotCount() const { return data.getSlotCount(); }

void Btree::gather(const Node& node, std::vector<int>& keys, std::vector<int>& addrs,
                   std::vector<int>& children) {
    for (int i = 0; i < node.keyCount(); ++i) {
        keys.push_back(node.getKey(i));
        addrs.push_back(node.getAddr(i));
    }
    for (int i = 0; i <= node.keyCount(); ++i) {
        children.push_back(node.getChild(i));
    }
}

void Btree::fillNode(Node& node, const std::vector<int>& keys, const std::vector<int>& addrs,
                     const std::vector<int>& children, int from, int count) {
    node = Node();
    for (int i = 0; i < count; ++i) {
        node.setEntry(i, keys[from + i], addrs[from + i]);
    }
    for (int i = 0; i <= count; ++i) {
        node.setChild(i, children[from + i]);
    }
    node.setKeyCount(count);
}

void Btree::redistribute(Node& left, Node& right, Node& parent, int sepPos,
                         const std::vector<int>& keys, const std::vector<int>& addrs,
                         const std::vector<int>& children) {
    int total = static_cast<int>(keys.size());
    int leftCount = (total - 1) / 2;
    int rightCount = total - 1 - leftCount;
    fillNode(left, keys, addrs, children, 0, leftCount);
    parent.setEntry(sepPos, keys[leftCount], addrs[leftCount]);
    fillNode(right, keys, addrs, children, leftCount + 1, rightCount);
}

bool Btree::descend(int key, std::vector<Step>& path) {
    path.clear();
    int current = pager.getRoot();
    if (current == NO_PAGE) {
        return false;
    }
    while (true) {
        Node node = pager.readNode(current);
        int pos = node.findPosition(key);
        bool found = pos < node.keyCount() && node.getKey(pos) == key;
        path.push_back(Step{current, node, pos, false});
        if (found) {
            return true;
        }
        if (node.isLeaf()) {
            return false;
        }
        current = node.getChild(pos);
    }
}

bool Btree::search(int key, Record& out) {
    std::vector<Step> path;
    if (!descend(key, path)) {
        return false;
    }
    const Step& step = path.back();
    out = data.read(step.node.getAddr(step.pos));
    return true;
}

bool Btree::update(const Record& record) {
    std::vector<Step> path;
    if (!descend(record.getKey(), path)) {
        return false;
    }
    const Step& step = path.back();
    data.write(step.node.getAddr(step.pos), record);
    return true;
}

bool Btree::insert(const Record& record) {
    std::vector<Step> path;
    if (descend(record.getKey(), path)) {
        return false;
    }
    int addr = data.append(record);
    if (path.empty()) {
        int pageNo = pager.allocPage();
        Node root;
        root.insertAt(0, record.getKey(), addr);
        pager.writeNode(pageNo, root);
        pager.setRoot(pageNo);
        return true;
    }
    insertAtLevel(path, static_cast<int>(path.size()) - 1, record.getKey(), addr, NO_PAGE);
    return true;
}

void Btree::insertAtLevel(std::vector<Step>& path, int level, int key, int addr, int rightChild) {
    Step& step = path[level]; 
    Node& node = step.node;

    if (!node.isFull()) {
        node.insertAt(step.pos, key, addr, rightChild);
        pager.writeNode(step.pageNo, node);
        return;
    }
    
    std::vector<int> keys, addrs, children;
    gather(node, keys, addrs, children); 
    keys.insert(keys.begin() + step.pos, key);
    addrs.insert(addrs.begin() + step.pos, addr);
    children.insert(children.begin() + step.pos + 1, rightChild);

    if (level > 0 && compensateOverflow(path, level, keys, addrs, children)) {
        return;
    }

    Node left, right;
    fillNode(left, keys, addrs, children, 0, D);
    fillNode(right, keys, addrs, children, D + 1, D);
    int medianKey = keys[D];
    int medianAddr = addrs[D];
    int rightNo = pager.allocPage();
    pager.writeNode(step.pageNo, left);
    pager.writeNode(rightNo, right);

    if (level == 0) {
        Node newRoot;
        newRoot.setChild(0, step.pageNo);
        newRoot.insertAt(0, medianKey, medianAddr, rightNo);
        int rootNo = pager.allocPage();
        pager.writeNode(rootNo, newRoot);
        pager.setRoot(rootNo);
    } else {
        insertAtLevel(path, level - 1, medianKey, medianAddr, rightNo);
    }
}

bool Btree::compensateOverflow(std::vector<Step>& path, int level,
                               const std::vector<int>& keys, const std::vector<int>& addrs,
                               const std::vector<int>& children) {
    Step& step = path[level];
    Step& parentStep = path[level - 1];
    Node& parent = parentStep.node;
    int idx = parentStep.pos;

    if (idx > 0) {
        int leftNo = parent.getChild(idx - 1);
        Node left = pager.readNode(leftNo);
        if (!left.isFull()) {
            std::vector<int> k, a, c;
            gather(left, k, a, c);
            k.push_back(parent.getKey(idx - 1));
            a.push_back(parent.getAddr(idx - 1));
            k.insert(k.end(), keys.begin(), keys.end());
            a.insert(a.end(), addrs.begin(), addrs.end());
            c.insert(c.end(), children.begin(), children.end());
            Node right;
            redistribute(left, right, parent, idx - 1, k, a, c);
            pager.writeNode(leftNo, left);
            pager.writeNode(step.pageNo, right);
            pager.writeNode(parentStep.pageNo, parent);
            return true;
        }
    }

    if (idx < parent.keyCount()) {
        int rightNo = parent.getChild(idx + 1);
        Node right = pager.readNode(rightNo);
        if (!right.isFull()) {
            std::vector<int> k = keys, a = addrs, c = children;
            k.push_back(parent.getKey(idx));
            a.push_back(parent.getAddr(idx));
            gather(right, k, a, c);
            Node left;
            redistribute(left, right, parent, idx, k, a, c);
            pager.writeNode(step.pageNo, left);
            pager.writeNode(rightNo, right);
            pager.writeNode(parentStep.pageNo, parent);
            return true;
        }
    }

    return false;
}

bool Btree::remove(int key) {
    std::vector<Step> path;
    if (!descend(key, path)) {
        return false;
    }
    int level = static_cast<int>(path.size()) - 1;
    int addr = path[level].node.getAddr(path[level].pos);
    data.remove(addr);

    if (path[level].node.isLeaf()) {
        path[level].node.removeAt(path[level].pos);
        path[level].dirty = true;
    } else {
        int internalLevel = level;
        int keyIdx = path[internalLevel].pos;
        path[internalLevel].pos = keyIdx + 1;
        int current = path[internalLevel].node.getChild(keyIdx + 1);
        while (true) {
            Node node = pager.readNode(current);
            path.push_back(Step{current, node, 0, false});
            if (node.isLeaf()) {
                break;
            }
            current = node.getChild(0);
        }
        level = static_cast<int>(path.size()) - 1;
        path[internalLevel].node.setEntry(keyIdx, path[level].node.getKey(0), path[level].node.getAddr(0));
        path[internalLevel].dirty = true;
        path[level].node.removeAt(0);
        path[level].dirty = true;
    }

    fixUnderflow(path, level);

    for (Step& step : path) {
        if (step.dirty) {
            pager.writeNode(step.pageNo, step.node);
            step.dirty = false;
        }
    }
    return true;
}

void Btree::fixUnderflow(std::vector<Step>& path, int level) {
    Step& step = path[level];
    Node& node = step.node;

    if (level == 0) {
        if (node.keyCount() == 0) {
            int newRoot = node.isLeaf() ? NO_PAGE : node.getChild(0);
            pager.freePage(step.pageNo);
            step.dirty = false;
            pager.setRoot(newRoot);
        }
        return;
    }

    if (node.keyCount() >= D) {
        return;
    }

    Step& parentStep = path[level - 1];
    Node& parent = parentStep.node;
    int idx = parentStep.pos;

    Node left, right;
    int leftNo = NO_PAGE, rightNo = NO_PAGE;
    bool haveLeft = false;

    if (idx > 0) {
        leftNo = parent.getChild(idx - 1);
        left = pager.readNode(leftNo);
        haveLeft = true;
        if (left.keyCount() > D) {
            std::vector<int> k, a, c;
            gather(left, k, a, c);
            k.push_back(parent.getKey(idx - 1));
            a.push_back(parent.getAddr(idx - 1));
            gather(node, k, a, c);
            redistribute(left, node, parent, idx - 1, k, a, c);
            pager.writeNode(leftNo, left);
            step.dirty = true;
            parentStep.dirty = true;
            return;
        }
    }

    if (idx < parent.keyCount()) {
        rightNo = parent.getChild(idx + 1);
        right = pager.readNode(rightNo);
        if (right.keyCount() > D) {
            std::vector<int> k, a, c;
            gather(node, k, a, c);
            k.push_back(parent.getKey(idx));
            a.push_back(parent.getAddr(idx));
            gather(right, k, a, c);
            redistribute(node, right, parent, idx, k, a, c);
            pager.writeNode(rightNo, right);
            step.dirty = true;
            parentStep.dirty = true;
            return;
        }
    }

    std::vector<int> k, a, c;
    if (haveLeft) {
        gather(left, k, a, c);
        k.push_back(parent.getKey(idx - 1));
        a.push_back(parent.getAddr(idx - 1));
        gather(node, k, a, c);
        fillNode(left, k, a, c, 0, static_cast<int>(k.size()));
        pager.writeNode(leftNo, left);
        pager.freePage(step.pageNo);
        step.dirty = false;
        parent.removeAt(idx - 1);
    } else {
        gather(node, k, a, c);
        k.push_back(parent.getKey(idx));
        a.push_back(parent.getAddr(idx));
        gather(right, k, a, c);
        fillNode(node, k, a, c, 0, static_cast<int>(k.size()));
        step.dirty = true;
        pager.freePage(rightNo);
        parent.removeAt(idx);
    }
    parentStep.dirty = true;
    fixUnderflow(path, level - 1);
}

void Btree::printTree() {
    int root = pager.getRoot();
    if (root == NO_PAGE) {
        std::cout << "(drzewo puste)\n";
        return;
    }
    printSubtree(root, 0);
}

void Btree::printFiles() {
    pager.printAll();
    data.printAll();
}

void Btree::printSubtree(int pageNo, int level) {
    Node node = pager.readNode(pageNo);
    std::cout << std::string(level * 4, ' ') << "[strona " << pageNo << "]";
    for (int i = 0; i < node.keyCount(); ++i) {
        std::cout << " " << node.getKey(i);
    }
    std::cout << "\n";
    if (!node.isLeaf()) {
        for (int i = 0; i <= node.keyCount(); ++i) {
            printSubtree(node.getChild(i), level + 1);
        }
    }
}

void Btree::printInOrder() {
    int root = pager.getRoot();
    if (root == NO_PAGE) {
        std::cout << "(drzewo puste)\n";
        return;
    }
    inorderSubtree(root);
}

void Btree::inorderSubtree(int pageNo) {
    Node node = pager.readNode(pageNo);
    for (int i = 0; i < node.keyCount(); ++i) {
        if (!node.isLeaf()) {
            inorderSubtree(node.getChild(i));
        }
        data.read(node.getAddr(i)).print();
    }
    if (!node.isLeaf()) {
        inorderSubtree(node.getChild(node.keyCount()));
    }
}

