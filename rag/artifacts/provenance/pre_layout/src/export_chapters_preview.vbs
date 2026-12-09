' Late-bound Word automation avoids the local PowerShell PIA/type-library cast failure.
Option Explicit
Const wdDoNotSaveChanges = 0
Const wdExportFormatPDF = 17
Const wdStatisticPages = 2
Dim wordApp, chapterDoc, fileSystem, chapterPath, previewPath, errorNumber, errorDescription, pageCount
Set fileSystem = CreateObject("Scripting.FileSystemObject")
chapterPath = fileSystem.GetAbsolutePathName(fileSystem.BuildPath(fileSystem.GetParentFolderName(WScript.ScriptFullName), "..\docs\CHUONG_1_2.docx"))
previewPath = fileSystem.BuildPath(fileSystem.GetParentFolderName(chapterPath), "CHUONG_1_2.preview.pdf")
On Error Resume Next
Set wordApp = CreateObject("Word.Application")
If Err.Number <> 0 Then
    WScript.Echo "Word creation failed: " & Err.Description
    WScript.Quit 1
End If
wordApp.Visible = False
wordApp.DisplayAlerts = 0
Set chapterDoc = wordApp.Documents.Open(chapterPath, False, True, False)
If Err.Number = 0 Then
    chapterDoc.Repaginate
    pageCount = chapterDoc.ComputeStatistics(wdStatisticPages)
    chapterDoc.ExportAsFixedFormat previewPath, wdExportFormatPDF
End If
errorNumber = Err.Number
errorDescription = Err.Description
Err.Clear
If Not chapterDoc Is Nothing Then chapterDoc.Close wdDoNotSaveChanges
wordApp.Quit wdDoNotSaveChanges
Set chapterDoc = Nothing
Set wordApp = Nothing
If errorNumber <> 0 Then
    WScript.Echo "PDF preview failed: " & errorDescription
    WScript.Quit 1
End If
WScript.Echo "Word PDF preview: " & previewPath & "; pages=" & pageCount
