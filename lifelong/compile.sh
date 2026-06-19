#!/bin/bash

DEBUG=$1

if [ "$DEBUG" = "debug" ]; then
    echo "Compiling in Debug mode..."
    CMAKE_BUILD_TYPE="Debug"
else
    echo "Compiling in Release mode..."
    CMAKE_BUILD_TYPE="Release"
fi

mkdir build

cd build
cmake ../ -DCMAKE_BUILD_TYPE=$CMAKE_BUILD_TYPE
cpuCores=`cat /proc/cpuinfo | grep "cpu cores" | uniq | awk '{print $NF}'`
make -j $cpuCores