cmake_minimum_required(VERSION 3.16)

project(w2s_examples LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(w2s src/w2s.cpp)
target_include_directories(w2s PUBLIC include)

add_executable(test_w2s tests/test_w2s.cpp)
target_link_libraries(test_w2s PRIVATE w2s)

if(MSVC)
    target_compile_options(w2s PRIVATE /W4)
    target_compile_options(test_w2s PRIVATE /W4)
else()
    target_compile_options(w2s PRIVATE -Wall -Wextra -Wpedantic)
    target_compile_options(test_w2s PRIVATE -Wall -Wextra -Wpedantic)
endif()

enable_testing()
add_test(NAME w2s COMMAND test_w2s)
