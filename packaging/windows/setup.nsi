Unicode true
RequestExecutionLevel user
!include "MUI2.nsh"
!include "x64.nsh"
!include "LogicLib.nsh"
Name "Sift 0.9.7 Preview"
!ifdef SIFT_TEST_DIR
OutFile "${SIFT_TEST_DIR}\sandbox.exe"
!else
OutFile "..\..\artifacts\Sift-0.9.7-Setup.exe"
!endif
InstallDir "$LOCALAPPDATA\Programs\Sift"
SetCompressor zlib
BrandingText "Sift • Less noise. Better discoveries."
!define SRC "..\..\artifacts\v097\dist\Sift"
!define APPKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\Sift"
!define EDGEHOST "Software\Microsoft\Edge\NativeMessagingHosts\app.sift.engine"
!define CHROMEHOST "Software\Google\Chrome\NativeMessagingHosts\app.sift.engine"
!define RUNKEY "Software\Microsoft\Windows\CurrentVersion\Run"
!include "nsDialogs.nsh"
!include "WinMessages.nsh"
AutoCloseWindow true
Var CopyOption
Var StartChoice
Var CopyOnInstall
Page custom SetupPage SaveSetup
!insertmacro MUI_PAGE_INSTFILES
!ifndef SIFT_TEST_DIR
Page custom GuidePage
!endif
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
 WriteRegStr HKCU "${EDGEHOST}" "" "$INSTDIR\native.json"
 WriteRegStr HKCU "${CHROMEHOST}" "" "$INSTDIR\native.json"
 CreateShortcut "$SMPROGRAMS\Sift.lnk" "$INSTDIR\Sift.exe"
 CreateShortcut "$SMPROGRAMS\Sift Setup.lnk" "$INSTDIR\Setup.html"
 WriteRegStr HKCU "${APPKEY}" "DisplayName" "Sift Preview"
 WriteRegStr HKCU "${APPKEY}" "DisplayVersion" "0.9.7"
 WriteRegStr HKCU "${APPKEY}" "DisplayIcon" "$INSTDIR\Sift.exe"
 WriteRegStr HKCU "${APPKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
 ReadRegStr $0 HKCU "${RUNKEY}" "Sift"
 StrCmp $0 '"$INSTDIR\Sift.exe"' +2
 StrCmp $0 '"$INSTDIR\Sift.exe" --auto' 0 +2
 DeleteRegValue HKCU "${RUNKEY}" "Sift"
!endif
SectionEnd
!ifndef SIFT_TEST_DIR
Section "Start Sift when I sign in" Startup
 WriteRegStr HKCU "${RUNKEY}" "Sift" '"$INSTDIR\Sift.exe" --auto'
SectionEnd
!endif
Function SetupPage
 !insertmacro MUI_HEADER_TEXT "Install Sift" "Chrome and Edge  •  Windows 64-bit"
 nsDialogs::Create 1018
 Pop $0
 ${If} $0 == error
   Abort
 ${EndIf}
 ${NSD_CreateLabel} 0 0 100% 30u "Sift installs the extension files and a local app for this Windows account. Finish adding the extension in your browser after installation."
 Pop $0
 ${NSD_CreateCheckbox} 0 38u 100% 15u "Copy the extension folder path to my clipboard"
 Pop $CopyOption
 ${NSD_Check} $CopyOption
 ${NSD_CreateCheckbox} 0 59u 100% 15u "Start Sift when I sign in"
 Pop $StartChoice
!ifndef SIFT_TEST_DIR
 ${If} ${SectionIsSelected} ${Startup}
   ${NSD_Check} $StartChoice
 ${EndIf}
!endif
 ${NSD_CreateLabel} 0 86u 100% 24u "You can leave sign-in off. Sift starts on demand when you open the extension or rate a video."
 Pop $0
 ${NSD_CreateLabel} 0 119u 100% 20u "Already installed? Close Sift before updating. Your profile stays in place."
 Pop $0
 nsDialogs::Show
FunctionEnd

