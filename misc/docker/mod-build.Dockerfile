# etlegacy8200, based on ET: Legacy
# Copyright (C) 2026 etlegacy8200 contributors
# Licensed under the GNU GPL v3 or later, see COPYING.txt.
#
# Mod release build environment: the ET: Legacy Linux build image (AlmaLinux 8,
# GCC toolset 15, 32 and 64 bit, glibc 2.28) plus MinGW-w64 for the Windows
# DLLs. Built and used by misc/build-mod-release.sh, which passes BASE_IMAGE
# (etlegacy/lnx-build:<hash of build.Dockerfile>, see misc/docker-ci.sh).

ARG BASE_IMAGE
FROM ${BASE_IMAGE}

# The winpthreads static libs are needed to link the DLLs with -static: this
# MinGW's libstdc++ depends on winpthread, and a libwinpthread-1.dll dependency
# would make qagame (C++ Omni-bot bridge) unloadable on Windows.
RUN dnf -y install epel-release && \
    dnf -y install \
      mingw64-gcc mingw64-gcc-c++ mingw64-winpthreads-static \
      mingw32-gcc mingw32-gcc-c++ mingw32-winpthreads-static \
      && dnf clean all

# Smoke-test the cross compilers, including a fully static C++ DLL (like qagame).
RUN printf 'int f(void){return 0;}\n' >/tmp/check.cpp && \
    x86_64-w64-mingw32-g++ -shared -static /tmp/check.cpp -o /tmp/check64.dll && \
    i686-w64-mingw32-g++ -shared -static /tmp/check.cpp -o /tmp/check32.dll && \
    file /tmp/check64.dll /tmp/check32.dll && \
    ! x86_64-w64-mingw32-objdump -p /tmp/check64.dll | grep -qi winpthread && \
    rm -f /tmp/check.cpp /tmp/check64.dll /tmp/check32.dll && \
    x86_64-w64-mingw32-gcc --version
