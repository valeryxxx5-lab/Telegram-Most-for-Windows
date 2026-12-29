' ============================================================================
' Telegram Most for Windows (v1.3.0) — Out-of-Process Auto-Update Script
' File: tools/apply_update.vbs
'
' Arguments:
'   WScript.Arguments(0) : TargetPID      (e.g., 14520)
'   WScript.Arguments(1) : ZipPath        (e.g., %TEMP%\TelegramMost_Update\Telegram_Most_v1.3.0_Portable_Release.zip)
'   WScript.Arguments(2) : InstallDir     (e.g., F:\Program\Telegram Most for Windows)
'   WScript.Arguments(3) : CurrentVersion (e.g., 1.2.6)
'
' Guarantees:
'   1. Waits up to 10s for TargetPID to exit gracefully; force-kills on timeout.
'   2. Backs up current binaries/code to InstallDir\backup_v<CurrentVersion>.
'   3. NEVER modifies or deletes %APPDATA%\TelegramMost, .env, settings.json,
'      *.session, *.db, logs\, or outbox\.
'   4. Extracts ZIP to staging folder and copies updated application files.
'   5. Automatic Rollback from backup_v<CurrentVersion> if extraction/copy fails.
'   6. Launches updated start_now.vbs and cleans up temporary staging artifacts.
' ============================================================================

Option Explicit
On Error Resume Next

Dim objShell, objFSO, objWMIService
Set objShell = CreateObject("WScript.Shell")
Set objFSO = CreateObject("Scripting.FileSystemObject")

If WScript.Arguments.Count < 4 Then
    WScript.Quit 1
End If

Dim targetPID, zipPath, installDir, currentVer
targetPID = CLng(WScript.Arguments(0))
zipPath = WScript.Arguments(1)
installDir = WScript.Arguments(2)
currentVer = WScript.Arguments(3)

' Remove trailing backslash from installDir if present
If Right(installDir, 1) = "\" Then
    installDir = Left(installDir, Len(installDir) - 1)
End If

Dim tempUpdateDir, logFile, stagingDir, backupDir
tempUpdateDir = objFSO.GetParentFolderName(zipPath)
logFile = installDir & "\update_install.log"
stagingDir = tempUpdateDir & "\extracted_" & targetPID
backupDir = installDir & "\backup_v" & currentVer

Sub WriteLog(msg)
    On Error Resume Next
    Dim ts
    Set ts = objFSO.OpenTextFile(logFile, 8, True)
    If Err.Number = 0 Then
        ts.WriteLine "[" & Now() & "] " & msg
        ts.Close
    End If
    Err.Clear
End Sub

WriteLog "=== Starting Auto-Update from v" & currentVer & " (PID=" & targetPID & ") ==="
WriteLog "Archive: " & zipPath
WriteLog "Target Dir: " & installDir

' ----------------------------------------------------------------------------
' STEP 1: Wait for TelegramMost process termination (up to 10 seconds)
' ----------------------------------------------------------------------------
Set objWMIService = GetObject("winmgmts:\\.\root\cimv2")
Dim i, colProcess, isRunning
For i = 1 To 20
    isRunning = False
    If Not (objWMIService Is Nothing) Then
        Set colProcess = objWMIService.ExecQuery("Select * from Win32_Process Where ProcessId = " & targetPID)
        If colProcess.Count > 0 Then
            isRunning = True
        End If
    End If
    If Not isRunning Then
        WriteLog "Process PID " & targetPID & " exited gracefully."
        Exit For
    End If
    WScript.Sleep 500
Next

If isRunning Then
    WriteLog "Timeout (10s) waiting for PID " & targetPID & ". Force-killing process..."
    objShell.Run "cmd.exe /c taskkill /F /PID " & targetPID & " /T", 0, True
    WScript.Sleep 1000
End If

' ----------------------------------------------------------------------------
' STEP 2: Backup current application binaries and code into backup_vX.Y.Z
' (User data in %APPDATA%\TelegramMost, .env, settings.json, *.session are untouched)
' ----------------------------------------------------------------------------
WriteLog "Creating backup in: " & backupDir
If objFSO.FolderExists(backupDir) Then
    objFSO.DeleteFolder backupDir, True
End If
objFSO.CreateFolder backupDir

Dim appDirs, appFiles, itemName, srcPath, dstPath
appDirs = Array("src", "assets", "bin", "tools", "_internal")
appFiles = Array("TelegramMost.exe", "start_now.vbs", "delayed_autostart.vbs", "requirements.txt", "README.md", "README_EN.md", "SECURITY.md")

For Each itemName In appDirs
    srcPath = installDir & "\" & itemName
    dstPath = backupDir & "\" & itemName
    If objFSO.FolderExists(srcPath) Then
        objFSO.CopyFolder srcPath, dstPath, True
    End If
Next

For Each itemName In appFiles
    srcPath = installDir & "\" & itemName
    dstPath = backupDir & "\" & itemName
    If objFSO.FileExists(srcPath) Then
        objFSO.CopyFile srcPath, dstPath, True
    End If
Next
Err.Clear

' ----------------------------------------------------------------------------
' STEP 3: Extract ZIP archive to staging directory and overwrite app files
' ----------------------------------------------------------------------------
If objFSO.FolderExists(stagingDir) Then
    objFSO.DeleteFolder stagingDir, True
End If
objFSO.CreateFolder stagingDir

Function EscapePsSingleQuote(val)
    EscapePsSingleQuote = Replace(CStr(val), "'", "''")
