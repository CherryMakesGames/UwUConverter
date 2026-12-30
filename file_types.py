from media_formats import AUDIO_INPUTS, VIDEO_INPUTS, AUDIO_ENCODERS, VIDEO_ENCODERS
from media_formats import COMPRESSIBLE_VIDEO


def conversion_items(formats, extension):
    return [
        (f"{i:02}_{fmt}", "Convert To " + ("Audio OGG" if fmt == "ogg" else fmt.upper()), fmt.upper())
        for i, fmt in enumerate(formats, 1)
        if "." + fmt != extension
    ]


def video_items(extension):
    items = [
        ("01_music", "Music Conversions", conversion_items(AUDIO_ENCODERS, extension)),
        ("02_video", "Video Conversions", conversion_items(VIDEO_ENCODERS, extension)),
    ]
    if extension in COMPRESSIBLE_VIDEO:
        items.append(("03_compression", "Compression", [
            ("01_lossless", "Lossless Optimize", "VIDEO_COMPRESS_LOSSLESS"),
            ("02_25", "Compress By 25%", "VIDEO_COMPRESS_25"),
            ("03_50", "Compress By 50%", "VIDEO_COMPRESS_50"),
            ("04_75", "Compress By 75%", "VIDEO_COMPRESS_75"),
        ]))
    return items


