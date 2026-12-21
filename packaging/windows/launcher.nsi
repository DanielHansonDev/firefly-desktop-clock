Unicode true
RequestExecutionLevel user
SilentInstall silent
AutoCloseWindow true
Name "Desktop Clock Preview"
OutFile "payload\Desktop Clock.exe"
Icon "clock.ico"
Section
  SetOutPath "$EXEDIR\runtime"
  ClearErrors
  Exec '"$EXEDIR\runtime\pythonw.exe" -B "$EXEDIR\runtime\launch.py"'
  IfErrors 0 +3
    MessageBox MB_ICONSTOP "The clock could not start. Extract the entire package or reinstall it."
    SetErrorLevel 1
SectionEnd
