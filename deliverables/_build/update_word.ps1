param([string]$Docx, [string]$Pdf)
# Met à jour tous les champs (TOC, légendes, renvois) avec Word, enregistre le DOCX et exporte le PDF.
$ErrorActionPreference = "Stop"
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
  $doc = $word.Documents.Open($Docx, $false, $false)
  $doc.Repaginate()
  for ($i = 0; $i -lt 2; $i++) {
    $doc.Fields.Update() | Out-Null
    foreach ($t in $doc.TablesOfContents) { $t.Update() }
    foreach ($t in $doc.TablesOfFigures) { $t.Update() }
    $doc.Repaginate()
  }
  $pages = $doc.ComputeStatistics(2)
  Write-Output "PAGES=$pages"
  $doc.Save()
  if ($Pdf) { $doc.ExportAsFixedFormat($Pdf, 17) }
  $doc.Close($false)
} finally {
  $word.Quit()
}