file_types = {
    **{ext: video_items(ext) for ext in sorted(VIDEO_INPUTS)},
    **{ext: conversion_items(AUDIO_ENCODERS, ext) for ext in sorted(AUDIO_INPUTS)},

    # images
    ".png": [
        ("01_conversion", "Image Conversions", [
            ("01_jpg", "Convert To JPG", "JPG"),
            ("02_jpeg", "Convert To JPEG", "JPEG"),
            ("03_webp", "Convert To WEBP", "WEBP"),
            ("04_ico", "Convert To ICO", "ICO"),
            ("05_tif", "Convert To TIF", "TIF"),
            ("06_tiff", "Convert To TIFF", "TIFF"),
            ("07_pdf", "Convert To PDF", "PDF")
        ]),
        ("02_compression", "Compression", [
            ("01_lossless", "Lossless Optimize", "IMAGE_COMPRESS_LOSSLESS"),
            ("02_25", "Compress By 25%", "IMAGE_COMPRESS_25"),
            ("03_50", "Compress By 50%", "IMAGE_COMPRESS_50"),
            ("04_75", "Compress By 75%", "IMAGE_COMPRESS_75")
        ])
    ],
    ".jpg": [
        ("01_conversion", "Image Conversions", [
            ("01_png", "Convert To PNG", "PNG"),
            ("02_jpeg", "Convert To JPEG", "JPEG"),
            ("03_webp", "Convert To WEBP", "WEBP"),
            ("04_ico", "Convert To ICO", "ICO"),
            ("05_tif", "Convert To TIF", "TIF"),
            ("06_tiff", "Convert To TIFF", "TIFF"),
            ("07_pdf", "Convert To PDF", "PDF")
        ]),
        ("02_compression", "Compression", [
            ("01_lossless", "Lossless Optimize", "IMAGE_COMPRESS_LOSSLESS"),
            ("02_25", "Compress By 25%", "IMAGE_COMPRESS_25"),
            ("03_50", "Compress By 50%", "IMAGE_COMPRESS_50"),
            ("04_75", "Compress By 75%", "IMAGE_COMPRESS_75")
        ])
    ],
    ".jpeg": [
        ("01_conversion", "Image Conversions", [
            ("01_png", "Convert To PNG", "PNG"),
            ("02_jpg", "Convert To JPG", "JPG"),
            ("03_webp", "Convert To WEBP", "WEBP"),
            ("04_ico", "Convert To ICO", "ICO"),
            ("05_tif", "Convert To TIF", "TIF"),
            ("06_tiff", "Convert To TIFF", "TIFF"),
            ("07_pdf", "Convert To PDF", "PDF")
        ]),
        ("02_compression", "Compression", [
            ("01_lossless", "Lossless Optimize", "IMAGE_COMPRESS_LOSSLESS"),
            ("02_25", "Compress By 25%", "IMAGE_COMPRESS_25"),
            ("03_50", "Compress By 50%", "IMAGE_COMPRESS_50"),
            ("04_75", "Compress By 75%", "IMAGE_COMPRESS_75")
        ])
    ],
    ".webp": [
        ("01_conversion", "Image Conversions", [
            ("01_png", "Convert To PNG", "PNG"),
            ("02_jpg", "Convert To JPG", "JPG"),
            ("03_jpeg", "Convert To JPEG", "JPEG"),
            ("04_ico", "Convert To ICO", "ICO"),
            ("05_tif", "Convert To TIF", "TIF"),
            ("06_tiff", "Convert To TIFF", "TIFF"),
            ("07_pdf", "Convert To PDF", "PDF")
        ]),
        ("02_compression", "Compression", [
            ("01_lossless", "Lossless Optimize", "IMAGE_COMPRESS_LOSSLESS"),
            ("02_25", "Compress By 25%", "IMAGE_COMPRESS_25"),
            ("03_50", "Compress By 50%", "IMAGE_COMPRESS_50"),
            ("04_75", "Compress By 75%", "IMAGE_COMPRESS_75")
        ])
    ],
    ".ico": [
        ("01_png", "Convert To PNG", "PNG"),
        ("02_jpg", "Convert To JPG", "JPG"),
        ("03_jpeg", "Convert To JPEG", "JPEG"),
        ("04_webp", "Convert To WEBP", "WEBP"),
        ("05_pdf", "Convert To PDF", "PDF")
    ],
    ".raw": [
        ("01_png", "Convert To PNG", "PNG"),
        ("02_jpg", "Convert To JPG", "JPG"),
        ("03_jpeg", "Convert To JPEG", "JPEG"),
        ("04_webp", "Convert To WEBP", "WEBP"),
        ("05_ico", "Convert To ICO", "ICO"),
        ("06_tif", "Convert To TIF", "TIF"),
        ("07_tiff", "Convert To TIFF", "TIFF"),
        ("08_pdf", "Convert To PDF", "PDF")
    ],


    ".tif": [
        ("01_conversion", "Image Conversions", [
            ("01_png", "Convert To PNG", "PNG"),
            ("02_jpg", "Convert To JPG", "JPG"),
            ("03_jpeg", "Convert To JPEG", "JPEG"),
            ("04_webp", "Convert To WEBP", "WEBP"),
            ("05_ico", "Convert To ICO", "ICO"),
            ("06_tiff", "Convert To TIFF", "TIFF"),
            ("07_pdf", "Convert To PDF", "PDF")
        ])
    ],
    ".tiff": [
        ("01_conversion", "Image Conversions", [
            ("01_png", "Convert To PNG", "PNG"),
            ("02_jpg", "Convert To JPG", "JPG"),
            ("03_jpeg", "Convert To JPEG", "JPEG"),
            ("04_webp", "Convert To WEBP", "WEBP"),
            ("05_ico", "Convert To ICO", "ICO"),
            ("06_tif", "Convert To TIF", "TIF"),
            ("07_pdf", "Convert To PDF", "PDF")
        ])
    ],


    # 3D models
    ".obj": [
        ("01_stl", "Convert To STL", "MODELSTL"),
        ("02_ply", "Convert To PLY", "MODELPLY"),
        ("03_glb", "Convert To GLB", "MODELGLB")
    ],
    ".stl": [
        ("01_obj", "Convert To OBJ", "MODELOBJ"),
        ("02_ply", "Convert To PLY", "MODELPLY"),
        ("03_glb", "Convert To GLB", "MODELGLB")
    ],
    ".ply": [
        ("01_obj", "Convert To OBJ", "MODELOBJ"),
        ("02_stl", "Convert To STL", "MODELSTL"),
        ("03_glb", "Convert To GLB", "MODELGLB")
    ],
    ".glb": [
        ("01_obj", "Convert To OBJ", "MODELOBJ"),
        ("02_stl", "Convert To STL", "MODELSTL"),
        ("03_ply", "Convert To PLY", "MODELPLY")
    ],

    # documents
    ".pdf": [
        ("01_docx", "Convert To DOCX", "DOCXFPDF")
    ],
    ".docx": [
        ("01_pdf", "Convert To PDF", "DOCPDF"),
        ("02_txt", "Convert To TXT", "DOCTXT"),
        ("03_odt", "Convert To ODT", "DOCODT")
    ],
    ".txt": [
        ("01_pdf", "Convert To PDF", "DOCPDF"),
        ("02_odt", "Convert To ODT", "DOCODT"),
        ("03_docx", "Convert To DOCX", "DOCDOCX")
    ],
    ".odt": [
        ("01_pdf", "Convert To PDF", "DOCPDF"),
        ("02_txt", "Convert To TXT", "DOCTXT"),
        ("03_docx", "Convert To DOCX", "DOCDOCX")
    ],

    # spreadsheets
    ".xlsx": [
        ("01_pdf", "Convert To PDF", "SHEETPDF"),
        ("02_xls", "Convert To XLS", "SHEETXLS"),
        ("03_ods", "Convert To ODS", "SHEETODS"),
        ("04_csv", "Convert To CSV", "SHEETCSV"),
        ("05_tsv", "Convert To TSV", "SHEETTSV")
    ],
    ".xls": [
        ("01_pdf", "Convert To PDF", "SHEETPDF"),
        ("02_xlsx", "Convert To XLSX", "SHEETXLSX"),
        ("03_ods", "Convert To ODS", "SHEETODS"),
        ("04_csv", "Convert To CSV", "SHEETCSV"),
        ("05_tsv", "Convert To TSV", "SHEETTSV")
    ],
    ".ods": [
        ("01_pdf", "Convert To PDF", "SHEETPDF"),
        ("02_xlsx", "Convert To XLSX", "SHEETXLSX"),
        ("03_xls", "Convert To XLS", "SHEETXLS"),
        ("04_csv", "Convert To CSV", "SHEETCSV"),
        ("05_tsv", "Convert To TSV", "SHEETTSV")
    ],
    ".csv": [
        ("01_pdf", "Convert To PDF", "SHEETPDF"),
        ("02_xlsx", "Convert To XLSX", "SHEETXLSX"),
        ("03_xls", "Convert To XLS", "SHEETXLS"),
        ("04_ods", "Convert To ODS", "SHEETODS"),
        ("05_tsv", "Convert To TSV", "SHEETTSV")
    ],
    ".xlsb": [
        ("01_pdf", "Convert To PDF", "SHEETPDF"),
        ("02_xlsx", "Convert To XLSX", "SHEETXLSX"),
        ("03_xls", "Convert To XLS", "SHEETXLS"),
        ("04_ods", "Convert To ODS", "SHEETODS"),
        ("05_csv", "Convert To CSV", "SHEETCSV"),
        ("06_tsv", "Convert To TSV", "SHEETTSV")
    ],
    ".xlsm": [
        ("01_pdf", "Convert To PDF", "SHEETPDF"),
        ("02_xlsx", "Convert To XLSX", "SHEETXLSX"),
        ("03_xls", "Convert To XLS", "SHEETXLS"),
        ("04_ods", "Convert To ODS", "SHEETODS"),
        ("05_csv", "Convert To CSV", "SHEETCSV"),
        ("06_tsv", "Convert To TSV", "SHEETTSV")
    ],
    ".tsv": [
        ("01_pdf", "Convert To PDF", "SHEETPDF"),
        ("02_xlsx", "Convert To XLSX", "SHEETXLSX"),
        ("03_xls", "Convert To XLS", "SHEETXLS"),
        ("04_ods", "Convert To ODS", "SHEETODS"),
        ("05_csv", "Convert To CSV", "SHEETCSV")
    ]
}
