@echo off
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvarsall.bat" x64 >nul || exit /b 1
cd /d "%~dp0"
rem build.bat      : release version.dll (build\release)
rem build.bat test : test build with the input/screenshot harness (build\test); never distribute
set O=build\release
set DEF=
if "%1"=="test" (
  set O=build\test
  set DEF=/DGFJP_TEST
)
if not exist %O% mkdir %O%
rc /nologo /fo %O%\gfjp.res gfjp.rc || exit /b 1
cl /nologo /O2 /W3 /D_CRT_SECURE_NO_WARNINGS /utf-8 /LD /MT %DEF% /Fo%O%\ gfjp.c data.c exestr.c %O%\gfjp.res /link /DEF:version.def /OUT:%O%\version.dll /IMPLIB:%O%\version.lib || exit /b 1
echo BUILD OK %O%\version.dll