Function SaveSetup
 ${NSD_GetState} $CopyOption $CopyOnInstall
!ifndef SIFT_TEST_DIR
 ${NSD_GetState} $StartChoice $0
 ${If} $0 == ${BST_CHECKED}
   !insertmacro SelectSection ${Startup}
 ${Else}
   !insertmacro UnselectSection ${Startup}
 ${EndIf}
!endif
FunctionEnd

!ifndef SIFT_TEST_DIR
Function CopyFolderPath
   ; A private edit control uses standard Unicode copy. No clipboard reads.
   StrCpy $1 "$INSTDIR\extension"
   System::Call 'user32::CreateWindowExW(i 0, w "EDIT", w r1, i 0x80000000, i 0, i 0, i 0, i 0, p 0, p 0, p 0, p 0) p.r0'
   ${If} $0 != 0
     SendMessage $0 ${EM_SETSEL} 0 -1
     SendMessage $0 ${WM_COPY} 0 0
     System::Call 'user32::DestroyWindow(p r0)'
   ${EndIf}
FunctionEnd

Function CopyAgain
 Pop $0
 Call CopyFolderPath
FunctionEnd

Function GuidePage
 !insertmacro MUI_HEADER_TEXT "Finish setup in your browser" "Sift is installed. Add the extension to Chrome or Edge."
 nsDialogs::Create 1018
 Pop $0
 ${If} $0 == error
   MessageBox MB_OK "Open Sift Setup from the Start menu for instructions."
   Abort
 ${EndIf}
 ${NSD_CreateLabel} 0 0 100% 21u "1. Open the browser menu and choose Extensions > Manage extensions."
 Pop $0
 ${NSD_CreateLabel} 0 23u 100% 14u "2. Turn on Developer mode and choose Load unpacked."
 Pop $0
 ${NSD_CreateLabel} 0 41u 100% 14u "3. Paste this path in the Folder box and choose Select Folder."
 Pop $0
 ${NSD_CreateText} 0 58u 73% 15u "$INSTDIR\extension"
 Pop $0
 SendMessage $0 ${EM_SETREADONLY} 1 0
 ${NSD_CreateButton} 75% 57u 25% 17u "Copy path"
 Pop $0
 ${NSD_OnClick} $0 CopyAgain
 ${NSD_CreateLabel} 0 82u 100% 17u "4. Open Sift from the Extensions menu. Pin it for easy access."
 Pop $0
 ${NSD_CreateLabel} 0 105u 100% 15u "Already added Sift? Reload it and refresh your YouTube tabs."
 Pop $0
 ${NSD_CreateLabel} 0 124u 100% 14u "To see these steps again, open Sift Setup from the Start menu."
 Pop $0
 ${If} $CopyOnInstall == ${BST_CHECKED}
   Call CopyFolderPath
 ${EndIf}
 nsDialogs::Show
FunctionEnd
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
 StrCmp $0 '"$INSTDIR\Sift.exe" --auto' done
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
 StrCmp $0 '"$INSTDIR\Sift.exe"' +2
 StrCmp $0 '"$INSTDIR\Sift.exe" --auto' 0 +2
 DeleteRegValue HKCU "${RUNKEY}" "Sift"
 DeleteRegKey HKCU "${APPKEY}"
 ReadRegStr $0 HKCU "${EDGEHOST}" ""
 StrCmp $0 "$INSTDIR\native.json" 0 +2
 DeleteRegKey HKCU "${EDGEHOST}"
 ReadRegStr $0 HKCU "${CHROMEHOST}" ""
 StrCmp $0 "$INSTDIR\native.json" 0 +2
 DeleteRegKey HKCU "${CHROMEHOST}"
 Delete "$SMPROGRAMS\Sift.lnk"
 Delete "$SMPROGRAMS\Sift Setup.lnk"
!endif
 !include "..\..\artifacts\v097\uninstall-files.nsh"
 Delete "$INSTDIR\Uninstall.exe"
 RMDir "$INSTDIR"
SectionEnd