End Function

WriteLog "Extracting ZIP archive to staging folder: " & stagingDir
Dim psCmd, psExitCode, safeZipPs, safeStagingPs
safeZipPs = EscapePsSingleQuote(zipPath)
safeStagingPs = EscapePsSingleQuote(stagingDir)
psCmd = "powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -Command " & _
        """Expand-Archive -LiteralPath '" & safeZipPs & "' -DestinationPath '" & safeStagingPs & "' -Force"""
psExitCode = objShell.Run(psCmd, 0, True)

' If single root subfolder inside ZIP, unwrap it
Dim stagingRoot, subFolder, folderObj
stagingRoot = stagingDir
Set folderObj = objFSO.GetFolder(stagingDir)
If folderObj.Files.Count = 0 And folderObj.SubFolders.Count = 1 Then
    For Each subFolder In folderObj.SubFolders
        stagingRoot = subFolder.Path
    Next
End If

Dim updateFailed
updateFailed = False
If psExitCode <> 0 Or Not objFSO.FolderExists(stagingRoot) Then
    WriteLog "ERROR: Extraction failed with exit code " & psExitCode
    updateFailed = True
End If

If Not updateFailed Then
    ' Copy updated directories and files into installDir (preserving user data)
    Dim fObj, dObj, baseNameLower
    Set folderObj = objFSO.GetFolder(stagingRoot)
    For Each dObj In folderObj.SubFolders
        baseNameLower = LCase(dObj.Name)
        ' Never overwrite runtime user directories
        If baseNameLower <> "outbox" And baseNameLower <> "logs" And baseNameLower <> "temp" And baseNameLower <> "config" Then
            objFSO.CopyFolder dObj.Path, installDir & "\" & dObj.Name, True
            If Err.Number <> 0 Then
                WriteLog "ERROR copying folder " & dObj.Name & ": " & Err.Description
                updateFailed = True
                Err.Clear
                Exit For
            End If
        End If
    Next

    If Not updateFailed Then
        For Each fObj In folderObj.Files
            baseNameLower = LCase(fObj.Name)
            ' Never overwrite .env, settings.json, *.session, or *.db
            If baseNameLower <> ".env" And baseNameLower <> "settings.json" And Right(baseNameLower, 8) <> ".session" And Right(baseNameLower, 3) <> ".db" Then
                objFSO.CopyFile fObj.Path, installDir & "\" & fObj.Name, True
                If Err.Number <> 0 Then
                    WriteLog "ERROR copying file " & fObj.Name & ": " & Err.Description
                    updateFailed = True
                    Err.Clear
                    Exit For
                End If
            End If
        Next
    End If
End If

' ----------------------------------------------------------------------------
' STEP 4: Rollback on error
' ----------------------------------------------------------------------------
If updateFailed Then
    WriteLog "CRITICAL: Update failed! Rolling back from " & backupDir & "..."
    For Each itemName In appDirs
        srcPath = backupDir & "\" & itemName
        dstPath = installDir & "\" & itemName
        If objFSO.FolderExists(srcPath) Then
            objFSO.CopyFolder srcPath, dstPath, True
        End If
    Next
    For Each itemName In appFiles
        srcPath = backupDir & "\" & itemName
        dstPath = installDir & "\" & itemName
        If objFSO.FileExists(srcPath) Then
            objFSO.CopyFile srcPath, dstPath, True
        End If
    Next
    Err.Clear
    WriteLog "Rollback completed."
Else
    WriteLog "Update files applied successfully!"
End If

' ----------------------------------------------------------------------------
' STEP 5: Relaunch application via start_now.vbs (or TelegramMost.exe)
' ----------------------------------------------------------------------------
Dim startVbs, exePath
startVbs = installDir & "\start_now.vbs"
exePath = installDir & "\TelegramMost.exe"

If objFSO.FileExists(startVbs) Then
    WriteLog "Launching start_now.vbs..."
    objShell.CurrentDirectory = installDir
    objShell.Run "wscript.exe """ & startVbs & """", 0, False
ElseIf objFSO.FileExists(exePath) Then
    WriteLog "Launching TelegramMost.exe --minimized..."
    objShell.CurrentDirectory = installDir
    objShell.Run """" & exePath & """ --minimized", 0, False
End If

' ----------------------------------------------------------------------------
' STEP 6: Cleanup temporary update staging files & rotate old backups (keep=1)
' ----------------------------------------------------------------------------
WriteLog "Cleaning up temporary files..."
If objFSO.FolderExists(stagingDir) Then
    objFSO.DeleteFolder stagingDir, True
End If
If Not updateFailed Then
    If objFSO.FileExists(zipPath) Then
        objFSO.DeleteFile zipPath, True
    End If
    Dim subDir, keepBackupName
    keepBackupName = LCase("backup_v" & currentVer)
    For Each subDir In objFSO.GetFolder(installDir).SubFolders
        If Left(LCase(subDir.Name), 8) = "backup_v" And LCase(subDir.Name) <> keepBackupName Then
            objFSO.DeleteFolder subDir.Path, True
            If Err.Number = 0 Then
                WriteLog "Removed old backup: " & subDir.Name
            Else
                WriteLog "WARNING: Could not remove old backup " & subDir.Name & ": " & Err.Description
                Err.Clear
            End If
        End If
    Next
End If
WriteLog "=== Auto-Update finished ==="
WScript.Quit 0
