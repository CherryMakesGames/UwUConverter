import argparse
import os
import pathlib
import sys
import traceback

from version import APP_VERSION
from media_formats import (
    AUDIO_INPUTS, AUDIO_OUTPUTS, VIDEO_INPUTS, VIDEO_OUTPUTS,
    AUDIO_ENCODERS, VIDEO_ENCODERS, COMPRESSIBLE_VIDEO,
)

VERSION = APP_VERSION

IMAGE_INPUTS = {
    ".png", ".jpg", ".jpeg", ".webp", ".ico",
    ".tif", ".tiff", ".raw"
}
IMAGE_OUTPUTS = {
    "png", "jpg", "jpeg", "webp", "ico",
    "tif", "tiff", "pdf"
}

DOCUMENT_INPUTS = {".pdf", ".docx", ".odt", ".txt"}
DOCUMENT_OUTPUTS = {"pdf", "docx", "odt", "txt"}

SPREADSHEET_INPUTS = {
    ".xlsx", ".xls", ".xlsb", ".xlsm",
    ".ods", ".csv", ".tsv"
}
SPREADSHEET_OUTPUTS = {
    "pdf", "xlsx", "xls", "ods", "csv", "tsv"
}

MODEL_INPUTS = {
    ".obj", ".stl", ".ply", ".glb"
}
MODEL_OUTPUTS = {
    "obj", "stl", "ply", "glb"
}

BATCH_OUTPUTS = {
    "image": IMAGE_OUTPUTS,
    "video": VIDEO_OUTPUTS | AUDIO_OUTPUTS,
    "audio": AUDIO_OUTPUTS,
    "document": DOCUMENT_OUTPUTS,
    "spreadsheet": SPREADSHEET_OUTPUTS,
    "model": MODEL_OUTPUTS,
}


def bitrate(value):
    value = value.lower()
    scale = {"k": 1000, "m": 1000000}.get(value[-1:], 1)
    amount = int(value[:-1] if scale != 1 else value) * scale
    if not 0 < amount <= 2147483647:
        raise argparse.ArgumentTypeError("Use a positive bitrate such as 192k or 4M")
    return amount


def media_options(args, category, fmt):
    options = {
        key: getattr(args, key)
        for key in ("video_codec", "audio_codec", "video_bitrate", "audio_bitrate",
                    "sample_rate", "channels", "no_audio")
        if getattr(args, key) is not None
    }
    if not options:
        return {}
    if category not in ("audio", "video") or fmt not in AUDIO_OUTPUTS | VIDEO_OUTPUTS:
        raise ValueError("Encoding options require an audio or video conversion")
    if fmt in AUDIO_OUTPUTS and (args.video_codec or args.video_bitrate or args.no_audio):
        raise ValueError("Video options require video output")
    if args.no_audio and any(k in options for k in ("audio_codec", "audio_bitrate", "sample_rate", "channels")):
        raise ValueError("--no-audio conflicts with audio encoding options")
    if args.sample_rate is not None and not 0 < args.sample_rate <= 768000:
        raise ValueError("Sample rate must be between 1 and 768000 Hz")

    from audio_converter import choose_encoder
    video, audio = VIDEO_ENCODERS.get(fmt, ((), AUDIO_ENCODERS.get(fmt)))
    for kind, names in (("video", video), ("audio", audio)):
        key = kind + "_codec"
        if key in options:
            name = options[key]
            if name not in names:
                raise ValueError(f"Unsupported {kind} codec '{name}' for {fmt}. Choose from " + ", ".join(names))
            choose_encoder([name])
    encoder = args.audio_codec or audio[0]
    if args.audio_bitrate and (encoder.startswith("pcm_") or encoder in ("flac", "alac")):
        raise ValueError(f"{encoder} does not accept a target audio bitrate")
    return options


