CXX      := g++
D        ?= 2
CXXFLAGS := -std=c++17 -Wall -Wextra -O2 -DBTREE_D=$(D)

MODULES  := Btree DataFile Experiment Node Pager Record
INCLUDES := $(addprefix -I,$(MODULES))

SRCS     := main.cpp $(foreach m,$(MODULES),$(m)/$(m).cpp)
OBJS     := $(SRCS:%.cpp=build/%.o)
DEPS     := $(OBJS:.o=.d)

TARGET    := btree
GENERATOR := generuj
GEN_SRC   := generate_file/generate.cpp

.PHONY: all run generator data report clean

all: $(TARGET)

$(TARGET): $(OBJS)
	$(CXX) $(OBJS) -o $@

build/%.o: %.cpp
	@mkdir -p $(dir $@)
	$(CXX) $(CXXFLAGS) $(INCLUDES) -MMD -MP -c $< -o $@

run: $(TARGET)
	./$(TARGET)

$(GENERATOR): $(GEN_SRC)
	$(CXX) $(CXXFLAGS) $< -o $@

generator: $(GENERATOR)

data: $(GENERATOR)
	@mkdir -p dane
	./$(GENERATOR)

report:
	python3 generuj_sprawozdanie.py

clean:
	rm -rf build $(TARGET) $(GENERATOR) index.bin data.bin

-include $(DEPS)