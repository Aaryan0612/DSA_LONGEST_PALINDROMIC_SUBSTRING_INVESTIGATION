ifeq ($(origin CXX),default)
CXX := clang++
endif
CXXFLAGS ?= -std=c++17 -Wall -Wextra -Wpedantic -Werror -O2
INCLUDES := -Isrc
ASAN_FLAGS := -std=c++17 -Wall -Wextra -Wpedantic -Werror -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer

BUILD_DIR := build
TARGET := $(BUILD_DIR)/lps
CORE_SRC := src/palindrome_algorithms.cpp
CORE_OBJ := $(BUILD_DIR)/palindrome_algorithms.o
MAIN_SRC := src/main.cpp
MAIN_OBJ := $(BUILD_DIR)/main.o
TEST_SRC := tests/test_main.cpp
TEST_BIN := $(BUILD_DIR)/test_main
TEST_ASAN_BIN := $(BUILD_DIR)/test_main_asan
BENCH_SRC := benchmarks/benchmark.cpp
BENCH_BIN := $(BUILD_DIR)/benchmark

.PHONY: all test test-asan benchmark clean

all: $(TARGET)

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

$(CORE_OBJ): $(CORE_SRC) src/palindrome_algorithms.hpp | $(BUILD_DIR)
	$(CXX) $(CXXFLAGS) $(INCLUDES) -c $< -o $@

$(MAIN_OBJ): $(MAIN_SRC) src/palindrome_algorithms.hpp | $(BUILD_DIR)
	$(CXX) $(CXXFLAGS) $(INCLUDES) -c $< -o $@

$(TARGET): $(CORE_OBJ) $(MAIN_OBJ)
	$(CXX) $(CXXFLAGS) $^ -o $@

test: $(CORE_OBJ)
	@if [ ! -f "$(TEST_SRC)" ]; then \
		echo "Error: $(TEST_SRC) not found." >&2; \
		exit 1; \
	fi
	$(CXX) $(CXXFLAGS) $(INCLUDES) $(TEST_SRC) $(CORE_OBJ) -o $(TEST_BIN)
	./$(TEST_BIN)

test-asan:
	@if [ ! -f "$(TEST_SRC)" ]; then \
		echo "Error: $(TEST_SRC) not found." >&2; \
		exit 1; \
	fi
	mkdir -p $(BUILD_DIR)
	$(CXX) $(ASAN_FLAGS) $(INCLUDES) $(TEST_SRC) $(CORE_SRC) -o $(TEST_ASAN_BIN)
	./$(TEST_ASAN_BIN)

benchmark: $(CORE_OBJ)
	@if [ ! -f "$(BENCH_SRC)" ]; then \
		echo "Error: $(BENCH_SRC) not found." >&2; \
		exit 1; \
	fi
	$(CXX) $(CXXFLAGS) $(INCLUDES) $(BENCH_SRC) $(CORE_OBJ) -o $(BENCH_BIN)

clean:
	rm -rf $(BUILD_DIR)