def codecs_command(fmt):
    from audio_converter import available_encoders

    formats = {**VIDEO_ENCODERS, **{k: ((), v) for k, v in AUDIO_ENCODERS.items()}}
    if fmt and fmt not in formats:
        raise ValueError("Unsupported media format: " + fmt)
    for name in [fmt] if fmt else formats:
        video, audio = formats[name]
        print(name.upper())
        for kind, names in (("video", video), ("audio", audio)):
            if names:
                print(f"  {kind}: " + (", ".join(available_encoders(names)) or "unavailable"))
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="UwUConverter",
        description=(
            "UwUConverter command line interface. "
            "Convert files, compress media, or batch-convert folders "
            "without opening the GUI."
        ),
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"UwUConverter {VERSION}",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Print a full traceback if a command fails.",
    )

    commands = parser.add_subparsers(
        dest="command",
        required=True
    )

    # Convert
    convert = commands.add_parser(
        "convert",
        help="Convert one file."
    )
    convert.add_argument(
        "input",
        help="Input file path."
    )
    convert.add_argument(
        "-t", "--to",
        required=True,
        metavar="FORMAT",
        help="Output format, for example webp, mp4, opus, docx, or csv.",
    )
    convert.add_argument(
        "-o", "--output",
        metavar="PATH",
        help="Exact output path."
    )
    convert.add_argument(
        "--output-dir",
        metavar="DIR",
        help="Put the converted file in this directory."
    )
    convert.add_argument(
        "--suffix",
        default="",
        metavar="TEXT",
        help="Append text to the output filename before the extension."
    )
    convert.add_argument(
        "-f", "--force",
        action="store_true",
        help="Overwrite an existing output file."
    )
    convert.add_argument(
        "--delete-source",
        action="store_true",
        help="Delete the source only after conversion succeeds."
    )

    # Compress
    compress = commands.add_parser(
        "compress",
        help="Compress one image or video."
    )
    compress.add_argument(
        "input",
        help="Input file path."
    )
    compression_mode = compress.add_mutually_exclusive_group(
        required=True
    )
    compression_mode.add_argument(
        "--lossless",
        action="store_true",
        help="Run lossless optimization."
    )
    compression_mode.add_argument(
        "--percent",
        type=int,
        metavar="1-99",
        help="Target any file-size reduction from 1 to 99 percent."
    )
    compress.add_argument(
        "-f", "--force",
        action="store_true",
        help="Overwrite the generated output if it already exists."
    )

    # Batch
    batch = commands.add_parser(
        "batch",
        help="Batch-convert a folder without opening the GUI."
    )
    batch.add_argument(
        "folder",
        help="Folder to process. Direct children only."
    )
    batch.add_argument(
        "-c", "--category",
        required=True,
        choices=sorted(BATCH_OUTPUTS),
        help="File category to process."
    )
    batch.add_argument(
        "-t", "--to",
        required=True,
        metavar="FORMAT",
        help="Output format."
    )
    batch.add_argument(
        "-m", "--mode",
        default="folder",
        choices=("replace", "folder", "beside"),
        help=(
            "Output mode: replace originals, create a sibling output "
            "folder, or place outputs beside originals. Default: folder."
        ),
    )
    batch.add_argument(
        "--log",
        action="store_true",
        help="Create a detailed log in the source folder."
    )
    batch.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Only print the final summary."
    )

    codecs = commands.add_parser("codecs", help="List installed encoders by output format.")
    codecs.add_argument("-t", "--to", type=normalize_format, help="Show one output format.")

    for command in (convert, batch):
        group = command.add_argument_group("Media encoding (forces transcoding)")
        group.add_argument("--video-codec", "-vc", type=str.lower, help="Video encoder from the codecs command.")
        group.add_argument("--audio-codec", "-ac", type=str.lower, help="Audio encoder from the codecs command.")
        group.add_argument("--video-bitrate", type=bitrate, help="Target video bitrate, e.g. 4M.")
        group.add_argument("--audio-bitrate", type=bitrate, help="Target audio bitrate, e.g. 192k.")
        group.add_argument("--sample-rate", type=int, help="Audio sample rate in Hz.")
        group.add_argument("--channels", type=int, choices=(1, 2), help="Mono or stereo.")
        group.add_argument("--no-audio", action="store_true", default=None, help="Drop audio from video output.")

    # Archive
    archive = commands.add_parser(
        "archive",
        help="Very basic 7-Zip archive commands."
    )
    archive_commands = archive.add_subparsers(
        dest="archive_command",
        required=True
    )

    archive_create = archive_commands.add_parser(
        "create",
        help="Create an archive with 7-Zip."
    )
    archive_create.add_argument(
        "output",
        help="Output archive path."
    )
    archive_create.add_argument(
        "inputs",
        nargs="+",
        help="Files and folders to add."
    )
    archive_create.add_argument(
        "-t", "--type",
        dest="archive_type",
        choices=(
            "7z", "zip", "tar", "gzip", "gz",
            "bzip2", "bz2", "xz", "wim"
        ),
        help=(
            "Archive type. Defaults to the output extension. "
            "Supports 7z, zip, tar, gzip, bzip2, xz, and wim."
        )
    )
    archive_create.add_argument(
        "-l", "--level",
        type=int,
        default=5,
        metavar="0-9",
        help="Compression level from 0 to 9. Default: 5."
    )
    archive_create.add_argument(
        "-p", "--password",
        help="Archive password."
    )
    archive_create.add_argument(
        "--encrypt-headers",
        action="store_true",
        help="Encrypt filenames too. 7z archives only."
    )
    archive_create.add_argument(
        "-f", "--force",
        action="store_true",
        help="Replace an existing archive."
    )

    archive_extract = archive_commands.add_parser(
        "extract",
        help="Extract an archive."
    )
    archive_extract.add_argument(
        "archive",
        help="Archive to extract."
    )
    archive_extract.add_argument(
        "-o", "--output",
        help="Output folder. Defaults to a folder named after the archive."
    )
    archive_extract.add_argument(
        "-p", "--password",
        help="Archive password."
    )
    archive_extract.add_argument(
        "--here",
        action="store_true",
        help=(
            "Extract directly beside the archive instead of "
            "into an archive-named folder."
        )
    )
    archive_extract.add_argument(
        "--delete-source",
        action="store_true",
        help=(
            "Delete the archive only after extraction succeeds."
        )
    )
    archive_extract.add_argument(
        "--skip-existing",
        action="store_true",
        help="Do not overwrite files that already exist."
    )

    archive_list = archive_commands.add_parser(
        "list",
        help="List archive contents."
    )
    archive_list.add_argument(
        "archive",
        help="Archive to inspect."
    )

    archive_test = archive_commands.add_parser(
        "test",
        help="Test archive integrity."
    )
    archive_test.add_argument(
        "archive",
        help="Archive to test."
    )
    archive_test.add_argument(
        "-p", "--password",
        help="Archive password."
    )

    update = commands.add_parser(
        "update",
        help="Check for and install a UwUConverter update."
    )
    update.add_argument(
        "--check-only",
        action="store_true",
        help="Check for an update without installing it."
    )
    update.add_argument(
        "-y", "--yes",
        action="store_true",
        help="Install without asking for confirmation."
    )

    commands.add_parser(
        "settings",
        help="Open graphical preferences and context-menu customization."
    )
    commands.add_parser(
        "formats",
        help="List supported input and output formats."
    )
    commands.add_parser(
        "install-menu",
        help="Install or refresh file-manager integration."
    )
    commands.add_parser(
        "uninstall-menu",
        help="Remove file-manager integration."
    )

    return parser


