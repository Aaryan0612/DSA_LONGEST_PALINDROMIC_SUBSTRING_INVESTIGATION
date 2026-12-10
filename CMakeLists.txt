cmake_minimum_required(VERSION 3.16)
project(LongestPalindromicSubstring VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(lps_core STATIC
    src/palindrome_algorithms.cpp
)
target_include_directories(lps_core PUBLIC
    "${CMAKE_CURRENT_SOURCE_DIR}/src"
)
target_compile_options(lps_core PRIVATE
    -Wall
    -Wextra
    -Wpedantic
    -Werror
)

add_executable(lps
    src/main.cpp
)
target_link_libraries(lps PRIVATE lps_core)
target_compile_options(lps PRIVATE
    -Wall
    -Wextra
    -Wpedantic
    -Werror
)

if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_main.cpp")
    enable_testing()
    add_executable(lps_tests
        tests/test_main.cpp
    )
    target_link_libraries(lps_tests PRIVATE lps_core)
    target_compile_options(lps_tests PRIVATE
        -Wall
        -Wextra
        -Wpedantic
        -Werror
    )
    add_test(NAME palindrome_tests COMMAND lps_tests)
endif()

if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/benchmarks/benchmark.cpp")
    add_executable(lps_benchmark
        benchmarks/benchmark.cpp
    )
    target_link_libraries(lps_benchmark PRIVATE lps_core)
    target_compile_options(lps_benchmark PRIVATE
        -Wall
        -Wextra
        -Wpedantic
        -Werror
    )
endif()
