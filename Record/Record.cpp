#include "Record.h"

#include <iostream>

Record::Record() : key(0), x(0.0), y(0.0) {}

Record::Record(int key, double x, double y) : key(key), x(x), y(y) {}

int Record::getKey() const { return key; }

double Record::getX() const { return x; }

double Record::getY() const { return y; }

void Record::setCoordinates(double newX, double newY) {
    x = newX;
    y = newY;
}

void Record::print() const {
    std::cout << "klucz=" << key << "  x=" << x << "  y=" << y << "\n";
}