def clean_cli_path(value):
    # Windows filenames cannot contain a double quote, so trimming a
    # stray quote here is safe and makes copied PowerShell paths more
    # forgiving. Matching single quotes are also stripped.
    value = str(value).strip()

    if os.name == "nt":
        value = value.strip('"')

        if (
            len(value) >= 2
            and value[0] == "'"
            and value[-1] == "'"
        ):
            value = value[1:-1]

        # Defensively handle a single accidental trailing quote too.
        value = value.rstrip('"')

    return value


def normalize_format(value):
    return value.lower().lstrip(".")


def default_output_path(
    input_path,
    output_format,
    output_dir=None,
    suffix=""
):
    extension = "." + output_format

    parent = (
        pathlib.Path(
            clean_cli_path(output_dir)
        ).expanduser().resolve()
        if output_dir
        else input_path.parent
    )

    filename = input_path.stem + suffix + extension
    output = parent / filename

    if output.resolve() == input_path.resolve():
        output = parent / (
            input_path.stem
            + (suffix or "_converted")
            + extension
        )

    return output


def ensure_output_available(path, force):
    if path.exists() and not force:
        raise FileExistsError(
            f"Output already exists: {path}\n"
            "Use --force to overwrite it."
        )


def convert_command(args):
    source = pathlib.Path(
        clean_cli_path(args.input)
    ).expanduser().resolve()

    if not source.is_file():
        raise FileNotFoundError(
            f"Input file does not exist: {source}"
        )

    output_format = normalize_format(args.to)

    if args.output and args.output_dir:
        raise ValueError(
            "--output and --output-dir cannot be used together."
        )

    if args.output:
        output = pathlib.Path(
            clean_cli_path(args.output)
        ).expanduser().resolve()
    else:
        output = default_output_path(
            source,
            output_format,
            output_dir=args.output_dir,
            suffix=args.suffix,
        )

    output.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    ensure_output_available(
        output,
        args.force
    )

    if source == output:
        raise ValueError("Input and output paths must differ")

    extension = source.suffix.lower()
    category = "video" if extension in VIDEO_INPUTS else "audio" if extension in AUDIO_INPUTS else None
    options = media_options(args, category, output_format)

    if category:
        from batch_converter import dispatch_conversion, make_temp_output, validate_output

        if output_format not in BATCH_OUTPUTS[category]:
            raise ValueError(f"Unsupported output '{output_format}' for {category} input.")
        temp = make_temp_output(output)
        try:
            dispatch_conversion(source, temp, category, output_format, **options)
            validate_output(temp)
            os.replace(temp, output)
        finally:
            temp.unlink(missing_ok=True)

    elif extension in IMAGE_INPUTS:
        from image_converter import convert_image

        if output_format not in IMAGE_OUTPUTS:
            raise ValueError(
                f"Unsupported output '{output_format}' "
                "for image input."
            )

        convert_image(
            str(source),
            str(output),
            output_format
        )

    elif extension in DOCUMENT_INPUTS:
        from document_converter import convert_document

        if output_format not in DOCUMENT_OUTPUTS:
            raise ValueError(
                f"Unsupported output '{output_format}' "
                "for document input."
            )

        document_format = output_format

        if (
            extension == ".pdf"
            and output_format == "docx"
        ):
            document_format = "docx_from_pdf"
        elif extension == ".pdf":
            raise ValueError(
                "PDF input currently only supports DOCX output."
            )

        convert_document(
            str(source),
            str(output),
            document_format
        )


    elif extension in MODEL_INPUTS:
        from model_converter import convert_model

        if output_format not in MODEL_OUTPUTS:
            raise ValueError(
                f"Unsupported output '{output_format}' "
                "for 3D model input."
            )

        convert_model(
            str(source),
            str(output),
            output_format
        )

    elif extension in SPREADSHEET_INPUTS:
        from spreadsheet_converter import convert_spreadsheet

        if output_format not in SPREADSHEET_OUTPUTS:
            raise ValueError(
                f"Unsupported output '{output_format}' "
                "for spreadsheet input."
            )

        convert_spreadsheet(
            str(source),
            str(output),
            output_format
        )

    else:
        raise ValueError(
            "Unsupported input extension: "
            + (extension or "(none)")
        )

    if (
        args.delete_source
        and source != output
        and output.is_file()
        and output.stat().st_size > 0
    ):
        source.unlink()

    print(output)
    return 0


