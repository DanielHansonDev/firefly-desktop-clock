Unicode true
RequestExecutionLevel user
!include MUI2.nsh
!include LogicLib.nsh
!include Sections.nsh
!include x64.nsh
!include Win\COM.nsh
!include remove.nsh
!define TITLE "Firefly Desktop Clock"
!define ARP "Software\Microsoft\Windows\CurrentVersion\Uninstall\desktop-clock-dev"
!define RUN "Software\Microsoft\Windows\CurrentVersion\Run"
!define EXE "$INSTDIR\Clock\Desktop Clock.exe"
Name "${TITLE}"
OutFile "ClockWizard.exe"
InstallDir "$LOCALAPPDATA\Programs\DesktopClockPreview"
SetCompressor /FINAL zlib
ShowInstDetails nevershow
!define MUI_ICON "clock.ico"
!define MUI_UNICON "clock.ico"
!define MUI_WELCOMEPAGE_TITLE "Install Firefly Desktop Clock"
!define MUI_WELCOMEPAGE_TEXT "Version ${VERSION} for your Windows account.$\r$\n$\r$\nQuit the clock from its tray menu before continuing. Your saved themes and schedule will be kept."
!insertmacro MUI_PAGE_WELCOME
!define MUI_COMPONENTSPAGE_NODESC
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "${EXE}"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

!macro Guard
  SetShellVarContext current
  SetRegView 64
  System::Call 'kernel32::CreateMutexW(p 0, i 0, w "Local\DesktopClockPreviewFiles") p.r0 ?e'
  Pop $1
  ${If} $0 == 0
  ${OrIf} $1 == 183
    MessageBox MB_ICONSTOP "Quit Firefly Desktop Clock from the tray and close other setup windows, then try again." /SD IDOK
    SetErrorLevel 10
    Abort
  ${EndIf}
!macroend

 ; Migrate only shortcuts that resolve to our installed launcher.
!macro CheckLink file
  StrCpy $4 ""
  !insertmacro ComHlpr_CreateInProcInstance ${CLSID_ShellLink} ${IID_IShellLink} r0 ""
  ${If} $0 P<> 0
    ${IUnknown::QueryInterface} $0 '("${IID_IPersistFile}",.r1)'
    ${If} $1 P<> 0
      ${IPersistFile::Load} $1 '("${file}",0).r2'
      ${If} $2 = 0
        ${IShellLink::GetPath} $0 '(.r3,${NSIS_MAX_STRLEN},0,4).r2'
        ${If} $2 = 0
          StrCpy $4 $3
        ${EndIf}
      ${EndIf}
      ${IUnknown::Release} $1 ""
    ${EndIf}
    ${IUnknown::Release} $0 ""
  ${EndIf}
!macroend

Var OldMenu
Var OldDesktop

Section "Clock and Start menu shortcut" core
  SectionIn RO
  SetOutPath "$INSTDIR\Staging"
  ClearErrors
  File /r "payload\*"
  IfErrors failed
  SetOutPath "$INSTDIR"
  IfFileExists "$INSTDIR\Clock\installed.flag" 0 fresh
  Rename "$INSTDIR\Clock" "$INSTDIR\Previous"
  IfErrors failed
  fresh:
  Rename "$INSTDIR\Staging" "$INSTDIR\Clock"
  IfErrors rollback
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  ClearErrors
  CreateShortcut "$SMPROGRAMS\${TITLE}.lnk" "${EXE}"
  ${IfNot} ${Errors}
  ${AndIf} $OldMenu == "${EXE}"
    Delete "$SMPROGRAMS\Desktop Clock Preview.lnk"
  ${EndIf}
  WriteRegStr HKCU "${ARP}" "DisplayName" "${TITLE}"
  WriteRegStr HKCU "${ARP}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${ARP}" "DisplayIcon" "${EXE}"
  WriteRegStr HKCU "${ARP}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${ARP}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${ARP}" "NoModify" 1
  WriteRegDWORD HKCU "${ARP}" "NoRepair" 1
  !insertmacro RemovePayload "Previous"
  Goto complete
  rollback:
  Rename "$INSTDIR\Previous" "$INSTDIR\Clock"
  failed:
  !insertmacro RemovePayload "Staging"
  SetErrorLevel 2
  Abort "Installation failed. Check disk space and close the clock."
  complete:
SectionEnd

