' Update fields, tables of contents and lists of figures/tables in a .docx, save it, optionally export a PDF.
' Usage: cscript //nologo finalize_word.vbs <file.docx> [file.pdf]
Option Explicit
Dim word, doc, item, args
Set args = WScript.Arguments
Set word = CreateObject("Word.Application")
word.Visible = False
word.DisplayAlerts = 0
Set doc = word.Documents.Open(args(0), False, False)
doc.Fields.Update
For Each item In doc.TablesOfContents
    item.Update
Next
For Each item In doc.TablesOfFigures
    item.Update
Next
doc.Repaginate
For Each item In doc.TablesOfContents
    item.UpdatePageNumbers
Next
For Each item In doc.TablesOfFigures
    item.UpdatePageNumbers
Next
doc.Save
If args.Count > 1 Then doc.ExportAsFixedFormat args(1), 17
WScript.Echo "pages: " & doc.ComputeStatistics(2)
doc.Close False
word.Quit
