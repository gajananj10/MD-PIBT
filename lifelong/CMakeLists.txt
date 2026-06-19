set(CMAKE_C_COMPILER "gcc")
set(CMAKE_CXX_COMPILER "g++")

cmake_minimum_required(VERSION 3.4)
project(mdpibt)

set(CMAKE_CXX_STANDARD 11)

if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE "RELEASE")
endif()

include_directories("inc")

# Get source files excluding specific ones
file(GLOB SOURCES "src/*.cpp")

# Find Boost components
find_package(Threads REQUIRED)
find_package(Boost 1.67.0 REQUIRED COMPONENTS program_options system filesystem)
include_directories(${Boost_INCLUDE_DIRS})
find_package(spdlog REQUIRED)

# Main executable
add_executable(mdpibt ${SOURCES})
target_link_libraries(mdpibt PRIVATE ${Boost_LIBRARIES} spdlog::spdlog)