Set fso = CreateObject("Scripting.FileSystemObject")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = dir

venvPy = dir & "\.venv\Scripts\pythonw.exe"
If fso.FileExists(venvPy) Then
    WshShell.Run """" & venvPy & """ """ & dir & "\app.py""", 0, False
Else
    WshShell.Run "pythonw """ & dir & "\app.py""", 0, False
End If
