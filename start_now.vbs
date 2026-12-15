' Telegram Most for Windows - Silent Instant Launch
' Launches TelegramMost immediately to system tray.

Set objFSO = CreateObject("Scripting.FileSystemObject")
Set objShell = CreateObject("WScript.Shell")

strScriptDir = objFSO.GetParentFolderName(WScript.ScriptFullName)
strExe = objFSO.BuildPath(strScriptDir, "TelegramMost.exe")

If objFSO.FileExists(strExe) Then
    objShell.CurrentDirectory = strScriptDir
    objShell.Run chr(34) & strExe & chr(34) & " --minimized", 0, False
End If
