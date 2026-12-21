Unicode true
RequestExecutionLevel user
SilentInstall silent
AutoCloseWindow true
Name "Firefly Desktop Clock"
OutFile "payload\Desktop Clock.exe"
Icon "clock.ico"
Section
  IfFileExists "$WINDIR\Sysnative\msvcp140.dll" +4
    MessageBox MB_ICONSTOP "Install the Microsoft Visual C++ x64 Redistributable first. See the Windows guide for the Microsoft download link." /SD IDOK
    SetErrorLevel 3
    Abort
  SetOutPath "$EXEDIR\runtime"
  ClearErrors
  Exec '"$EXEDIR\runtime\pythonw.exe" -B "$EXEDIR\runtime\launch.py"'
  IfErrors 0 +3
    MessageBox MB_ICONSTOP "The clock could not start. Extract the entire package or reinstall it."
    SetErrorLevel 1
SectionEnd