Section /o "Desktop shortcut" desktop
  ClearErrors
  CreateShortcut "$DESKTOP\${TITLE}.lnk" "${EXE}"
  ${IfNot} ${Errors}
  ${AndIf} $OldDesktop == "${EXE}"
    Delete "$DESKTOP\Desktop Clock Preview.lnk"
  ${EndIf}
SectionEnd

Section /o "Launch at login" login
  WriteRegStr HKCU "${RUN}" "desktop-clock-dev" '"${EXE}"'
SectionEnd

Section -Cleanup
  ${IfNot} ${SectionIsSelected} ${desktop}
    Delete "$DESKTOP\${TITLE}.lnk"
  ${EndIf}
  ${IfNot} ${SectionIsSelected} ${login}
    ReadRegStr $0 HKCU "${RUN}" "desktop-clock-dev"
    StrCmp $0 '"${EXE}"' 0 +2
      DeleteRegValue HKCU "${RUN}" "desktop-clock-dev"
  ${EndIf}
SectionEnd

Function .onInit
  ${IfNot} ${IsNativeAMD64}
    MessageBox MB_ICONSTOP "Firefly requires 64-bit x86 Windows." /SD IDOK
    Abort
  ${EndIf}
  IfFileExists "$WINDIR\Sysnative\msvcp140.dll" +4
    MessageBox MB_ICONSTOP "Install the Microsoft Visual C++ x64 Redistributable first. See the Windows guide for the Microsoft download link." /SD IDOK
    SetErrorLevel 3
    Abort
  !insertmacro Guard
  IfFileExists "$INSTDIR\Previous" conflict
  IfFileExists "$INSTDIR\Staging" conflict
  IfFileExists "$INSTDIR\Clock\installed.flag" owned
  IfFileExists "$INSTDIR\Clock" conflict
  IfFileExists "$INSTDIR\Uninstall.exe" conflict
  IfFileExists "$SMPROGRAMS\${TITLE}.lnk" conflict
  IfFileExists "$DESKTOP\${TITLE}.lnk" conflict
  Goto owned
  conflict:
    MessageBox MB_ICONSTOP "An unexpected folder or shortcut already exists. Setup will not overwrite it." /SD IDOK
    Abort
  owned:
  ${If} ${FileExists} "$INSTDIR\Clock\installed.flag"
    ${If} ${FileExists} "$SMPROGRAMS\${TITLE}.lnk"
      !insertmacro CheckLink "$SMPROGRAMS\${TITLE}.lnk"
      StrCmp $4 "${EXE}" +2
        Goto conflict
    ${EndIf}
    ${If} ${FileExists} "$DESKTOP\${TITLE}.lnk"
      !insertmacro CheckLink "$DESKTOP\${TITLE}.lnk"
      StrCmp $4 "${EXE}" +2
        Goto conflict
    ${EndIf}
    !insertmacro CheckLink "$SMPROGRAMS\Desktop Clock Preview.lnk"
    StrCpy $OldMenu $4
    !insertmacro CheckLink "$DESKTOP\Desktop Clock Preview.lnk"
    StrCpy $OldDesktop $4
    ${If} $OldDesktop == "${EXE}"
      !insertmacro SelectSection ${desktop}
    ${EndIf}
  ${EndIf}
  ${If} ${FileExists} "$DESKTOP\${TITLE}.lnk"
    !insertmacro SelectSection ${desktop}
  ${EndIf}
  ReadRegStr $0 HKCU "${RUN}" "desktop-clock-dev"
  ${If} $0 == '"${EXE}"'
    !insertmacro SelectSection ${login}
  ${ElseIf} $0 != ""
    SectionSetFlags ${login} ${SF_RO}
  ${EndIf}
FunctionEnd

Function un.onInit
  !insertmacro Guard
  IfFileExists "$INSTDIR\Clock\installed.flag" +2
    Abort
FunctionEnd

Section "Uninstall"
  ReadRegStr $0 HKCU "${RUN}" "desktop-clock-dev"
  StrCmp $0 '"${EXE}"' 0 +2
    DeleteRegValue HKCU "${RUN}" "desktop-clock-dev"
  DeleteRegKey HKCU "${ARP}"
  Delete "$SMPROGRAMS\${TITLE}.lnk"
  Delete "$DESKTOP\${TITLE}.lnk"
  !insertmacro RemovePayload "Clock"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
