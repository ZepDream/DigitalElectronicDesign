# =============================================================================
#  modelsim.tcl -- ModelSim startup script (auto-loaded from the current dir)
#
#  ModelSim 10.6e on this machine starts with Tcl encoding = iso8859-1, so the
#  source window decodes files as Latin-1 and Chinese comments look like
#  "u" + garbage.  The project sources are UTF-8, so tell ModelSim about it:
#
#    PrefSource(encoding)  -> encoding used by the Source window / editor
#    encoding system       -> encoding used by Tcl when reading files (.do etc.)
#
#  ModelSim loads "modelsim.tcl" from the current working directory at startup;
#  run_sim.bat / run_gui.bat / open_project.bat all "cd" into exp3\sim first,
#  so launching through those scripts picks this up automatically.
#
#  If Chinese in the Source window is still garbled, change "utf-8" below to
#  "gbk" - but then the files themselves must be GBK as well.
# =============================================================================
set PrefSource(encoding) "utf-8"
encoding system utf-8

puts "modelsim.tcl: source/editor encoding = utf-8"
