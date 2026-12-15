' Telegram Most for Windows - Delayed Autostart (5 minutes)
' Waits 5 minutes (300 000 ms) after Windows login before launching to system tray.

WScript.Sleep 300000

Set objFSO = CreateObject("Scripting.FileSystemObject")
Set objShell = CreateObject("WScript.Shell")

strScriptDir = objFSO.GetParentFolderName(WScript.ScriptFullName)
strExe = objFSO.BuildPath(strScriptDir, "TelegramMost.exe")

If objFSO.FileExists(strExe) Then
    objShell.CurrentDirectory = strScriptDir
    objShell.Run chr(34) & strExe & chr(34) & " --minimized", 0, False
End If
