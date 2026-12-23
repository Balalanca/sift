Unicode true
RequestExecutionLevel user
!include "MUI2.nsh"
!include "x64.nsh"
!include "LogicLib.nsh"
Name "Sift 0.5.2 Preview"
!ifdef SIFT_TEST_DIR
OutFile "${SIFT_TEST_DIR}\sandbox.exe"
!else
OutFile "..\..\artifacts\Sift-0.5.2-Setup.exe"
!endif
InstallDir "$LOCALAPPDATA\Programs\Sift"
SetCompressor zlib
BrandingText "Sift • Less noise. Better discoveries."
!define SRC "..\..\artifacts\v052\dist\Sift"
!define APPKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\Sift"
!define RUNKEY "Software\Microsoft\Windows\CurrentVersion\Run"
!define MUI_WELCOMEPAGE_TEXT "Install Sift for this Windows user. Close any running Sift window first.$\r$\n$\r$\nAfter setup, open Extensions in Chrome or Edge, enable Developer mode, select Load unpacked and choose the extension folder shown by Sift."
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\Sift.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Start Sift"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Section "Sift and unpacked extension" Core
 SectionIn RO
 SetShellVarContext current
 SetOutPath "$INSTDIR"
 File /r "${SRC}\*"
 WriteUninstaller "$INSTDIR\Uninstall.exe"
!ifndef SIFT_TEST_DIR
 CreateShortcut "$SMPROGRAMS\Sift.lnk" "$INSTDIR\Sift.exe"
 WriteRegStr HKCU "${APPKEY}" "DisplayName" "Sift Preview"
 WriteRegStr HKCU "${APPKEY}" "DisplayVersion" "0.5.2"
 WriteRegStr HKCU "${APPKEY}" "DisplayIcon" "$INSTDIR\Sift.exe"
 WriteRegStr HKCU "${APPKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
 ReadRegStr $0 HKCU "${RUNKEY}" "Sift"
 StrCmp $0 '"$INSTDIR\Sift.exe"' 0 +2
 DeleteRegValue HKCU "${RUNKEY}" "Sift"
!endif
SectionEnd
!ifndef SIFT_TEST_DIR
Section "Start Sift when I sign in" Startup
 WriteRegStr HKCU "${RUNKEY}" "Sift" '"$INSTDIR\Sift.exe"'
SectionEnd
!endif
Function .onInit
 ${IfNot} ${RunningX64}
  MessageBox MB_OK "Sift requires 64-bit Windows."
  Abort
 ${EndIf}
!ifdef SIFT_TEST_DIR
 StrCpy $INSTDIR "${SIFT_TEST_DIR}\payload"
!else
 StrCpy $INSTDIR "$LOCALAPPDATA\Programs\Sift"
 IfFileExists "$INSTDIR\Sift.exe" 0 done
 ReadRegStr $0 HKCU "${RUNKEY}" "Sift"
 StrCmp $0 '"$INSTDIR\Sift.exe"' done
 !insertmacro UnselectSection ${Startup}
 done:
!endif
FunctionEnd

Section "Uninstall"
 SetShellVarContext current
!ifdef SIFT_TEST_DIR
 StrCmp $INSTDIR "${SIFT_TEST_DIR}\payload" +2
 Abort
!else
 StrCmp $INSTDIR "$LOCALAPPDATA\Programs\Sift" +2
 Abort
 ReadRegStr $0 HKCU "${RUNKEY}" "Sift"
 StrCmp $0 '"$INSTDIR\Sift.exe"' 0 +2
 DeleteRegValue HKCU "${RUNKEY}" "Sift"
 DeleteRegKey HKCU "${APPKEY}"
 Delete "$SMPROGRAMS\Sift.lnk"
!endif
 !include "..\..\artifacts\v052\uninstall-files.nsh"
 Delete "$INSTDIR\Uninstall.exe"
 RMDir "$INSTDIR"
SectionEnd
