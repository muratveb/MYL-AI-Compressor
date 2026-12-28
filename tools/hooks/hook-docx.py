"""Ship the runtime templates, excluding the unpacked OPC source tree.

Its [Content_Types].xml is a reserved package part for MakeAppx.
"""
from PyInstaller.utils.hooks import collect_data_files

datas = collect_data_files("docx", includes=["templates/*.xml", "templates/default.docx"])
