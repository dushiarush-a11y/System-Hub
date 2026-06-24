Set sh = CreateObject("WScript.Shell")
projectDir = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
pythonw = projectDir & "\.venv\Scripts\pythonw.exe"
mainPy = projectDir & "\main.py"
sh.CurrentDirectory = projectDir
sh.Run """" & pythonw & """ """ & mainPy & """ --start-minimized", 0, False