def compress_command(args):
    if (
        not args.lossless
        and not 1 <= args.percent <= 99
    ):
        raise ValueError(
            "--percent must be between 1 and 99."
        )

    from media_compression import (
        compress_image_by_percent,
        compress_image_lossless,
        compress_video_by_percent,
        compress_video_lossless,
        get_output_path,
    )

    source = pathlib.Path(
        clean_cli_path(args.input)
    ).expanduser().resolve()

    if not source.is_file():
        raise FileNotFoundError(
            f"Input file does not exist: {source}"
        )

    extension = source.suffix.lower()

    if extension in COMPRESSIBLE_VIDEO:
        kind = "video"
    elif extension in {
        ".png", ".jpg", ".jpeg", ".webp"
    }:
        kind = "image"
    else:
        raise ValueError(
            "Compression currently supports "
            "MP4/M4V/MKV/MOV/AVI/WEBM and PNG/JPG/JPEG/WEBP."
        )

    suffix = (
        "_lossless"
        if args.lossless
        else f"_compressed_{args.percent}"
    )

    target = pathlib.Path(
        get_output_path(
            str(source),
            suffix
        )
    )

    ensure_output_available(
        target,
        args.force
    )

    if args.force and target.exists():
        target.unlink()

    if kind == "video":
        result = (
            compress_video_lossless(
                str(source)
            )
            if args.lossless
            else compress_video_by_percent(
                str(source),
                args.percent
            )
        )
    else:
        result = (
            compress_image_lossless(
                str(source)
            )
            if args.lossless
            else compress_image_by_percent(
                str(source),
                args.percent
            )
        )

    print(
        pathlib.Path(result).resolve()
    )

    return 0


