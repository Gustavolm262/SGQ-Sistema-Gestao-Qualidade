' Arranca o SGQ em rede, SEM janela. (Usado pela tarefa do Windows e pelo atalho.)
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
pasta = fso.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = pasta
sh.Run """" & pasta & "\iniciar-sgi.bat""", 0, False