def batch_progress_printer():
    last_phase = None
    last_processed = -1

    def callback(data):
        nonlocal last_phase, last_processed

        phase = data["phase"]

        if phase == "counting":
            if phase != last_phase:
                print(
                    "Scanning folder...",
                    flush=True
                )

            if (
                data["scanned"]
                and data["scanned"] % 1000 == 0
            ):
                print(
                    f"  {data['scanned']:,} entries checked",
                    flush=True
                )

        elif phase == "converting":
            processed = data["processed"]

            if processed == last_processed:
                return

            last_processed = processed

            print(
                f"[{processed:,}/{data['matched']:,}] "
                f"converted={data['converted']:,} "
                f"skipped={data['skipped']:,} "
                f"failed={data['failed']:,} "
                f"{data['current_file']}",
                flush=True,
            )

        last_phase = phase

    return callback


def batch_command(args):
    from batch_converter import batch_convert_folder

    output_format = normalize_format(
        args.to
    )

    allowed = BATCH_OUTPUTS[
        args.category
    ]

    if output_format not in allowed:
        raise ValueError(
            f"Unsupported {args.category} batch output "
            f"'{output_format}'. Allowed: "
            + ", ".join(sorted(allowed))
        )

    folder = pathlib.Path(
        clean_cli_path(args.folder)
    ).expanduser().resolve()

    if not folder.is_dir():
        raise NotADirectoryError(
            f"Folder does not exist: {folder}"
        )

    action = (
        f"batch_{args.category}_"
        f"{args.mode}_{output_format}"
    )

    progress = (
        None
        if args.quiet
        else batch_progress_printer()
    )

    stats = batch_convert_folder(
        str(folder),
        action,
        progress_callback=progress,
        create_log=args.log,
        media_options=media_options(args, args.category, output_format),
    )

    print(
        "Batch complete: "
        f"matched={stats['matched']:,}, "
        f"processed={stats['processed']:,}, "
        f"converted={stats['converted']:,}, "
        f"skipped={stats['skipped']:,}, "
        f"failed={stats['failed']:,}"
    )

    if stats["log_path"]:
        print(
            f"Log: {stats['log_path']}"
        )

    return 2 if stats["failed"] else 0


def archive_command(args):
    from archive_manager import (
        create_archive,
        extract_archive_with_options,
        list_archive,
        test_archive,
    )

    if args.archive_command == "create":
        output = create_archive(
            clean_cli_path(args.output),
            [
                clean_cli_path(item)
                for item in args.inputs
            ],
            archive_format=args.archive_type,
            level=args.level,
            password=args.password,
            encrypt_headers=args.encrypt_headers,
            force=args.force,
        )
        print(output)
        return 0

    if args.archive_command == "extract":
        archive_path = pathlib.Path(
            clean_cli_path(args.archive)
        ).expanduser().resolve()

        if args.here and args.output:
            raise ValueError(
                "--here and --output cannot be used together."
            )

        output_dir = (
            archive_path.parent
            if args.here
            else (
                clean_cli_path(args.output)
                if args.output
                else None
            )
        )

        output = extract_archive_with_options(
            archive_path,
            output_dir=output_dir,
            password=args.password,
            overwrite=not args.skip_existing,
            delete_source=args.delete_source,
        )
        print(output)
        return 0

    if args.archive_command == "list":
        return list_archive(
            clean_cli_path(args.archive)
        )

    if args.archive_command == "test":
        return test_archive(
            clean_cli_path(args.archive),
            password=args.password,
        )

    raise ValueError(
        "Unknown archive command: "
        + str(args.archive_command)
    )


def formats_command():
    sections = [
        (
            "Video",
            VIDEO_INPUTS,
            VIDEO_OUTPUTS | AUDIO_OUTPUTS
        ),
        (
            "Audio",
            AUDIO_INPUTS,
            AUDIO_OUTPUTS
        ),
        (
            "Images",
            IMAGE_INPUTS,
            IMAGE_OUTPUTS
        ),
        (
            "Documents",
            DOCUMENT_INPUTS,
            DOCUMENT_OUTPUTS
        ),
        (
            "Spreadsheets",
            SPREADSHEET_INPUTS,
            SPREADSHEET_OUTPUTS
        ),
        (
            "3D Models",
            MODEL_INPUTS,
            MODEL_OUTPUTS
        ),
    ]

    for title, inputs, outputs in sections:
        print(title)
        print(
            "  input:  "
            + ", ".join(
                sorted(
                    item.lstrip(".")
                    for item in inputs
                )
            )
        )
        print(
            "  output: "
            + ", ".join(
                sorted(outputs)
            )
        )

    return 0


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "convert":
            return convert_command(args)

        if args.command == "compress":
            return compress_command(args)

        if args.command == "batch":
            return batch_command(args)

        if args.command == "archive":
            return archive_command(args)

        if args.command == "update":
            from updater import run_update

            return run_update(
                force=True,
                check_only=args.check_only,
                assume_yes=args.yes,
            )

        if args.command == "settings":
            from settings_ui import open_settings
            open_settings()
            return 0

        if args.command == "codecs":
            return codecs_command(args.to)

        if args.command == "formats":
            return formats_command()

        if args.command == "install-menu":
            import platform_menu
            from file_types import file_types

            platform_menu.CreateExtensions(
                file_types
            )
            print(
                "UwUConverter file-manager integration "
                "installed/refreshed."
            )
            return 0

        if args.command == "uninstall-menu":
            import platform_menu
            from file_types import file_types

            platform_menu.RemoveExtensions(
                file_types
            )
            print(
                "UwUConverter file-manager integration removed."
            )
            return 0

        parser.error(
            "Unknown command"
        )

    except KeyboardInterrupt:
        print(
            "Cancelled.",
            file=sys.stderr
        )
        return 130

    except Exception as error:
        if args.debug:
            traceback.print_exc()
        else:
            print(
                f"error: {error}",
                file=sys.stderr
            )

        return 1


if __name__ == "__main__":
    raise SystemExit(main())
